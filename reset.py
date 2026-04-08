from app import app, mysql

with app.app_context():
    try:
        cur = mysql.connection.cursor()
        cur.execute("UPDATE advocates SET kyc_status = 'pending'")
        mysql.connection.commit()
        print("ALL ADVOCATES RESET TO PENDING")
    except Exception as e:
        print(f"Error: {e}")
