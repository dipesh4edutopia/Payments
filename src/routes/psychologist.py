from flask import Blueprint, request
from src.psychologistController import (
    create_psychologist, get_psychologist_by_id, update_psychologist, delete_psychologist,
    get_psychologists_by_language, get_psychologists_by_type
)
from src.authMiddleware import authenticate_jwt as authenticate_jwt_user, role_required

psychologist_bp = Blueprint('psychologist', __name__)

@psychologist_bp.route('/api/psychologists', methods=['POST'])
@authenticate_jwt_user
@role_required('admin', 'psychologist')
def create():
    return create_psychologist()

@psychologist_bp.route('/api/psychologists/<psychologist_id>', methods=['GET'])
@authenticate_jwt_user
@role_required('user', 'admin', 'psychologist')
def get_by_id(psychologist_id):
    return get_psychologist_by_id(psychologist_id)

@psychologist_bp.route('/api/psychologists/<psychologist_id>', methods=['PUT'])
@authenticate_jwt_user
@role_required('admin')
def update(psychologist_id):
    return update_psychologist(psychologist_id)

@psychologist_bp.route('/api/psychologists/<psychologist_id>', methods=['DELETE'])
@authenticate_jwt_user
@role_required('admin')
def delete(psychologist_id):
    return delete_psychologist(psychologist_id)

@psychologist_bp.route('/api/psychologists/language', methods=['GET'])
@authenticate_jwt_user
@role_required('user', 'admin', 'psychologist')
def by_language():
    return get_psychologists_by_language()

@psychologist_bp.route('/api/psychologists/type', methods=['GET'])
@authenticate_jwt_user
@role_required('user', 'admin', 'psychologist')
def by_type():
    return get_psychologists_by_type()