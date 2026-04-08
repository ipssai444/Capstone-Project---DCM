from app import app, mysql

with app.app_context():
    cur = mysql.connection.cursor()
    cur.execute("SELECT id, email, kyc_status, unique_id FROM advocates")
    rows = cur.fetchall()
    for r in rows:
        print(r)
