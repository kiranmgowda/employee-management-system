from flask import Flask, render_template, request, jsonify, redirect, url_for
from flask_pymongo import PyMongo
from bson.objectid import ObjectId
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from werkzeug.security import check_password_hash, generate_password_hash
import datetime
import logging

logging.basicConfig(
    filename='app.log',
    level=logging.INFO,
    format='%(asctime)s %(levelname)s: %(message)s'
)

app = Flask(__name__)
app.config["MONGO_URI"] = "mongodb://localhost:27017/ems"
app.config["JWT_SECRET_KEY"] = "your-secret-key-change-this"
app.config["SECRET_KEY"] = "your-secret-key-for-sessions"

mongo = PyMongo(app)
jwt = JWTManager(app)
CORS(app)

try:
    mongo.db.employees.create_index("email", unique=True)
    logging.info("Created index on employees.email (unique)")
except Exception as e:
    logging.warning(f"Email index not created or already exists: {str(e)}")

ADMIN_USERS = {
    "admin": generate_password_hash("admin123"),
    "hr": generate_password_hash("hr123")
}

def validate_employee(data):
    """Validate employee data for add/update operations."""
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

# ROUTES

@app.route("/")
def index():
    """Redirect to login page."""
    return render_template("login.html")

@app.route("/login")
def login_page():
    """Display login form."""
    return render_template("login.html")

@app.route("/api/login", methods=["POST"])
def login():
    """Authenticate user and return JWT token."""
    try:
        data = request.json
        username = data.get("username")
        password = data.get("password")
        logging.info(f"Login attempt for user: {username}")

        if username in ADMIN_USERS and check_password_hash(ADMIN_USERS[username], password):
            access_token = create_access_token(
                identity=username,
                expires_delta=datetime.timedelta(hours=24)
            )
            logging.info(f"User '{username}' logged in successfully.")
            return jsonify({
                "access_token": access_token,
                "username": username,
                "message": "Login successful"
            }), 200
        else:
            logging.warning(f"Failed login for user '{username}'. Invalid credentials.")
            return jsonify({"error": "Invalid credentials"}), 401
    except Exception as e:
        logging.error(f"Login error: {str(e)}")
        return jsonify({"error": "Login failed due to server error"}), 500

