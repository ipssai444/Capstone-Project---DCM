from app import app, mysql

with app.app_context():
    cur = mysql.connection.cursor()
    
    # Define columns to add
    columns_to_add = [
        ("state_jurisdiction", "VARCHAR(100)"),
        ("district_jurisdiction", "VARCHAR(100)"),
        ("court_establishment", "VARCHAR(200)"),
        ("petitioner_age", "INT"),
        ("petitioner_gender", "VARCHAR(20)"),
        ("petitioner_address", "VARCHAR(500)"),
        ("cause_of_action", "VARCHAR(500)"),
        ("date_of_cause_of_action", "DATE"),
        ("act_law", "VARCHAR(255)"),
        ("relevant_sections", "VARCHAR(255)"),
        ("respondent_state", "VARCHAR(100)"),
        ("respondent_district", "VARCHAR(100)"),
        ("respondent_age", "INT"),
        ("respondent_gender", "VARCHAR(20)")
    ]
    
    for col_name, col_type in columns_to_add:
        try:
            print(f"Adding {col_name} to complaints...")
            cur.execute(f"ALTER TABLE complaints ADD COLUMN {col_name} {col_type}")
        except Exception as e:
            if "Duplicate column name" in str(e):
                print(f"Column {col_name} already exists. Skipping.")
            else:
                print(f"Error adding {col_name}: {e}")
                
    mysql.connection.commit()
    cur.close()
    print("Migration complete!")
