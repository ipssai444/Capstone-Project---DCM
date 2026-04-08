import codecs

filepath = 'app.py'
with codecs.open(filepath, 'r', 'utf-8') as f:
    text = f.read()

# Replace the specific route signature
text = text.replace("@app.route('/forgot-password', methods=['GET', 'POST'])", 
                    "@app.route('/forgot_password', methods=['GET', 'POST'])")

with codecs.open(filepath, 'w', 'utf-8') as f:
    f.write(text)

print("URL path successfully repaired.")
