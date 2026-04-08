import codecs

def add_analytics_page_route():
    filepath = 'app.py'
    with codecs.open(filepath, 'r', 'utf-8') as f:
        content = f.read()

    new_route = """
@app.route('/citizen/analytics', methods=['GET'])
@login_required('citizen')
def citizen_analytics_page():
    return render_template('citizen_analytics.html')
"""
    if 'def citizen_analytics_page():' not in content:
        insert_marker = "@app.route('/file-complaint'"
        if insert_marker in content:
            content = content.replace(insert_marker, new_route + "\n" + insert_marker)
            with codecs.open(filepath, 'w', 'utf-8') as f:
                f.write(content)
            print("Analytics page route injected to app.py")
        else:
            print("Marker not found in app.py")
    else:
        print("Analytics page route already exists")

add_analytics_page_route()
