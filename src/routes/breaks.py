from flask import Blueprint
from src.breaksController import (
    add_psychologist_break,
    get_psychologist_breaks,
    delete_psychologist_break
)
from src.authMiddleware import authenticate_jwt as authenticate_jwt_user, role_required

breaks_bp = Blueprint('breaks_bp', __name__)

@breaks_bp.route('/api/breaks/add', methods=['POST'])
@authenticate_jwt_user
@role_required('psychologist')
def add_break():
    return add_psychologist_break()

@breaks_bp.route('/api/breaks', methods=['GET'])
@authenticate_jwt_user
@role_required('psychologist')
def get_breaks():
    return get_psychologist_breaks()

@breaks_bp.route('/api/breaks/delete/<break_id>', methods=['DELETE'])
@authenticate_jwt_user
@role_required('psychologist')
def delete_break(break_id):
    return delete_psychologist_break(break_id)
