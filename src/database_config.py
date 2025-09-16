"""
DEPRECATED: This file is deprecated. Use src.config instead.
Maintained for backward compatibility only.
"""

import warnings
from .config import get_supabase_client, get_supabase_service_client

# Issue deprecation warning
warnings.warn(
    "database_config.py is deprecated. Use 'from src.config import get_supabase_client' instead.",
    DeprecationWarning,
    stacklevel=2
)

# Re-export functions for backward compatibility
__all__ = ['get_supabase_client', 'get_supabase_service_client']

