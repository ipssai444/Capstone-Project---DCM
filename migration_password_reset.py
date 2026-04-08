import codecs

def inject_password_recovery():
    filepath = 'app.py'
    try:
        with codecs.open(filepath, 'r', 'utf-8') as f:
            content = f.read()

        # 1. Add itsdangerous import to the top
        if 'from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadTimeSignature' not in content:
            import_statement = "from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadTimeSignature\n"
            # simple inject after flask import
            flask_import = "from flask import Flask"
            if flask_import in content:
                content = content.replace(flask_import, import_statement + flask_import)

        # 2. Add the routes
        if 'def forgot_password():' not in content:
            routes_code = """
# --- PASSWORD RECOVERY LOGIC ---
def get_reset_serializer():
    return URLSafeTimedSerializer(app.config.get('SECRET_KEY', 'your_secret_key_here'))

@app.route('/forgot-password', methods=['GET', 'POST'])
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
            mock_html_message = f"Email sent successfully! (Mock Link: <a href='{reset_url}'>Click here to reset your password</a>)"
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
            # Inject it gracefully right above login route
            login_marker = "@app.route('/login'"
            if login_marker in content:
                content = content.replace(login_marker, routes_code + "\n" + login_marker)
            else:
                print("Could not find @app.route('/login'")
    
        with codecs.open(filepath, 'w', 'utf-8') as f:
            f.write(content)
        
        print("Password recovery backend mapped perfectly!")
    except Exception as e:
        print(f"Error: {e}")

inject_password_recovery()