@app.route("/api/logout", methods=["POST"])
@jwt_required()
def logout():
    """Log out user (JWT token invalidation handled client-side)."""
    try:
        user = get_jwt_identity()
        logging.info(f"User '{user}' logged out.")
        return jsonify({"message": "Logged out successfully"}), 200
    except Exception as e:
        logging.error(f"Logout error: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

@app.route("/dashboard")
def dashboard_page():
    """Display main dashboard after login."""
    return render_template("index.html")

@app.route("/api/employees", methods=["GET"])
@jwt_required()
def get_employees():
    """Get paginated and searchable list of employees."""
    try:
        user = get_jwt_identity()
        logging.info(f"User '{user}' accessed employee list.")
        
        page = int(request.args.get("page", 1))
        per_page = min(int(request.args.get("per_page", 10)), 50)  # Max 50 per page
        search = request.args.get("search", "").strip()
        
        query = {"deleted": {"$ne": True}}
        if search:
            query['$or'] = [
                {"name": {'$regex': search, '$options': 'i'}},
                {"email": {'$regex': search, '$options': 'i'}},
                {"department": {'$regex': search, '$options': 'i'}}
            ]
        
        skip = (page - 1) * per_page
        employees = []
        cursor = mongo.db.employees.find(query).skip(skip).limit(per_page).sort("name", 1)
        
        for emp in cursor:
            emp["_id"] = str(emp["_id"])
            employees.append(emp)
        
        total = mongo.db.employees.count_documents(query)
        return jsonify({
            "employees": employees,
            "total": total,
            "page": page,
            "per_page": per_page
        })
    except Exception as e:
        logging.error(f"Error in get_employees: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

@app.route("/api/employees", methods=["POST"])
@jwt_required()
def add_employee():
    """Add a new employee to the database."""
    try:
        data = request.json
        user = get_jwt_identity()
        
        # Validate input data
        errors = validate_employee(data)
        if errors:
            logging.warning(f"User '{user}' provided invalid employee data: {errors}")
            return jsonify({'error': errors}), 400
        
        # Check for duplicate email
        if mongo.db.employees.find_one({"email": data["email"], "deleted": {"$ne": True}}):
            logging.warning(f"User '{user}' tried to add employee with duplicate email: {data['email']}")
            return jsonify({'error': ["An employee with this email already exists."]}), 400
        
        # Add metadata
        data['created_by'] = user
        data['created_at'] = datetime.datetime.utcnow()
        data['deleted'] = False
        
        emp_id = mongo.db.employees.insert_one(data).inserted_id
        logging.info(f"User '{user}' added new employee: {data['name']} (ID: {emp_id})")
        return jsonify({"_id": str(emp_id), "message": "Employee added successfully"}), 201
    except Exception as e:
        logging.error(f"Error in add_employee: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

@app.route("/api/employees/<id>", methods=["PUT"])
@jwt_required()
def update_employee(id):
    """Update an existing employee."""
    try:
        data = request.json
        user = get_jwt_identity()
        
        # Validate input data
        errors = validate_employee(data)
        if errors:
            logging.warning(f"User '{user}' provided invalid employee data for update: {errors}")
            return jsonify({'error': errors}), 400
        
        # Check for duplicate email (excluding current employee)
        existing = mongo.db.employees.find_one({
            "email": data["email"], 
            "_id": {"$ne": ObjectId(id)}, 
            "deleted": {"$ne": True}
        })
        if existing:
            logging.warning(f"User '{user}' tried to update employee with duplicate email: {data['email']}")
            return jsonify({'error': ["An employee with this email already exists."]}), 400
        
        # Add metadata
        data['updated_by'] = user
        data['updated_at'] = datetime.datetime.utcnow()
        
        result = mongo.db.employees.update_one(
            {"_id": ObjectId(id)}, {"$set": data}
        )
        
        if result.matched_count:
            logging.info(f"User '{user}' updated employee ID: {id}")
            return jsonify({"message": "Employee updated successfully"})
        else:
            logging.warning(f"User '{user}' tried to update non-existent employee ID: {id}")
            return jsonify({"error": "Employee not found"}), 404
    except Exception as e:
        logging.error(f"Error in update_employee: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

@app.route("/api/employees/<id>", methods=["DELETE"])
@jwt_required()
def soft_delete_employee(id):
    """Soft delete an employee (mark as deleted)."""
    try:
        user = get_jwt_identity()
        
        result = mongo.db.employees.update_one(
            {"_id": ObjectId(id)},
            {"$set": {
                "deleted": True,
                "deleted_by": user,
                "deleted_at": datetime.datetime.utcnow()
            }}
        )
        
        if result.matched_count:
            logging.info(f"User '{user}' deleted employee ID: {id}")
            return jsonify({"message": "Employee deleted successfully"})
        else:
            logging.warning(f"User '{user}' tried to delete non-existent employee ID: {id}")
            return jsonify({"error": "Employee not found"}), 404
    except Exception as e:
        logging.error(f"Error in soft_delete_employee: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

@app.route("/api/employees/<id>/restore", methods=["POST"])
@jwt_required()
def restore_employee(id):
    """Restore a soft-deleted employee."""
    try:
        user = get_jwt_identity()
        
        result = mongo.db.employees.update_one(
            {"_id": ObjectId(id)},
            {"$unset": {"deleted": "", "deleted_by": "", "deleted_at": ""}}
        )
        
        if result.matched_count:
            logging.info(f"User '{user}' restored employee ID: {id}")
            return jsonify({"message": "Employee restored successfully"})
        else:
            logging.warning(f"User '{user}' tried to restore non-existent employee ID: {id}")
            return jsonify({"error": "Employee not found"}), 404
    except Exception as e:
        logging.error(f"Error in restore_employee: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

if __name__ == "__main__":
    app.run(debug=True)
