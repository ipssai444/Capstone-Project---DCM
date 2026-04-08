import re

with open("c:/Users/Pavan Sri Sai/Downloads/CAPSTONEF/app.py", "r", encoding="utf-8") as f:
    content = f.read()

pattern = re.compile(r"@app\.route\('/submit-complaint', methods=\['POST'\]\)\n@login_required\('citizen'\)\ndef submit_complaint\(\):.*?(?=\n@app\.route\('/download-document)", re.DOTALL)

# Use raw string to avoid escaping issues in re.sub
new_code = r"""@app.route('/submit-complaint', methods=['POST'])
@login_required('citizen')
def submit_complaint():
    form = request.form
    files = request.files.getlist('files[]')
    citizen_id = session['user_id']

    doc_paths = []
    UPLOAD_FOLDER = os.path.join(app.root_path, 'secure_uploads')
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    
    for f in files:
        if f and f.filename != '':
            try:
                if f.filename.lower().endswith('.pdf'):
                    filename = secure_filename(f.filename)
                    save_path = os.path.join(UPLOAD_FOLDER, filename)
                    f.save(save_path)
                    doc_paths.append('secure_uploads/' + filename) 
            except Exception as e:
                 flash(f"Error saving file {f.filename}: {str(e)}", 'error')
                 
    document_types = ','.join(request.form.getlist('documentTypes[]'))
    
    case_category = form.get('caseCategory')
    case_priority = form.get('priority')
    relief_type = form.get('reliefType')
    monetary_value = form.get('monetaryValue')
    monetary_value_db = monetary_value if monetary_value else None
    case_type = form.get('caseType')
    generated_case_number = generate_case_number(case_type)
    
    resp_age = form.get('respondentAge')
    resp_age_db = int(resp_age) if resp_age and resp_age.isdigit() else None

    # Retrieve all the native DB variables exactly matching eCourts payload
    try:
        cur = mysql.connection.cursor()
        cur.execute(\"\"\"
            INSERT INTO complaints (
                citizen_id, case_type, category, state_jurisdiction, district_jurisdiction, court_establishment,
                petitioner_age, petitioner_gender, petitioner_address,
                respondent_name, respondent_type, respondent_age, respondent_gender, 
                respondent_state, respondent_district, respondent_address, respondent_phone, respondent_email,
                petition_title, cause_of_action, date_of_cause_of_action, petition_description,
                act_law, relevant_sections, relief_type, monetary_value, priority,
                document_paths, document_types, signature_method, case_number
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            \"\"\",
            (
                citizen_id, case_type, case_category,
                form.get('stateJurisdiction'), form.get('districtJurisdiction'), form.get('courtEstablishment'),
                form.get('petitionerAge'), form.get('petitionerGender'), form.get('petitionerAddress'),
                form.get('respondentName'), form.get('respondentType'), resp_age_db, form.get('respondentGender'),
                form.get('respondentState'), form.get('respondentDistrict'), form.get('respondentAddress'),
                form.get('respondentPhone'), form.get('respondentEmail'),
                form.get('petitionTitle'), form.get('causeOfAction'), form.get('dateOfCauseOfAction'), form.get('petitionDescription'),
                form.get('actLaw'), form.get('relevantSections'), relief_type, monetary_value_db, case_priority,
                ','.join(doc_paths), document_types, form.get('signatureMethod'), generated_case_number
            )
        )
        mysql.connection.commit()
        new_complaint_id = cur.lastrowid
        cur.close()
        
        log_action(citizen_id, 'CASE_NUMBER_GENERATED', 'COMPLAINTS', new_complaint_id, None, {'case_number': generated_case_number})

        assigned_id, message = recommend_and_assign_advocate(
            new_complaint_id, case_category, monetary_value_db, case_priority
        )
        
        if assigned_id:
            import re
            score_match = re.search(r'Score: (\d+\.\d{2})', message)
            display_score = score_match.group(1) if score_match else "N/A"
            flash(f'Case Submitted! E-Filing ID is {generated_case_number}. Automatically assigned to Advocate ID {assigned_id} (ACT Score: {display_score}).', 'success')
        else:
            flash(f'Case Submitted! Assignment is pending manual review.', 'warning')
            
        return redirect(url_for('citizen_dashboard'))

    except Exception as e:
        mysql.connection.rollback()
        flash(f"An error occurred during realistic e-filing: {str(e)}", 'error')
        print(f"Database Insertion Error: {e}")
        return redirect(url_for('file_complaint'))
"""

new_file_content = pattern.sub(new_code.replace('\\', '\\\\'), content)

with open("c:/Users/Pavan Sri Sai/Downloads/CAPSTONEF/app.py", "w", encoding="utf-8") as f:
    f.write(new_file_content)

print(f"Successfully replaced submit route block. Replaced {len(content) - len(new_file_content)} chars difference.")
