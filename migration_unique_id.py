import sys
from app import app, mysql

def migrate_database():
    with app.app_context():
        try:
            cur = mysql.connection.cursor()
            
            # Add unique_id to citizens
            print("Adding unique_id column to citizens table...")
            cur.execute("""
                ALTER TABLE citizens
                ADD COLUMN unique_id VARCHAR(50) UNIQUE DEFAULT NULL;
            """)
            
            # Add unique_id to advocates
            print("Adding unique_id column to advocates table...")
            cur.execute("""
                ALTER TABLE advocates
                ADD COLUMN unique_id VARCHAR(50) UNIQUE DEFAULT NULL;
            """)
            
            mysql.connection.commit()
            cur.close()
            print("Successfully executed unique_id migration!")

        except Exception as e:
            print(f"Migration error: {e}")
            sys.exit(1)

if __name__ == "__main__":
    migrate_database()
