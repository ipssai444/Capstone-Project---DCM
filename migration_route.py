import codecs

with codecs.open('app.py', 'r', 'utf-8') as f:
    content = f.read()

new_route = """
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

@app.route('/dashboard/advocate')"""

content = content.replace("@app.route('/dashboard/advocate')", new_route)

with codecs.open('app.py', 'w', 'utf-8') as f:
    f.write(content)

print("Injected successfully.")
