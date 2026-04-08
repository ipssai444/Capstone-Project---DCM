from app import app, mysql

with app.app_context():
    cur = mysql.connection.cursor()
    cur.execute("DESCRIBE complaints")
    for row in cur.fetchall():
        print(row)
