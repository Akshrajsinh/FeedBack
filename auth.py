import random
from datetime import datetime, timedelta
from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash
from models import db, Admin, AuditLog
from email_service import send_password_reset_otp_email

auth_bp = Blueprint('auth', __name__)
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message_category = 'warning'

@login_manager.user_loader
def load_user(user_id):
    return Admin.query.get(int(user_id))

def log_audit(admin_id, action, details=""):
    try:
        log = AuditLog(admin_id=admin_id, action=action, details=details)
        db.session.add(log)
        db.session.commit()
    except Exception as e:
        db.session.rollback()

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('admin_dashboard'))
        
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        admin = Admin.query.filter((Admin.username == username) | (Admin.email == username)).first()
        
        if admin and admin.check_password(password):
            if not admin.is_active:
                flash("Your account has been deactivated. Please contact your system administrator.", "danger")
            else:
                login_user(admin, remember=True)
                log_audit(admin.id, "User Login", f"User {admin.username} ({admin.role}) logged in successfully.")
                flash(f"Welcome back, {admin.full_name}!", "success")
                next_page = request.args.get('next')
                return redirect(next_page or url_for('admin_dashboard'))
        else:
            flash("Invalid username/email or password.", "danger")
            
    return render_template('auth/login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    log_audit(current_user.id, "Admin Logout", f"User {current_user.username} logged out.")
    logout_user()
    flash("You have been logged out securely.", "info")
    return redirect(url_for('auth.login'))

@auth_bp.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    if request.method == 'POST':
        action = request.form.get('action', 'send_otp')
        
        # ACTION 1: Submit password details & send OTP
        if action == 'send_otp':
            current_pwd = request.form.get('current_password', '')
            new_pwd = request.form.get('new_password', '')
            confirm_pwd = request.form.get('confirm_password', '')
            
            if not current_user.check_password(current_pwd):
                flash("Incorrect current password.", "danger")
                return render_template('auth/change_password.html', step='step1')
            elif len(new_pwd) < 6:
                flash("New password must be at least 6 characters long.", "danger")
                return render_template('auth/change_password.html', step='step1')
            elif new_pwd != confirm_pwd:
                flash("New passwords do not match.", "danger")
                return render_template('auth/change_password.html', step='step1')
                
            otp_code = f"{random.randint(100000, 999999)}"
            expiry_ts = (datetime.now() + timedelta(minutes=10)).timestamp()
            
            session['pwd_otp'] = otp_code
            session['pwd_otp_expiry'] = expiry_ts
            session['pwd_otp_new_pwd'] = generate_password_hash(new_pwd)
            
            sent_success, email_msg = send_password_reset_otp_email(current_user.email, current_user.full_name, otp_code)
            
            if sent_success:
                flash(f"Verification OTP sent to your email ({current_user.email}).", "info")
            else:
                flash(f"Notice: {email_msg}", "warning")
                
            return render_template('auth/change_password.html', step='step2', email=current_user.email)
            
        # ACTION 2: Verify OTP & execute password change
        elif action == 'verify_otp':
            entered_otp = request.form.get('otp_code', '').strip()
            
            saved_otp = session.get('pwd_otp')
            expiry_ts = session.get('pwd_otp_expiry', 0)
            new_pwd_hash = session.get('pwd_otp_new_pwd')
            
            if not saved_otp or not new_pwd_hash:
                flash("Session expired or invalid verification request. Please try again.", "danger")
                return redirect(url_for('auth.change_password'))
                
            if datetime.now().timestamp() > expiry_ts:
                flash("OTP has expired. Please request a new verification code.", "danger")
                return render_template('auth/change_password.html', step='step1')
                
            if entered_otp != saved_otp:
                flash("Invalid OTP code. Please enter the correct 6-digit verification code.", "danger")
                return render_template('auth/change_password.html', step='step2', email=current_user.email)
                
            # Perform Password Update
            current_user.password_hash = new_pwd_hash
            db.session.commit()
            
            # Clear session OTP states
            session.pop('pwd_otp', None)
            session.pop('pwd_otp_expiry', None)
            session.pop('pwd_otp_new_pwd', None)
            
            log_audit(current_user.id, "Change Password", "Password updated successfully with Email OTP verification.")
            flash("Success! Your password has been updated successfully.", "success")
            return redirect(url_for('admin_profile'))
            
        # ACTION 3: Resend OTP
        elif action == 'resend_otp':
            new_pwd_hash = session.get('pwd_otp_new_pwd')
            if not new_pwd_hash:
                flash("Session expired. Please re-enter your password details.", "danger")
                return redirect(url_for('auth.change_password'))
                
            otp_code = f"{random.randint(100000, 999999)}"
            expiry_ts = (datetime.now() + timedelta(minutes=10)).timestamp()
            
            session['pwd_otp'] = otp_code
            session['pwd_otp_expiry'] = expiry_ts
            
            sent_success, email_msg = send_password_reset_otp_email(current_user.email, current_user.full_name, otp_code)
            if sent_success:
                flash(f"A new OTP code has been sent to {current_user.email}.", "info")
            else:
                flash(f"Notice: {email_msg}", "warning")
                
            return render_template('auth/change_password.html', step='step2', email=current_user.email)
            
    return render_template('auth/change_password.html', step='step1')

