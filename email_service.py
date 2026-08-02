import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from models import Setting
from config import Config

def get_smtp_host_for_email(email_address):
    """
    Auto-detect SMTP host and default port from email provider domain.
    """
    if not email_address or '@' not in email_address:
        return 'smtp.gmail.com', 587
    domain = email_address.split('@')[-1].lower().strip()
    
    if domain in ['gmail.com', 'googlemail.com']:
        return 'smtp.gmail.com', 587
    elif domain in ['outlook.com', 'hotmail.com', 'live.com', 'msn.com', 'office365.com']:
        return 'smtp.office365.com', 587
    elif domain in ['yahoo.com', 'ymail.com', 'rocketmail.com']:
        return 'smtp.mail.yahoo.com', 587
    elif domain in ['icloud.com', 'me.com', 'mac.com']:
        return 'smtp.mail.me.com', 587
    elif domain in ['zoho.com', 'zohomail.com']:
        return 'smtp.zoho.com', 587
    else:
        return f"smtp.{domain}", 587

def get_smtp_config():
    """
    Retrieves SMTP settings from database or environment with smart fallback defaults.
    """
    settings = {s.setting_key: s.setting_value for s in Setting.query.all()}
    
    smtp_user = settings.get('smtp_user') or os.environ.get('SMTP_USER', '')
    smtp_password = settings.get('smtp_password') or os.environ.get('SMTP_PASSWORD', '')
    
    auto_host, auto_port = get_smtp_host_for_email(smtp_user)
    
    smtp_host = settings.get('smtp_host') or os.environ.get('SMTP_HOST') or auto_host
    smtp_port_val = settings.get('smtp_port') or os.environ.get('SMTP_PORT') or str(auto_port)
    
    try:
        smtp_port = int(smtp_port_val)
    except (ValueError, TypeError):
        smtp_port = 587

    org_name = settings.get('college_name') or Config.ORGANIZATION_NAME
    
    return {
        'host': smtp_host,
        'port': smtp_port,
        'user': smtp_user,
        'password': smtp_password,
        'org_name': org_name
    }

