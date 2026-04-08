from app import app, mysql
with app.app_context():
    cur = mysql.connection.cursor()
    cur.execute("SELECT otp_code FROM advocates WHERE email='likhithbablu2004@gmail.com'")
    res = cur.fetchone()
    print("OTP is:", res['otp_code'] if res else 'Not found')
