from app import app, mysql

def migrate():
    with app.app_context():
        try:
            cur = mysql.connection.cursor()
            
            # Citizens alterations
            citizen_cols = [
                "ADD COLUMN preferred_language VARCHAR(50)",
                "ADD COLUMN emergency_contact VARCHAR(20)",
                "ADD COLUMN occupation VARCHAR(100)",
                "ADD COLUMN is_verified BOOLEAN DEFAULT FALSE",
                "ADD COLUMN otp_code VARCHAR(10)",
                "ADD COLUMN otp_expiry DATETIME"
            ]
            for col in citizen_cols:
                try:
                    cur.execute(f"ALTER TABLE citizens {col}")
                    print(f"Successfully executed: ALTER TABLE citizens {col}")
                except Exception as e:
                    print(f"Skipped citizens {col} - (likely already exists): {str(e)}")

            # Advocates alterations
            advocate_cols = [
                "ADD COLUMN bar_id_path VARCHAR(255)",
                "ADD COLUMN headshot_path VARCHAR(255)",
                "ADD COLUMN education VARCHAR(255)",
                "ADD COLUMN languages_spoken VARCHAR(255)",
                "ADD COLUMN is_verified BOOLEAN DEFAULT FALSE",
                "ADD COLUMN otp_code VARCHAR(10)",
                "ADD COLUMN otp_expiry DATETIME"
            ]
            for col in advocate_cols:
                try:
                    cur.execute(f"ALTER TABLE advocates {col}")
                    print(f"Successfully executed: ALTER TABLE advocates {col}")
                except Exception as e:
                    print(f"Skipped advocates {col} - (likely already exists): {str(e)}")

            mysql.connection.commit()
            cur.close()
            print("Database Schema Migration completed entirely successfully!")
        except Exception as e:
            print(f"Fatal Migration error: {e}")

if __name__ == '__main__':
    migrate()
