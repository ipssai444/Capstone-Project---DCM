import MySQLdb


def migrate_identities():
    db = MySQLdb.connect(
        host='localhost',
        user='root',
        passwd='Sai444@klu',
        db='complaint_management'
    )
    cur = db.cursor()
    print("Starting Enterprise Identification Migration...")

    # Update Citizens
    cur.execute("""
        UPDATE citizens
        SET unique_id = CONCAT('CTZ/', YEAR(created_at), '/', LPAD(id, 5, '0'))
        WHERE unique_id IS NULL OR unique_id NOT LIKE 'CTZ/%'
    """)
    db.commit()
    print(f"Updated Citizens identity formats. Affected rows: {cur.rowcount}")

    # Update Advocates
    cur.execute("""
        UPDATE advocates
        SET unique_id = CONCAT('ADV/', YEAR(created_at), '/', LPAD(id, 5, '0'))
        WHERE unique_id IS NULL OR unique_id NOT LIKE 'ADV/%'
    """)
    db.commit()
    print(f"Updated Advocates identity formats. Affected rows: {cur.rowcount}")

    cur.close()
    db.close()
    print("Migration Complete.")

if __name__ == '__main__':
    migrate_identities()
