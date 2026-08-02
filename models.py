from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class Admin(UserMixin, db.Model):
    __tablename__ = 'admins'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(50), default='Faculty') # SuperAdmin, Faculty
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Session(db.Model):
    __tablename__ = 'sessions'
    
    id = db.Column(db.Integer, primary_key=True)
    session_code = db.Column(db.String(50), unique=True, nullable=False)
    token = db.Column(db.String(64), unique=True, nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    event_name = db.Column(db.String(200), nullable=False)
    faculty_name = db.Column(db.String(120), nullable=False)
    subject = db.Column(db.String(120), nullable=False)
    department = db.Column(db.String(120), nullable=False)
    semester = db.Column(db.String(50), nullable=False)
    venue = db.Column(db.String(120), nullable=False)
    session_date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.String(20), nullable=False)
    end_time = db.Column(db.String(20), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='Active', index=True) # Draft, Active, Closed, Archived
    qr_image_path = db.Column(db.String(255), nullable=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey('admins.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    creator = db.relationship('Admin', backref='created_sessions', lazy=True)
    questions = db.relationship('Question', backref='session', cascade='all, delete-orphan', lazy=True)
    participants = db.relationship('Participant', backref='session', cascade='all, delete-orphan', lazy=True)
    feedbacks = db.relationship('Feedback', backref='session', cascade='all, delete-orphan', lazy=True)

    @property
    def total_responses(self):
        return len(self.feedbacks)
        
    @property
    def average_score(self):
        if not self.feedbacks:
            return 0.0
        scores = [f.overall_score for f in self.feedbacks]
        return round(sum(scores) / len(scores), 2)


class Question(db.Model):
    __tablename__ = 'questions'
    
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('sessions.id'), nullable=False)
    question_text = db.Column(db.Text, nullable=False)
    question_type = db.Column(db.String(50), nullable=False) 
    # Types: rating_star, rating_emoji, yes_no, multiple_choice, checkbox, dropdown, short_answer, paragraph
    is_required = db.Column(db.Boolean, default=True)
    sort_order = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    options = db.relationship('QuestionOption', backref='question', cascade='all, delete-orphan', lazy=True)
    answers = db.relationship('FeedbackAnswer', backref='question', cascade='all, delete-orphan', lazy=True)


class QuestionOption(db.Model):
    __tablename__ = 'question_options'
    
    id = db.Column(db.Integer, primary_key=True)
    question_id = db.Column(db.Integer, db.ForeignKey('questions.id'), nullable=False)
    option_text = db.Column(db.String(200), nullable=False)
    option_value = db.Column(db.String(100), nullable=True)
    sort_order = db.Column(db.Integer, default=1)


class Participant(db.Model):
    __tablename__ = 'participants'
    
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('sessions.id'), nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    enrollment_no = db.Column(db.String(80), nullable=True)
    email = db.Column(db.String(120), nullable=True)
    mobile_no = db.Column(db.String(30), nullable=True)
    browser_token = db.Column(db.String(128), nullable=True)
    ip_address = db.Column(db.String(60), nullable=True)
    submission_time = db.Column(db.DateTime, default=datetime.utcnow)
    
    feedback = db.relationship('Feedback', backref='participant', uselist=False, cascade='all, delete-orphan')


class Feedback(db.Model):
    __tablename__ = 'feedback'
    
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('sessions.id'), nullable=False)
    participant_id = db.Column(db.Integer, db.ForeignKey('participants.id'), nullable=False)
    overall_score = db.Column(db.Float, default=0.0) # Percentage 0 to 100
    performance_label = db.Column(db.String(50), default='Average') # Very Poor, Poor, Average, Good, Excellent
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    answers = db.relationship('FeedbackAnswer', backref='feedback', cascade='all, delete-orphan', lazy=True)


class FeedbackAnswer(db.Model):
    __tablename__ = 'feedback_answers'
    
    id = db.Column(db.Integer, primary_key=True)
    feedback_id = db.Column(db.Integer, db.ForeignKey('feedback.id'), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey('questions.id'), nullable=False)
    answer_text = db.Column(db.Text, nullable=True)
    rating_value = db.Column(db.Float, nullable=True) # e.g. 1 to 5, or 1/0 for Yes/No
    rating_percentage = db.Column(db.Float, nullable=True) # 20%, 40%, 60%, 80%, 100%


class Setting(db.Model):
    __tablename__ = 'settings'
    
    id = db.Column(db.Integer, primary_key=True)
    setting_key = db.Column(db.String(100), unique=True, nullable=False)
    setting_value = db.Column(db.Text, nullable=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class AuditLog(db.Model):
    __tablename__ = 'audit_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.Integer, db.ForeignKey('admins.id'), nullable=True)
    action = db.Column(db.String(100), nullable=False)
    details = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
