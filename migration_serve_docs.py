import os
import codecs
import re

# 1. Add download_document route to app.py
app_py_path = 'app.py'
text = codecs.open(app_py_path, 'r', 'utf-8').read()

route_code = """
@app.route('/download/<path:filename>')
def download_document(filename):
    import os
    from flask import send_from_directory
    clean_filename = os.path.basename(filename)
    # The uploads folder is literally static/uploads
    return send_from_directory(app.config['UPLOAD_FOLDER'], clean_filename)
"""

if 'def download_document' not in text:
    anchor = "if __name__ == '__main__':"
    if anchor in text:
        text = text.replace(anchor, route_code + "\\n" + anchor)
        codecs.open(app_py_path, 'w', 'utf-8').write(text)
        print("Injected download_document into app.py")

# 2. Update the HTML templates
html_files = [
    'templates/advocate_case_detail.html',
    'templates/advocate_new_cases.html',
    'templates/citizen_case_tracking.html'
]

for filepath in html_files:
    if os.path.exists(filepath):
        html_code = codecs.open(filepath, 'r', 'utf-8').read()
        
        # We need to replace the messy string manipulation with cleaner url_for
        
        if 'citizen_case_tracking' in filepath or 'advocate_case_detail' in filepath:
            pattern = re.compile(r"\{\{\s*url_for\('static',\s*filename=doc\.file_path\.split\('static/'\)\[-1\]\)\s*\}\}")
            new_html = pattern.sub(r"{{ url_for('download_document', filename=doc.file_path) }}", html_code)
            codecs.open(filepath, 'w', 'utf-8').write(new_html)
            print(f"Updated {filepath}")
            
        elif 'advocate_new_cases' in filepath:
            pattern2 = re.compile(r"\{\{\s*url_for\('static',\s*filename='uploads/' \+ doc_path\.split\('static/uploads/'\)\[-1\]\)\s*\}\}")
            new_html2 = pattern2.sub(r"{{ url_for('download_document', filename=doc_path) }}", html_code)
            codecs.open(filepath, 'w', 'utf-8').write(new_html2)
            print(f"Updated {filepath}")
