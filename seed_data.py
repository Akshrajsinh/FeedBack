import random
import secrets
from datetime import datetime, date, timedelta
from app import app
from models import db, Admin, Session, Question, QuestionOption, Participant, Feedback, FeedbackAnswer, Setting, AuditLog
from qr_generator import generate_session_qr
from config import Config

def seed():
    with app.app_context():
        db.drop_all()
        db.create_all()
        
        print("[INFO] Seeding Database...")
        
        # 1. Admin Account
        admin = Admin(
            username='admin',
            email='admin@institute.edu',
            full_name='Dr. Robert Vance',
            role='Administrator'
        )
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        print("[SUCCESS] Admin created: admin / admin123")
        
        # 2. System Settings
        settings = [
            Setting(setting_key='college_name', setting_value='State Institute of Engineering & Technology'),
            Setting(setting_key='smtp_host', setting_value='smtp.institute.edu'),
            Setting(setting_key='smtp_port', setting_value='587'),
            Setting(setting_key='smtp_user', setting_value='feedback-alerts@institute.edu')
        ]
        db.session.add_all(settings)
        db.session.commit()
        
        # 3. Sample Sessions
        session_data = [
            {
                'title': 'Advanced Machine Learning & Neural Networks',
                'event_name': 'Tech Vision Seminar 2026',
                'faculty_name': 'Dr. Alan Turing',
                'subject': 'Artificial Intelligence',
                'department': 'Computer Science',
                'semester': 'Semester 6',
                'venue': 'Auditorium Hall A',
                'days_offset': 0,
                'status': 'Active'
            },
            {
                'title': 'Cloud Architecture & Microservices Workshop',
                'event_name': 'Annual Software Workshop',
                'faculty_name': 'Prof. Grace Hopper',
                'subject': 'Cloud Computing',
                'department': 'Information Technology',
                'semester': 'Semester 8',
                'venue': 'Lab 4B',
                'days_offset': -2,
                'status': 'Active'
            },
            {
                'title': 'VLSI Systems & Digital Circuit Design',
                'event_name': 'Electronics Guest Lecture',
                'faculty_name': 'Dr. Claude Shannon',
                'subject': 'VLSI Engineering',
                'department': 'Electrical Engineering',
                'semester': 'Semester 5',
                'venue': 'Seminar Room 2',
                'days_offset': -5,
                'status': 'Closed'
            },
            {
                'title': 'Robotics & Mechatronics Applications',
                'event_name': 'Automation Symposium',
                'faculty_name': 'Prof. Nikola Tesla',
                'subject': 'Robotics',
                'department': 'Mechanical Engineering',
                'semester': 'Semester 7',
                'venue': 'Main Workshop',
                'days_offset': -10,
                'status': 'Closed'
            }
        ]
        
        created_sessions = []
        for s_idx, s in enumerate(session_data, start=1):
            token = secrets.token_urlsafe(12)
            session_code = f"SESS-{100 + s_idx}"
            s_date = date.today() + timedelta(days=s['days_offset'])
            
            # Generate QR
            qr_path = generate_session_qr(token, "http://127.0.0.1:5000", output_folder="static/qr")
            
            sess = Session(
                session_code=session_code,
                token=token,
                title=s['title'],
                event_name=s['event_name'],
                faculty_name=s['faculty_name'],
                subject=s['subject'],
                department=s['department'],
                semester=s['semester'],
                venue=s['venue'],
                session_date=s_date,
                start_time="10:00 AM",
                end_time="12:30 PM",
                description=f"Interactive session on {s['title']} covering key concepts, practical demonstrations, and Q&A.",
                status=s['status'],
                qr_image_path=qr_path
            )
            db.session.add(sess)
            db.session.commit()
            created_sessions.append(sess)
            
            # Add Questions to each session
            questions = [
                ("How clear were the explanations and presentation materials?", "rating_star", True, 1),
                ("How engaging and knowledgeable was the speaker?", "rating_emoji", True, 2),
                ("Was the session well-structured and delivered on schedule?", "yes_no", True, 3),
                ("How would you rate the overall value of this session?", "rating_star", True, 4),
                ("What was your primary takeaway or suggestion?", "paragraph", False, 5)
            ]
            
            q_objs = []
            for q_text, q_type, req, sort_idx in questions:
                q = Question(
                    session_id=sess.id,
                    question_text=q_text,
                    question_type=q_type,
                    is_required=req,
                    sort_order=sort_idx
                )
                db.session.add(q)
                db.session.commit()
                q_objs.append(q)
                
            # Seed 8 to 15 Feedback Responses per session
            names = ["Alice Smith", "Bob Johnson", "Charlie Davis", "Diana Prince", "Ethan Hunt", 
                     "Fiona Gallagher", "George Clark", "Hannah Abbott", "Ian Malcolm", "Julia Roberts"]
            
            num_responses = random.randint(8, 12)
            for r_i in range(num_responses):
                p_name = names[r_i % len(names)]
                enroll_no = f"2024CS{101 + r_i + s_idx * 15}"
                b_token = secrets.token_hex(8)
                
                sub_time = datetime.combine(s_date, datetime.min.time()) + timedelta(hours=10, minutes=random.randint(15, 120))
                
                participant = Participant(
                    session_id=sess.id,
                    full_name=p_name,
                    enrollment_no=enroll_no,
                    email=f"{p_name.lower().replace(' ', '.')}@student.edu",
                    mobile_no=f"98765{random.randint(10000, 99999)}",
                    browser_token=b_token,
                    ip_address=f"192.168.1.{random.randint(10, 250)}",
                    submission_time=sub_time
                )
                db.session.add(participant)
                db.session.commit()
                
                # Answer ratings
                answers_dict = {}
                for q_item in q_objs:
                    if q_item.question_type in ['rating_star', 'rating_emoji']:
                        answers_dict[str(q_item.id)] = str(random.choice([4, 5, 5, 5, 3]))
                    elif q_item.question_type == 'yes_no':
                        answers_dict[str(q_item.id)] = 'Yes' if random.random() > 0.1 else 'No'
                    else:
                        answers_dict[str(q_item.id)] = "Great explanation! Really enjoyed the practical examples."
                        
                # Calculate Score
                sum_pct = 0.0
                rating_q_cnt = 0
                processed = []
                for q_item in q_objs:
                    q_id = q_item.id
                    val = answers_dict.get(str(q_id))
                    r_val = None
                    r_pct = None
                    ans_txt = str(val)
                    if q_item.question_type in ['rating_star', 'rating_emoji']:
                        r_val = float(val)
                        r_pct = r_val * 20.0
                        sum_pct += r_pct
                        rating_q_cnt += 1
                        ans_txt = f"{int(r_val)} Rating"
                    elif q_item.question_type == 'yes_no':
                        r_val = 1.0 if val == 'Yes' else 0.0
                        r_pct = 100.0 if val == 'Yes' else 0.0
                        sum_pct += r_pct
                        rating_q_cnt += 1
                        
                    processed.append({
                        'q_id': q_id,
                        'ans_txt': ans_txt,
                        'r_val': r_val,
                        'r_pct': r_pct
                    })
                    
                score = round(sum_pct / rating_q_cnt, 2) if rating_q_cnt > 0 else 0.0
                if score <= 20: label = "Very Poor"
                elif score <= 40: label = "Poor"
                elif score <= 60: label = "Average"
                elif score <= 80: label = "Good"
                else: label = "Excellent"
                
                feedback = Feedback(
                    session_id=sess.id,
                    participant_id=participant.id,
                    overall_score=score,
                    performance_label=label,
                    submitted_at=sub_time
                )
                db.session.add(feedback)
                db.session.commit()
                
                for pr in processed:
                    fa = FeedbackAnswer(
                        feedback_id=feedback.id,
                        question_id=pr['q_id'],
                        answer_text=pr['ans_txt'],
                        rating_value=pr['r_val'],
                        rating_percentage=pr['r_pct']
                    )
                    db.session.add(fa)
                db.session.commit()

        # Audit Logs
        log1 = AuditLog(admin_id=1, action="System Setup", details="Initial database seed completed.")
        db.session.add(log1)
        db.session.commit()
        
        print("[SUCCESS] Seeding completed successfully!")
        print(f"[INFO] Created {len(created_sessions)} sessions with live QR codes & responses.")

if __name__ == '__main__':
    seed()
