from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.employee import (
    get_employees, add_employee, update_employee,
    soft_delete_employee, restore_employee
)

employee_bp = Blueprint('employee_bp', _name_)

@employee_bp.route("/api/employees", methods=["GET"])
@jwt_required()
def route_get_employees():
    return get_employees(request, get_jwt_identity())

@employee_bp.route("/api/employees", methods=["POST"])
@jwt_required()
def route_add_employee():
    return add_employee(request, get_jwt_identity())

@employee_bp.route("/api/employees/<id>", methods=["PUT"])
@jwt_required()
def route_update_employee(id):
    return update_employee(id, request, get_jwt_identity())

@employee_bp.route("/api/employees/<id>", methods=["DELETE"])
@jwt_required()
def route_soft_delete_employee(id):
    return soft_delete_employee(id, get_jwt_identity())

@employee_bp.route("/api/employees/<id>/restore", methods=["POST"])
@jwt_required()
def route_restore_employee(id):
    return restore_employee(id, get_jwt_identity())