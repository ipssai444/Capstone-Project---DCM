import codecs

def add_analytics_route():
    filepath = 'app.py'
    with codecs.open(filepath, 'r', 'utf-8') as f:
        content = f.read()

    # Route definition
    new_route = """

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
"""

    if '/api/citizen/analytics' not in content:
        # Finding a good place to insert it (after /submit-feedback)
        insert_marker = "@app.route('/submit-feedback'"
        if insert_marker in content:
            # We insert before the submit feedback route
            content = content.replace(insert_marker, new_route + "\n" + insert_marker)
            with codecs.open(filepath, 'w', 'utf-8') as f:
                f.write(content)
            print("Analytics route successfully added to app.py")
        else:
            print("Insert marker not found in app.py")
    else:
        print("Analytics route already exists in app.py")

add_analytics_route()
