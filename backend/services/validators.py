def validate_job_data(data):
    
    errors = {}
    
    if not data.get('title'):
        errors['title'] = 'Title is required.'
        
    if not data.get('company'):
        errors['company'] = 'Company is required.'

    if not data.get('column_id'):
        errors['column_id'] = 'Column ID is required.'
    
    salary = data.get('salary')
    if salary:
        
        try:
            int(salary)
            
        except ValueError:
            errors['salary'] = 'Salary must be a number.'
            
    return errors


MAX_RESUME_SIZE = 5 * 1024 * 1024


def validate_resume_pdf(uploaded_file):
    if uploaded_file is None:
        return None

    if uploaded_file.size > MAX_RESUME_SIZE:
        return 'Resume PDF must be 5 MiB or smaller.'

    if not uploaded_file.name.lower().endswith('.pdf'):
        return 'Resume must be a PDF file.'

    header = uploaded_file.read(1024)
    uploaded_file.seek(0)
    if b'%PDF-' not in header:
        return 'The uploaded file does not appear to be a PDF.'

    return None