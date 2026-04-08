import json
from datetime import datetime, timedelta
from werkzeug.security import check_password_hash

def get_admin_dashboard_stats(mysql):
    try:
        cur = mysql.connection.cursor()

        cur.execute("SELECT COUNT(*) AS total FROM complaints")
        total_complaints = cur.fetchone()['total']
        
        cur.execute("SELECT COUNT(*) AS total FROM advocates")
        total_advocates = cur.fetchone()['total']
        
        cur.execute("SELECT COUNT(*) AS total FROM citizens")
        total_citizens = cur.fetchone()['total']
        
        overdue_threshold = datetime.now() - timedelta(days=14)
        cur.execute("""
            SELECT COUNT(*) AS overdue
            FROM complaints
            WHERE status NOT IN ('Resolved', 'Closed') AND date_filed < %s
        """, (overdue_threshold,))
        overdue_complaints = cur.fetchone()['overdue']
        
        cur.execute("SELECT COUNT(*) AS resolved_count FROM complaints WHERE status = 'Resolved'")
        resolved_count = cur.fetchone()['resolved_count']
        
        counts = {
            'total_complaints': total_complaints,
            'total_advocates': total_advocates,
            'total_citizens': total_citizens,
            'overdue_complaints': overdue_complaints,
            'resolution_rate': f"{resolved_count / total_complaints * 100:.1f}%" if total_complaints else '0.0%'
        }
        
        cur.close()
        return counts, None

    except Exception as e:
        return None, str(e)


def get_citizen_dashboard_data(mysql, citizen_id):
    try:
        cur = mysql.connection.cursor()
        cur.execute("""
            SELECT 
                c.complaint_id, c.petition_title, c.category, c.status, c.date_filed, c.case_number, 
                c.next_hearing_date, 
                a.first_name AS advocate_first_name, 
                a.last_name AS advocate_last_name
            FROM complaints c
            LEFT JOIN advocates a ON c.assigned_advocate_id = a.id
            WHERE c.citizen_id = %s
            ORDER BY c.date_filed DESC
        """, (citizen_id,))
        citizen_complaints_raw = cur.fetchall()
        cur.close()

        citizen_complaints = []
        resolved_count = 0
        pending_count = 0

        for complaint in citizen_complaints_raw:
            complaint['advocate_name'] = f"{complaint['advocate_first_name'] or ''} {complaint['advocate_last_name'] or ''}".strip() or "Unassigned"
            
            if complaint['status'].lower() == 'resolved':
                resolved_count += 1
            elif complaint['status'].lower() not in ('resolved', 'closed'):
                pending_count += 1
            
            citizen_complaints.append(complaint)

        stats = {
            'total': len(citizen_complaints_raw),
            'resolved': resolved_count,
            'pending': pending_count
        }
        return citizen_complaints, stats, None

    except Exception as e:
        return None, None, str(e)


def get_advocate_dashboard_data(mysql, advocate_id):
    try:
        cur = mysql.connection.cursor()
        dashboard_counts = {}

        cur.execute("""
            SELECT COUNT(*) AS count
            FROM complaints
            WHERE assigned_advocate_id = %s AND status NOT IN ('Resolved', 'Closed')
        """, (advocate_id,))
        dashboard_counts['active_cases'] = cur.fetchone()['count']
        
        cur.execute("""
            SELECT COUNT(*) AS count
            FROM complaints
            WHERE assigned_advocate_id = %s AND status = 'Resolved'
        """, (advocate_id,))
        dashboard_counts['resolved_cases'] = cur.fetchone()['count']
        
        cur.execute("""
            SELECT COUNT(DISTINCT citizen_id) AS count
            FROM complaints
            WHERE assigned_advocate_id = %s
        """, (advocate_id,))
        dashboard_counts['total_clients'] = cur.fetchone()['count']
        
        cur.execute("""
            SELECT COUNT(*) AS count
            FROM complaints
            WHERE assigned_advocate_id = %s AND next_hearing_date IS NOT NULL AND next_hearing_date > CURDATE()
        """, (advocate_id,))
        dashboard_counts['pending_hearings'] = cur.fetchone()['count']
        
        cur.execute("""
            SELECT 
                c.complaint_id, c.case_type, c.category, c.status, c.next_hearing_date, c.case_number,
                cit.first_name AS citizen_first_name, 
                cit.last_name AS citizen_last_name
            FROM complaints c
            LEFT JOIN citizens cit ON c.citizen_id = cit.id
            WHERE c.assigned_advocate_id = %s
            ORDER BY c.date_filed DESC
            LIMIT 5
        """, (advocate_id,))
        active_cases_raw = cur.fetchall()

        cur.execute("""
            SELECT 
                complaint_id, petition_title, priority, date_filed, case_number
            FROM complaints
            WHERE assigned_advocate_id = %s AND priority IN ('Urgent', 'High') AND status NOT IN ('Resolved', 'Closed')
            ORDER BY priority DESC, date_filed ASC
        """, (advocate_id,))
        urgent_cases = cur.fetchall()

        cur.execute("""
            SELECT 
                complaint_id, petition_title, priority, next_hearing_date, case_number
            FROM complaints
            WHERE assigned_advocate_id = %s 
              AND next_hearing_date IS NOT NULL 
              AND next_hearing_date BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 7 DAY)
            ORDER BY next_hearing_date ASC
        """, (advocate_id,))
        upcoming_hearings = cur.fetchall()
        cur.close()

        active_cases = [{
            'complaint_id': case['complaint_id'],
            'formatted_complaint_id': case['case_number'],
            'category': case['category'],
            'status': case['status'],
            'next_hearing_date': case['next_hearing_date'],
            'first_name': case['citizen_first_name'],
            'last_name': case['citizen_last_name']
        } for case in active_cases_raw]

        return dashboard_counts, active_cases, urgent_cases, upcoming_hearings, None

    except Exception as e:
        return None, None, None, None, str(e)

