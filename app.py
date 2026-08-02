import os
import json
import secrets
from datetime import datetime, date, timedelta
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, send_file, make_response
from flask_login import login_required, current_user
from sqlalchemy import func, desc, or_, and_

from config import Config
from models import db, Admin, Session, Question, QuestionOption, Participant, Feedback, FeedbackAnswer, Setting, AuditLog
from auth import auth_bp, login_manager, log_audit
from qr_generator import generate_session_qr, get_qr_data_uri
from reports import generate_pdf_report, export_feedbacks_to_excel, export_feedbacks_to_csv
from email_service import send_user_credentials_email, send_test_smtp_email, get_smtp_host_for_email

app = Flask(__name__, static_folder='static', static_url_path='/static')
app.config.from_object(Config)

# Initialize Extensions
db.init_app(app)
login_manager.init_app(app)
app.register_blueprint(auth_bp)

# Production Startup: Ensure directories, tables, and admin seed exist on deployment
with app.app_context():
    try:
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        os.makedirs(app.config['QR_FOLDER'], exist_ok=True)
        db.create_all()
        # Seed initial admin account if database is freshly initialized
        if not Admin.query.first():
            admin = Admin(
                username='admin',
                email='admin@institute.edu',
                full_name='System Administrator',
                role='SuperAdmin'
            )
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()

        # Seed initial session #1 if database has no sessions yet
        if not Session.query.first():
            admin_user = Admin.query.first()
            if admin_user:
                token = secrets.token_urlsafe(12)
                demo_session = Session(
                    session_code="SESS-101",
                    token=token,
                    title="Advanced Machine Learning & Neural Networks",
                    event_name="Tech Vision Seminar 2026",
                    faculty_name="Dr. Alan Turing",
                    subject="Artificial Intelligence",
                    department="Computer Science",
                    semester="Semester 6",
                    venue="Auditorium Hall A",
                    session_date=date.today(),
                    start_time="10:00 AM",
                    end_time="12:30 PM",
                    description="Interactive session covering machine learning, deep neural networks, and live feedback.",
                    status="Active",
                    created_by_id=admin_user.id
                )
                db.session.add(demo_session)
                db.session.commit()
                
                default_qs = [
                    ("How clear were the explanations and presentation materials?", "rating_star", True, 1),
                    ("How engaging and knowledgeable was the speaker?", "rating_emoji", True, 2),
                    ("Was the session well-structured and delivered on schedule?", "yes_no", True, 3),
                    ("Any suggestions or additional feedback?", "paragraph", False, 4)
                ]
                for q_t, q_tp, req, sort_i in default_qs:
                    db.session.add(Question(session_id=demo_session.id, question_text=q_t, question_type=q_tp, is_required=req, sort_order=sort_i))
                db.session.commit()
    except Exception as init_err:
        app.logger.warning(f"Startup initialization notice: {init_err}")



# Context processor for global settings
@app.context_processor
def inject_global_settings():
    try:
        college_setting = Setting.query.filter_by(setting_key='college_name').first()
        logo_setting = Setting.query.filter_by(setting_key='college_logo').first()
        college_name = college_setting.setting_value if college_setting else Config.ORGANIZATION_NAME
        college_logo = logo_setting.setting_value if logo_setting else None
    except Exception:
        college_name = Config.ORGANIZATION_NAME
        college_logo = None
    return dict(
        app_name=Config.APP_NAME,
        college_name=college_name,
        college_logo=college_logo,
        current_year=datetime.now().year
    )

# Helper function: Calculate score
def calculate_feedback_score(answers_dict, session_id):
    """
    Calculates overall score percentage (0 - 100%) and performance label.
    Only rating questions (5-Star, Emoji, Yes/No) count towards score calculation.
    """
    questions = Question.query.filter_by(session_id=session_id).all()
    question_map = {q.id: q for q in questions}
    
    total_rating_questions = 0
    sum_percentages = 0.0
    processed_answers = []
    
    for q_id_str, val in answers_dict.items():
        try:
            q_id = int(q_id_str)
        except ValueError:
            continue
            
        question = question_map.get(q_id)
        if not question:
            continue
            
        rating_value = None
        rating_percentage = None
        answer_text = None
        
        q_type = question.question_type
        
        if q_type in ['rating_star', 'rating_emoji']:
            try:
                r_val = float(val)
                rating_value = r_val
                # 1 Star = 20%, 2 Star = 40%, 3 Star = 60%, 4 Star = 80%, 5 Star = 100%
                rating_percentage = min(100.0, max(0.0, r_val * 20.0))
                sum_percentages += rating_percentage
                total_rating_questions += 1
                answer_text = f"{int(r_val)} Star / Emoji Rating"
            except (ValueError, TypeError):
                answer_text = str(val)

        elif q_type == 'percentage_slider':
            try:
                r_val = float(val)
                rating_value = r_val
                rating_percentage = min(100.0, max(0.0, r_val))
                sum_percentages += rating_percentage
                total_rating_questions += 1
                answer_text = f"{int(r_val)}%"
            except (ValueError, TypeError):
                answer_text = str(val)
                
        elif q_type == 'yes_no':
            ans_str = str(val).strip().lower()
            if ans_str in ['yes', '1', 'true']:
                rating_value = 1.0
                rating_percentage = 100.0
                answer_text = "Yes"
            else:
                rating_value = 0.0
                rating_percentage = 0.0
                answer_text = "No"
            sum_percentages += rating_percentage
            total_rating_questions += 1
            
        elif q_type in ['multiple_choice', 'dropdown']:
            answer_text = str(val)
        elif q_type == 'checkbox':
            if isinstance(val, list):
                answer_text = ", ".join(val)
            else:
                answer_text = str(val)
        else: # short_answer, paragraph
            answer_text = str(val)
            
        processed_answers.append({
            'question_id': q_id,
            'answer_text': answer_text,
            'rating_value': rating_value,
            'rating_percentage': rating_percentage
        })
        
    if total_rating_questions > 0:
        overall_score = round(sum_percentages / total_rating_questions, 2)
    else:
        overall_score = 0.0
        
    # Performance Label Mapping
    if overall_score <= 20.0:
        label = "Very Poor"
    elif overall_score <= 40.0:
        label = "Poor"
    elif overall_score <= 60.0:
        label = "Average"
    elif overall_score <= 80.0:
        label = "Good"
    else:
        label = "Excellent"
        
    return overall_score, label, processed_answers


