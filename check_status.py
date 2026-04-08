from app import app, mysql

with app.app_context():
    cur = mysql.connection.cursor()
    cur.execute("SELECT id, first_name, email, kyc_status FROM advocates")
    rows = cur.fetchall()
    for r in rows:
        print(r)
