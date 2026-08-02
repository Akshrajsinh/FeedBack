# Smart QR-Based Live Feedback & Session Evaluation System

A complete, production-ready, responsive web application built with **HTML5, CSS3 (Modern Light Theme + Glassmorphism), JavaScript (Vanilla JS), Bootstrap 5, Chart.js, DataTables, SweetAlert2, Python Flask, Flask-SQLAlchemy, and MySQL**.

---

## 🌟 Key Features

### 👤 Administrator Role
- **Secure Authentication**: Password hashing using Werkzeug scrypt/PBKDF2, Flask-Login session management, CSRF protection.
- **Executive Analytics Dashboard**:
  - Metric cards: Total Sessions, Active Sessions, Closed Sessions, Total Responses, Today's Responses, Average Score, Highest/Lowest Rated Session, Total QR Codes Generated.
  - Interactive Chart.js visualizations: Daily Feedback Trend, Satisfaction Pie Chart, Faculty Performance, Department Performance.
- **Session Management**: Full CRUD (Create, Edit, Delete, Activate, Close, Archive, Duplicate sessions with 11 metadata fields).
- **Dynamic Question Builder**:
  - 8 supported question types: 5-Star Rating, Emoji Rating, Yes/No, Multiple Choice, Checkbox, Dropdown, Short Answer, Paragraph.
  - Drag & drop reordering, required toggles, choice options builder, live phone preview.
- **Automatic QR Code Generation**:
  - Generates unique session code, token, and high-resolution PNG/SVG QR codes.
  - Download PNG/SVG, print poster layout, copy direct link, regenerate QR tokens.
- **Reports & Analytics**:
  - Session Analytics (mean, median, min, max, performance label distribution).
  - Faculty & Department performance benchmarking.
  - Searchable DataTables with filters for today, week, month, department, faculty.
  - Export options: PDF (ReportLab), Excel (.xlsx via pandas/openpyxl), CSV (.csv), and Browser Print.
- **Individual Feedback Evaluation Report**: Detailed PDF and HTML view for individual participant answers.
- **System Settings & Audit Logs**: College branding, SMTP configuration, audit log history tracking admin actions.

### 📱 Participant Role
- **Scan & Evaluate**: Scan QR Code with smartphone or click session link.
- **Participant Details**: Full Name (Required), Enrollment Number, Email, Mobile.
- **Dynamic Questionnaire**: Interactive 5-Star rating, Emoji rating, Yes/No toggle, choice selections.
- **Duplicate Submission Protection**: Token-based check (Browser Token + Session Token + Enrollment Number + IP Address validation) with user-friendly "Already Submitted" screen.
- **Instant Feedback Score & Thank You**:
  - Automatic overall score calculation (0–100%).
  - Animated circular progress gauge.
  - Performance Label mapping (0–20% Very Poor, 21–40% Poor, 41–60% Average, 61–80% Good, 81–100% Excellent).

---

## 🛠️ Technology Stack

