import codecs

filepath = 'app.py'
text = codecs.open(filepath, 'r', 'utf-8').read()

new_route = """
@app.route('/admin/manage-complaints')
@admin_login_required
def admin_manage_complaints():
    cur = mysql.connection.cursor()
    query = '''
    SELECT 
        c.id as complaint_id, 
        c.case_number,
        c.date_filed, 
        CONCAT(cit.first_name, ' ', cit.last_name) as citizen_name,
        c.petition_title,
        c.category,
        c.case_type,
        c.court_location,
        c.district,
        c.status,
        IF(a.id IS NOT NULL, CONCAT(a.first_name, ' ', a.last_name), 'Unassigned') as advocate_name
    FROM complaints c
    LEFT JOIN citizens cit ON c.citizen_id = cit.id
    LEFT JOIN advocates a ON c.advocate_id = a.id
    ORDER BY c.date_filed DESC
    '''
    cur.execute(query)
    complaints = cur.fetchall()
    cur.close()
    return render_template('admin_manage_complaints.html', complaints=complaints)
"""

if "def admin_manage_complaints():" not in text:
    anchor = "def admin_manage_users():"
    if anchor in text:
        text = text.replace(anchor, new_route + "\\n" + anchor)
        codecs.open(filepath, 'w', 'utf-8').write(text)
        print("Injected admin_manage_complaints successfully.")
    else:
        print("Error: Could not find anchor admin_manage_users")
else:
    print("Already exists.")
