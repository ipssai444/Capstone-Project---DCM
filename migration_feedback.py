import MySQLdb

def create_feedback_table():
    try:
        conn = MySQLdb.connect(
            host='localhost',
            user='root',
            password='Sai444@klu',
            database='complaint_management'
        )
        cursor = conn.cursor()
        
        # Create table mapping directly to the frontend schema
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS system_feedback (
                feedback_id INT AUTO_INCREMENT PRIMARY KEY,
                citizen_id INT NOT NULL,
                rating INT,
                feedback_area VARCHAR(100),
                tech_bug BOOLEAN DEFAULT FALSE,
                comments TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (citizen_id) REFERENCES citizens(id) ON DELETE CASCADE
            );
        """)
        
        conn.commit()
        print("Successfully created system_feedback table.")
        
    except Exception as e:
        print(f"Error migrating DB: {str(e)}")
    finally:
        if 'conn' in locals() and conn:
            cursor.close()
            conn.close()

if __name__ == '__main__':
    create_feedback_table()
