import os
from app import app, mysql

with app.app_context():
    # Make sure secure_uploads exists and has dummy files
    secure_dir = os.path.join(app.root_path, 'secure_uploads')
    os.makedirs(secure_dir, exist_ok=True)
    
    with open(os.path.join(secure_dir, 'dummy_bar_id.pdf'), 'w') as f:
        f.write("%PDF-1.4 Mock Bar ID Document")
    with open(os.path.join(secure_dir, 'dummy_headshot.jpg'), 'w') as f:
        f.write("Mock JPG Image Data")

    cur = mysql.connection.cursor()
    cur.execute("UPDATE advocates SET bar_id_path = 'dummy_bar_id.pdf', headshot_path = 'dummy_headshot.jpg'")
    mysql.connection.commit()
    print("Injected dummy documents for older profiles!")
