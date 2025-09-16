import os
import logging
from google.oauth2 import service_account
import google.auth.transport.requests

logger = logging.getLogger(__name__)

def get_google_access_token():
    """Generates a Google API access token from a service account file."""
    try:
        service_account_file = os.getenv('GOOGLE_SERVICE_ACCOUNT_FILE')
        if not service_account_file or not os.path.exists(service_account_file):
            logger.error(f"Google service account file not found at path: {service_account_file}")
            return None

        creds = service_account.Credentials.from_service_account_file(
            service_account_file,
            scopes=["https://www.googleapis.com/auth/androidpublisher"]
        )

        auth_req = google.auth.transport.requests.Request()
        creds.refresh(auth_req)

        logger.info("Successfully generated Google API access token.")
        return creds.token

    except Exception as e:
        logger.error(f"Failed to generate Google API access token: {e}", exc_info=True)
        return None
