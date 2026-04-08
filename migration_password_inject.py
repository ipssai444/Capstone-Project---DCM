import codecs

def inject_routes():
    filepath = 'app.py'
    text = codecs.open(filepath, 'r', 'utf-8').read()

    routes_code = """
# --- PASSWORD RECOVERY LOGIC ---
def get_reset_serializer():
    return URLSafeTimedSerializer(app.config.get('SECRET_KEY', 'your_secret_key_here'))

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
            # Generate stateless token
            serializer = get_reset_serializer()
            # Token payload
            payload = {'email': email, 'role': role}
            token = serializer.dumps(payload, salt='password-reset-salt')
            
            # Construct the absolute URL
            reset_url = url_for('reset_password', token=token, _external=True)
            
            # Since we have no SMTP email server connected, we flash the URL for testing
            mock_html_message = f"Email simulated successfully! (Mock Link: <a href='{reset_url}'>Click here to reset your password</a>)"
            flash(mock_html_message, 'success')
            return redirect(url_for('forgot_password'))
        else:
            flash('No account was found with that email address.', 'error')
            
    return render_template('forgot_password.html')

@app.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    serializer = get_reset_serializer()
    try:
        # Max age: 1800 seconds (30 minutes)
        payload = serializer.loads(token, salt='password-reset-salt', max_age=1800)
    except SignatureExpired:
        flash('The password reset link has expired. Please request a new one.', 'error')
        return redirect(url_for('forgot_password'))
    except BadTimeSignature:
        flash('The password reset link is invalid.', 'error')
        return redirect(url_for('forgot_password'))
    except Exception:
        flash('Invalid request.', 'error')
        return redirect(url_for('forgot_password'))

    email = payload.get('email')
    role = payload.get('role')

    if request.method == 'POST':
        new_password = request.form.get('password')
        if not new_password or len(new_password) < 6:
            flash('Password must be at least 6 characters long.', 'error')
            return render_template('reset_password.html')

        # Hash and update
        password_hash = generate_password_hash(new_password)
        table = 'citizens' if role == 'citizen' else 'advocates'
        
        cur = mysql.connection.cursor()
        # Verify user still exists before update
        cur.execute(f"SELECT id FROM {table} WHERE email = %s", (email,))
        if not cur.fetchone():
            cur.close()
            flash('User account no longer exists.', 'error')
            return redirect(url_for('login'))
            
        cur.execute(f"UPDATE {table} SET password_hash = %s WHERE email = %s", (password_hash, email))
        mysql.connection.commit()
        cur.close()

        flash('Your password has been reset successfully! You can now log in.', 'success')
        return redirect(url_for('login'))

    return render_template('reset_password.html')
# -------------------------------
"""
    if "def get_reset_serializer():" not in text:
        # Split on def login() to safely prepend
        parts = text.split("def login():")
        if len(parts) > 1:
            # Look backwards for the @app.route
            last_route_start = parts[0].rfind("@app.route('/login'")
            if last_route_start != -1:
                new_text = parts[0][:last_route_start] + routes_code + "\n" + parts[0][last_route_start:] + "def login():" + parts[1]
                codecs.open(filepath, 'w', 'utf-8').write(new_text)
                print("Force-Injected successfully!")
            else:
                print("Could not find @app.route before def login")
        else:
            print("Could not find def login()")
    else:
        print("Already injected!")

inject_routes()