# Helper function: User-scoped session and feedback queries
def get_user_sessions_query():
    if getattr(current_user, 'role', '') == 'SuperAdmin':
        return Session.query
    return Session.query.filter(Session.created_by_id == current_user.id)

def get_user_feedbacks_query():
    if getattr(current_user, 'role', '') == 'SuperAdmin':
        return Feedback.query
    return Feedback.query.join(Session).filter(Session.created_by_id == current_user.id)

def check_session_permission(sess_obj):
    if getattr(current_user, 'role', '') != 'SuperAdmin' and sess_obj.created_by_id != current_user.id:
        flash("Access Denied: You can only view and manage your own sessions.", "danger")
        return False
    return True


# ---------------------------------------------------------
# ADMIN ROUTES
# ---------------------------------------------------------

@app.route('/')
def home():
    if current_user.is_authenticated:
        return redirect(url_for('admin_dashboard'))
    return redirect(url_for('auth.login'))

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    sessions_q = get_user_sessions_query()
    feedbacks_q = get_user_feedbacks_query()
    
    # Card Metrics
    total_sessions = sessions_q.count()
    active_sessions = sessions_q.filter(Session.status == 'Active').count()
    closed_sessions = sessions_q.filter(Session.status == 'Closed').count()
    
    total_responses = feedbacks_q.count()
    
    today_start = datetime.combine(date.today(), datetime.min.time())
    today_responses = feedbacks_q.filter(Feedback.submitted_at >= today_start).count()
    
    if getattr(current_user, 'role', '') == 'SuperAdmin':
        avg_score_query = db.session.query(func.avg(Feedback.overall_score)).scalar()
    else:
        avg_score_query = db.session.query(func.avg(Feedback.overall_score)).join(Session).filter(Session.created_by_id == current_user.id).scalar()
        
    avg_feedback_score = round(avg_score_query, 1) if avg_score_query else 0.0
    
    # Highest & Lowest Rated Sessions
    scores_query = db.session.query(
        Session.title,
        func.avg(Feedback.overall_score).label('avg_score'),
        func.count(Feedback.id).label('resp_count')
    ).join(Feedback)
    
    if getattr(current_user, 'role', '') != 'SuperAdmin':
        scores_query = scores_query.filter(Session.created_by_id == current_user.id)
        
    session_scores = scores_query.group_by(Session.id).having(func.count(Feedback.id) > 0).all()
    
    highest_session = max(session_scores, key=lambda x: x.avg_score) if session_scores else None
    lowest_session = min(session_scores, key=lambda x: x.avg_score) if session_scores else None
    
    total_qr_generated = sessions_q.filter(Session.qr_image_path.isnot(None)).count()
    
    recent_sessions = sessions_q.order_by(Session.created_at.desc()).limit(5).all()
    recent_feedbacks = feedbacks_q.order_by(Feedback.submitted_at.desc()).limit(5).all()
    
    return render_template('admin/dashboard.html',
        total_sessions=total_sessions,
        active_sessions=active_sessions,
        closed_sessions=closed_sessions,
        total_responses=total_responses,
        today_responses=today_responses,
        avg_feedback_score=avg_feedback_score,
        highest_session=highest_session,
        lowest_session=lowest_session,
        total_qr_generated=total_qr_generated,
        recent_sessions=recent_sessions,
        recent_feedbacks=recent_feedbacks
    )

