from flask import Blueprint
from src.breakController import (
    add_psychologist_break,
    get_psychologist_breaks,
    delete_psychologist_break
)
from src.utils.auth import authenticate_jwt_user, role_required

break_bp = Blueprint('break_bp', __name__)

@break_bp.route('/api/break/add', methods=['POST'])
@authenticate_jwt_user
@role_required('psychologist')
def add_break():
    return add_psychologist_break()

@break_bp.route('/api/break', methods=['GET'])
@authenticate_jwt_user
@role_required('psychologist')
def get_breaks():
    return get_psychologist_breaks()

@break_bp.route('/api/break/delete/<break_id>', methods=['DELETE'])
@authenticate_jwt_user
@role_required('psychologist')
def delete_break(break_id):
    return delete_psychologist_break(break_id)
