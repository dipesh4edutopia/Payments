from flask import Blueprint, request
from src.userController import register_user, login_user, get_user_by_phone, update_user, delete_user
from src.authMiddleware import authenticate_jwt as authenticate_jwt_user, role_required

user_bp = Blueprint('user', __name__)

@user_bp.route('/api/users/register', methods=['POST'])
def register():
    """User registration endpoint"""
    data = request.get_json()
    return register_user(data)

@user_bp.route('/api/users/login', methods=['POST'])
def login():
    """User login endpoint"""
    return login_user()

@user_bp.route('/api/users/phone/<phone>', methods=['GET'])
@authenticate_jwt_user
@role_required('admin')
def get_by_phone(phone):
    """Get user by phone number (admin only)"""
    return get_user_by_phone(phone)

@user_bp.route('/api/users/<user_id>', methods=['PUT'])
@authenticate_jwt_user
@role_required('user', 'admin')
def update(user_id):
    return update_user(user_id, request.get_json())

@user_bp.route('/api/users/<user_id>', methods=['DELETE'])
@authenticate_jwt_user
@role_required('user', 'admin')
def delete(user_id):
    return delete_user(user_id)