# Dashboard Charts JSON API
@app.route('/api/admin/dashboard-charts')
@login_required
def dashboard_charts_api():
    feedbacks_q = get_user_feedbacks_query()
    sessions_q = get_user_sessions_query()
    
    # 1. Daily Feedback (Last 7 Days)
    today = date.today()
    daily_labels = []
    daily_counts = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        day_start = datetime.combine(day, datetime.min.time())
        day_end = datetime.combine(day, datetime.max.time())
        cnt = feedbacks_q.filter(Feedback.submitted_at >= day_start, Feedback.submitted_at <= day_end).count()
        daily_labels.append(day.strftime('%b %d'))
        daily_counts.append(cnt)
        
    # 2. Faculty Performance
    faculty_query = db.session.query(
        Session.faculty_name,
        func.avg(Feedback.overall_score).label('avg_score')
    ).join(Feedback)
    if getattr(current_user, 'role', '') != 'SuperAdmin':
        faculty_query = faculty_query.filter(Session.created_by_id == current_user.id)
    faculty_perf = faculty_query.group_by(Session.faculty_name).order_by(desc('avg_score')).limit(6).all()
    
    faculty_labels = [f[0] for f in faculty_perf] or ["Dr. Smith", "Prof. Johnson", "Dr. Williams"]
    faculty_scores = [round(f[1], 1) for f in faculty_perf] or [88.5, 92.0, 84.0]
    
    # 3. Department Performance
    dept_query = db.session.query(
        Session.department,
        func.avg(Feedback.overall_score).label('avg_score'),
        func.count(Feedback.id).label('total_responses')
    ).join(Feedback)
    if getattr(current_user, 'role', '') != 'SuperAdmin':
        dept_query = dept_query.filter(Session.created_by_id == current_user.id)
    dept_perf = dept_query.group_by(Session.department).all()
    
    dept_labels = [d[0] for d in dept_perf] or ["Computer Science", "Electrical", "Mechanical", "Civil"]
    dept_scores = [round(d[1], 1) for d in dept_perf] or [89.2, 85.0, 81.5, 87.0]
    
    # 4. Overall Satisfaction Distribution
    satisfaction_counts = {
        'Excellent (81-100%)': feedbacks_q.filter(Feedback.overall_score > 80).count(),
        'Good (61-80%)': feedbacks_q.filter(Feedback.overall_score > 60, Feedback.overall_score <= 80).count(),
        'Average (41-60%)': feedbacks_q.filter(Feedback.overall_score > 40, Feedback.overall_score <= 60).count(),
        'Poor (21-40%)': feedbacks_q.filter(Feedback.overall_score > 20, Feedback.overall_score <= 40).count(),
        'Very Poor (0-20%)': feedbacks_q.filter(Feedback.overall_score <= 20).count(),
    }
    
    return jsonify({
        'daily': {'labels': daily_labels, 'counts': daily_counts},
        'faculty': {'labels': faculty_labels, 'scores': faculty_scores},
        'department': {'labels': dept_labels, 'scores': dept_scores},
        'satisfaction': {'labels': list(satisfaction_counts.keys()), 'counts': list(satisfaction_counts.values())}
    })

# Session Management
@app.route('/admin/sessions')
@login_required
def admin_sessions():
    status_filter = request.args.get('status', 'all')
    query = get_user_sessions_query()
    if status_filter != 'all':
        query = query.filter(Session.status == status_filter)
    sessions = query.order_by(Session.created_at.desc()).all()
    return render_template('admin/sessions.html', sessions=sessions, current_filter=status_filter)

@app.route('/admin/sessions/create', methods=['GET', 'POST'])
@login_required
def create_session():
    if request.method == 'POST':
        title = request.form.get('title').strip()
        event_name = request.form.get('event_name').strip()
        faculty_name = request.form.get('faculty_name').strip()
        subject = request.form.get('subject').strip()
        department = request.form.get('department').strip()
        semester = request.form.get('semester').strip()
        venue = request.form.get('venue').strip()
        session_date_str = request.form.get('session_date')
        start_time = request.form.get('start_time')
        end_time = request.form.get('end_time')
        description = request.form.get('description', '').strip()
        status = request.form.get('status', 'Active')
        
        session_date = datetime.strptime(session_date_str, '%Y-%m-%d').date() if session_date_str else date.today()
        
        token = secrets.token_urlsafe(12)
        session_code = f"SESS-{secrets.token_hex(3).upper()}"
        
        # Generate QR
        qr_path = generate_session_qr(token, request.host_url, os.path.join(app.root_path, Config.QR_FOLDER))
        
        new_session = Session(
            session_code=session_code,
            token=token,
            title=title,
            event_name=event_name,
            faculty_name=faculty_name,
            subject=subject,
            department=department,
            semester=semester,
            venue=venue,
            session_date=session_date,
            start_time=start_time,
            end_time=end_time,
            description=description,
            status=status,
            qr_image_path=qr_path,
            created_by_id=current_user.id
        )
        db.session.add(new_session)
        db.session.commit()
        
        # Add default feedback questions for immediate usability
        default_questions = [
            ("How would you rate the clarity of the presentation?", "rating_star", True, 1),
            ("How effective was the speaker in engaging the audience?", "rating_emoji", True, 2),
            ("Was the subject matter relevant and useful?", "yes_no", True, 3),
            ("Pacing and duration of the session:", "multiple_choice", False, 4),
            ("Any suggestions or additional feedback?", "paragraph", False, 5)
        ]
        for q_text, q_type, req, sort_idx in default_questions:
            q = Question(session_id=new_session.id, question_text=q_text, question_type=q_type, is_required=req, sort_order=sort_idx)
            db.session.add(q)
            db.session.commit()
            if q_type == 'multiple_choice':
                db.session.add_all([
                    QuestionOption(question_id=q.id, option_text="Too Fast", sort_order=1),
                    QuestionOption(question_id=q.id, option_text="Just Right", sort_order=2),
                    QuestionOption(question_id=q.id, option_text="Too Slow", sort_order=3)
                ])
                db.session.commit()
                
        log_audit(current_user.id, "Create Session", f"Created session '{title}' ({session_code}).")
        flash(f"Session '{title}' created successfully with auto-generated QR code!", "success")
        return redirect(url_for('question_builder', session_id=new_session.id))
        
    return render_template('admin/session_form.html', session=None)

