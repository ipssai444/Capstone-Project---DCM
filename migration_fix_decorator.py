import codecs

filepath = 'app.py'
with codecs.open(filepath, 'r', 'utf-8') as f:
    text = f.read()

# I will systematically extract the broken admin_manage_complaints block
start_marker = "@app.route('/admin/manage-complaints')"
end_marker = "return render_template('admin_manage_complaints.html', complaints=complaints)"

if start_marker in text and end_marker in text:
    start_idx = text.find(start_marker)
    end_idx = text.find(end_marker) + len(end_marker)
    
    # Extract the block
    complaints_block = text[start_idx:end_idx]
    
    # Remove it from the current position
    text = text[:start_idx] + text[end_idx:]
    
    # Re-insert the complaints block safely above "@app.route('/admin/manage-users')"
    insert_marker = "@app.route('/admin/manage-users')"
    insert_idx = text.find(insert_marker)
    
    if insert_idx != -1:
        text = text[:insert_idx] + complaints_block + "\\n\\n" + text[insert_idx:]
        
        with codecs.open(filepath, 'w', 'utf-8') as f:
            f.write(text)
        print("Decorator hierarchy fixed!")
    else:
        print("Could not find insert marker")
        
else:
    print("Could not find start/end markers")
