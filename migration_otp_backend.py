import codecs
import re

def rewrite_recovery_backend():
    filepath = 'app.py'
    text = codecs.open(filepath, 'r', 'utf-8').read()

    new_otp_code = """
# --- REAL-TIME OTP RECOVERY LOGIC ---
import smtplib
import random
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import time

def send_real_otp_email(target_email, otp_code):
    sender_email = os.environ.get('MAIL_USERNAME', 'mock@domain.com')
    sender_password = os.environ.get('MAIL_PASSWORD', 'mockpassword')
    
    # If the user hasn't configured real credentials, we print it to terminal and flash safely to prevent a crash!
    if sender_email == 'mock@domain.com':
        print(f"\\n[MOCK EMAIL] To: {target_email} -> OTP: {otp_code}\\n")
        return False
        
    try:
        msg = MIMEMultipart()
        msg['From'] = f"Digital Complaint System <{sender_email}>"
        msg['To'] = target_email
        msg['Subject'] = "Password Reset Authorization Code"
        
        body = f"Hello,\\n\\nYour highly secure 6-digit verification code is:\\n\\n{otp_code}\\n\\nThis code will expire in 5 minutes.\\n\\nIf you did not request this, please ignore this email.\\n\\nRegards,\\nSystems Administrator"
        msg.attach(MIMEText(body, 'plain'))
        
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_email, sender_password)
        server.send_message(msg)
        server.quit()
        return True
    except Exception as e:
        print(f"SMTP Error: {e}")
        return False

@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        role = request.form.get('role')
        email = request.form.get('email')
        
        if not role or not email:
            flash('Please fill out all fields.', 'error')
            return render_template('forgot_password.html')

        table = 'citizens' if role == 'citizen' else 'advocates'
        cur = mysql.connection.cursor()
        cur.execute(f"SELECT id, email FROM {table} WHERE email = %s", (email,))
        user_record = cur.fetchone()
        cur.close()

        if user_record:
            # Generate 6-digit OTP mapping
            otp_code = str(random.SystemRandom().randint(100000, 999999))
            
            # Save to standard session
            session['reset_otp'] = otp_code
            session['reset_email'] = email
            session['reset_role'] = role
            # Expiry time explicitly written in epoch
            session['reset_expiry'] = int(time.time()) + 300 
            
            email_sent = send_real_otp_email(email, otp_code)
            
            if email_sent:
                flash("An authentic Verification Code has been dispatched to your email inbox.", "success")
            else:
                flash(f"[System Notice] Using Mock Mode because SMTP credentials are not configured. Your OTP is: {otp_code}", "success")
                
            return redirect(url_for('verify_otp'))
            
        else:
            flash('No active account was found with that email address.', 'error')
            
    return render_template('forgot_password.html')

@app.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    if 'reset_otp' not in session:
        flash("Unauthorized. Please initiate the request again.", "error")
        return redirect(url_for('forgot_password'))
        
    if request.method == 'POST':
        user_input_otp = request.form.get('otp_code', '').strip()
        
        if int(time.time()) > session.get('reset_expiry', 0):
            session.pop('reset_otp', None)
            flash("Your verification code has officially expired. Please generate a new one.", "error")
            return redirect(url_for('forgot_password'))
            
        if user_input_otp == session['reset_otp']:
            # Mark authorization clear
            session['otp_verified'] = True
            flash("Verification successful! You may now securely construct your new password.", "success")
            return redirect(url_for('reset_password'))
        else:
            flash("The Verification Code provided does not match. Please verify your typing.", "error")
            
    return render_template('verify_otp.html', email=session.get('reset_email', 'Your Email'))

@app.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    if not session.get('otp_verified'):
        flash("You strictly must verify your identity via OTP before completing this operation.", "error")
        return redirect(url_for('forgot_password'))

    email = session.get('reset_email')
    role = session.get('reset_role')

    if request.method == 'POST':
        new_password = request.form.get('password')
        if not new_password or len(new_password) < 6:
            flash('Password must contain at least 6 secure characters.', 'error')
            return render_template('reset_password.html')

        password_hash = generate_password_hash(new_password)
        table = 'citizens' if role == 'citizen' else 'advocates'
        
        cur = mysql.connection.cursor()
        cur.execute(f"SELECT id FROM {table} WHERE email = %s", (email,))
        if not cur.fetchone():
            cur.close()
            flash('Core user identity could not be established.', 'error')
            return redirect(url_for('login'))
            
        cur.execute(f"UPDATE {table} SET password_hash = %s WHERE email = %s", (password_hash, email))
        mysql.connection.commit()
        cur.close()

        # Erase session traces entirely for definitive security!
        session.pop('reset_otp', None)
        session.pop('reset_email', None)
        session.pop('reset_role', None)
        session.pop('reset_expiry', None)
        session.pop('otp_verified', None)

        flash('Cryptographic reset successful! Please log in using your newly constructed credentials.', 'success')
        return redirect(url_for('login'))

    return render_template('reset_password.html')
# -------------------------------
"""

    # We need to slice out the old password recovery block.
    start_marker = "# --- PASSWORD RECOVERY LOGIC ---"
    end_marker = "# -------------------------------"
    
    if start_marker in text and end_marker in text:
        start_idx = text.find(start_marker)
        end_idx = text.find(end_marker, start_idx) + len(end_marker)
        
        new_text = text[:start_idx] + new_otp_code.strip() + "\\n" + text[end_idx:]
        codecs.open(filepath, 'w', 'utf-8').write(new_text)
        print("Real-Time OTP Backend architecture successfully replaced the old one!")
    else:
        print("Could not find the old block. Manual injection required.")

rewrite_recovery_backend()
