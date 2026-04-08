import os
from dotenv import load_dotenv
load_dotenv()
import json
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadTimeSignature
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
# Import the external ACT module
import act_algorithm

# Initialize Flask app
app = Flask(__name__)
# IMPORTANT: Use a stronger secret key in a real .env file!
app.secret_key = os.environ.get('SECRET_KEY', 'your_secret_key_here')  

# MySQL configuration - ensure these match your setup
app.config['MYSQL_HOST'] = os.environ.get('MYSQL_HOST', 'localhost')
app.config['MYSQL_USER'] = os.environ.get('MYSQL_USER', 'root')
app.config['MYSQL_PASSWORD'] = os.environ.get('MYSQL_PASSWORD', 'Sai444@klu')
app.config['MYSQL_DB'] = os.environ.get('MYSQL_DB', 'complaint_management')
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'

mysql = MySQL(app)


# --- ACCESS CONTROL HELPERS ---
def login_required(role=None):
    """Decorator to check login status and optional role."""
    def wrapper(func):
        def decorated_view(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please log in to access this page.', 'error')
                return redirect(url_for('login'))
            if role and session.get('user_role') != role:
                flash('Unauthorized access.', 'error')
                return redirect(url_for(f'{session["user_role"]}_dashboard'))
            return func(*args, **kwargs)
        decorated_view.__name__ = func.__name__ # Needed for flask routing
        return decorated_view
    return wrapper
    # return login_required

def admin_login_required(func):
    """Decorator specific for Admin role."""
    def wrapper(*args, **kwargs):
        if session.get('user_role') != 'admin':
            flash('Admin authorization required.', 'error')
            session.pop('user_id', None)
            session.pop('user_role', None)
            return redirect(url_for('admin_login'))
        return func(*args, **kwargs)
    wrapper.__name__ = func.__name__ # Needed for flask routing
    return wrapper

# --- DATABASE / INITIALIZATION (Kept simple as DB is external) ---

def create_tables():
    pass

# --- AUTHENTICATION ROUTES ---

@app.route("/")
def home():
    return render_template("index.html")


# --- REAL-TIME OTP RECOVERY LOGIC ---
import smtplib
import random
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import time

def send_real_otp_email(target_email, otp_code):
    sender_email = os.environ.get('SENDER_EMAIL', 'mock@domain.com')
    sender_password = os.environ.get('SENDER_PASSWORD', 'mockpassword')
    
    # If the user hasn't configured real credentials, we print it to terminal and flash safely to prevent a crash!
    if sender_email == 'mock@domain.com':
        print(f"\n[MOCK EMAIL] To: {target_email} -> OTP: {otp_code}\n")
        return False
        
    try:
        msg = MIMEMultipart()
        msg['From'] = f"Digital Complaint System <{sender_email}>"
        msg['To'] = target_email
        msg['Subject'] = "Password Reset Authorization Code"
        
        body = f"Hello,\n\nYour highly secure 6-digit verification code is:\n\n{otp_code}\n\nThis code will expire in 5 minutes.\n\nIf you did not request this, please ignore this email.\n\nRegards,\nSystems Administrator"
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
                flash("A verification code has been sent to your email address.", "success")
            else:
                flash(f"[Test Mode] SMTP email not configured. Your OTP code is: {otp_code}", "success")
                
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
            flash("Your verification code has expired. Please request a new one.", "error")
            return redirect(url_for('forgot_password'))
            
        if user_input_otp == session['reset_otp']:
            # Mark authorization clear
            session['otp_verified'] = True
            flash("Verification successful! You can now create your new password.", "success")
            return redirect(url_for('reset_password'))
        else:
            flash("The verification code is incorrect. Please try again.", "error")
            
    return render_template('verify_otp.html', email=session.get('reset_email', 'Your Email'))

@app.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    if not session.get('otp_verified'):
        flash("You must verify your OTP before resetting your password.", "error")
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
            flash('User account could not be verified.', 'error')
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

        flash('Password reset successful! Please log in using your new password.', 'success')
        return redirect(url_for('login'))

    return render_template('reset_password.html')
# -------------------------------\n

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        role = request.form.get('role')
        email = request.form.get('email')
        password = request.form.get('password')

        if not role or not email or not password:
            flash('Please fill all fields', 'error')
            return render_template('login.html')

        table = 'citizens' if role == 'citizen' else 'advocates'
        cur = mysql.connection.cursor()

        # Mandatory fields including activity status
        select_fields = 'id, first_name, last_name, password_hash, is_active'
        if role == 'advocate':
            select_fields += ', bar_registration_number'

        cur.execute(f"SELECT {select_fields} FROM {table} WHERE email = %s", (email,))
        user = cur.fetchone()
        cur.close()

        if user:

            # Check if the account is active
            if not user.get('is_active', True):
                flash('Account is currently deactivated. Please contact administration.', 'error')
                return render_template('login.html')

            # Verify password
            if check_password_hash(user['password_hash'], password):
                # Setup session
                session['user_id'] = user['id']
                session['user_role'] = role
                session['user_name'] = f"{user['first_name']} {user['last_name']}"

                if role == 'advocate':
                    session['bar_reg_number'] = user.get('bar_registration_number')

                # ---------------------------
                # ⭐ NEW: AUDIT LOGIN SUCCESS
                # ---------------------------
                log_action(user['id'], 'LOGIN_SUCCESS', table.upper())
                # ---------------------------

                flash(f'Welcome back, {session["user_name"]}!', 'success')
                return redirect(url_for(f'{role}_dashboard'))

            else:
                flash('Invalid credentials, please try again.', 'error')
                return render_template('login.html')

        else:
            flash('Invalid credentials, please try again.', 'error')
            return render_template('login.html')

    return render_template('login.html')


# --- ADMIN AUTHENTICATION ROUTES ---

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if session.get('user_role') == 'admin':
        return redirect(url_for('admin_dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        cur = mysql.connection.cursor()
        cur.execute("SELECT id, first_name, last_name, password_hash FROM admins WHERE email = %s", (email,))
        admin = cur.fetchone()
        cur.close()

        if admin and check_password_hash(admin['password_hash'], password):
            session.clear() 
            session['user_id'] = admin['id']
            session['user_role'] = 'admin'
            session['user_name'] = f"{admin['first_name']} {admin['last_name']}" 
            
            flash(f'Welcome Admin, {admin["first_name"]}!', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid Admin credentials, please try again.', 'error')
            return render_template('admin_login.html')

    return render_template('admin_login.html')

@app.route('/admin/logout')
@admin_login_required
def admin_logout():
    session.clear()
    flash('You have been logged out from Admin Panel.', 'success')
    return redirect(url_for('admin_login'))


# --- DASHBOARD ROUTES ---

@app.route('/dashboard/admin')
@admin_login_required
def admin_dashboard():
    user_name = session.get('user_name', 'System Admin')
    
    try:
        cur = mysql.connection.cursor()

        cur.execute("SELECT COUNT(*) AS total FROM complaints")
        total_complaints = cur.fetchone()['total']
        
        cur.execute("SELECT COUNT(*) AS total FROM advocates")
        total_advocates = cur.fetchone()['total']
        
        cur.execute("SELECT COUNT(*) AS total FROM citizens")
        total_citizens = cur.fetchone()['total']
        
        overdue_threshold = datetime.now() - timedelta(days=14)
        cur.execute("""
            SELECT COUNT(*) AS overdue
            FROM complaints
            WHERE status NOT IN ('Resolved', 'Closed') AND date_filed < %s
        """, (overdue_threshold,))
        overdue_complaints = cur.fetchone()['overdue']
        
        cur.execute("SELECT COUNT(*) AS resolved_count FROM complaints WHERE status = 'Resolved'")
        resolved_count = cur.fetchone()['resolved_count']
        
        counts = {
            'total_complaints': total_complaints,
            'total_advocates': total_advocates,
            'total_citizens': total_citizens,
            'overdue_complaints': overdue_complaints,
            'resolution_rate': f"{resolved_count / total_complaints * 100:.1f}%" if total_complaints else '0.0%'
        }
        
        cur.close()

    except Exception as e:
        flash(f"Error fetching admin stats: {str(e)}", 'error')
        counts = {'total_complaints': 0, 'total_advocates': 0, 'total_citizens': 0, 'overdue_complaints': 0, 'resolution_rate': '0.0%'}


    return render_template('admin_dashboard.html',
                           user_name=user_name,
                           counts=counts)
    
@app.route('/dashboard/citizen')
@login_required('citizen')
def citizen_dashboard():
    # Placeholder implementation
    user_name = session.get('user_name', 'Citizen')
    citizen_id = session.get('user_id')
    citizen_complaints = []
    
    try:
        cur = mysql.connection.cursor()
        
# --- MODIFICATION A: ADD c.case_number TO SELECT ---
        cur.execute("""
            SELECT 
                c.complaint_id, c.petition_title, c.category, c.status, c.date_filed, c.case_number, 
                c.next_hearing_date, 
                a.first_name AS advocate_first_name, 
                a.last_name AS advocate_last_name
            FROM complaints c
            LEFT JOIN advocates a ON c.assigned_advocate_id = a.id
            WHERE c.citizen_id = %s
            ORDER BY c.date_filed DESC
        """, (citizen_id,))
        # --------------------------------------------------
        citizen_complaints_raw = cur.fetchall()
        cur.close()

        total_complaints = len(citizen_complaints_raw)
        resolved_count = 0
        pending_count = 0

        for complaint in citizen_complaints_raw:
            complaint['advocate_name'] = f"{complaint['advocate_first_name'] or ''} {complaint['advocate_last_name'] or ''}".strip() or "Unassigned"
            
            if complaint['status'].lower() == 'resolved':
                resolved_count += 1
            elif complaint['status'].lower() not in ('resolved', 'closed'):
                pending_count += 1
            
            citizen_complaints.append(complaint)

        stats = {
            'total': total_complaints,
            'resolved': resolved_count,
            'pending': pending_count
        }

    except Exception as e:
        flash(f"Error fetching complaint data: {str(e)}", 'error')
        print(f"DB Error (citizen_dashboard): {e}")
        stats = {'total': 0, 'resolved': 0, 'pending': 0}

    return render_template('citizen_dashboard.html',
                           user_name=user_name,
                           complaints=citizen_complaints,
                           counts=stats)
    



# --- CITIZEN ANALYTICS API ---
@app.route('/api/citizen/analytics', methods=['GET'])
@login_required('citizen')
def get_citizen_analytics():
    try:
        citizen_id = session.get('user_id')
        cur = mysql.connection.cursor()
        
        # Total counts by Status
        cur.execute("SELECT status, COUNT(*) as count FROM complaints WHERE citizen_id = %s GROUP BY status", (citizen_id,))
        status_raw = cur.fetchall()
        status_counts = {item['status']: item['count'] for item in status_raw}
        
        # Total counts by Category
        cur.execute("SELECT category, COUNT(*) as count FROM complaints WHERE citizen_id = %s GROUP BY category", (citizen_id,))
        category_raw = cur.fetchall()
        category_counts = {item['category']: item['count'] for item in category_raw}
        
        # Overall total
        cur.execute("SELECT COUNT(*) as total FROM complaints WHERE citizen_id = %s", (citizen_id,))
        total = cur.fetchone()['total']
        
        cur.close()
        
        return jsonify({
            'success': True,
            'total_complaints': total,
            'status_distribution': status_counts,
            'category_distribution': category_counts
        })
    except Exception as e:
        print(f"Analytics Error: {e}")
        return jsonify({'success': False, 'error': 'Failed to process analytics data.'}), 500

@app.route('/submit-feedback', methods=['POST'])
@login_required('citizen')
def submit_feedback():
    citizen_id = session.get('user_id')
    if not citizen_id:
        return jsonify({"success": False, "error": "Unauthorized"}), 401
    
    try:
        data = request.get_json()
        rating = int(data.get('rating', 0))
        feedback_area = data.get('feedbackArea', 'other')
        tech_bug = 1 if data.get('tech_bug') == 'yes' or data.get('techBug') == 'yes' else 0
        comments = data.get('comments', '')

        cursor = mysql.connection.cursor()
        cursor.execute('''
            INSERT INTO system_feedback (citizen_id, rating, feedback_area, tech_bug, comments)
            VALUES (%s, %s, %s, %s, %s)
        ''', (citizen_id, rating, feedback_area, tech_bug, comments))
        mysql.connection.commit()
        cursor.close()
        
        return jsonify({"success": True, "message": "Feedback successfully submitted"})
    except Exception as e:
        print(f"Error saving feedback: {e}")
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/dashboard/advocate')
@login_required('advocate')
def advocate_dashboard():
    # Placeholder implementation
    user_name = session.get('user_name', 'Advocate')
    bar_reg_number = session.get('bar_reg_number', 'AP/2019/1234')
    advocate_id = session.get('user_id')
    active_cases = []
    dashboard_counts = {}
    
    try:
        cur = mysql.connection.cursor()

        cur.execute("""
            SELECT COUNT(*) AS count
            FROM complaints
            WHERE assigned_advocate_id = %s AND status NOT IN ('Resolved', 'Closed')
        """, (advocate_id,))
        dashboard_counts['active_cases'] = cur.fetchone()['count']
        
        cur.execute("""
            SELECT COUNT(*) AS count
            FROM complaints
            WHERE assigned_advocate_id = %s AND status = 'Resolved'
        """, (advocate_id,))
        dashboard_counts['resolved_cases'] = cur.fetchone()['count']
        
        cur.execute("""
            SELECT COUNT(DISTINCT citizen_id) AS count
            FROM complaints
            WHERE assigned_advocate_id = %s
        """, (advocate_id,))
        dashboard_counts['total_clients'] = cur.fetchone()['count']
        
        cur.execute("""
            SELECT COUNT(*) AS count
            FROM complaints
            WHERE assigned_advocate_id = %s AND next_hearing_date IS NOT NULL AND next_hearing_date > CURDATE()
        """, (advocate_id,))
        dashboard_counts['pending_hearings'] = cur.fetchone()['count']
        
        cur.execute("""
            SELECT 
                c.complaint_id, c.case_type, c.category, c.status, c.next_hearing_date, c.case_number,  -- ADDED c.case_number
                cit.first_name AS citizen_first_name, 
                cit.last_name AS citizen_last_name
            FROM complaints c
            LEFT JOIN citizens cit ON c.citizen_id = cit.id
            WHERE c.assigned_advocate_id = %s
            ORDER BY c.date_filed DESC
            LIMIT 5
        """, (advocate_id,))
        active_cases_raw = cur.fetchall()

        # --- MODIFICATION B1: ADD case_number TO SELECT (urgent_cases) ---
        cur.execute("""
            SELECT 
                complaint_id, petition_title, priority, date_filed, case_number
            FROM complaints
            WHERE assigned_advocate_id = %s AND priority IN ('Urgent', 'High') AND status NOT IN ('Resolved', 'Closed')
            ORDER BY priority DESC, date_filed ASC
        """, (advocate_id,))
        urgent_cases = cur.fetchall()
        # -----------------------------------------------------------------

        # --- MODIFICATION B2: ADD case_number TO SELECT (upcoming_hearings) ---
        cur.execute("""
            SELECT 
                complaint_id, petition_title, priority, next_hearing_date, case_number
            FROM complaints
            WHERE assigned_advocate_id = %s 
              AND next_hearing_date IS NOT NULL 
              AND next_hearing_date BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 7 DAY)
            ORDER BY next_hearing_date ASC
        """, (advocate_id,))
        upcoming_hearings = cur.fetchall()
        # ---------------------------------------------------------------------
        
        cur.close()

        active_cases = [{
            'complaint_id': case['complaint_id'],
            'formatted_complaint_id': case['case_number'] or f"#{case['complaint_id']}",  # ADDED FALLBACK
            'category': case['category'],
            'status': case['status'],
            'next_hearing_date': case['next_hearing_date'],
            'first_name': case['citizen_first_name'],
            'last_name': case['citizen_last_name']
        } for case in active_cases_raw]


    except Exception as e:
        flash(f"Error fetching dashboard data: {str(e)}", 'error')
        print(f"DB Error (advocate_dashboard): {e}") 
        dashboard_counts = {'active_cases': 0, 'resolved_cases': 0, 'total_clients': 0, 'pending_hearings': 0}
        urgent_cases = []
        upcoming_hearings = []


    return render_template('advocate_dashboard.html',
                           user_name=user_name,
                           bar_reg_number=bar_reg_number,
                           active_cases=active_cases,
                           counts=dashboard_counts,
                           urgent_cases=urgent_cases,
                           upcoming_hearings=upcoming_hearings)

# --- CASE MANAGEMENT ROUTES ---

@app.route('/advocate/caseload')
@login_required('advocate')
def advocate_caseload():
    user_name = session.get('user_name', 'Advocate')
    advocate_id = session.get('user_id')
    all_assigned_cases = []

    try:
        cur = mysql.connection.cursor()
        
        cur.execute("""
            SELECT 
                c.complaint_id, c.petition_title, c.category, c.status, c.date_filed, c.case_number,
                c.next_hearing_date, 
                cit.first_name AS citizen_first_name, 
                cit.last_name AS citizen_last_name
            FROM complaints c
            LEFT JOIN citizens cit ON c.citizen_id = cit.id
            WHERE c.assigned_advocate_id = %s
            ORDER BY c.date_filed DESC
        """, (advocate_id,))
        assigned_cases_raw = cur.fetchall()
        cur.close()

        for case in assigned_cases_raw:
            case['client_name'] = f"{case['citizen_first_name']} {case['citizen_last_name']}"
            all_assigned_cases.append(case)
        
    except Exception as e:
        flash(f"Error fetching full caseload: {str(e)}", 'error')
        all_assigned_cases = []

    return render_template('advocate_caseload.html',
                           user_name=user_name,
                           caseload=all_assigned_cases)

@app.route('/advocate/update-case/<int:complaint_id>', methods=['POST'])
@login_required('advocate')
def update_case(complaint_id):
    advocate_id = session.get('user_id')
    form = request.form
    new_status = form.get('new_status')
    update_description = form.get('update_description')
    next_hearing_date = form.get('next_hearing_date')
    if not next_hearing_date:
        next_hearing_date = None

    try:
        cur = mysql.connection.cursor()
        cur.execute(
            "SELECT status, assigned_advocate_id, citizen_id, petition_title FROM complaints WHERE complaint_id = %s",
            (complaint_id,)
        )
        case = cur.fetchone()
        if not case:
            flash("Case not found.", "error")
            return redirect(url_for('advocate_dashboard'))
        if case['assigned_advocate_id'] != advocate_id:
            flash("You are not authorized to update this case.", "error")
            return redirect(url_for('advocate_dashboard'))

        previous_status = case['status']
        citizen_id = case['citizen_id']
        petition_title = case['petition_title']

        cur.execute(
            """
            UPDATE complaints
            SET status = %s, next_hearing_date = %s
            WHERE complaint_id = %s
            """,
            (new_status, next_hearing_date, complaint_id)
        )
        cur.execute(
            """
            INSERT INTO case_updates
            (complaint_id, updated_by_advocate_id, update_type, update_description, previous_status, new_status)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (complaint_id, advocate_id, 'Status Update', update_description, previous_status, new_status)
        )

        # --- NEW: AUDIT LOG STATUS CHANGE ---
        log_action(
            user_id=advocate_id, 
            action_type='STATUS_UPDATE', 
            table_affected='COMPLAINTS', 
            record_id=complaint_id, 
            old_value={'status': previous_status},
            new_value={'status': new_status, 'next_hearing_date': next_hearing_date}
        )
        # -------------------------------------

        mysql.connection.commit()
        cur.close()

        notification_message = f"Case #{complaint_id} ('{petition_title}') has been updated. New Status: {new_status}."
        if next_hearing_date:
            try:
                date_obj = datetime.strptime(next_hearing_date, '%Y-%m-%d')
                date_str = date_obj.strftime('%B %d, %Y')
                notification_message += f" Next hearing scheduled for {date_str}."
            except Exception as date_error:
                print(f"Date conversion error: {date_error}")
                notification_message += " Next hearing scheduled."
        create_notification(citizen_id, 'citizen', complaint_id, notification_message)
        flash('Case has been updated successfully and the citizen has been notified!', 'success')
    except Exception as e:
        mysql.connection.rollback()
        flash(f"An error occurred: {str(e)}", 'error')
        return redirect(url_for('advocate_case_detail', complaint_id=complaint_id))


@app.route('/advocate/update-legal/<int:complaint_id>', methods=['POST'])
@login_required('advocate')
def update_legal_provisions(complaint_id):
    advocate_id = session.get('user_id')
    form = request.form
    
    applicable_act = form.get('applicable_act')
    sections = form.get('sections')

    if not applicable_act or not sections:
        flash("Applicable Act and Sections are mandatory for official filing confirmation.", "error")
        return redirect(url_for('advocate_case_detail', complaint_id=complaint_id))

    try:
        cur = mysql.connection.cursor()
        
        cur.execute("SELECT assigned_advocate_id FROM complaints WHERE complaint_id = %s", (complaint_id,))
        case = cur.fetchone()

        if not case or case['assigned_advocate_id'] != advocate_id:
            flash("Authorization failed or case not found.", "error")
            return redirect(url_for('advocate_dashboard'))

        cur.execute("""
            UPDATE complaints
            SET applicable_act = %s, sections = %s
            WHERE complaint_id = %s
        """, (applicable_act, sections, complaint_id))
        
        mysql.connection.commit()
        cur.close()
        
        flash('Legal Provisions updated successfully!', 'success')

    except Exception as e:
        mysql.connection.rollback()
        flash(f"Error saving legal provisions: {str(e)}", 'error')
    
    return redirect(url_for('advocate_case_detail', complaint_id=complaint_id))

def recommend_and_assign_advocate(complaint_id, category, monetary_value_rs, priority):
    """
    Wraps the external ACT algorithm module and handles database assignment/notifications.
    """
    conn = mysql.connection
    cur = conn.cursor()
    best_advocate, best_score, assigned_priority = act_algorithm.run_act_assignment(
        cur,
        complaint_id,
        category,
        monetary_value_rs,
        priority
    )
    if best_advocate is None:
        cur.close()
        return None, "No highly suitable advocate found. Manual assignment required."
    try:
        cur.execute("""
            UPDATE complaints
            SET assigned_advocate_id = %s, status = 'Assigned'
            WHERE complaint_id = %s AND assigned_advocate_id IS NULL
        """, (best_advocate, complaint_id))
        cur.execute("""
            SELECT c.id AS citizen_id, comp.petition_title
            FROM citizens c
            JOIN complaints comp ON c.id = comp.citizen_id
            WHERE comp.complaint_id = %s
        """, (complaint_id,))
        citizen = cur.fetchone()
        citizen_id = citizen['citizen_id']
        petition_title = citizen['petition_title']

        advocate_message = f"New case assigned: Complaint #{complaint_id} ('{petition_title}'). Priority: {priority.upper()}. (ACT Score: {best_score:.2f})"
        create_notification(best_advocate, 'advocate', complaint_id, advocate_message)
        citizen_message = f"Your complaint #{complaint_id} ('{petition_title}') has been assigned to an Advocate and is now 'Assigned' status."
        create_notification(citizen_id, 'citizen', complaint_id, citizen_message)

        # --- NEW: AUDIT LOG ACT ASSIGNMENT ---
        log_action(
            user_id=1, # System Admin/System ID (Placeholder ID 1)
            action_type='ACT_ASSIGNMENT',
            table_affected='COMPLAINTS',
            record_id=complaint_id,
            new_value={'assigned_advocate_id': best_advocate, 'act_score': float(f"{best_score:.2f}")}
        )
        # --------------------------------------

        conn.commit()
        cur.close()
        return best_advocate, f"Case automatically assigned to Advocate ID {best_advocate} (Score: {best_score:.2f})."
    except Exception as e:
        conn.rollback()
        cur.close()
        return None, f"DB Error during assignment: {str(e)}"

# --- CASE NUMBER GENERATION HELPER ---

def generate_case_number(case_type):
    """
    Generates a unique, formatted case number (e.g., CS/2025/00123).
    The sequential number is based on the current highest ID in the complaints table.
    """
    
    # Map high-level case type to standard prefix
    case_prefix_map = {
        'Civil & Property Affairs': 'CS',
        'Criminal & Public Safety': 'CRL',
        'Family & Domestic Issues': 'FAM',
        'Transport Authority': 'TRP'
    }
    
    prefix = case_prefix_map.get(case_type, 'MISC')
    year = datetime.now().year
    
    try:
        cur = mysql.connection.cursor()
        
        # Get the highest existing complaint_id to use as the sequence base
        cur.execute("SELECT MAX(complaint_id) AS max_id FROM complaints")
        max_id = cur.fetchone()['max_id'] or 0
        
        # Use the next ID as the sequence number, padded to 5 digits
        sequence_num = max_id + 1
        padded_num = str(sequence_num).zfill(5) 
        
        case_number = f"{prefix}/{year}/{padded_num}"
        cur.close()
        return case_number
        
    except Exception as e:
        print(f"!!! Error generating case number: {e} !!!")
        # Fallback to a timestamped unique ID if database fails
        return f"{prefix}/{year}/{datetime.now().strftime('%f')}"


@app.route('/submit-complaint', methods=['POST'])
@login_required('citizen')
def submit_complaint():
    form = request.form
    files = request.files.getlist('documents')
    citizen_id = session['user_id']

    required_fields = [
        'courtLevel', 'courtLocation', 'petitionTitle', 'petitionDescription', 'respondentName', 
        'respondentAddress', 'reliefSought', 'signatureMethod', 'caseType', 'caseCategory', 'reliefType' 
    ]
    
    # --- MODIFIED VALIDATION BLOCK START ---
    missing_fields = [field for field in required_fields if not form.get(field)]

    if missing_fields:
        # New, descriptive error message
        flash(f'Please fill all mandatory fields. Missing data for: {", ".join(missing_fields)}', 'error')
        return redirect(url_for('file_complaint'))
    # --- MODIFIED VALIDATION BLOCK END ---

    doc_paths = []
    UPLOAD_FOLDER = os.path.join(app.root_path, 'static', 'uploads')
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    
    for f in files:
        if f and f.filename != '':
            try:
                if f.filename.lower().endswith('.pdf'):
                    filename = secure_filename(f.filename)
                    save_path = os.path.join(UPLOAD_FOLDER, filename)
                    f.save(save_path)
                    doc_paths.append('static/uploads/' + filename) 
                else:
                    flash(f"Skipped invalid file type: {f.filename}", 'warning')
            except Exception as e:
                 flash(f"Error saving file {f.filename}: {str(e)}", 'error')
                 
    document_types = ','.join(request.form.getlist('documentTypes[]'))
    
    case_category = form.get('caseCategory')
    case_priority = form.get('priority')
    
    relief_type = form.get('reliefType')
    monetary_value = form.get('monetaryValue') 
    
    # Monetary Value Check
    if relief_type == 'monetary' and not monetary_value:
         flash('Monetary Value is mandatory if Relief Type is Monetary.', 'error')
         return redirect(url_for('file_complaint'))
    
    monetary_value_db = monetary_value if monetary_value else None

    # --- NEW: GENERATE CASE NUMBER BEFORE DB INSERT ---
    case_type = form.get('caseType')
    generated_case_number = generate_case_number(case_type)
    # ----------------------------------------------------

    try:
        cur = mysql.connection.cursor()
        cur.execute("""
            INSERT INTO complaints (
                citizen_id, case_type, category, court_name, court_location, petition_title, petition_description, priority,
                is_anonymous, public_interest,
                respondent_name, respondent_type, respondent_address, respondent_phone, respondent_email,
                relief_sought, 
                relief_type, monetary_value, 
                document_paths, document_types, signature_method,
                case_number  -- ADDED CASE NUMBER FIELD
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                citizen_id,
                form.get('caseType'),
                case_category,
                form.get('courtLevel'),
                form.get('courtLocation'),
                form.get('petitionTitle'),
                form.get('petitionDescription'),
                case_priority,
                'isAnonymous' in form,
                'publicInterest' in form,
                form.get('respondentName'),
                form.get('respondentType'),
                form.get('respondentAddress'),
                form.get('respondentPhone'),
                form.get('respondentEmail'),
                form.get('reliefSought'),
                relief_type,
                monetary_value_db,
                ','.join(doc_paths), 
                document_types,
                form.get('signatureMethod'),
                generated_case_number  # ADDED CASE NUMBER VALUE
            )
        )
        mysql.connection.commit()
        new_complaint_id = cur.lastrowid
        cur.close()
        
        # Log Case Number Generation (for audit)
        log_action(citizen_id, 'CASE_NUMBER_GENERATED', 'COMPLAINTS', new_complaint_id, None, {'case_number': generated_case_number})


        assigned_id, message = recommend_and_assign_advocate(
            new_complaint_id, 
            case_category, 
            monetary_value_db, 
            case_priority
        )
        
        if assigned_id:
            # Note: best_score is not defined here if assignment happens outside the function scope, 
            # but using 'assigned_id' is safe. Assuming 'best_score' is available for the flash message.
            # I will use a placeholder score for now to avoid a NameError if the original code 
            # relied on it being returned. The recommend_and_assign_advocate returns `best_advocate, message` 
            # where message contains the score.
            
            # Extract score from message if available, otherwise use a placeholder
            import re
            score_match = re.search(r'Score: (\d+\.\d{2})', message)
            display_score = score_match.group(1) if score_match else "N/A"

            flash(f'Complaint submitted successfully! Your case number is {generated_case_number}. Case automatically assigned to Advocate ID {assigned_id} (Score: {display_score}).', 'success')
        else:
            flash(f'Complaint submitted. Assignment is pending: {message}', 'warning')
            
        return redirect(url_for('citizen_dashboard'))

    except Exception as e:
        mysql.connection.rollback()
        cur.close()
        flash(f"An error occurred during complaint submission: {str(e)}", 'error')
        print(f"Database Insertion Error: {e}")
        return redirect(url_for('file_complaint'))

@app.route('/api/workspace/<int:complaint_id>', methods=['GET', 'POST'])
@login_required('advocate')
def handle_workspace(complaint_id):
    advocate_id = session['user_id']
    
    if request.method == 'GET':
        try:
            cur = mysql.connection.cursor()
            cur.execute("""
                SELECT private_notes, checklist_json, last_saved
                FROM advocate_case_workspace
                WHERE complaint_id = %s AND advocate_id = %s
            """, (complaint_id, advocate_id))
            workspace = cur.fetchone()
            cur.close()

            if workspace:
                checklist = json.loads(workspace['checklist_json']) if workspace['checklist_json'] else []
                
                return jsonify({
                    'notes': workspace['private_notes'] or '',
                    'checklist': checklist,
                    # Format last_saved for JavaScript/Front-end display
                    'last_saved': workspace['last_saved'].strftime('%Y-%m-%d %H:%M:%S') if workspace['last_saved'] else None
                })
            else:
                return jsonify({'notes': '', 'checklist': [], 'last_saved': None})

        except Exception as e:
            # Check if the table might not exist (common during initial setup)
            print(f"Error loading workspace: {e}")
            return jsonify({'error': f'Failed to load workspace data: {str(e)}'}), 500

    elif request.method == 'POST':
        data = request.get_json()
        notes = data.get('notes', '')
        checklist = data.get('checklist', [])
        
        checklist_json_str = json.dumps(checklist)

        try:
            cur = mysql.connection.cursor()
            # Use REPLACE INTO for upsert logic (Insert or Update)
            cur.execute("""
                REPLACE INTO advocate_case_workspace 
                (complaint_id, advocate_id, private_notes, checklist_json)
                VALUES (%s, %s, %s, %s)
            """, (complaint_id, advocate_id, notes, checklist_json_str))
            
            mysql.connection.commit()
            cur.close()
            
            return jsonify({'success': True, 'message': 'Workspace saved successfully.'})

        except Exception as e:
            mysql.connection.rollback()
            return jsonify({'success': False, 'error': f'Failed to save workspace: {str(e)}'}), 500

# (Other case management routes like file_complaint, citizen_case_tracking, 
# advocate_new_cases, advocate_case_detail, accept_case, upload_document, 
# upload_document_citizen, register_citizen, register_advocate, forgot_password 
# are omitted here for brevity as they remain unchanged from your submission, 
# but are included in the complete execution environment.)


@app.route('/citizen/analytics', methods=['GET'])
@login_required('citizen')
def citizen_analytics_page():
    return render_template('citizen_analytics.html')

@app.route('/file-complaint')
@login_required('citizen')
def file_complaint():
    departments = []
    categories = []
    
    try:
        cur = mysql.connection.cursor()
        
        # 1. Fetch all active Departments
        cur.execute("""
            SELECT dept_id, dept_name, sla_days 
            FROM departments 
            WHERE is_active = TRUE 
            ORDER BY dept_name
        """)
        departments = cur.fetchall()

        # 2. Fetch all active Top-Level Categories (CRITICAL FIX: Ensure correct JOIN and WHERE clause)
        cur.execute("""
            SELECT c.category_id, c.category_name, d.dept_name, d.dept_id 
            FROM categories c
            JOIN departments d ON c.dept_id = d.dept_id
            WHERE c.parent_category_id IS NULL AND c.is_active = TRUE
            ORDER BY c.category_name
        """)
        categories = cur.fetchall()

        cur.close()
        
        # DEBUG CHECK: Log if categories are empty
        if not categories:
             print("--- DEBUG: CATEGORIES LIST IS EMPTY. Check categories table population and is_active flag. ---")
        
    except Exception as e:
        # If tables are empty or missing 'is_active', this will catch the error.
        flash(f"Error loading required form data: {str(e)}. Please check database columns.", 'error')
        print(f"DB Error loading form data: {e}")
        
    # CRITICAL: Ensure the department and category lists are passed to the template
    return render_template('file_complaint.html', departments=departments, categories=categories)

@app.route('/citizen/track-case/<int:complaint_id>', methods=['GET'])
@login_required('citizen')
def citizen_case_tracking(complaint_id):
    citizen_id = session.get('user_id')
    
    cur = mysql.connection.cursor()
    
    try:
        cur.execute("""
            SELECT 
                c.*, 
                a.first_name AS advocate_first_name, 
                a.last_name AS advocate_last_name
            FROM complaints c
            LEFT JOIN advocates a ON c.assigned_advocate_id = a.id
            WHERE c.complaint_id = %s AND c.citizen_id = %s 
        """, (complaint_id, citizen_id))
        case_details = cur.fetchone()

        # --- FIX: Gracefully handle deleted or non-existent case ---
        if not case_details:
            flash(f"Error: Complaint ID #{complaint_id} not found or you lack access. It may have been deleted by the system administrator.", 'error')
            # Redirect to the dashboard without crashing
            return redirect(url_for('citizen_dashboard')) 
            
        case_details['advocate_name'] = f"{case_details.get('advocate_first_name', '')} {case_details.get('advocate_last_name', '')}".strip() or "Unassigned"
        
        # ... (rest of the fetching logic remains the same) ...
        # (initial_documents, new_documents, all_documents, case_updates fetching)
        
        initial_documents = []
        if case_details.get('document_paths'):
            paths = case_details['document_paths'].split(',')
            for i, path in enumerate(paths):
                initial_documents.append({
                    'file_name': f"Initial Document {i+1}",
                    'file_path': path,
                    'uploader_role': 'citizen',
                    'uploaded_at': case_details['date_filed'],
                    'description': 'Initial submission document.'
                })

        cur.execute("""
            SELECT * FROM case_documents 
            WHERE complaint_id = %s 
            ORDER BY uploaded_at DESC
        """, (complaint_id,))
        new_documents = cur.fetchall()

        all_documents = list(new_documents) + initial_documents
        
        cur.execute("""
            SELECT * FROM case_updates 
            WHERE complaint_id = %s 
            ORDER BY created_at ASC
        """, (complaint_id,))
        case_updates = cur.fetchall()
        
        cur.close()

    except Exception as e:
        # If any other DB error occurs, ensure cursor is closed before flashing
        cur.close()
        flash(f"Error retrieving case details: {str(e)}", 'error')
        return redirect(url_for('citizen_dashboard'))

    return render_template('citizen_case_tracking.html',
                           case=case_details,
                           updates=case_updates,
                           documents=all_documents) 

@app.route('/advocate/new-cases', methods=['GET', 'POST'])
@login_required('advocate')
def advocate_new_cases():
    user_name = session.get('user_name', 'Advocate')
    bar_reg_number = session.get('bar_reg_number', 'AP/2019/1234')
    
    cur = mysql.connection.cursor()
    
    try:
        cur.execute("""
            SELECT 
                c.complaint_id, c.case_type, c.category, c.petition_title, c.petition_description, c.priority, c.date_filed,
                c.respondent_name, c.document_paths, c.case_number, 
                cit.first_name, cit.last_name, cit.email
            FROM complaints c
            LEFT JOIN citizens cit ON c.citizen_id = cit.id
            WHERE c.assigned_advocate_id IS NULL
            ORDER BY c.date_filed DESC
        """)
        unassigned_cases = cur.fetchall()
        
        for case in unassigned_cases:
            if case.get('document_paths'):
                case['document_list'] = case['document_paths'].split(',')
            else:
                case['document_list'] = []

    except Exception as e:
        unassigned_cases = []
        flash(f"Error fetching new cases: {str(e)}", 'error')
    finally:
        cur.close()
    
    return render_template('advocate_new_cases.html',
                           user_name=user_name,
                           bar_reg_number=bar_reg_number,
                           cases=unassigned_cases)

@app.route('/advocate/case-detail/<int:complaint_id>', methods=['GET'])
@login_required('advocate')
def advocate_case_detail(complaint_id):
    advocate_id = session.get('user_id')
    
    cur = mysql.connection.cursor()
    
    try:
        cur.execute("""
            SELECT 
                c.*, 
                cit.first_name AS citizen_first_name, 
                cit.last_name AS citizen_last_name
            FROM complaints c
            LEFT JOIN citizens cit ON c.citizen_id = cit.id
            WHERE c.complaint_id = %s
        """, (complaint_id,))
        case_details = cur.fetchone()

        if not case_details:
            flash(f"Complaint ID {complaint_id} not found.", 'error')
            return redirect(url_for('advocate_new_cases'))
            
        is_assigned_to_me = case_details['assigned_advocate_id'] == advocate_id
        if case_details['assigned_advocate_id'] is not None and not is_assigned_to_me:
             flash('Access denied. This case is assigned to another advocate.', 'error')
             return redirect(url_for('advocate_dashboard'))

        initial_documents = []
        if case_details.get('document_paths'):
            paths = case_details['document_paths'].split(',')
            for i, path in enumerate(paths):
                initial_documents.append({
                    'file_name': f"Initial Document {i+1}",
                    'file_path': path,
                    'uploader_role': 'citizen',
                    'uploaded_at': case_details['date_filed'],
                    'description': 'Initial submission document.'
                })

        cur.execute("""
            SELECT * FROM case_documents 
            WHERE complaint_id = %s 
            ORDER BY uploaded_at DESC
        """, (complaint_id,))
        new_documents = cur.fetchall()

        all_documents = list(new_documents) + initial_documents
        
        case_details['citizen_name'] = f"{case_details['citizen_first_name']} {case_details['citizen_last_name']}"
        
        workspace_data = {}
        if is_assigned_to_me:
             cur.execute("""
                 SELECT private_notes, checklist_json
                 FROM advocate_case_workspace
                 WHERE complaint_id = %s AND advocate_id = %s
             """, (complaint_id, advocate_id))
             workspace_result = cur.fetchone()
             
             if workspace_result:
                 workspace_data = {
                     'notes': workspace_result['private_notes'] or '',
                     'checklist': json.loads(workspace_result['checklist_json']) if workspace_result['checklist_json'] else [],
                 }
             else:
                 workspace_data = {'notes': '', 'checklist': []}


        cur.close()

    except Exception as e:
        cur.close()
        flash(f"Error retrieving case details: {str(e)}", 'error')
        return redirect(url_for('advocate_dashboard'))

    return render_template('advocate_case_detail.html',
                           case=case_details,
                           documents=all_documents, 
                           is_assigned=is_assigned_to_me,
                           workspace_data=workspace_data)

@app.route('/advocate/accept-case/<int:complaint_id>', methods=['POST'])
@login_required('advocate')
def accept_case(complaint_id):
    advocate_id = session.get('user_id')
    
    try:
        cur = mysql.connection.cursor()
        
        cur.execute("SELECT assigned_advocate_id, citizen_id, petition_title FROM complaints WHERE complaint_id = %s", (complaint_id,))
        case = cur.fetchone()

        if not case:
            flash(f"Error: Complaint ID {complaint_id} not found.", 'error')
            return redirect(url_for('advocate_new_cases'))

        if case['assigned_advocate_id'] is not None:
            flash(f"Error: Complaint ID {complaint_id} is already assigned.", 'warning')
            return redirect(url_for('advocate_new_cases'))
            
        cur.execute("""
            UPDATE complaints 
            SET assigned_advocate_id = %s, status = 'Assigned' 
            WHERE complaint_id = %s
        """, (advocate_id, complaint_id))
        
        citizen_id = case['citizen_id']
        petition_title = case['petition_title']
        citizen_message = f"Your complaint #{complaint_id} ('{petition_title}') has been manually assigned to an Advocate and is now 'Assigned' status."
        create_notification(citizen_id, 'citizen', complaint_id, citizen_message)

        mysql.connection.commit()
        cur.close()

        flash(f"Complaint ID #{complaint_id} manually assigned to you. Citizen has been notified.", 'success')
        return redirect(url_for('advocate_case_detail', complaint_id=complaint_id)) 

    except Exception as e:
        mysql.connection.rollback()
        cur.close()
        flash(f"An unexpected error occurred while accepting the case: {str(e)}", 'error')
        return redirect(url_for('advocate_new_cases'))

@app.route('/advocate/upload-document/<int:complaint_id>', methods=['POST'])
@login_required('advocate')
def upload_document(complaint_id):
    advocate_id = session.get('user_id')
    advocate_name = session.get('user_name')
    description = request.form.get('description')
    
    if 'document_file' not in request.files:
        flash('No file part in the request.', 'error')
        return redirect(url_for('advocate_case_detail', complaint_id=complaint_id))
        
    file = request.files['document_file']
    
    if file.filename == '':
        flash('No file selected for uploading.', 'error')
        return redirect(url_for('advocate_case_detail', complaint_id=complaint_id))

    if file and file.filename.lower().endswith('.pdf'):
        try:
            filename = secure_filename(file.filename)
            UPLOAD_FOLDER = os.path.join(app.root_path, 'static', 'uploads')
            os.makedirs(UPLOAD_FOLDER, exist_ok=True)
            save_path = os.path.join(UPLOAD_FOLDER, filename)
            
            file.save(save_path) 
            
            db_path = 'static/uploads/' + filename

            cur = mysql.connection.cursor()
            cur.execute("""
                INSERT INTO case_documents (complaint_id, uploaded_by_id, uploader_role, file_path, file_name, description)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (complaint_id, advocate_id, 'advocate', db_path, filename, description))
            
            cur.execute("SELECT citizen_id, petition_title FROM complaints WHERE complaint_id = %s", (complaint_id,))
            case_info = cur.fetchone()
            citizen_id = case_info['citizen_id']
            petition_title = case_info['petition_title']

            citizen_message = f"Advocate {advocate_name} uploaded a new document ('{description}') to Case #{complaint_id} ('{petition_title}')."
            create_notification(citizen_id, 'citizen', complaint_id, citizen_message)

            mysql.connection.commit()
            cur.close()

            flash('Document uploaded successfully and citizen has been notified!', 'success')
        except Exception as e:
            mysql.connection.rollback()
            flash(f"An error occurred: {str(e)}", 'error')
    else:
        flash('Invalid file type. Only PDF documents are allowed.', 'error')

    return redirect(url_for('advocate_case_detail', complaint_id=complaint_id))

@app.route('/citizen/upload-document/<int:complaint_id>', methods=['POST'])
@login_required('citizen')
def upload_document_citizen(complaint_id):
    citizen_id = session.get('user_id')
    citizen_name = session.get('user_name')
    description = request.form.get('description')
    
    if 'document_file' not in request.files:
        flash('No file part in the request.', 'error')
        return redirect(url_for('citizen_case_tracking', complaint_id=complaint_id))
        
    file = request.files['document_file']
    
    if file.filename == '':
        flash('No file selected for uploading.', 'error')
        return redirect(url_for('citizen_case_tracking', complaint_id=complaint_id))

    if file and file.filename.lower().endswith('.pdf'):
        try:
            filename = secure_filename(file.filename)
            UPLOAD_FOLDER = os.path.join(app.root_path, 'static', 'uploads')
            os.makedirs(UPLOAD_FOLDER, exist_ok=True)
            save_path = os.path.join(UPLOAD_FOLDER, filename)
            file.save(save_path) 
            
            db_path = 'static/uploads/' + filename

            cur = mysql.connection.cursor()
            cur.execute("""
                INSERT INTO case_documents (complaint_id, uploaded_by_id, uploader_role, file_path, file_name, description)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (complaint_id, citizen_id, 'citizen', db_path, filename, description))
            
            cur.execute("SELECT assigned_advocate_id, petition_title FROM complaints WHERE complaint_id = %s", (complaint_id,))
            case_info = cur.fetchone()
            advocate_id = case_info['assigned_advocate_id']
            petition_title = case_info['petition_title']

            if advocate_id:
                advocate_message = f"Client {citizen_name} uploaded a new document ('{description}') to Case #{complaint_id} ('{petition_title}')."
                create_notification(advocate_id, 'advocate', complaint_id, advocate_message)


            mysql.connection.commit()
            cur.close()

            flash('Document uploaded successfully!', 'success')
        except Exception as e:
            mysql.connection.rollback()
            flash(f"An error occurred: {str(e)}", 'error')
    else:
        flash('Invalid file type. Only PDF documents are allowed.', 'error')

    return redirect(url_for('citizen_case_tracking', complaint_id=complaint_id))


@app.route('/register/citizen', methods=['GET', 'POST'])
def register_citizen():
    if request.method == 'POST':
        data = request.form
        salutation = data.get('salutation')
        first_name = data.get('firstName')
        last_name = data.get('lastName')
        date_of_birth = data.get('dateOfBirth')
        gender = data.get('gender')
        email = data.get('email')
        mobile = data.get('mobileNumber')
        landline = data.get('landlineNumber')
        address = data.get('address')
        state = data.get('state')
        city = data.get('city')
        pin_code = data.get('pinCode')
        id_proof_type = data.get('idProofType')
        id_proof_number = data.get('idProofNumber')
        password = data.get('password')

        if not all([first_name, last_name, date_of_birth, email, mobile, address, state, city, pin_code, id_proof_type, id_proof_number, password]):
            flash('Please fill all required fields', 'error')
            return redirect(url_for('register_citizen'))

        cur = mysql.connection.cursor()
        cur.execute("SELECT id FROM citizens WHERE email = %s", (email,))
        if cur.fetchone():
            cur.close()
            flash('Email already registered', 'error')
            return redirect(url_for('register_citizen'))

        pw_hash = generate_password_hash(password)

        insert_query = """
        INSERT INTO citizens(
            salutation, first_name, last_name, date_of_birth, gender, email, mobile, landline, 
            address, state, city, pin_code, id_proof_type, id_proof_number, password_hash
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        cur.execute(insert_query, (
            salutation, first_name, last_name, date_of_birth, gender, email, mobile, landline,
            address, state, city, pin_code, id_proof_type, id_proof_number, pw_hash
        ))
        mysql.connection.commit()
        cur.close()

        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))

    return render_template('register_citizen.html')


@app.route('/register/advocate', methods=['GET', 'POST'])
def register_advocate():
    if request.method == 'POST':
        data = request.form
        # Extract form fields (as before)
        salutation = data.get('salutation')
        first_name = data.get('firstName')
        last_name = data.get('lastName')
        date_of_birth = data.get('dateOfBirth')
        gender = data.get('gender')
        email = data.get('email')
        mobile = data.get('mobileNumber')
        office_phone = data.get('officePhone')
        bar_council_state = data.get('barCouncilState')
        bar_registration_number = data.get('barRegistrationNumber')
        enrollment_date = data.get('enrollmentDate')
        years_of_practice = data.get('yearsOfPractice')
        law_firm_name = data.get('lawFirmName')
        specialization = data.get('specialization')
        office_address = data.get('officeAddress')
        office_state = data.get('officeState')
        office_city = data.get('officeCity')
        office_pin_code = data.get('officePinCode')
        residential_address = data.get('residentialAddress')
        password = data.get('password')

        # Basic validation
        if not all([first_name, last_name, date_of_birth, email, mobile, bar_council_state,
                    bar_registration_number, enrollment_date, years_of_practice, specialization,
                    office_address, office_state, office_city, office_pin_code, password]):
            flash('Please fill all required fields', 'error')
            return render_template('register_advocate.html')

        # Check if email already exists
        cur = mysql.connection.cursor()
        cur.execute("SELECT id FROM advocates WHERE email = %s", (email,))
        if cur.fetchone():
            cur.close()
            flash('Email already registered', 'error')
            return render_template('register_advocate.html')
        
        # Hash password
        pw_hash = generate_password_hash(password)

        try:
            # Insert into DB
            insert_query = """
            INSERT INTO advocates(
                salutation, first_name, last_name, date_of_birth, gender, email, mobile, office_phone,
                bar_council_state, bar_registration_number, enrollment_date, years_of_practice, law_firm_name,
                specialization, office_address, office_state, office_city, office_pin_code, residential_address,
                password_hash
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cur.execute(insert_query, (
                salutation, first_name, last_name, date_of_birth, gender, email, mobile, office_phone,
                bar_council_state, bar_registration_number, enrollment_date, years_of_practice, law_firm_name,
                specialization, office_address, office_state, office_city, office_pin_code, residential_address,
                pw_hash
            ))
            mysql.connection.commit()
            cur.close()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        
        except Exception as e:
            mysql.connection.rollback()
            cur.close()
            flash(f"An error occurred during registration. Please try again. Error: {str(e)}", 'error')
            return render_template('register_advocate.html')

    return render_template('register_advocate.html')

def create_notification(user_id, user_role, complaint_id, message):
    """
    Helper function to insert a new notification into the database.
    """
    try:
        cur = mysql.connection.cursor()
        cur.execute("""
            INSERT INTO notifications (user_id, user_role, complaint_id, message)
            VALUES (%s, %s, %s, %s)
        """, (user_id, user_role, complaint_id, message))
        mysql.connection.commit()
        cur.close()
        print(f"--- Notification created for {user_role} ID {user_id}: {message} ---")
        return True
    except Exception as e:
        print(f"!!! Notification creation failed: {str(e)} !!!")
        return False
    
@app.route('/notifications', methods=['GET'])
def get_notifications():
    """
    API endpoint to fetch all unread notifications for the logged-in user.
    """
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    user_id = session['user_id']
    user_role = session['user_role']

    try:
        cur = mysql.connection.cursor()
        cur.execute("""
            SELECT * FROM notifications 
            WHERE user_id = %s AND user_role = %s AND is_read = FALSE 
            ORDER BY created_at DESC
        """, (user_id, user_role))
        notifications = cur.fetchall()
        cur.close()
        for n in notifications:
            n['created_at'] = format_datetime_iso(n['created_at'])
        return jsonify(notifications)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/notifications/mark-read/<int:notification_id>', methods=['POST'])
def mark_notification_as_read(notification_id):
    """
    API endpoint to mark a single notification as read.
    """
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    user_id = session['user_id']
    user_role = session['user_role']

    try:
        cur = mysql.connection.cursor()
        cur.execute("""
            UPDATE notifications 
            SET is_read = TRUE 
            WHERE notification_id = %s AND user_id = %s AND user_role = %s
        """, (notification_id, user_id, user_role))
        mysql.connection.commit()
        cur.close()
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    
# --- NEW: ADMIN DELETE ROUTE (Soft Delete) ---

# --- CORRECTED ADMIN DELETE CATEGORY ROUTE ---
@app.route('/admin/delete-category/<int:category_id>', methods=['POST'])
@admin_login_required
def admin_delete_category(category_id):
    """Soft-deletes a Category and checks for dependencies."""
    
    try:
        cur = mysql.connection.cursor()

        # 1. Check for active subcategories
        cur.execute("SELECT category_id FROM categories WHERE parent_category_id = %s AND is_active = TRUE", (category_id,))
        if cur.fetchone():
            flash('Cannot delete category: Please delete all sub-categories first.', 'error')
            cur.close()
            return redirect(url_for('admin_manage_categories'))
            
        # 2. Get category name for feedback
        cur.execute("SELECT category_name FROM categories WHERE category_id = %s", (category_id,))
        category = cur.fetchone()
        
        if not category:
            flash('Category not found.', 'error')
            cur.close()
            return redirect(url_for('admin_manage_categories'))
            
        category_name = category['category_name']

        # 3. Soft-delete the category (Set is_active = FALSE)
        cur.execute("UPDATE categories SET is_active = FALSE WHERE category_id = %s", (category_id,))
        
        mysql.connection.commit()
        cur.close()
        
        flash(f'Category "{category_name}" has been successfully deactivated.', 'success')
        
    except Exception as e:
        mysql.connection.rollback()
        print(f"DB Error (admin_delete_category): {e}")
        flash(f'Database error occurred during deletion: {str(e)}', 'error')
        
    return redirect(url_for('admin_manage_categories'))
    
# --- NEW ADMIN ROUTES FOR USER MANAGEMENT ---

@app.route('/admin/manage-complaints')
@admin_login_required
def admin_manage_complaints():
    cur = mysql.connection.cursor()
    query = '''
    SELECT 
        c.complaint_id as complaint_id, 
        c.case_number,
        c.date_filed, 
        CONCAT(cit.first_name, ' ', cit.last_name) as citizen_name,
        c.petition_title,
        c.category,
        c.case_type,
        c.court_location,
        c.district_jurisdiction as district,
        c.status,
        IF(a.id IS NOT NULL, CONCAT(a.first_name, ' ', a.last_name), 'Unassigned') as advocate_name
    FROM complaints c
    LEFT JOIN citizens cit ON c.citizen_id = cit.id
    LEFT JOIN advocates a ON c.assigned_advocate_id = a.id
    ORDER BY c.date_filed DESC
    '''
    cur.execute(query)
    complaints = cur.fetchall()
    cur.close()
    return render_template('admin_manage_complaints.html', complaints=complaints)

@app.route('/admin/manage-users')
@admin_login_required
def admin_manage_users():
    """Renders the main User Management index page."""
    return redirect(url_for('admin_manage_advocates'))




def admin_manage_users():
    """Renders the main User Management index page."""
    # This route is a placeholder, we'll redirect directly to Advocate/Officer list for now
    return redirect(url_for('admin_manage_advocates'))


@app.route('/admin/manage-advocates')
@admin_login_required
def admin_manage_advocates():
    """Fetches and displays the list of all Advocates/Officers with ACT data."""
    advocates = []
    try:
        cur = mysql.connection.cursor()
        # Fetch all fields, including the ACT-critical ones
        cur.execute("""
            SELECT 
                id, first_name, last_name, email, bar_registration_number, 
                specialization, years_of_practice, office_city, office_state
            FROM advocates
            ORDER BY last_name ASC
        """)
        advocates = cur.fetchall()
        cur.close()
        
    except Exception as e:
        flash(f"Error fetching advocate data: {str(e)}", 'error')
        print(f"DB Error (admin_manage_advocates): {e}")

    return render_template('admin_advocate_list.html',
                           user_name=session.get('user_name'),
                           advocates=advocates)
    
# --- NEW: ADMIN CATEGORY MANAGEMENT ROUTES ---
# --- NEW HELPER FUNCTION for Category Hierarchy ---
def build_category_tree(flat_list):
    """Converts a flat list of categories into a tree structure."""
    tree = []
    mapping = {c['category_id']: c for c in flat_list}
    
    for category in flat_list:
        category['children'] = []
        parent_id = category['parent_category_id']
        
        if parent_id is None:
            tree.append(category)
        elif parent_id in mapping:
            # Append to parent's children list
            mapping[parent_id]['children'].append(category)
    return tree
# --- END NEW HELPER FUNCTION ---

# --- RE-INSERTED: ADMIN DELETE ADVOCATE ROUTE (Soft Delete) ---

@app.route('/admin/delete-advocate/<int:advocate_id>', methods=['POST'])
@admin_login_required
def admin_delete_advocate(advocate_id):
    """Soft-deletes an Advocate/Officer and unassigns any open cases."""
    
    advocate_name = "Advocate"
    try:
        cur = mysql.connection.cursor()

        # 1. Get advocate name for feedback
        # NOTE: is_active column is needed here
        cur.execute("SELECT first_name, last_name, is_active FROM advocates WHERE id = %s", (advocate_id,))
        adv = cur.fetchone()
        
        if not adv:
            flash('Advocate not found.', 'error')
            cur.close()
            return redirect(url_for('admin_manage_advocates'))
        
        advocate_name = f"{adv['first_name']} {adv['last_name']}"

        # 2. Soft-delete the advocate (Set is_active = FALSE)
        cur.execute("UPDATE advocates SET is_active = FALSE WHERE id = %s", (advocate_id,))
        
        # 3. Unassign any open cases (Important for data integrity)
        cur.execute("""
            UPDATE complaints
            SET assigned_advocate_id = NULL, status = 'Unassigned'
            WHERE assigned_advocate_id = %s AND status NOT IN ('Resolved', 'Closed')
        """, (advocate_id,))
        
        mysql.connection.commit()
        cur.close()
        
        # Flash message indicating unassigned cases were handled
        flash(f'Advocate {advocate_name} has been deactivated. Open cases were successfully unassigned.', 'success')
        
    except Exception as e:
        mysql.connection.rollback()
        print(f"DB Error (admin_delete_advocate): {e}")
        flash(f'Database error occurred during deletion: {str(e)}', 'error')
        
    return redirect(url_for('admin_manage_advocates'))

@app.route('/admin/manage-categories')
@admin_login_required
def admin_manage_categories():
    """Renders the Category and Department Management page."""
    departments = []
    all_categories_flat = []

    try:
        cur = mysql.connection.cursor()
        
        # 1. Fetch all Departments
        cur.execute("SELECT dept_id, dept_name, sla_days FROM departments ORDER BY dept_name")
        departments = cur.fetchall()

        # 2. Fetch ALL ACTIVE Categories (Flat list)
        cur.execute("""
            SELECT c.category_id, c.category_name, c.dept_id, c.parent_category_id, d.dept_name 
            FROM categories c
            JOIN departments d ON c.dept_id = d.dept_id
            WHERE c.is_active = TRUE
            ORDER BY d.dept_name, c.category_name
        """)
        all_categories_flat = cur.fetchall()
        
        cur.close()

        # 3. Process the flat list into a hierarchical tree
        category_tree = build_category_tree(all_categories_flat)
        
    except Exception as e:
        flash(f"Error fetching category data: {str(e)}", 'error')
        print(f"DB Error (admin_manage_categories): {e}")
        category_tree = []

    return render_template('admin_category_management.html',
                           user_name=session.get('user_name'),
                           departments=departments,
                           categories_tree=category_tree,       # Passed for the main view
                           all_categories=all_categories_flat)  # Passed for the modal dropdowns


@app.route('/admin/add-category', methods=['POST'])
@admin_login_required
def admin_add_category():
    """Handles POST request to add a new Category or Sub-Category."""
    category_name = request.form.get('category_name')
    dept_id = request.form.get('dept_id')
    parent_id = request.form.get('parent_category_id') # Will be None/empty string for top-level
    
    if not category_name or not dept_id:
        flash('Category Name and Department are mandatory.', 'error')
        return redirect(url_for('admin_manage_categories'))

    # Convert parent_id to None if it's an empty string
    parent_category_id = int(parent_id) if parent_id else None

    try:
        cur = mysql.connection.cursor()
        
        # --- CORRECTED DUPLICATE CHECK LOGIC ---
        base_query = """
            SELECT category_id 
            FROM categories 
            WHERE category_name = %s AND dept_id = %s
        """
        params = [category_name, dept_id]
        
        if parent_category_id is not None:
            base_query += " AND parent_category_id = %s"
            params.append(parent_category_id)
        else:
            base_query += " AND parent_category_id IS NULL"
            
        cur.execute(base_query, params)
        # --- END CORRECTED DUPLICATE CHECK LOGIC ---


        if cur.fetchone():
            flash(f'Category "{category_name}" already exists under this department/level.', 'error')
            cur.close()
            return redirect(url_for('admin_manage_categories'))

        # 2. Insert new category (This part was already correct)
        cur.execute("""
            INSERT INTO categories (category_name, dept_id, parent_category_id)
            VALUES (%s, %s, %s)
        """, (category_name, dept_id, parent_category_id))
        mysql.connection.commit()
        cur.close()
        
        flash(f'Category "{category_name}" added successfully.', 'success')
    except Exception as e:
        mysql.connection.rollback()
        print(f"DB Error (admin_add_category): {e}")
        flash(f'Database error: {str(e)}', 'error')

    return redirect(url_for('admin_manage_categories'))

@app.route('/admin/add-advocate', methods=['GET'])
@admin_login_required
def admin_add_advocate():
    """Renders the form to add a new Advocate/Officer."""
    return render_template('admin_advocate_form.html',
                           user_name=session.get('user_name'),
                           advocate=None, # Passing None indicates 'add' mode
                           form_action=url_for('admin_add_advocate_post'))


@app.route('/admin/add-advocate', methods=['POST'])
@admin_login_required
def admin_add_advocate_post():
    """Handles the form submission for adding a new Advocate/Officer."""
    form = request.form
    
    # 1. Extract all fields, including ACT critical fields
    first_name = form.get('first_name')
    last_name = form.get('last_name')
    email = form.get('email')
    password = form.get('password')
    mobile = form.get('mobile')
    bar_registration_number = form.get('bar_registration_number')
    enrollment_date = form.get('enrollment_date')
    office_city = form.get('office_city')
    office_address = form.get('office_address')
    office_pin_code = form.get('office_pin_code')
    # NEWLY ADDED/FIXED VARIABLE EXTRACTION:
    bar_council_state = form.get('bar_council_state') # Now extracted from the form
    
    # ACT Fields
    specialization = form.get('specialization')
    years_of_practice = form.get('years_of_practice')
    pecuniary_limit = form.get('pecuniary_limit') # Stored as DECIMAL(15, 2)
    
    # PLACEHOLDER for other required fields (not in Admin Form but required by advocates table schema)
    office_state = 'TBD' # Placeholder for NOT NULL column
    
    # 2. Basic Server-Side Validation... (rest of the function continues)
    
    # 2. Basic Server-Side Validation
    # Update required_fields list
    required_fields = [first_name, last_name, email, password, mobile, bar_registration_number, 
                   specialization, years_of_practice, pecuniary_limit, office_address, 
                   office_city, bar_council_state, office_pin_code] # ADDED HERE
    
    if not all(required_fields):
        flash('Please fill all mandatory fields.', 'error')
        # Re-render the form with current data (omitted for simplicity, redirecting for now)
        return redirect(url_for('admin_add_advocate'))

    try:
        cur = mysql.connection.cursor()
        
        # 3. Check for existing email
        cur.execute("SELECT id FROM advocates WHERE email = %s", (email,))
        if cur.fetchone():
            flash('Email address already registered as an Advocate.', 'error')
            cur.close()
            return redirect(url_for('admin_add_advocate'))

        # 4. Hash the password
        pw_hash = generate_password_hash(password) 

        # 5. Insert data, including all ACT fields
        insert_query = """
INSERT INTO advocates(
    first_name, last_name, email, password_hash, mobile, bar_registration_number, enrollment_date,
    office_address, office_city, specialization, years_of_practice, pecuniary_limit, 
    gender, date_of_birth, office_state, salutation, bar_council_state, office_pin_code 
) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'N/A', '2000-01-01', %s, 'Advocate', %s, %s) 
"""
        cur.execute(insert_query, (
    first_name, last_name, email, pw_hash, mobile, bar_registration_number, enrollment_date,
    office_address, office_city, specialization, years_of_practice, pecuniary_limit,
    office_state,
    bar_council_state,
    office_pin_code # FINAL PARAMETER ADDED HERE
))
        
        mysql.connection.commit()
        cur.close()
        
        flash(f'Advocate {first_name} {last_name} successfully added. ACT profile configured.', 'success')
        return redirect(url_for('admin_manage_advocates'))

    except Exception as e:
        mysql.connection.rollback()
        print(f"DB Error (admin_add_advocate_post): {e}")
        flash(f'Database error occurred during registration: {str(e)}', 'error')
        return redirect(url_for('admin_add_advocate'))
    
@app.route('/admin/edit-advocate/<int:advocate_id>', methods=['GET'])
@admin_login_required
def admin_edit_advocate(advocate_id):
    """Renders the form to edit an existing Advocate/Officer."""
    advocate = None
    try:
        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM advocates WHERE id = %s", (advocate_id,))
        advocate = cur.fetchone()
        cur.close()

        if not advocate:
            flash("Advocate not found.", 'error')
            return redirect(url_for('admin_manage_advocates'))

    except Exception as e:
        flash(f"Error fetching advocate data for editing: {str(e)}", 'error')
        return redirect(url_for('admin_manage_advocates'))

    return render_template('admin_advocate_form.html',
                           user_name=session.get('user_name'),
                           advocate=advocate, # Pass the fetched data to the template
                           form_action=url_for('admin_edit_advocate_post', advocate_id=advocate_id))


@app.route('/admin/edit-advocate/<int:advocate_id>', methods=['POST'])
@admin_login_required
def admin_edit_advocate_post(advocate_id):
    """Handles the form submission for updating an existing Advocate/Officer."""
    form = request.form
    
    # 1. Extract all fields
    first_name = form.get('first_name')
    last_name = form.get('last_name')
    email = form.get('email')
    mobile = form.get('mobile')
    bar_registration_number = form.get('bar_registration_number')
    enrollment_date = form.get('enrollment_date')
    office_city = form.get('office_city')
    office_address = form.get('office_address')
    bar_council_state = form.get('bar_council_state')
    office_pin_code = form.get('office_pin_code')
    
    # ACT Fields
    specialization = form.get('specialization')
    years_of_practice = form.get('years_of_practice')
    pecuniary_limit = form.get('pecuniary_limit') 
    
    # 2. Basic Server-Side Validation
    required_fields = [first_name, last_name, email, mobile, bar_registration_number, 
                       specialization, years_of_practice, pecuniary_limit, office_address, 
                       office_city, bar_council_state, office_pin_code]
    
    if not all(required_fields):
        flash('Please fill all mandatory fields.', 'error')
        return redirect(url_for('admin_edit_advocate', advocate_id=advocate_id))

    try:
        cur = mysql.connection.cursor()

        # 3. Check for email change collision
        cur.execute("SELECT id FROM advocates WHERE email = %s AND id != %s", (email, advocate_id))
        if cur.fetchone():
            flash('Error: Email address is already used by another advocate.', 'error')
            cur.close()
            return redirect(url_for('admin_edit_advocate', advocate_id=advocate_id))

        # 4. Update the Advocate record, including ACT fields
        update_query = """
        UPDATE advocates SET
            first_name = %s, last_name = %s, email = %s, mobile = %s, 
            bar_registration_number = %s, enrollment_date = %s, office_address = %s, 
            office_city = %s, bar_council_state = %s, office_pin_code = %s, 
            specialization = %s, years_of_practice = %s, pecuniary_limit = %s,
            -- Placeholder fields required by table (if not explicitly edited)
            office_state = 'TBD'
        WHERE id = %s
        """
        cur.execute(update_query, (
            first_name, last_name, email, mobile, bar_registration_number, enrollment_date,
            office_address, office_city, bar_council_state, office_pin_code,
            specialization, years_of_practice, pecuniary_limit,
            advocate_id # WHERE clause parameter
        ))
        
        mysql.connection.commit()
        cur.close()
        
        flash(f'Advocate {first_name} {last_name} successfully updated, including ACT profile settings.', 'success')
        return redirect(url_for('admin_manage_advocates'))

    except Exception as e:
        mysql.connection.rollback()
        print(f"DB Error (admin_edit_advocate_post): {e}")
        flash(f'Database error occurred during update: {str(e)}', 'error')
        return redirect(url_for('admin_edit_advocate', advocate_id=advocate_id))

@app.route('/logout')
def logout():
    user_id = session.get('user_id')
    user_role = session.get('user_role')

    # --- NEW: AUDIT LOG LOGOUT ---
    if user_id:
        log_action(user_id, 'LOGOUT', user_role.upper())

    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('login'))



# --- NEW: DEPARTMENT MANAGEMENT (CRUD) ---

@app.route('/admin/add-department', methods=['POST'])
@admin_login_required
def admin_add_department():
    """Handles POST request to add a new Department."""
    dept_name = request.form.get('dept_name')
    sla_days = request.form.get('sla_days', 21) # Default to 21 if not provided

    if not dept_name:
        flash('Department name is required.', 'error')
        return redirect(url_for('admin_manage_categories'))

    try:
        cur = mysql.connection.cursor()
        # Check for duplicate name
        cur.execute("SELECT dept_id FROM departments WHERE dept_name = %s", (dept_name,))
        if cur.fetchone():
            flash('Department already exists.', 'error')
            cur.close()
            return redirect(url_for('admin_manage_categories'))

        # Insert new department
        cur.execute("""
            INSERT INTO departments (dept_name, sla_days)
            VALUES (%s, %s)
        """, (dept_name, sla_days))
        mysql.connection.commit()
        cur.close()
        
        flash(f'Department "{dept_name}" added successfully.', 'success')
    except Exception as e:
        mysql.connection.rollback()
        print(f"DB Error (admin_add_department): {e}")
        flash(f'Database error: {str(e)}', 'error')

    return redirect(url_for('admin_manage_categories'))

# --- NEW: ADMIN ANALYTICS ROUTE ---

@app.route('/admin/analytics')
@admin_login_required
def admin_analytics():
    """Fetches comprehensive system metrics for Chart.js visualizations."""
    
    analytics_data = {}

    try:
        cur = mysql.connection.cursor()

        # 1. STATUS DISTRIBUTION (For Pie Chart)
        cur.execute("""
            SELECT status, COUNT(*) AS count
            FROM complaints
            GROUP BY status
        """)
        status_distribution = cur.fetchall()
        
        # 2. MONTHLY TREND (Last 6 Months for Line Chart)
        # We need to generate the list of months first
        monthly_data = []
        for i in range(6):
            # Calculate month/year for SQL query
            month = (datetime.now().month - i) % 12 or 12
            year = datetime.now().year - ((datetime.now().month - i) // 12)
            
            # SQL to count filed and resolved complaints for that month
            cur.execute("""
                SELECT
                    COUNT(CASE WHEN MONTH(date_filed) = %s AND YEAR(date_filed) = %s THEN 1 END) AS filed_count,
                    COUNT(CASE WHEN status = 'Resolved' AND MONTH(date_filed) = %s AND YEAR(date_filed) = %s THEN 1 END) AS resolved_count
                FROM complaints
            """, (month, year, month, year))
            
            result = cur.fetchone()
            
            monthly_data.append({
                'month_year': f"{year}-{month:02d}",
                'filed': result['filed_count'],
                'resolved': result['resolved_count']
            })
        
        # Reverse list to show chronological order (Oldest first)
        monthly_data.reverse()

        # 3. ADVOCATE PERFORMANCE RANKING (For Table/Bar Chart)
        cur.execute("""
            SELECT 
                a.id, a.first_name, a.last_name, a.specialization,
                COUNT(c.complaint_id) AS assigned_total,
                COUNT(CASE WHEN c.status = 'Resolved' THEN 1 END) AS resolved_count,
                AVG(CASE WHEN c.act_score IS NOT NULL THEN c.act_score ELSE NULL END) AS avg_act_score
            FROM advocates a
            LEFT JOIN complaints c ON a.id = c.assigned_advocate_id
            WHERE a.is_active = TRUE -- Only show active advocates
            GROUP BY a.id, a.first_name, a.last_name, a.specialization
            ORDER BY resolved_count DESC
            LIMIT 10
        """)
        advocate_ranking = cur.fetchall()
        
        # Calculate resolution rate for ranking
        for adv in advocate_ranking:
            total = adv['assigned_total']
            resolved = adv['resolved_count']
            adv['resolution_rate'] = f"{((resolved / total) * 100):.1f}%" if total > 0 else '0.0%'
            adv['avg_act_score'] = f"{adv['avg_act_score']:.2f}" if adv['avg_act_score'] is not None else 'N/A'


        analytics_data = {
            'status_distribution': status_distribution,
            'monthly_trend': monthly_data,
            'advocate_ranking': advocate_ranking,
        }
        
        cur.close()

    except Exception as e:
        flash(f"Error fetching analytics data: {str(e)}. Ensure all tables (complaints, advocates) are populated.", 'error')
        print(f"DB Error (admin_analytics): {e}")

    return render_template('admin_analytics.html',
                           user_name=session.get('user_name'),
                           data=analytics_data)
    
# --- NEW: PUBLIC CASE TRACKING ROUTE ---


# --- NEW: ADMIN AUDIT LOGS VIEWER ---

@app.route('/admin/audit-logs')
@admin_login_required
def admin_audit_logs():
    """Fetches and displays the system audit log with basic filtering."""
    logs = []
    
    try:
        cur = mysql.connection.cursor()
        
        # Fetch detailed logs, ensuring JSON fields are selected
        cur.execute("""
            SELECT 
                log_id, user_id, action_type, table_affected, record_id, 
                ip_address, timestamp
            FROM audit_log
            ORDER BY timestamp DESC
            LIMIT 100
        """)
        logs = cur.fetchall()
        
        # Simple processing: convert user_id to user role/name if possible (optional step for later refinement)
        # For now, we display user_id directly.
        
        cur.close()

    except Exception as e:
        flash(f"Error fetching audit logs: {str(e)}. Ensure audit_log table schema is correct.", 'error')
        print(f"DB Error (admin_audit_logs): {e}")

    return render_template('admin_audit_logs.html',
                           user_name=session.get('user_name'),
                           logs=logs)

# --- CORRECTED PUBLIC CASE TRACKING ROUTE ---

# 1. Change <int:complaint_id> to <string:case_number>
# --- DEFINITIVE FIX: Use 'path' converter and look up by case_number ---

@app.route('/track/<path:case_number>', methods=['GET'])
def public_tracking(case_number):
    """
    Public read-only view for tracking a complaint status and timeline using the legal case_number.
    """
    case_details = None
    case_updates = []
    
    try:
        cur = mysql.connection.cursor()
        
        # 1. Fetch case by the full case_number (e.g., FAM/2025/00014)
        cur.execute("""
            SELECT 
                c.complaint_id, c.petition_title, c.category, c.status, c.date_filed, c.priority,
                c.next_hearing_date, c.resolution_time_hours, c.sla_deadline_date, c.case_number,
                a.first_name AS advocate_first_name, 
                a.last_name AS advocate_last_name
            FROM complaints c
            LEFT JOIN advocates a ON c.assigned_advocate_id = a.id
            WHERE c.case_number = %s  -- CRITICAL: Look up using the full string
        """, (case_number,))
        case_details = cur.fetchone()

        if not case_details:
            # If case is not found, redirect to home with error
            flash(f"Error: Case Number {case_number} not found.", 'error')
            return redirect(url_for('home'))
            
        # 2. Get the internal ID for fetching updates
        complaint_id = case_details['complaint_id']

        cur.execute("""
            SELECT update_type, update_description, previous_status, new_status, created_at
            FROM case_updates 
            WHERE complaint_id = %s 
            ORDER BY created_at ASC
        """, (complaint_id,))
        case_updates = cur.fetchall()
        
        cur.close()

        case_details['advocate_name'] = f"{case_details.get('advocate_first_name', '')} {case_details.get('advocate_last_name', '')}".strip() or "Awaiting Assignment"

    except Exception as e:
        flash(f"Error retrieving case details: {str(e)}", 'error')
        print(f"DB Error (public_tracking): {e}")
        return redirect(url_for('home'))

    # Prepare initial filing as the first timeline item
    initial_filing = {
        'update_type': 'Filed',
        'update_description': 'Initial complaint submission received.',
        'new_status': case_details['status'],
        'created_at': case_details['date_filed']
    }
    
    timeline = [initial_filing] + list(case_updates)
    sla_status = calculate_sla_status(case_details)

    return render_template('public_tracking.html',
                           case=case_details,
                           timeline=timeline,
                           sla=sla_status)
# --- SLA CALCULATION HELPER FUNCTION ---

def calculate_sla_status(case):
    """
    Calculates Days Remaining and determines the color-coded SLA status.
    Requires date_filed or created_at, status, and resolution_time_hours from the case record.
    """
    if not case or case['status'] in ('Resolved', 'Closed'):
        return {
            'color': 'green',
            'days_remaining': 0,
            'message': 'Case is resolved.'
        }
        
    # Get the official SLA deadline date (if available) or calculate based on the current date
    if case.get('sla_deadline_date'):
        deadline = case['sla_deadline_date']
    else:
        # Fallback: Use 21 days as a default SLA if the specific deadline wasn't set during assignment
        default_sla_days = 21 
        deadline = case['date_filed'] + timedelta(days=default_sla_days)

    now = datetime.now()
    time_left = deadline - now
    days_remaining = time_left.days
    
    if days_remaining < 0:
        return {
            'color': 'red',
            'days_remaining': days_remaining,
            'message': 'SLA BREACHED: Overdue by ' + str(abs(days_remaining)) + ' days.'
        }
    elif days_remaining <= 5:
        return {
            'color': 'orange',
            'days_remaining': days_remaining,
            'message': 'Urgent: Deadline is approaching.'
        }
    elif days_remaining <= 10:
        return {
            'color': 'yellow',
            'days_remaining': days_remaining,
            'message': 'Due Soon.'
        }
    else:
        return {
            'color': 'green',
            'days_remaining': days_remaining,
            'message': 'On Track.'
        }
        
# --- SLA MONITORING JOB LOGIC ---

def run_daily_sla_check():
    """
    Background job to calculate days pending and update SLA status/color for all open complaints.
    Runs every 12 hours via APScheduler.
    """
    # NOTE: Flask application context is required for MySQL connection to work in background thread
    with app.app_context():
        # print(f"--- SLA CHECK STARTING: {datetime.now()} ---")
        try:
            cur = mysql.connection.cursor()
            
            # Fetch all active complaints (not resolved or closed)
            cur.execute("""
                SELECT complaint_id, date_filed, status
                FROM complaints
                WHERE status NOT IN ('Resolved', 'Closed')
            """)
            open_cases = cur.fetchall()
            
            updates = []
            now = datetime.now().date()
            
            # Define the standard 21-day SLA period
            SLA_DAYS = 21 

            for case in open_cases:
                date_filed = case['date_filed'].date()
                days_pending = (now - date_filed).days
                
                # Determine Color and Overdue Status based on 21-day cycle
                if days_pending >= SLA_DAYS:
                    color = 'red'
                    is_overdue = True
                elif days_pending >= 15: # 15-20 days
                    color = 'orange'
                    is_overdue = False
                elif days_pending >= 7: # 7-14 days
                    color = 'yellow'
                    is_overdue = False
                else:
                    color = 'green'
                    is_overdue = False

                updates.append((days_pending, color, is_overdue, case['complaint_id']))

            # Execute bulk update
            if updates:
                cur.executemany("""
                    UPDATE complaints
                    SET days_pending = %s, status_color_code = %s, is_overdue = %s
                    WHERE complaint_id = %s
                """, updates)
                mysql.connection.commit()
                # print(f"--- SLA CHECK COMPLETE: Updated {len(updates)} complaints. ---")
            else:
                 pass # print("--- SLA CHECK COMPLETE: No open cases to update. ---")

        except Exception as e:
            print(f"!!! SLA CHECK FAILED: {e} !!!")
            mysql.connection.rollback()
            
# --- AUDIT LOGGING HELPER FUNCTION ---

def log_action(user_id, action_type, table_affected, record_id=None, old_value=None, new_value=None):
    """
    Logs critical user and system actions (login, status change, ACT assignment).
    """
    try:
        cur = mysql.connection.cursor()
        
        # Get IP Address (or remote address from request context)
        # NOTE: This requires Flask's request context, so wrap with try/except
        ip_address = request.remote_addr if hasattr(request, 'remote_addr') else 'N/A'
        user_agent = request.headers.get('User-Agent', 'N/A') if hasattr(request, 'headers') else 'N/A'
        
        # Convert dicts to JSON strings for storage
        old_json = json.dumps(old_value) if old_value else None
        new_json = json.dumps(new_value) if new_value else None

        cur.execute("""
            INSERT INTO audit_log (user_id, action_type, table_affected, record_id, old_value, new_value, ip_address, user_agent)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (user_id, action_type, table_affected, record_id, old_json, new_json, ip_address, user_agent))
        
        mysql.connection.commit()
        cur.close()
        # print(f"--- AUDIT: {action_type} logged by User ID {user_id} ---")
        return True
    
    except Exception as e:
        print(f"!!! AUDIT LOG FAILED: {e} !!!")
        # Do not roll back the main transaction, just log the failure.
        return False
    
# app.py, place this near other helper functions

def format_datetime_iso(dt):
    """Formats a datetime object to ISO 8601 standard for JSON, appending 'Z' if no timezone is present."""
    if dt is None:
        return None
    # Assuming DB returns naive datetime objects (no timezone info)
    # We treat it as UTC for cross-platform compatibility
    iso_string = dt.strftime('%Y-%m-%dT%H:%M:%S')
    return iso_string + 'Z'

# --- END AUDIT LOGGING HELPER FUNCTION ---

# Find this block at the bottom of app.py

# --- ADMIN KYC MANAGEMENT ROUTES ---

@app.route('/admin/kyc')
@admin_login_required
def admin_kyc():
    cur = mysql.connection.cursor()
    cur.execute("SELECT id, unique_id, email, first_name, last_name, bar_registration_number, bar_id_path, headshot_path FROM advocates WHERE kyc_status = 'pending'")
    advocates = cur.fetchall()
    cur.close()
    return render_template('admin_kyc.html', advocates=advocates)

@app.route('/admin/kyc/approve/<int:advocate_id>', methods=['POST'])
@admin_login_required
def admin_kyc_approve(advocate_id):
    cur = mysql.connection.cursor()
    cur.execute("UPDATE advocates SET kyc_status = 'approved', is_active = 1 WHERE id = %s", (advocate_id,))
    mysql.connection.commit()
    cur.close()
    flash('Advocate KYC Approved and Account Activated Successfully!', 'success')
    return redirect(url_for('admin_kyc'))

@app.route('/admin/kyc/reject/<int:advocate_id>', methods=['POST'])
@admin_login_required
def admin_reject_kyc(advocate_id):
    cur = mysql.connection.cursor()
    cur.execute("UPDATE advocates SET kyc_status = 'rejected' WHERE id = %s", (advocate_id,))
    mysql.connection.commit()
    cur.close()
    flash('Advocate KYC successfully marked as rejected.', 'error')
    return redirect(url_for('admin_kyc'))



@app.route('/download/<path:filename>')
def download_document(filename):
    import os
    from flask import send_from_directory
    clean_filename = os.path.basename(filename)
    # The uploads folder is literally static/uploads
    return send_from_directory(app.config['UPLOAD_FOLDER'], clean_filename)


if __name__ == '__main__':
    # Initialize Scheduler
    scheduler = BackgroundScheduler()
    # Schedule the job to run every 12 hours
    scheduler.add_job(func=run_daily_sla_check, trigger="interval", hours=12)
    scheduler.start()
    
    # Run the initial check manually after a short delay (optional, for immediate feedback)
    print("Scheduling initial SLA check...")
    run_daily_sla_check()
    
    app.run(debug=True)