def send_test_smtp_email(to_email):
    """
    Sends a test email to verify SMTP configuration.
    Returns tuple: (success_bool, message_string)
    """
    try:
        config = get_smtp_config()
        smtp_host = config['host']
        smtp_port = config['port']
        smtp_user = config['user']
        smtp_password = config['password']
        org_name = config['org_name']
        
        if not smtp_user:
            return False, "SMTP Sender Email is missing. Please enter your email address."
        if not smtp_password:
            return False, "SMTP Password is missing. Please enter your email password / App password."
            
        msg = MIMEMultipart('alternative')
        msg['Subject'] = f"✅ SMTP Connection Verified - {org_name}"
        msg['From'] = f"{org_name} Feedback System <{smtp_user}>"
        msg['To'] = to_email
        
        text_body = f"Hello,\n\nThis is a verification test email from {org_name} Live Feedback System.\n\nYour SMTP settings are working properly!\nSender Email: {smtp_user}\nSMTP Server: {smtp_host}:{smtp_port}\n"
        
        html_body = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <style>
    body {{ margin: 0; padding: 0; background-color: #f1f5f9; font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; -webkit-font-smoothing: antialiased; }}
    .wrapper {{ padding: 30px 15px; }}
    .email-card {{ max-width: 560px; margin: 0 auto; background: #ffffff; border-radius: 16px; overflow: hidden; box-shadow: 0 20px 40px rgba(15, 23, 42, 0.08); border: 1px solid #e2e8f0; }}
    .banner {{ background: linear-gradient(135deg, #1e3a8a 0%, #2563eb 60%, #4f46e5 100%); padding: 32px 30px; text-align: center; color: #ffffff; }}
    .banner-badge {{ display: inline-block; background: rgba(255, 255, 255, 0.18); backdrop-filter: blur(8px); padding: 5px 14px; border-radius: 20px; font-size: 11px; font-weight: 700; letter-spacing: 0.05em; text-transform: uppercase; margin-bottom: 12px; border: 1px solid rgba(255,255,255,0.25); }}
    .banner h1 {{ margin: 0; font-size: 22px; font-weight: 800; letter-spacing: -0.02em; color: #ffffff; }}
    .banner-sub {{ margin-top: 6px; font-size: 13px; color: #93c5fd; opacity: 0.95; }}
    .content {{ padding: 32px 30px; color: #334155; line-height: 1.6; font-size: 15px; }}
    .status-badge {{ display: flex; align-items: center; gap: 10px; background: #f0fdf4; border: 1px solid #bbf7d0; padding: 14px 18px; border-radius: 12px; color: #166534; font-weight: 700; font-size: 15px; margin-bottom: 22px; }}
    .info-table {{ width: 100%; border-collapse: collapse; background: #f8fafc; border-radius: 12px; overflow: hidden; border: 1px solid #e2e8f0; margin: 18px 0; }}
    .info-table td {{ padding: 12px 16px; font-size: 14px; border-bottom: 1px solid #e2e8f0; }}
    .info-table tr:last-child td {{ border-bottom: none; }}
    .label-col {{ font-weight: 700; color: #64748b; width: 140px; }}
    .val-col {{ font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace; color: #0f172a; font-weight: 600; word-break: break-all; }}
    .footer {{ padding: 20px 30px; background-color: #f8fafc; border-top: 1px solid #e2e8f0; text-align: center; font-size: 12px; color: #94a3b8; }}
  </style>
</head>
<body>
  <div class="wrapper">
    <div class="email-card">
      <div class="banner">
        <div class="banner-badge">System Verification</div>
        <h1>{org_name}</h1>
        <div class="banner-sub">Smart QR-Based Live Feedback System</div>
      </div>
      
      <div class="content">
        <div class="status-badge">
          <span style="font-size: 20px;">⚡</span>
          <span>SMTP Email Connection Successful!</span>
        </div>
        
        <p>This verification message confirms that your SMTP email settings have been configured properly and are fully operational.</p>
        
        <table class="info-table">
          <tr>
            <td class="label-col">Sender Email</td>
            <td class="val-col">{smtp_user}</td>
          </tr>
          <tr>
            <td class="label-col">SMTP Server</td>
            <td class="val-col">{smtp_host}:{smtp_port}</td>
          </tr>
          <tr>
            <td class="label-col">Status</td>
            <td class="val-col" style="color: #16a34a;">Active & Ready</td>
          </tr>
        </table>
        
        <p style="font-size: 13px; color: #64748b; margin-top: 20px; margin-bottom: 0;">
          Account registration emails, faculty credentials, and session notifications will now be dispatched automatically through this address.
        </p>
      </div>
      
      <div class="footer">
        &copy; {org_name} • Automated System Notification
      </div>
    </div>
  </div>
</body>
</html>
"""
        msg.attach(MIMEText(text_body, 'plain'))
        msg.attach(MIMEText(html_body, 'html'))
        
        with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
            server.starttls()
            server.login(smtp_user, smtp_password)
            server.sendmail(smtp_user, [to_email], msg.as_string())
            
        return True, f"SMTP Connection Successful! Test email sent to {to_email}"
    except Exception as e:
        return False, f"SMTP Connection Failed: {str(e)}"

def send_user_credentials_email(to_email, full_name, username, password, role="Faculty", login_url=None):
    """
    Sends account creation email containing username and password via SMTP.
    Returns tuple: (success_bool, message_string)
    """
    try:
        config = get_smtp_config()
        smtp_host = config['host']
        smtp_port = config['port']
        smtp_user = config['user']
        smtp_password = config['password']
        org_name = config['org_name']
            
        if not login_url:
            login_url = "http://localhost:5000/auth/login"

        if not smtp_user or not smtp_password:
            return False, f"SMTP not configured. Created user {full_name} ({username}) with password: {password}"

        msg = MIMEMultipart('alternative')
        msg['Subject'] = f"🔑 Welcome to {Config.APP_NAME} - Your Login Credentials"
        msg['From'] = f"{org_name} Feedback System <{smtp_user}>"
        msg['To'] = to_email

        text_body = f"""Dear {full_name},

An account has been created for you on the {Config.APP_NAME}.

Your Account Credentials:
------------------------------------------
Role: {role}
Username: {username}
Temporary Password: {password}
Login URL: {login_url}
------------------------------------------

Please log in and change your password under Profile Settings.

Best regards,
{org_name} System Administration
"""

        html_body = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <style>
    body {{ margin: 0; padding: 0; background-color: #f1f5f9; font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; -webkit-font-smoothing: antialiased; }}
    .wrapper {{ padding: 30px 15px; }}
    .email-card {{ max-width: 580px; margin: 0 auto; background: #ffffff; border-radius: 16px; overflow: hidden; box-shadow: 0 20px 40px rgba(15, 23, 42, 0.08); border: 1px solid #e2e8f0; }}
    .banner {{ background: linear-gradient(135deg, #1e3a8a 0%, #2563eb 50%, #4f46e5 100%); padding: 36px 30px; text-align: center; color: #ffffff; }}
    .banner-badge {{ display: inline-block; background: rgba(255, 255, 255, 0.18); backdrop-filter: blur(8px); padding: 5px 14px; border-radius: 20px; font-size: 11px; font-weight: 700; letter-spacing: 0.05em; text-transform: uppercase; margin-bottom: 12px; border: 1px solid rgba(255,255,255,0.25); }}
    .banner h1 {{ margin: 0; font-size: 24px; font-weight: 800; letter-spacing: -0.02em; color: #ffffff; }}
    .banner-sub {{ margin-top: 6px; font-size: 13px; color: #93c5fd; opacity: 0.95; }}
    .content {{ padding: 32px 30px; color: #334155; line-height: 1.6; font-size: 15px; }}
    .greeting {{ font-size: 17px; font-weight: 700; color: #0f172a; margin-bottom: 8px; }}
    .cred-box {{ background: #f8fafc; border: 1px solid #e2e8f0; border-left: 5px solid #2563eb; padding: 20px; border-radius: 12px; margin: 24px 0; box-shadow: 0 4px 12px rgba(0,0,0,0.02); }}
    .cred-title {{ font-size: 12px; font-weight: 800; text-transform: uppercase; letter-spacing: 0.05em; color: #2563eb; margin-bottom: 14px; }}
    .cred-row {{ display: flex; align-items: center; margin-bottom: 10px; font-size: 14px; }}
    .cred-row:last-child {{ margin-bottom: 0; }}
    .cred-label {{ font-weight: 700; width: 140px; color: #64748b; }}
    .cred-val {{ font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace; font-size: 15px; font-weight: 700; color: #0f172a; background: #ffffff; padding: 4px 10px; border-radius: 6px; border: 1px solid #cbd5e1; display: inline-block; }}
    .btn-container {{ text-align: center; margin: 30px 0 20px; }}
    .btn {{ display: inline-block; background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%); color: #ffffff !important; text-decoration: none; padding: 14px 32px; border-radius: 30px; font-weight: 700; font-size: 15px; box-shadow: 0 8px 20px rgba(37, 99, 235, 0.35); }}
    .security-note {{ background-color: #fffbeb; border: 1px solid #fef08a; padding: 12px 16px; border-radius: 10px; font-size: 13px; color: #92400e; margin-top: 24px; }}
    .footer {{ padding: 22px 30px; background-color: #f8fafc; border-top: 1px solid #e2e8f0; text-align: center; font-size: 12px; color: #94a3b8; }}
  </style>
</head>
<body>
  <div class="wrapper">
    <div class="email-card">
      <div class="banner">
        <div class="banner-badge">Account Activation</div>
        <h1>{org_name}</h1>
        <div class="banner-sub">Smart QR-Based Live Feedback System</div>
      </div>
      
      <div class="content">
        <div class="greeting">Dear {full_name},</div>
        <p>An administrator has created an evaluation access account for you on the {Config.APP_NAME}.</p>
        
        <div class="cred-box">
          <div class="cred-title">🔐 Your Access Credentials</div>
          <div class="cred-row">
            <span class="cred-label">Assigned Role:</span>
            <span style="color: #2563eb; font-weight: 700;">{role}</span>
          </div>
          <div class="cred-row">
            <span class="cred-label">Username / Email:</span>
            <span class="cred-val">{username}</span>
          </div>
          <div class="cred-row">
            <span class="cred-label">Password:</span>
            <span class="cred-val">{password}</span>
          </div>
        </div>
        
        <p>You can log in to create custom feedback questionnaires, issue live session QR codes, and view real-time participant analytics.</p>
        
        <div class="btn-container">
          <a href="{login_url}" class="btn">Log In to Your Dashboard &rarr;</a>
        </div>
        
        <div class="security-note">
          🔒 <strong>Security Tip:</strong> Please log in and change your temporary password immediately under your <em>Profile Settings</em>.
        </div>
      </div>
      
      <div class="footer">
        &copy; {org_name} • Automated System Notification
      </div>
    </div>
  </div>
</body>
</html>
"""

        msg.attach(MIMEText(text_body, 'plain'))
        msg.attach(MIMEText(html_body, 'html'))

        with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
            server.starttls()
            if smtp_password:
                server.login(smtp_user, smtp_password)
            server.sendmail(smtp_user, [to_email], msg.as_string())

        return True, f"Credentials email sent successfully to {to_email}"

    except Exception as e:
        return False, f"Failed to send email to {to_email}: {str(e)}"

def send_password_reset_otp_email(to_email, full_name, otp_code):
    """
    Sends 6-digit OTP email for password verification.
    Returns tuple: (success_bool, message_string)
    """
    try:
        config = get_smtp_config()
        smtp_host = config['host']
        smtp_port = config['port']
        smtp_user = config['user']
        smtp_password = config['password']
        org_name = config['org_name']

        if not smtp_user or not smtp_password:
            return False, f"SMTP email not configured. Security Verification OTP is: {otp_code}"

        msg = MIMEMultipart('alternative')
        msg['Subject'] = f"🛡️ {otp_code} is your Password Verification OTP - {org_name}"
        msg['From'] = f"{org_name} Feedback System <{smtp_user}>"
        msg['To'] = to_email

        text_body = f"Dear {full_name},\n\nYour 6-digit One-Time Verification Code for updating your password is:\n\n{otp_code}\n\nThis code will expire in 10 minutes. If you did not request this, please ignore this email.\n"

        html_body = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <style>
    body {{ margin: 0; padding: 0; background-color: #f1f5f9; font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; -webkit-font-smoothing: antialiased; }}
    .wrapper {{ padding: 30px 15px; }}
    .email-card {{ max-width: 560px; margin: 0 auto; background: #ffffff; border-radius: 16px; overflow: hidden; box-shadow: 0 20px 40px rgba(15, 23, 42, 0.08); border: 1px solid #e2e8f0; }}
    .banner {{ background: linear-gradient(135deg, #1e3a8a 0%, #2563eb 50%, #4f46e5 100%); padding: 32px 30px; text-align: center; color: #ffffff; }}
    .banner-badge {{ display: inline-block; background: rgba(255, 255, 255, 0.18); backdrop-filter: blur(8px); padding: 5px 14px; border-radius: 20px; font-size: 11px; font-weight: 700; letter-spacing: 0.05em; text-transform: uppercase; margin-bottom: 10px; border: 1px solid rgba(255,255,255,0.25); }}
    .banner h1 {{ margin: 0; font-size: 22px; font-weight: 800; color: #ffffff; }}
    .banner-sub {{ margin-top: 4px; font-size: 13px; color: #93c5fd; }}
    .content {{ padding: 32px 30px; color: #334155; line-height: 1.6; text-align: center; }}
    .otp-box {{ background: #eff6ff; border: 2px dashed #2563eb; border-radius: 16px; padding: 20px; margin: 25px 0; text-align: center; }}
    .otp-code {{ font-family: 'SFMono-Regular', Consolas, monospace; font-size: 36px; font-weight: 800; letter-spacing: 0.35em; color: #1e40af; text-indent: 0.35em; }}
    .expiry {{ font-size: 13px; color: #64748b; margin-top: 8px; font-weight: 600; }}
    .warning-text {{ font-size: 13px; color: #ef4444; background: #fef2f2; border: 1px solid #fee2e2; border-radius: 10px; padding: 10px 14px; margin-top: 20px; display: inline-block; text-align: left; }}
    .footer {{ padding: 20px 30px; background-color: #f8fafc; border-top: 1px solid #e2e8f0; text-align: center; font-size: 12px; color: #94a3b8; }}
  </style>
</head>
<body>
  <div class="wrapper">
    <div class="email-card">
      <div class="banner">
        <div class="banner-badge">Security Verification</div>
        <h1>{org_name}</h1>
        <div class="banner-sub">Password Change Authorization</div>
      </div>
      
      <div class="content">
        <p style="font-size: 16px; font-weight: 700; color: #0f172a; margin-top: 0;">Hello {full_name},</p>
        <p>You requested to change your account password. Enter the 6-digit OTP code below to complete your security verification:</p>
        
        <div class="otp-box">
          <div class="otp-code">{otp_code}</div>
          <div class="expiry">⏱️ Valid for 10 minutes</div>
        </div>
        
        <div class="warning-text">
          ⚠️ <strong>Security Alert:</strong> Never share this OTP with anyone. Our support team will never ask for your verification code.
        </div>
      </div>
      
      <div class="footer">
        &copy; {org_name} • Automated Security Dispatch
      </div>
    </div>
  </div>
</body>
</html>
"""

        msg.attach(MIMEText(text_body, 'plain'))
        msg.attach(MIMEText(html_body, 'html'))

        with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
            server.starttls()
            if smtp_password:
                server.login(smtp_user, smtp_password)
            server.sendmail(smtp_user, [to_email], msg.as_string())

        return True, f"Security OTP sent to {to_email}"

    except Exception as e:
        return False, f"Failed to send OTP email: {str(e)}"