@app.route('/admin/sessions/<int:session_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_session(session_id):
    sess_obj = Session.query.get_or_404(session_id)
    if not check_session_permission(sess_obj):
        return redirect(url_for('admin_sessions'))
        
    if request.method == 'POST':
        sess_obj.title = request.form.get('title').strip()
        sess_obj.event_name = request.form.get('event_name').strip()
        sess_obj.faculty_name = request.form.get('faculty_name').strip()
        sess_obj.subject = request.form.get('subject').strip()
        sess_obj.department = request.form.get('department').strip()
        sess_obj.semester = request.form.get('semester').strip()
        sess_obj.venue = request.form.get('venue').strip()
        sess_obj.start_time = request.form.get('start_time')
        sess_obj.end_time = request.form.get('end_time')
        sess_obj.description = request.form.get('description', '').strip()
        sess_obj.status = request.form.get('status', sess_obj.status)
        
        session_date_str = request.form.get('session_date')
        if session_date_str:
            sess_obj.session_date = datetime.strptime(session_date_str, '%Y-%m-%d').date()
            
        db.session.commit()
        log_audit(current_user.id, "Edit Session", f"Updated session #{session_id} ({sess_obj.title}).")
        flash(f"Session '{sess_obj.title}' updated successfully!", "success")
        return redirect(url_for('session_detail', session_id=session_id))
        
    return render_template('admin/session_form.html', session=sess_obj)

@app.route('/admin/sessions/<int:session_id>')
@login_required
def session_detail(session_id):
    sess_obj = Session.query.get_or_404(session_id)
    if not check_session_permission(sess_obj):
        return redirect(url_for('admin_sessions'))
        
    feedbacks = Feedback.query.filter_by(session_id=session_id).order_by(Feedback.submitted_at.desc()).all()
    questions = Question.query.filter_by(session_id=session_id).order_by(Question.sort_order).all()
    
    # Calculate score metrics for this session
    scores = [f.overall_score for f in feedbacks]
    avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0
    max_score = max(scores) if scores else 0.0
    min_score = min(scores) if scores else 0.0
    
    return render_template('admin/session_detail.html',
        session=sess_obj,
        feedbacks=feedbacks,
        questions=questions,
        avg_score=avg_score,
        max_score=max_score,
        min_score=min_score
    )

@app.route('/admin/sessions/<int:session_id>/delete', methods=['POST'])
@login_required
def delete_session(session_id):
    sess_obj = Session.query.get_or_404(session_id)
    if not check_session_permission(sess_obj):
        return redirect(url_for('admin_sessions'))
        
    title = sess_obj.title
    db.session.delete(sess_obj)
    db.session.commit()
    log_audit(current_user.id, "Delete Session", f"Deleted session #{session_id} ({title}).")
    flash(f"Session '{title}' has been deleted.", "info")
    return redirect(url_for('admin_sessions'))

@app.route('/admin/sessions/<int:session_id>/status/<string:status_val>', methods=['POST'])
@login_required
def change_session_status(session_id, status_val):
    sess_obj = Session.query.get_or_404(session_id)
    if not check_session_permission(sess_obj):
        return redirect(url_for('admin_sessions'))
        
    sess_obj.status = status_val
    db.session.commit()
    log_audit(current_user.id, "Session Status Update", f"Session #{session_id} status set to {status_val}.")
    flash(f"Session status changed to '{status_val}'.", "success")
    return redirect(url_for('session_detail', session_id=session_id))

@app.route('/admin/sessions/<int:session_id>/duplicate', methods=['POST'])
@login_required
def duplicate_session(session_id):
    orig = Session.query.get_or_404(session_id)
    if not check_session_permission(orig):
        return redirect(url_for('admin_sessions'))
        
    token = secrets.token_urlsafe(12)
    session_code = f"SESS-{secrets.token_hex(3).upper()}"
    qr_path = generate_session_qr(token, request.host_url, os.path.join(app.root_path, Config.QR_FOLDER))
    
    new_sess = Session(
        session_code=session_code,
        token=token,
        title=f"Copy of {orig.title}",
        event_name=orig.event_name,
        faculty_name=orig.faculty_name,
        subject=orig.subject,
        department=orig.department,
        semester=orig.semester,
        venue=orig.venue,
        session_date=date.today(),
        start_time=orig.start_time,
        end_time=orig.end_time,
        description=orig.description,
        status='Draft',
        qr_image_path=qr_path,
        created_by_id=current_user.id
    )
    db.session.add(new_sess)
    db.session.commit()
    
    # Duplicate Questions & Options
    for q in orig.questions:
        new_q = Question(
            session_id=new_sess.id,
            question_text=q.question_text,
            question_type=q.question_type,
            is_required=q.is_required,
            sort_order=q.sort_order
        )
        db.session.add(new_q)
        db.session.commit()
        for opt in q.options:
            new_opt = QuestionOption(
                question_id=new_q.id,
                option_text=opt.option_text,
                option_value=opt.option_value,
                sort_order=opt.sort_order
            )
            db.session.add(new_opt)
    db.session.commit()
    
    log_audit(current_user.id, "Duplicate Session", f"Duplicated session #{session_id} to #{new_sess.id}.")
    flash(f"Session duplicated successfully as 'Copy of {orig.title}'!", "success")
    return redirect(url_for('question_builder', session_id=new_sess.id))


# Dynamic Question Builder
@app.route('/admin/sessions/<int:session_id>/builder')
@login_required
def question_builder(session_id):
    sess_obj = Session.query.get_or_404(session_id)
    if not check_session_permission(sess_obj):
        return redirect(url_for('admin_sessions'))
    questions = Question.query.filter_by(session_id=session_id).order_by(Question.sort_order).all()
    return render_template('admin/question_builder.html', session=sess_obj, questions=questions)

@app.route('/api/questions/add', methods=['POST'])
@login_required
def api_add_question():
    data = request.get_json() or {}
    session_id = data.get('session_id')
    question_text = data.get('question_text', '').strip()
    question_type = data.get('question_type', 'rating_star')
    is_required = bool(data.get('is_required', True))
    options = data.get('options', [])
    
    if not session_id or not question_text:
        return jsonify({'success': False, 'message': 'Missing question text or session ID'}), 400
        
    max_order = db.session.query(func.max(Question.sort_order)).filter_by(session_id=session_id).scalar() or 0
    
    q = Question(
        session_id=session_id,
        question_text=question_text,
        question_type=question_type,
        is_required=is_required,
        sort_order=max_order + 1
    )
    db.session.add(q)
    db.session.commit()
    
    opt_objs = []
    if question_type in ['multiple_choice', 'checkbox', 'dropdown'] and options:
        for idx, opt_txt in enumerate(options, start=1):
            if str(opt_txt).strip():
                opt = QuestionOption(question_id=q.id, option_text=str(opt_txt).strip(), sort_order=idx)
                db.session.add(opt)
                opt_objs.append(str(opt_txt).strip())
        db.session.commit()
        
    return jsonify({
        'success': True,
        'message': 'Question added successfully',
        'question': {
            'id': q.id,
            'question_text': q.question_text,
            'question_type': q.question_type,
            'is_required': q.is_required,
            'sort_order': q.sort_order,
            'options': opt_objs
        }
    })

@app.route('/api/questions/<int:question_id>/delete', methods=['POST'])
@login_required
def api_delete_question(question_id):
    q = Question.query.get_or_404(question_id)
    db.session.delete(q)
    db.session.commit()
    return jsonify({'success': True, 'message': 'Question deleted'})

@app.route('/api/questions/reorder', methods=['POST'])
@login_required
def api_reorder_questions():
    data = request.get_json() or {}
    order_list = data.get('order', []) # List of question_ids in order
    for index, q_id in enumerate(order_list, start=1):
        q = Question.query.get(q_id)
        if q:
            q.sort_order = index
    db.session.commit()
    return jsonify({'success': True, 'message': 'Order updated'})


# QR Code Management
@app.route('/admin/sessions/<int:session_id>/qr')
@login_required
def view_qr_code(session_id):
    sess_obj = Session.query.get(session_id)
    if not sess_obj:
        flash(f"Session #{session_id} was not found. Please select or create a session.", "warning")
        return redirect(url_for('admin_sessions'))
        
    if not check_session_permission(sess_obj):
        return redirect(url_for('admin_sessions'))
        
    qr_data_uri = get_qr_data_uri(sess_obj.token, request.host_url)
    session_url = url_for('participant_welcome', token=sess_obj.token, _external=True)
    return render_template('admin/qr_code.html', session=sess_obj, session_url=session_url, qr_data_uri=qr_data_uri)


@app.route('/admin/sessions/<int:session_id>/qr/regenerate', methods=['POST'])
@login_required
def regenerate_qr(session_id):
    sess_obj = Session.query.get_or_404(session_id)
    if not check_session_permission(sess_obj):
        return redirect(url_for('admin_sessions'))
        
    sess_obj.token = secrets.token_urlsafe(12)
    sess_obj.qr_image_path = generate_session_qr(sess_obj.token, request.host_url, os.path.join(app.root_path, Config.QR_FOLDER))
    db.session.commit()
    log_audit(current_user.id, "Regenerate QR", f"Regenerated QR token for session #{session_id}.")
    flash("QR Code regenerated with a new secure token!", "success")
    return redirect(url_for('view_qr_code', session_id=session_id))


# Analytics Pages
@app.route('/admin/analytics')
@login_required
def session_analytics():
    sessions = get_user_sessions_query().order_by(Session.created_at.desc()).all()
    selected_id = request.args.get('session_id', type=int)
    
    target_session = Session.query.get(selected_id) if selected_id else (sessions[0] if sessions else None)
    if target_session and not check_session_permission(target_session):
        target_session = sessions[0] if sessions else None
        
    metrics = {
        'total_responses': 0,
        'avg_score': 0.0,
        'highest_score': 0.0,
        'lowest_score': 0.0,
        'median_score': 0.0,
        'distribution': {'Excellent': 0, 'Good': 0, 'Average': 0, 'Poor': 0, 'Very Poor': 0}
    }
    
    if target_session and target_session.feedbacks:
        scores = [f.overall_score for f in target_session.feedbacks]
        scores.sort()
        n = len(scores)
        metrics['total_responses'] = n
        metrics['avg_score'] = round(sum(scores) / n, 1)
        metrics['highest_score'] = scores[-1]
        metrics['lowest_score'] = scores[0]
        metrics['median_score'] = scores[n // 2] if n % 2 != 0 else round((scores[n//2 - 1] + scores[n//2]) / 2, 1)
        
        for f in target_session.feedbacks:
            if f.performance_label in metrics['distribution']:
                metrics['distribution'][f.performance_label] += 1
                
    return render_template('admin/analytics.html', sessions=sessions, target_session=target_session, metrics=metrics)

@app.route('/admin/analytics/faculty')
@login_required
def faculty_analytics():
    query = db.session.query(
        Session.faculty_name,
        func.count(func.distinct(Session.id)).label('total_sessions'),
        func.count(Feedback.id).label('total_responses'),
        func.avg(Feedback.overall_score).label('avg_score')
    ).outerjoin(Feedback, Session.id == Feedback.session_id)
    if getattr(current_user, 'role', '') != 'SuperAdmin':
        query = query.filter(Session.created_by_id == current_user.id)
    faculties = query.group_by(Session.faculty_name).all()
    
    return render_template('admin/faculty_analytics.html', faculties=faculties)

@app.route('/admin/analytics/department')
@login_required
def dept_analytics():
    query = db.session.query(
        Session.department,
        func.count(func.distinct(Session.id)).label('total_sessions'),
        func.count(Feedback.id).label('total_responses'),
        func.avg(Feedback.overall_score).label('avg_score')
    ).outerjoin(Feedback, Session.id == Feedback.session_id)
    if getattr(current_user, 'role', '') != 'SuperAdmin':
        query = query.filter(Session.created_by_id == current_user.id)
    depts = query.group_by(Session.department).all()
    
    return render_template('admin/dept_analytics.html', depts=depts)


# Reports Management & DataTables
@app.route('/admin/reports')
@login_required
def admin_reports():
    date_filter = request.args.get('date_filter', 'all')
    dept_filter = request.args.get('department', 'all')
    faculty_filter = request.args.get('faculty', 'all')
    
    query = get_user_feedbacks_query().join(Participant)
    
    if dept_filter != 'all':
        query = query.filter(Session.department == dept_filter)
    if faculty_filter != 'all':
        query = query.filter(Session.faculty_name == faculty_filter)
        
    today = date.today()
    if date_filter == 'today':
        query = query.filter(func.date(Feedback.submitted_at) == today)
    elif date_filter == 'week':
        week_ago = today - timedelta(days=7)
        query = query.filter(func.date(Feedback.submitted_at) >= week_ago)
    elif date_filter == 'month':
        month_ago = today - timedelta(days=30)
        query = query.filter(func.date(Feedback.submitted_at) >= month_ago)
        
    feedbacks = query.order_by(Feedback.submitted_at.desc()).all()
    
    dept_q = db.session.query(Session.department).distinct()
    faculty_q = db.session.query(Session.faculty_name).distinct()
    if getattr(current_user, 'role', '') != 'SuperAdmin':
        dept_q = dept_q.filter(Session.created_by_id == current_user.id)
        faculty_q = faculty_q.filter(Session.created_by_id == current_user.id)
        
    departments = [d[0] for d in dept_q.all()]
    faculties = [f[0] for f in faculty_q.all()]
    
    return render_template('reports/index.html',
        feedbacks=feedbacks,
        departments=departments,
        faculties=faculties,
        current_date_filter=date_filter,
        current_dept=dept_filter,
        current_faculty=faculty_filter
    )

@app.route('/admin/reports/<int:feedback_id>')
@login_required
def individual_report(feedback_id):
    fb = Feedback.query.get_or_404(feedback_id)
    if not check_session_permission(fb.session):
        return redirect(url_for('admin_reports'))
    return render_template('reports/individual.html', feedback=fb)

@app.route('/admin/reports/<int:feedback_id>/pdf')
@login_required
def download_individual_pdf(feedback_id):
    fb = Feedback.query.get_or_404(feedback_id)
    if not check_session_permission(fb.session):
        return redirect(url_for('admin_reports'))
    pdf_filename = f"Feedback_Report_{fb.id}_{fb.participant.full_name.replace(' ', '_')}.pdf"
    output_dir = os.path.join(app.root_path, 'static', 'uploads', 'pdf')
    os.makedirs(output_dir, exist_ok=True)
    pdf_path = os.path.join(output_dir, pdf_filename)
    
    generate_pdf_report(fb, pdf_path)
    return send_file(pdf_path, as_attachment=True, download_name=pdf_filename)

@app.route('/admin/reports/export/excel')
@login_required
def export_reports_excel():
    feedbacks = get_user_feedbacks_query().order_by(Feedback.submitted_at.desc()).all()
    excel_stream = export_feedbacks_to_excel(feedbacks)
    return send_file(
        excel_stream,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f'Feedback_Reports_{date.today().strftime("%Y%m%d")}.xlsx'
    )

@app.route('/admin/reports/export/csv')
@login_required
def export_reports_csv():
    feedbacks = get_user_feedbacks_query().order_by(Feedback.submitted_at.desc()).all()
    csv_data = export_feedbacks_to_csv(feedbacks)
    response = make_response(csv_data)
    response.headers['Content-Type'] = 'text/csv'
    response.headers['Content-Disposition'] = f'attachment; filename=Feedback_Reports_{date.today().strftime("%Y%m%d")}.csv'
    return response

@app.route('/admin/reports/<int:feedback_id>/delete', methods=['POST'])
@login_required
def delete_feedback(feedback_id):
    fb = Feedback.query.get_or_404(feedback_id)
    if not check_session_permission(fb.session):
        return redirect(url_for('admin_reports'))
    db.session.delete(fb)
    db.session.commit()
    log_audit(current_user.id, "Delete Feedback", f"Deleted feedback response #{feedback_id}.")
    flash("Feedback response deleted successfully.", "info")
    return redirect(url_for('admin_reports'))


# ---------------------------------------------------------
# USER MANAGEMENT ROUTES (SuperAdmin Only)
# ---------------------------------------------------------

@app.route('/admin/users')
@login_required
def admin_users():
    if getattr(current_user, 'role', '') != 'SuperAdmin':
        flash("Access Denied: Administrator privileges required.", "danger")
        return redirect(url_for('admin_dashboard'))
        
    users = Admin.query.order_by(Admin.created_at.desc()).all()
    return render_template('admin/users.html', users=users)

@app.route('/admin/users/create', methods=['POST'])
@login_required
def create_user():
    if getattr(current_user, 'role', '') != 'SuperAdmin':
        flash("Access Denied: Administrator privileges required.", "danger")
        return redirect(url_for('admin_dashboard'))
        
    username = request.form.get('username', '').strip()
    email = request.form.get('email', '').strip().lower()
    full_name = request.form.get('full_name', '').strip()
    role = request.form.get('role', 'Faculty').strip()
    custom_password = request.form.get('password', '').strip()
    
    if not username or not email or not full_name:
        flash("Please fill in all required user fields.", "danger")
        return redirect(url_for('admin_users'))
        
    if Admin.query.filter_by(username=username).first():
        flash(f"Username '{username}' is already taken.", "danger")
        return redirect(url_for('admin_users'))
        
    if Admin.query.filter_by(email=email).first():
        flash(f"Email address '{email}' is already registered.", "danger")
        return redirect(url_for('admin_users'))
        
    raw_password = custom_password if custom_password else secrets.token_urlsafe(8)
    
    new_user = Admin(
        username=username,
        email=email,
        full_name=full_name,
        role=role,
        is_active=True
    )
    new_user.set_password(raw_password)
    
    db.session.add(new_user)
    db.session.commit()
    
    log_audit(current_user.id, "Create User", f"Created user '{username}' ({role}).")
    
    # Dispatch Email with credentials
    login_url = url_for('auth.login', _external=True)
    sent_success, email_msg = send_user_credentials_email(email, full_name, username, raw_password, role, login_url)
    
    if sent_success:
        flash(f"User '{full_name}' ({username}) created successfully! Credentials emailed to {email}.", "success")
    else:
        flash(f"User '{full_name}' created! Notice: {email_msg}", "warning")
        
    return redirect(url_for('admin_users'))

@app.route('/admin/users/<int:user_id>/status', methods=['POST'])
@login_required
def toggle_user_status(user_id):
    if getattr(current_user, 'role', '') != 'SuperAdmin':
        flash("Access Denied: Administrator privileges required.", "danger")
        return redirect(url_for('admin_dashboard'))
        
    target_user = Admin.query.get_or_404(user_id)
    if target_user.id == current_user.id:
        flash("You cannot deactivate your own account.", "warning")
        return redirect(url_for('admin_users'))
        
    target_user.is_active = not target_user.is_active
    db.session.commit()
    
    status_str = "Activated" if target_user.is_active else "Deactivated"
    log_audit(current_user.id, "Toggle User Status", f"{status_str} user #{user_id} ({target_user.username}).")
    flash(f"User '{target_user.full_name}' has been {status_str.lower()}.", "success")
    return redirect(url_for('admin_users'))

@app.route('/admin/users/<int:user_id>/resend-credentials', methods=['POST'])
@login_required
def resend_user_credentials(user_id):
    if getattr(current_user, 'role', '') != 'SuperAdmin':
        flash("Access Denied: Administrator privileges required.", "danger")
        return redirect(url_for('admin_dashboard'))
        
    target_user = Admin.query.get_or_404(user_id)
    new_password = secrets.token_urlsafe(8)
    target_user.set_password(new_password)
    db.session.commit()
    
    log_audit(current_user.id, "Resend Credentials", f"Reset and resent credentials for user #{user_id} ({target_user.username}).")
    
    login_url = url_for('auth.login', _external=True)
    sent_success, email_msg = send_user_credentials_email(target_user.email, target_user.full_name, target_user.username, new_password, target_user.role, login_url)
    
    if sent_success:
        flash(f"New credentials emailed successfully to {target_user.email}.", "success")
    else:
        flash(f"Password reset to '{new_password}'! Notice: {email_msg}", "warning")
        
    return redirect(url_for('admin_users'))

@app.route('/admin/users/<int:user_id>/delete', methods=['POST'])
@login_required
def delete_user(user_id):
    if getattr(current_user, 'role', '') != 'SuperAdmin':
        flash("Access Denied: Administrator privileges required.", "danger")
        return redirect(url_for('admin_dashboard'))
        
    target_user = Admin.query.get_or_404(user_id)
    if target_user.id == current_user.id:
        flash("You cannot delete your own account.", "danger")
        return redirect(url_for('admin_users'))
        
    name = target_user.full_name
    db.session.delete(target_user)
    db.session.commit()
    
    log_audit(current_user.id, "Delete User", f"Deleted user #{user_id} ({name}).")
    flash(f"User '{name}' has been deleted.", "info")
    return redirect(url_for('admin_users'))


# Settings & Profile
@app.route('/admin/profile', methods=['GET', 'POST'])
@login_required
def admin_profile():
    if request.method == 'POST':
        current_user.full_name = request.form.get('full_name', '').strip()
        current_user.email = request.form.get('email', '').strip()
        db.session.commit()
        log_audit(current_user.id, "Update Profile", "Admin profile updated.")
        flash("Profile updated successfully!", "success")
        return redirect(url_for('admin_profile'))
    return render_template('admin/profile.html')

@app.route('/admin/settings', methods=['GET', 'POST'])
@login_required
def admin_settings():
    if request.method == 'POST':
        action_type = request.form.get('action_type', '').strip()
        
        # Test Email Handler
        if action_type == 'test_email':
            target_email = request.form.get('test_email', '').strip() or current_user.email
            success, msg = send_test_smtp_email(target_email)
            if success:
                flash(msg, "success")
            else:
                flash(msg, "danger")
            return redirect(url_for('admin_settings'))

        # Standard Settings Save Handler
        college_name = request.form.get('college_name', '').strip()
        smtp_user = request.form.get('smtp_user', '').strip()
        smtp_password = request.form.get('smtp_password', '').strip()
        smtp_host = request.form.get('smtp_host', '').strip()
        smtp_port = request.form.get('smtp_port', '').strip()
        
        # Auto-detect SMTP host and port if host is not provided
        if smtp_user and not smtp_host:
            auto_host, auto_port = get_smtp_host_for_email(smtp_user)
            smtp_host = auto_host
            if not smtp_port:
                smtp_port = str(auto_port)
                
        if smtp_host and not smtp_port:
            smtp_port = '587'
            
        # Preserve existing password if user left field blank
        if not smtp_password:
            existing_pwd = Setting.query.filter_by(setting_key='smtp_password').first()
            if existing_pwd:
                smtp_password = existing_pwd.setting_value
        
        settings_dict = {
            'college_name': college_name,
            'smtp_host': smtp_host,
            'smtp_port': smtp_port,
            'smtp_user': smtp_user,
            'smtp_password': smtp_password
        }
        
        for key, val in settings_dict.items():
            st = Setting.query.filter_by(setting_key=key).first()
            if not st:
                st = Setting(setting_key=key, setting_value=val)
                db.session.add(st)
            else:
                st.setting_value = val
        db.session.commit()
        log_audit(current_user.id, "Update Settings", "System SMTP and general settings updated.")
        flash("Settings saved successfully!", "success")
        return redirect(url_for('admin_settings'))
        
    all_settings = {s.setting_key: s.setting_value for s in Setting.query.all()}
    logs = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(15).all()
    return render_template('admin/settings.html', settings=all_settings, logs=logs)

@app.route('/admin/settings/test-email', methods=['POST'])
@login_required
def admin_test_email():
    target_email = request.form.get('test_email', '').strip() or current_user.email
    success, msg = send_test_smtp_email(target_email)
    if success:
        flash(msg, "success")
    else:
        flash(msg, "danger")
    return redirect(url_for('admin_settings'))




# ---------------------------------------------------------
# PARTICIPANT WORKFLOW ROUTES
# ---------------------------------------------------------

@app.route('/participant/session/<string:token>')
@app.route('/session/<string:token>')
def participant_welcome(token):
    sess_obj = Session.query.filter_by(token=token).first_or_404()
    
    if sess_obj.status != 'Active':
        return render_template('participant/session_closed.html', session=sess_obj)
        
    return render_template('participant/welcome.html', session=sess_obj)

@app.route('/participant/session/<string:token>/form', methods=['GET', 'POST'])
def participant_form(token):
    sess_obj = Session.query.filter_by(token=token).first_or_404()
    
    if sess_obj.status != 'Active':
        return redirect(url_for('participant_welcome', token=token))
        
    questions = Question.query.filter_by(session_id=sess_obj.id).order_by(Question.sort_order).all()
    
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        enrollment_no = request.form.get('enrollment_no', '').strip()
        email = request.form.get('email', '').strip()
        mobile_no = request.form.get('mobile_no', '').strip()
        browser_token = request.form.get('browser_token', '').strip()
        ip_address = request.remote_addr
        
        # DUPLICATE SUBMISSION PROTECTION
        # Check by browser_token OR enrollment_no (if provided)
        dup_query = Participant.query.filter_by(session_id=sess_obj.id)
        is_duplicate = False
        
        if browser_token:
            if dup_query.filter_by(browser_token=browser_token).first():
                is_duplicate = True
        if enrollment_no and not is_duplicate:
            if dup_query.filter_by(enrollment_no=enrollment_no).first():
                is_duplicate = True
                
        if is_duplicate:
            return redirect(url_for('participant_duplicate', token=token))
            
        # Register Participant
        participant = Participant(
            session_id=sess_obj.id,
            full_name=full_name,
            enrollment_no=enrollment_no,
            email=email,
            mobile_no=mobile_no,
            browser_token=browser_token,
            ip_address=ip_address
        )
        db.session.add(participant)
        db.session.commit()
        
        # Process Feedback Answers & Calculate Score
        answers_dict = {}
        for key in request.form:
            if key.startswith('q_'):
                q_id_str = key.replace('q_', '')
                # Handle multi-checkbox
                if len(request.form.getlist(key)) > 1:
                    answers_dict[q_id_str] = request.form.getlist(key)
                else:
                    answers_dict[q_id_str] = request.form.get(key)
                    
        overall_score, label, processed_answers = calculate_feedback_score(answers_dict, sess_obj.id)
        
        feedback = Feedback(
            session_id=sess_obj.id,
            participant_id=participant.id,
            overall_score=overall_score,
            performance_label=label
        )
        db.session.add(feedback)
        db.session.commit()
        
        for item in processed_answers:
            ans = FeedbackAnswer(
                feedback_id=feedback.id,
                question_id=item['question_id'],
                answer_text=item['answer_text'],
                rating_value=item['rating_value'],
                rating_percentage=item['rating_percentage']
            )
            db.session.add(ans)
        db.session.commit()
        
        return redirect(url_for('participant_thank_you', feedback_id=feedback.id))
        
    return render_template('participant/form.html', session=sess_obj, questions=questions)

@app.route('/participant/thank-you/<int:feedback_id>')
def participant_thank_you(feedback_id):
    fb = Feedback.query.get_or_404(feedback_id)
    return render_template('participant/thank_you.html', feedback=fb)

@app.route('/participant/session/<string:token>/duplicate')
def participant_duplicate(token):
    sess_obj = Session.query.filter_by(token=token).first_or_404()
    return render_template('participant/duplicate.html', session=sess_obj)


# Error Handlers
@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    import traceback
    app.logger.error(f"500 Internal Server Error: {str(error)}\n{traceback.format_exc()}")
    return render_template('500.html'), 500



if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, host='0.0.0.0', port=5000)
