import codecs

filepath = 'app.py'
text = codecs.open(filepath, 'r', 'utf-8').read()

new_routes = """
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
    cur.execute("UPDATE advocates SET kyc_status = 'approved' WHERE id = %s", (advocate_id,))
    mysql.connection.commit()
    cur.close()
    flash('Advocate KYC Approved Successfully!', 'success')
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
"""

if "def admin_kyc():" not in text:
    anchor = "if __name__ == '__main__':"
    if anchor in text:
        text = text.replace(anchor, new_routes + "\\n" + anchor)
        codecs.open(filepath, 'w', 'utf-8').write(text)
        print("KYC Routes added securely.")
    else:
        print("Couldn't find footer")
else:
    print("Already exists.")

