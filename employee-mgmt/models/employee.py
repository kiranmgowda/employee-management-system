from flask import jsonify, current_app
from bson.objectid import ObjectId
import datetime
from utils.validator import validate_employee
import logging

def get_employees(request, user):
    try:
        page = int(request.args.get("page", 1))
        per_page = min(int(request.args.get("per_page", 10)), 50)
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
        mongo = current_app.extensions['pymongo']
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

def add_employee(request, user):
    try:
        data = request.json
        errors = validate_employee(data)
        if errors:
            logging.warning(f"User '{user}' provided invalid employee data: {errors}")
            return jsonify({'error': errors}), 400

        mongo = current_app.extensions['pymongo']
        if mongo.db.employees.find_one({"email": data["email"], "deleted": {"$ne": True}}):
            return jsonify({'error': ["An employee with this email already exists."]}), 400

        data['created_by'] = user
        data['created_at'] = datetime.datetime.utcnow()
        data['deleted'] = False
        emp_id = mongo.db.employees.insert_one(data).inserted_id
        logging.info(f"User '{user}' added new employee: {data['name']} (ID: {emp_id})")
        return jsonify({"_id": str(emp_id), "message": "Employee added successfully"}), 201
    except Exception as e:
        logging.error(f"Error in add_employee: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

def update_employee(id, request, user):
    try:
        data = request.json
        errors = validate_employee(data)
        if errors:
            return jsonify({'error': errors}), 400

        mongo = current_app.extensions['pymongo']
        existing = mongo.db.employees.find_one({
            "email": data["email"],
            "_id": {"$ne": ObjectId(id)},
            "deleted": {"$ne": True}
        })
        if existing:
            return jsonify({'error': ["An employee with this email already exists."]}), 400

        data['updated_by'] = user
        data['updated_at'] = datetime.datetime.utcnow()
        result = mongo.db.employees.update_one(
            {"_id": ObjectId(id)}, {"$set": data}
        )
        if result.matched_count:
            return jsonify({"message": "Employee updated successfully"})
        else:
            return jsonify({"error": "Employee not found"}), 404
    except Exception as e:
        logging.error(f"Error in update_employee: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

def soft_delete_employee(id, user):
    try:
        mongo = current_app.extensions['pymongo']
        result = mongo.db.employees.update_one(
            {"_id": ObjectId(id)},
            {"$set": {
                "deleted": True,
                "deleted_by": user,
                "deleted_at": datetime.datetime.utcnow()
            }}
        )
        if result.matched_count:
            return jsonify({"message": "Employee deleted successfully"})
        else:
            return jsonify({"error": "Employee not found"}), 404
    except Exception as e:
        logging.error(f"Error in soft_delete_employee: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500

def restore_employee(id, user):
    try:
        mongo = current_app.extensions['pymongo']
        result = mongo.db.employees.update_one(
            {"_id": ObjectId(id)},
            {"$unset": {"deleted": "", "deleted_by": "", "deleted_at": ""}}
        )
        if result.matched_count:
            return jsonify({"message": "Employee restored successfully"})
        else:
            return jsonify({"error": "Employee not found"}), 404
    except Exception as e:
        logging.error(f"Error in restore_employee: {str(e)}")
        return jsonify({"error": "Internal server error"}), 500