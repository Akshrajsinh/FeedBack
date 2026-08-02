import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'smart-qr-feedback-super-secret-key-2026'
    
    # Vercel Serverless Environment Check
    IS_VERCEL = os.environ.get('VERCEL') == '1'
    
    # Resolve Database URI with PostgreSQL dialect fix for cloud platforms (Vercel, Render, Heroku)
    raw_db_uri = os.environ.get('DATABASE_URL') or os.environ.get('DB_URI')
    if raw_db_uri:
        if raw_db_uri.startswith('postgres://'):
            raw_db_uri = raw_db_uri.replace('postgres://', 'postgresql://', 1)
        SQLALCHEMY_DATABASE_URI = raw_db_uri
    else:
        # Fallback to MySQL if configured, else /tmp/feedback_system.db for Vercel, else local SQLite
        MYSQL_USER = os.environ.get('MYSQL_USER', '')
        MYSQL_HOST = os.environ.get('MYSQL_HOST', '')
        if MYSQL_USER and MYSQL_HOST:
            MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', '')
            MYSQL_DB = os.environ.get('MYSQL_DB', 'feedback_system')
            MYSQL_PORT = os.environ.get('MYSQL_PORT', '3306')
            SQLALCHEMY_DATABASE_URI = f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}"
        elif IS_VERCEL:
            SQLALCHEMY_DATABASE_URI = "sqlite:////tmp/feedback_system.db"
        else:
            SQLALCHEMY_DATABASE_URI = f"sqlite:///{os.path.join(BASE_DIR, 'feedback_system.db')}"
    
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Production Database Connection Pool Options
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 280,
    }
    
    # Upload & QR directories (Writable /tmp on Vercel serverless)
    if IS_VERCEL:
        UPLOAD_FOLDER = os.path.join('/tmp', 'uploads')
        QR_FOLDER = os.path.join('/tmp', 'qr')
    else:
        UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
        QR_FOLDER = os.path.join(BASE_DIR, 'static', 'qr')
    
    # Application Info
    APP_NAME = "Smart QR-Based Live Feedback & Session Evaluation System"
    ORGANIZATION_NAME = "Government Engineering & Technology Institute"
    
    # Security
    SESSION_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_HTTPONLY = True


