import math
from datetime import date

# --- Mock Database Interaction (Replace with Flask-SQLAlchemy or direct cursor calls later) ---

# In your final production system, this data would come from your OFFICER database table.
# For now, we simulate the required officer profile fields (Specialization, Experience, Limit).
# This helper function simulates what we currently use in app.py's ACT V2.0 logic.
def get_advocate_profile_stats(specialization_text):
    """
    Simulates retrieving an advocate's ACT profile data (Seniority and Pecuniary Limit).
    """
    # Simulate years of experience for seniority check (e.g., 5+ years is senior)
    # Since we can't query the full DB here, we'll assume a default check based on text presence.
    is_senior = 'senior' in specialization_text.lower() or 'property' in specialization_text.lower()
    
    return {
        # Senior officers handle 50 Lakhs, Junior/others handle 5 Lakhs (simulated)
        'pecuniary_limit': 5000000.00 if is_senior else 500000.00,
        # Seniority Multiplier (1.5x for senior)
        'seniority_multiplier': 1.5 if is_senior else 1.0 
    }

# --- ACT ALGORITHM CORE LOGIC ---

def run_act_assignment(db_cursor, complaint_id, category, monetary_value_rs, priority):
    """
    ACT Algorithm: Automated Context-Based Triage (V2.0)
    Scores all advocates and assigns the complaint to the best-fit person.
    
    :param db_cursor: MySQL cursor object for database interaction.
    :param complaint_id: The ID of the new complaint.
    :param category: The complaint's category (e.g., 'consumer-fraud').
    :param monetary_value_rs: The pecuniary value of the relief sought (or None).
    :param priority: The urgency level ('low', 'medium', 'high', 'urgent').
    :returns: (best_advocate_id, score, status_message)
    """
    
    # 1. Fetch all active advocates and their specialization/workload
    db_cursor.execute("""
        SELECT 
            a.id, 
            a.specialization,
            COUNT(c.complaint_id) AS current_workload
        FROM advocates a
        LEFT JOIN complaints c ON a.id = c.assigned_advocate_id AND c.status NOT IN ('Resolved', 'Closed')
        GROUP BY a.id, a.specialization
        ORDER BY current_workload ASC, a.id ASC
    """)
    advocates = db_cursor.fetchall()
    
    if not advocates:
        return None, 0, "No advocates registered for assignment."

    best_advocate = None
    best_score = -9999 
    
    category_lower = category.lower()
    monetary_value = float(monetary_value_rs) if monetary_value_rs else 0.0

    # Define Priority Score Bonuses (RULE 3)
    priority_scores = {
        'urgent': 10,
        'high': 5,
        'medium': 1,
        'low': 0
    }
    urgency_bonus = priority_scores.get(priority.lower(), 0)
    
    for adv in advocates:
        adv_id = adv['id']
        workload = adv['current_workload']
        specialization_text = adv['specialization'].lower()
        score = 0
        
        # Get ACT Profile Stats (Simulated RULE 5 & Pecuniary Limit)
        adv_stats = get_advocate_profile_stats(specialization_text)
        pecuniary_limit = adv_stats['pecuniary_limit']
        seniority_multiplier = adv_stats['seniority_multiplier']
        
        # --- Scoring Rule 1: Specialization Match (Weight: +20) ---
        if category_lower in specialization_text:
            score += 20
        
        # --- Scoring Rule 2: Pecuniary Competency Match (Weight: +15) ---
        if monetary_value > 0:
            if monetary_value <= pecuniary_limit:
                score += 15 # Perfect match
            elif monetary_value <= pecuniary_limit * 2:
                score += 5  # Stretch assignment
            else:
                score -= 10 # Penalty (Too big)
        else:
            score += 5 # Non-monetary case bonus

        # --- Scoring Rule 3: Urgency Bonus (Weight: +0 to +10) ---
        score += urgency_bonus 

        # --- Scoring Rule 4: Workload Penalty (Weight: -2 per case) ---
        score -= (workload * 2) 
        
        # --- Scoring Rule 5: Seniority Multiplier (Applied Last) ---
        score *= seniority_multiplier
        
        if score > best_score:
            best_score = score
            best_advocate = adv_id

    # 2. Final Assignment
    if best_advocate is None:
        best_advocate = advocates[0]['id'] # Fallback to lowest workload advocate

    return best_advocate, best_score, priority