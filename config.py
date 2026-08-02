import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'smart-qr-feedback-super-secret-key-2026'
    
    # MySQL connection string fallback to SQLite for instant out-of-the-box functionality
    MYSQL_USER = os.environ.get('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', '')
    MYSQL_HOST = os.environ.get('MYSQL_HOST', 'localhost')
    MYSQL_DB = os.environ.get('MYSQL_DB', 'feedback_system')
    MYSQL_PORT = os.environ.get('MYSQL_PORT', '3306')
    
    DEFAULT_MYSQL_URI = f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}"
    
    # Database URI priority: DB_URI env var -> MySQL -> SQLite fallback
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or os.environ.get('DB_URI') or f"sqlite:///{os.path.join(BASE_DIR, 'feedback_system.db')}"
    
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Upload directories
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
    QR_FOLDER = os.path.join(BASE_DIR, 'static', 'qr')
    
    # Application Info
    APP_NAME = "Smart QR-Based Live Feedback & Session Evaluation System"
    ORGANIZATION_NAME = "Government Engineering & Technology Institute"
    
    # Security
    SESSION_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_HTTPONLY = True
