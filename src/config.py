"""
Centralized configuration for the psychology booking system.
Consolidates database and application settings management.
"""

import os
import logging
from typing import Optional
from dotenv import load_dotenv
from supabase import create_client, Client

logger = logging.getLogger(__name__)

class Settings:
    """Application settings with environment variable support"""
    
    def __init__(self):
        self._load_environment()
    
    def _load_environment(self) -> None:
        """Load environment variables from .env file"""
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        dotenv_path = os.path.join(project_root, '.env')
        load_dotenv(dotenv_path=dotenv_path, verbose=True)
        logger.info(f"Environment variables loaded from: {dotenv_path}")
    
    # Database Settings
    @property
    def supabase_url(self) -> Optional[str]:
        return os.environ.get("SUPABASE_URL")
    
    @property
    def supabase_key(self) -> Optional[str]:
        return os.environ.get("SUPABASE_KEY")
    
    @property
    def supabase_service_key(self) -> Optional[str]:
        return os.environ.get("SUPABASE_SERVICE_KEY")
    
    # JWT Settings
    @property
    def jwt_secret_key(self) -> str:
        return os.environ.get("JWT_SECRET_KEY", "your-secret-key-here")
    
    @property
    def jwt_algorithm(self) -> str:
        return os.environ.get("JWT_ALGORITHM", "HS256")
    
    # Application Settings
    @property
    def debug(self) -> bool:
        return os.environ.get("DEBUG", "False").lower() in ("true", "1", "yes")
    
    @property
    def page_size(self) -> int:
        return int(os.environ.get("PAGE_SIZE", "5"))
    
    @property
    def admin_email(self) -> Optional[str]:
        return os.environ.get("ADMIN_EMAIL")
    
    @property
    def admin_password(self) -> Optional[str]:
        return os.environ.get("ADMIN_PASSWORD")
    
    # Razorpay Settings
    @property
    def razorpay_key_id(self) -> Optional[str]:
        return os.environ.get("RAZORPAY_KEY_ID")
    
    @property
    def razorpay_key_secret(self) -> Optional[str]:
        return os.environ.get("RAZORPAY_KEY_SECRET")
    
    # SMS/Bhash Settings
    @property
    def bhash_user(self) -> Optional[str]:
        return os.environ.get("BHASH_USER")
    
    @property
    def bhash_pass(self) -> Optional[str]:
        return os.environ.get("BHASH_PASS")
    
    @property
    def bhash_sender(self) -> Optional[str]:
        return os.environ.get("BHASH_SENDER")
    
    # SMTP Settings
    @property
    def smtp_server(self) -> Optional[str]:
        return os.environ.get("SMTP_SERVER")
    
    @property
    def smtp_port(self) -> int:
        return int(os.environ.get("SMTP_PORT", "587"))
    
    @property
    def smtp_user(self) -> Optional[str]:
        return os.environ.get("SMTP_USER")
    
    @property
    def smtp_username(self) -> Optional[str]:
        return os.environ.get("SMTP_USER")  # Alias for backward compatibility
    
    @property
    def smtp_password(self) -> Optional[str]:
        return os.environ.get("SMTP_PASSWORD")
    
    @property
    def smtp_from(self) -> Optional[str]:
        return os.environ.get("SMTP_FROM")
    
    @property
    def smtp_use_tls(self) -> bool:
        return os.environ.get("SMTP_USE_TLS", "True").lower() in ("true", "1", "yes")
    
    # Flask Settings
    @property
    def flask_env(self) -> str:
        return os.environ.get("FLASK_ENV", "development")
    
    @property
    def flask_debug(self) -> bool:
        return os.environ.get("FLASK_DEBUG", "False").lower() in ("true", "1", "yes")

class DatabaseConfig:
    """Centralized database configuration and connection management"""
    
    def __init__(self):
        self._supabase_client: Optional[Client] = None
        self._supabase_service_client: Optional[Client] = None
        self._initialized = False
        self.settings = Settings()
    
    def initialize(self) -> None:
        """Initialize database connections with proper error handling"""
        if self._initialized:
            return
            
        try:
            supabase_url = self.settings.supabase_url
            supabase_key = self.settings.supabase_key
            supabase_service_key = self.settings.supabase_service_key
            
            if not supabase_url or not supabase_key:
                raise ValueError(
                    "Missing required environment variables: SUPABASE_URL and SUPABASE_KEY must be set"
                )
            
            # Create public client
            self._supabase_client = create_client(supabase_url, supabase_key)
            logger.info("Supabase public client initialized successfully")
            
            # Create service client if service key is available
            if supabase_service_key:
                self._supabase_service_client = create_client(supabase_url, supabase_service_key)
                logger.info("Supabase service client initialized successfully")
            else:
                logger.warning("SUPABASE_SERVICE_KEY not found. Admin operations may be limited.")
            
            self._initialized = True
            
        except Exception as e:
            logger.error(f"Failed to initialize database connections: {str(e)}")
            raise
    
    def get_client(self) -> Client:
        """Get the public Supabase client"""
        if not self._initialized:
            self.initialize()
        
        if self._supabase_client is None:
            raise RuntimeError("Supabase client not initialized. Check your environment variables.")
        
        return self._supabase_client
    
    def get_service_client(self) -> Client:
        """Get the service role Supabase client for admin operations"""
        if not self._initialized:
            self.initialize()
        
        if self._supabase_service_client is None:
            raise RuntimeError("Supabase service client not initialized. Check SUPABASE_SERVICE_KEY.")
        
        return self._supabase_service_client

# Global instances
settings = Settings()
db_config = DatabaseConfig()

# Backward compatibility functions (to replace the old database_config.py)
def get_supabase_client() -> Client:
    """Get the public Supabase client (backward compatible)"""
    return db_config.get_client()

def get_supabase_service_client() -> Client:
    """Get the service role Supabase client (backward compatible)"""
    return db_config.get_service_client()
