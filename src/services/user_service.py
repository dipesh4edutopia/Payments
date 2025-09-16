"""
User service for the psychology booking system.
Contains business logic for user management, authentication, and credit operations.
Consolidates functionality from the original userController.py.
"""

import logging
import datetime
from typing import Optional, Tuple
from werkzeug.security import generate_password_hash, check_password_hash
import bcrypt
from supabase import Client

from ..config import get_supabase_client
from ..utils.error_handler import (
    NotFoundError, ValidationError, AuthenticationError, 
    InsufficientCreditsError, DatabaseError
)

logger = logging.getLogger(__name__)

class UserService:
    """Service class for user-related operations"""
    
    def __init__(self, db_client: Optional[Client] = None):
        """Initialize UserService with optional database client"""
        self.db = db_client or get_supabase_client()
    
    def authenticate_user(self, email: str, password: str) -> Tuple[dict, str]:
        """Authenticate user and return user data and JWT token"""
        try:
            # Get user by email
            result = self.db.table('users').select('*').eq('email', email.lower()).execute()
            
            if not result.data:
                logger.warning(f"auth_fail: user_not_found email={email}")
                raise AuthenticationError("Invalid email or password")
            
            user = result.data[0]
            
            if not user.get('is_verified'):
                logger.warning(f"auth_fail: not_verified email={email}")
                raise AuthenticationError("Account not verified. Please check your email.")
            
            # Verify password (support PBKDF2 and legacy bcrypt)
            stored_hash = user.get('password_hash', '') or ''
            # If bcrypt hash (prefixes like $2b$, $2a$, $2y$), verify with bcrypt
            if stored_hash.startswith(('$2b$', '$2a$', '$2y$')):
                logger.info(f"auth_info: scheme=bcrypt email={email}")
                try:
                    if not bcrypt.checkpw(password.encode('utf-8'), stored_hash.encode('utf-8')):
                        logger.warning(f"auth_fail: bcrypt_mismatch email={email}")
                        raise AuthenticationError("Invalid email or password")
                    # Successful legacy bcrypt login: rehash to PBKDF2 for consistency
                    new_hash = generate_password_hash(password, method="pbkdf2:sha256", salt_length=16)
                    try:
                        self.db.table('users').update({
                            'password_hash': new_hash,
                            'updated_at': datetime.datetime.utcnow().isoformat()
                        }).eq('id', user['id']).execute()
                        logger.info(f"auth_info: migrated_bcrypt_to_pbkdf2 email={email}")
                    except Exception:
                        # Non-fatal if rehash update fails; proceed with login
                        logger.warning(f"auth_warn: migrate_failed email={email}")
                except Exception:
                    # Treat any bcrypt verification issues as invalid credentials
                    logger.warning(f"auth_fail: bcrypt_error email={email}")
                    raise AuthenticationError("Invalid email or password")
            else:
                # Default path expects Werkzeug PBKDF2-formatted hashes (e.g., pbkdf2:sha256:...$salt$hash)
                if ':' not in stored_hash or '$' not in stored_hash:
                    # Treat malformed/unsupported hashes as invalid credentials
                    logger.warning(f"auth_fail: malformed_hash email={email}")
                    raise AuthenticationError("Invalid email or password")
                try:
                    if not check_password_hash(stored_hash, password):
                        logger.warning(f"auth_fail: pbkdf2_mismatch email={email}")
                        raise AuthenticationError("Invalid email or password")
                except ValueError:
                    # Map OpenSSL/HMAC errors (e.g., "digital envelope routines: unsupported") to auth failure
                    logger.warning(f"auth_fail: pbkdf2_value_error email={email}")
                    raise AuthenticationError("Invalid email or password")
            
            # Remove sensitive data from response
            user.pop('password_hash', None)
            
            logger.info(f"User authenticated successfully: {email}")
            return user, "jwt_token_placeholder"  # JWT generation would be handled by auth middleware
            
        except Exception as e:
            logger.error(f"Authentication error: {str(e)}")
            raise
    
    def create_user(self, username: str, email: str, password: str, mobile_number: Optional[str] = None, role: str = "user") -> dict:
        """Create a new user with validation"""
        try:
            # Validate input
            if not username or len(username.strip()) == 0:
                raise ValidationError("Username is required")
            
            if not email or len(email.strip()) == 0:
                raise ValidationError("Email is required")
            
            if not password or len(password) < 8:
                raise ValidationError("Password must be at least 8 characters long")
            
            # Check if user already exists
            existing_user = self.db.table('users').select('id').eq('email', email.lower()).execute()
            if existing_user.data:
                raise ValidationError(f"User with email {email} already exists")
            
            # Check if username already exists
            existing_username = self.db.table('users').select('id').eq('username', username).execute()
            if existing_username.data:
                raise ValidationError(f"Username {username} already exists")
            
            # Hash password (pin algorithm for consistency across environments)
            password_hash = generate_password_hash(password, method="pbkdf2:sha256", salt_length=16)
            
            # Prepare user data (based on actual schema)
            user_data = {
                'username': username,
                'email': email.lower(),
                'password_hash': password_hash,
                'role': role,
                'is_verified': False
            }
            
            # Insert user into database
            result = self.db.table('users').insert(user_data).execute()
            
            if not result.data:
                raise DatabaseError("Failed to create user")
            
            logger.info(f"User created successfully: {email}")
            
            # Remove sensitive data from response
            created_user = result.data[0]
            created_user.pop('password_hash', None)
            return created_user
            
        except Exception as e:
            logger.error(f"Error creating user: {str(e)}")
            raise
    
    def get_user_by_id(self, user_id: int) -> dict:
        """Get user by ID"""
        try:
            result = self.db.table('users').select('*').eq('id', user_id).execute()
            
            if not result.data:
                raise NotFoundError("User", user_id)
            
            user = result.data[0]
            user.pop('password_hash', None)  # Remove sensitive data
            return user
            
        except Exception as e:
            logger.error(f"Error getting user by ID {user_id}: {str(e)}")
            raise
    
    def get_user_by_email(self, email: str) -> dict:
        """Get user by email"""
        try:
            result = self.db.table('users').select('*').eq('email', email.lower()).execute()
            
            if not result.data:
                raise NotFoundError("User")
            
            user = result.data[0]
            user.pop('password_hash', None)  # Remove sensitive data
            return user
            
        except Exception as e:
            logger.error(f"Error getting user by email {email}: {str(e)}")
            raise
    
    def get_user_by_phone(self, phone: str) -> dict:
        """Get user by mobile number (using username field as phone storage)"""
        try:
            # Note: Using username field to store phone numbers due to schema limitations
            result = self.db.table('users').select('*').eq('username', phone).execute()
            
            if not result.data:
                raise NotFoundError("User")
            
            user = result.data[0]
            user.pop('password_hash', None)  # Remove sensitive data
            return user
            
        except Exception as e:
            logger.error(f"Error getting user by phone {phone}: {str(e)}")
            raise
    
    def update_user(self, user_id: int, update_data: dict) -> dict:
        """Update user information"""
        try:
            # Check if user exists
            existing_user = self.get_user_by_id(user_id)
            
            # Allowed fields for update (based on actual schema)
            allowed_fields = ['email', 'password', 'is_verified', 'role', 'username']
            filtered_data = {k: v for k, v in update_data.items() if k in allowed_fields}
            
            if not filtered_data:
                raise ValidationError("No valid fields to update")
            
            # Hash password if provided (pin algorithm)
            if 'password' in filtered_data:
                filtered_data['password_hash'] = generate_password_hash(
                    filtered_data.pop('password'), method="pbkdf2:sha256", salt_length=16
                )
            
            # Normalize email if provided
            if 'email' in filtered_data and isinstance(filtered_data['email'], str):
                filtered_data['email'] = filtered_data['email'].strip().lower()

            # Add updated timestamp
            filtered_data['updated_at'] = datetime.datetime.utcnow().isoformat()
            
            # Update user in database
            result = self.db.table('users').update(filtered_data).eq('id', user_id).execute()
            
            if not result.data:
                raise DatabaseError("Failed to update user")
            
            logger.info(f"User updated successfully: {user_id}")
            
            # Remove sensitive data from response
            updated_user = result.data[0]
            updated_user.pop('password_hash', None)
            return updated_user
            
        except Exception as e:
            logger.error(f"Error updating user {user_id}: {str(e)}")
            raise
    
    def delete_user(self, user_id: int) -> bool:
        """Delete user"""
        try:
            # Check if user exists
            self.get_user_by_id(user_id)
            
            # Delete user from database
            result = self.db.table('users').delete().eq('id', user_id).execute()
            
            if not result.data:
                raise DatabaseError("Failed to delete user")
            
            logger.info(f"User deleted successfully: {user_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting user {user_id}: {str(e)}")
            raise
    
    def get_user_credits(self, user_id: int) -> float:
        """Get user's current credit balance (credits field not in schema - returns 0)"""
        try:
            # Note: credits field doesn't exist in current schema
            # This is a placeholder implementation
            logger.warning(f"Credits field not implemented in schema for user {user_id}")
            return 0.0
            
        except Exception as e:
            logger.error(f"Error getting user credits for {user_id}: {str(e)}")
            raise
    
    def update_user_credits(self, user_id: int, credit_amount: float) -> float:
        """Update user credits by adding the specified amount (credits field not in schema)"""
        try:
            # Note: credits field doesn't exist in current schema
            # This is a placeholder implementation
            logger.warning(f"Credits field not implemented in schema for user {user_id}")
            return 0.0
            
        except Exception as e:
            logger.error(f"Error updating user credits for {user_id}: {str(e)}")
            raise
    
    def verify_user(self, user_id: int) -> dict:
        """Mark user as verified"""
        try:
            return self.update_user(user_id, {'is_verified': True})
            
        except Exception as e:
            logger.error(f"Error verifying user {user_id}: {str(e)}")
            raise

    def is_user_premium(self, user_id) -> dict:
        """Checks if a user is premium from any source - DEPRECATED: Use PremiumService instead"""
        from ..services.premium_service import PremiumService
        
        logger.warning("UserService.is_user_premium is deprecated. Use PremiumService.is_user_premium instead.")
        premium_service = PremiumService(self.db)
        return premium_service.is_user_premium(user_id)
