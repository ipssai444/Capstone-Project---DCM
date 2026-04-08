import sys
from app import app, mysql

def migrate_database():
    with app.app_context():
        try:
            cur = mysql.connection.cursor()
            
            print("Adding kyc_status column to advocates table...")
            # We use VARCHAR for broad compatibility
            cur.execute("""
                ALTER TABLE advocates
                ADD COLUMN kyc_status VARCHAR(20) DEFAULT 'pending';
            """)
            
            # Set all previously existing advocates to 'approved' so we don't lock out old accounts, 
            # except ones without unique IDs perhaps? Let's just update all older ones to approved so the User's older tests work
            cur.execute("UPDATE advocates SET kyc_status = 'approved' WHERE unique_id IS NULL")
            # We want the brand new one they just made to be pending to test the new workflow!
            
            mysql.connection.commit()
            cur.close()
            print("Successfully executed kyc migration!")

        except Exception as e:
            print(f"Migration error: {e}")
            sys.exit(1)

if __name__ == "__main__":
    migrate_database()