def get_departments_and_categories(mysql):
    try:
        cur = mysql.connection.cursor()
        cur.execute("""
            SELECT dept_id, dept_name, sla_days 
            FROM departments 
            WHERE is_active = TRUE 
            ORDER BY dept_name
        """)
        departments = cur.fetchall()

        cur.execute("""
            SELECT c.category_id, c.category_name, d.dept_name, d.dept_id 
            FROM categories c
            JOIN departments d ON c.dept_id = d.dept_id
            WHERE c.parent_category_id IS NULL AND c.is_active = TRUE
            ORDER BY c.category_name
        """)
        categories = cur.fetchall()
        cur.close()
        return departments, categories, None
    except Exception as e:
        return None, None, str(e)


def get_citizen_case_tracking_data(mysql, complaint_id, citizen_id):
    try:
        cur = mysql.connection.cursor()
        cur.execute("""
            SELECT 
                c.*, 
                a.first_name AS advocate_first_name, 
                a.last_name AS advocate_last_name
            FROM complaints c
            LEFT JOIN advocates a ON c.assigned_advocate_id = a.id
            WHERE c.complaint_id = %s AND c.citizen_id = %s 
        """, (complaint_id, citizen_id))
        case_details = cur.fetchone()

        if not case_details:
            cur.close()
            return None, None, None, None
            
        cur.execute("""
            SELECT * FROM case_documents 
            WHERE complaint_id = %s 
            ORDER BY uploaded_at DESC
        """, (complaint_id,))
        new_documents = cur.fetchall()
        
        cur.execute("""
            SELECT * FROM case_updates 
            WHERE complaint_id = %s 
            ORDER BY created_at ASC
        """, (complaint_id,))
        case_updates = cur.fetchall()
        
        cur.close()
        return case_details, new_documents, case_updates, None

    except Exception as e:
        return None, None, None, str(e)


def get_admin_case_tracking_data(mysql, complaint_id):
    try:
        cur = mysql.connection.cursor()
        cur.execute("""
            SELECT
                c.*,
                a.first_name AS advocate_first_name,
                a.last_name AS advocate_last_name
            FROM complaints c
            LEFT JOIN advocates a ON c.assigned_advocate_id = a.id
            WHERE c.complaint_id = %s
        """, (complaint_id,))
        case_details = cur.fetchone()

        if not case_details:
            cur.close()
            return None, None, None, None

        cur.execute("""
            SELECT * FROM case_documents
            WHERE complaint_id = %s
            ORDER BY uploaded_at DESC
        """, (complaint_id,))
        new_documents = cur.fetchall()

        cur.execute("""
            SELECT * FROM case_updates
            WHERE complaint_id = %s
            ORDER BY created_at ASC
        """, (complaint_id,))
        case_updates = cur.fetchall()

        cur.close()
        return case_details, new_documents, case_updates, None

    except Exception as e:
        return None, None, None, str(e)


def get_advocate_workspace(mysql, complaint_id, advocate_id):
    try:
        cur = mysql.connection.cursor()
        cur.execute("""
            SELECT private_notes, checklist_json, last_saved
            FROM advocate_case_workspace
            WHERE complaint_id = %s AND advocate_id = %s
        """, (complaint_id, advocate_id))
        workspace = cur.fetchone()
        cur.close()
        return workspace, None
    except Exception as e:
        return None, str(e)


def save_advocate_workspace(mysql, complaint_id, advocate_id, notes, checklist_json_str):
    try:
        cur = mysql.connection.cursor()
        cur.execute("""
            REPLACE INTO advocate_case_workspace 
            (complaint_id, advocate_id, private_notes, checklist_json)
            VALUES (%s, %s, %s, %s)
        """, (complaint_id, advocate_id, notes, checklist_json_str))
        mysql.connection.commit()
        cur.close()
        return True, None
    except Exception as e:
        mysql.connection.rollback()
        return False, str(e)


def save_case_document(mysql, complaint_id, user_id, role, file_path, file_name, description):
    try:
        cur = mysql.connection.cursor()
        cur.execute("""
            INSERT INTO case_documents (complaint_id, uploaded_by_id, uploader_role, file_path, file_name, description)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (complaint_id, user_id, role, file_path, file_name, description))
        
        cur.execute("""
            SELECT citizen_id, assigned_advocate_id, petition_title 
            FROM complaints WHERE complaint_id = %s
        """, (complaint_id,))
        case_info = cur.fetchone()
        
        mysql.connection.commit()
        cur.close()
        return case_info, None
    except Exception as e:
        mysql.connection.rollback()
        return None, str(e)


def manual_case_assignment(mysql, complaint_id, advocate_id):
    try:
        cur = mysql.connection.cursor()
        
        cur.execute("SELECT assigned_advocate_id, citizen_id, petition_title FROM complaints WHERE complaint_id = %s", (complaint_id,))
        case = cur.fetchone()

        if not case:
            cur.close()
            return None, "Complaint not found."

        if case['assigned_advocate_id'] is not None:
            cur.close()
            return None, "Complaint is already assigned."
            
        cur.execute("""
            UPDATE complaints 
            SET assigned_advocate_id = %s, status = 'Assigned' 
            WHERE complaint_id = %s
        """, (advocate_id, complaint_id))
        
        mysql.connection.commit()
        cur.close()
        return case, None
    except Exception as e:
        mysql.connection.rollback()
        return None, str(e)
