from app import app, mysql
import sys

with app.app_context():
    try:
        cur = mysql.connection.cursor()
        
        cur.execute("DESCRIBE advocates")
        cols = cur.fetchall()
        for c in cols:
            print("Column:", c.get('Field', c))
            
        cur.execute("SELECT id, unique_id, bar_id_path, headshot_path FROM advocates LIMIT 5")
        rows = cur.fetchall()
        print("\nDATA:")
        for r in rows:
            print(r)
            
    except Exception as e:
        print("Error:", e)
