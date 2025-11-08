def validate_employee(data):
    errors = []
    if not data.get('name') or len(data['name'].strip()) < 2:
        errors.append("Name is required and should have at least 2 characters.")

    if not data.get('email') or '@' not in data['email']:
        errors.append("Valid email is required.")

    if not data.get('position') or len(data['position'].strip()) < 2:
        errors.append("Position is required.")

    if 'department' in data and data['department'] and len(data['department'].strip()) < 2:
        errors.append("Department should have at least 2 characters if provided.")

    if not data.get('salary'):
        errors.append("Salary is required.")
    else:
        try:
            salary = float(data['salary'])
            if salary < 0:
                errors.append("Salary must be a positive number.")
        except ValueError:
            errors.append("Salary must be a numeric value.")

    return errors