- **Frontend**: HTML5, CSS3 (Modern Light Theme, #2563EB accent, Glassmorphism), JavaScript (Vanilla JS), Bootstrap 5.3, Bootstrap Icons, Chart.js 4.4, DataTables 1.13, SweetAlert2 11
- **Backend**: Python 3.10+, Flask 3.0, Flask-SQLAlchemy 3.1, Flask-Login 0.6, Flask-WTF 1.2
- **Database**: MySQL (Default schema in `database/feedback.sql`) with automatic SQLite fallback out-of-the-box
- **Libraries**: `qrcode`, `Pillow`, `pandas`, `openpyxl`, `reportlab`, `pymysql`

---

## 🚀 Quick Start Guide (Local Setup & Demo)

### 1. Prerequisites
- Python 3.9+ installed
- MySQL Server / XAMPP (Optional, SQLite works automatically out-of-the-box)

### 2. Installation Steps
```bash
# Clone or open project directory
cd d:\Project\Hari-Prabodham

# Install Python dependencies
pip install -r requirements.txt

# Seed sample sessions, questions, and responses
python seed_data.py

# Run Flask Development Server
python app.py
```

Open your browser at `http://127.0.0.1:5000`

### 🔑 Default Credentials
- **Admin Login**: `/login`
- **Username**: `admin`
- **Password**: `admin123`

---

## 🗄️ MySQL Database Setup (XAMPP / Production)

To connect the application to a live MySQL server:

1. Open **XAMPP Control Panel** and start **Apache** & **MySQL**.
2. Open phpMyAdmin (`http://localhost/phpmyadmin`) or MySQL Workbench.
3. Import `database/feedback.sql`:
   ```sql
   SOURCE database/feedback.sql;
   ```
4. Set environment variable or update `config.py`:
   ```python
   # In config.py or environment variables:
   MYSQL_USER = 'root'
   MYSQL_PASSWORD = ''
   MYSQL_HOST = 'localhost'
   MYSQL_DB = 'feedback_system'
   ```

---

## 🌐 Deployment Instructions

### 🖥️ 1. Deployment on Render / Railway
- Set Build Command: `pip install -r requirements.txt`
- Set Start Command: `gunicorn app:app`
- Add Environment Variable:
  - `SECRET_KEY`: `<your-random-secret-key>`
  - `DATABASE_URL`: `mysql+pymysql://user:pass@host:3306/dbname`

### 🐧 2. Deployment on Ubuntu Linux (Nginx + Gunicorn)
1. Install dependencies:
   ```bash
   sudo apt update && sudo apt install python3-pip python3-venv nginx mysql-server -y
   ```
2. Setup virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt gunicorn
   ```
3. Run seed script:
   ```bash
   python3 seed_data.py
   ```
4. Configure Systemd service for Gunicorn: `/etc/systemd/system/feedback.service`:
   ```ini
   [Unit]
   Description=Gunicorn instance to serve Smart Feedback App
   After=network.target

   [Service]
   User=ubuntu
   Group=www-data
   WorkingDirectory=/var/www/Hari-Prabodham
   ExecStart=/var/www/Hari-Prabodham/venv/bin/gunicorn --workers 3 --bind 127.0.0.1:5000 app:app

   [Install]
   WantedBy=multi-user.target
   ```
5. Enable and start service:
   ```bash
   sudo systemctl start feedback
   sudo systemctl enable feedback
   ```
6. Configure Nginx reverse proxy pointing to `http://127.0.0.1:5000`.

---

## 📁 Project Directory Structure

```
feedback_system/
├── app.py                  # Main Flask routes, calculations, and APIs
├── config.py               # Environment & database settings
├── models.py               # SQLAlchemy database models
├── auth.py                 # Flask-Login authentication blueprint & audit logs
├── qr_generator.py         # PNG & SVG QR code generator module
├── reports.py              # PDF (ReportLab), Excel, & CSV export module
├── seed_data.py            # CLI script to seed sample data & admin account
├── requirements.txt        # Python package dependencies
├── database/
│   └── feedback.sql        # Complete MySQL database DDL dump & seed SQL
├── static/
│   ├── css/
│   │   └── style.css       # Modern Light Theme, Glassmorphism, CSS variables
│   ├── js/
│   │   ├── main.js         # SweetAlert2 toasts, datatables, clipboard
│   │   ├── question_builder.js  # Dynamic question builder logic
│   │   ├── dashboard_charts.js # Chart.js charts
│   │   └── participant.js       # Browser token & score animations
│   └── qr/                 # Generated session QR images
├── templates/
│   ├── layouts/
│   │   ├── base.html
│   │   ├── admin_base.html
│   │   └── participant_base.html
│   ├── admin/
│   │   ├── dashboard.html
│   │   ├── sessions.html
│   │   ├── session_form.html
│   │   ├── session_detail.html
│   │   ├── question_builder.html
│   │   ├── qr_code.html
│   │   ├── analytics.html
│   │   ├── faculty_analytics.html
│   │   ├── dept_analytics.html
│   │   ├── settings.html
│   │   └── profile.html
│   ├── participant/
│   │   ├── welcome.html
│   │   ├── form.html
│   │   ├── thank_you.html
│   │   └── duplicate.html
│   ├── auth/
│   │   ├── login.html
│   │   └── change_password.html
│   └── reports/
│       ├── index.html
│       └── individual.html
└── README.md
```

---

## 📄 License
This project is released under the MIT License.
