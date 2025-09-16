import os
import sys
import logging
from dotenv import load_dotenv

# Get the absolute path to the project root
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Construct the full path to the .env file
dotenv_path = os.path.join(project_root, '.env')

# Load the .env file with an explicit path and verbose output for confirmation
load_dotenv(dotenv_path=dotenv_path, verbose=True)


# Add project root to Python path to allow for absolute imports
root_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if root_path not in sys.path:
    sys.path.insert(0, root_path)
from flask import Flask, send_from_directory, request, jsonify
from flask_cors import CORS

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import controllers and blueprints
from src.psychologistController import (
    create_psychologist, get_psychologist_by_id, update_psychologist, 
    delete_psychologist, get_psychologists_by_type, get_psychologists_by_language
)
from src.userController import (
    register_user, update_user, delete_user, login_user
)
from src.availabilityController import (
    create_availability, get_availability_by_psychologist, update_availability_status,
    delete_availability,
    create_availability_slots_for_all_psychologists,
    get_availability_for_psychologist,
    toggle_availability_full_day, toggle_availability_segment, toggle_availability_slot,
    get_psychologist_breaks, add_psychologist_break, delete_psychologist_break
)
from src.BookingController import (
    create_booking, get_bookings_by_user, check_refund_eligibility, check_reschedule_cost,
    cancel_booking_by_user, reschedule_booking_by_user, process_completed_bookings,
    add_psychologist_comments, mark_session_attendance, add_user_comments,
    cancel_by_psychologist, handle_razorpay_webhook
)
from src.authMiddleware import authenticate_jwt, authenticate_jwt_psychologist
from src.routes.user import user_bp
from src.routes.psychologist import psychologist_bp
from src.routes.psychologist_codes import psychologist_codes_bp
from src.routes.availability import availability_bp
from src.routes.breaks import breaks_bp
from src.routes.booking import booking_bp
from src.routes.admin import admin_bp
from src.routes.otp import otp_bp
from src.routes.password import password_bp
from src.routes.license import license_bp
from src.routes.holidays import holidays_bp
from src.routes.payments import payments_bp
from src.routes.direct_routes import direct_routes_bp
from src.routes.premium import premium_bp

# Create and configure the Flask app
app = Flask(__name__, static_folder=os.path.join(os.path.dirname(__file__), 'static'))
app.config['SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'asdf#FGSgvasgf$5$WGT')
app.config['JSON_SORT_KEYS'] = False
CORS(app, origins="*")

# Register all blueprints
app.register_blueprint(user_bp)
app.register_blueprint(psychologist_bp)
app.register_blueprint(availability_bp)
app.register_blueprint(breaks_bp)
app.register_blueprint(booking_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(otp_bp)
app.register_blueprint(password_bp)
app.register_blueprint(license_bp)
app.register_blueprint(holidays_bp)
app.register_blueprint(payments_bp)
app.register_blueprint(psychologist_codes_bp, url_prefix='/api/admin/psychologist-codes')
app.register_blueprint(direct_routes_bp) # Registering the refactored direct routes
app.register_blueprint(premium_bp)

# Error handlers
@app.errorhandler(500)
def handle_500(error):
    logger.error(f'Server error: {error}')
    return jsonify({'error': 'Internal server error'}), 500

@app.errorhandler(404)
def handle_404(error):
    return jsonify({'error': 'Not found'}), 404

# Health check and warmup routes
@app.route('/')
def health_check():
    return jsonify({'status': 'healthy', 'message': 'Psychology Booking System API is running'})

@app.route('/_ah/warmup')
def warmup():
    return '', 200

if __name__ == '__main__':
    # Determine run mode from environment variable, default to development
    is_production = os.environ.get('FLASK_ENV') == 'production'
    port = int(os.environ.get('PORT', 8080 if is_production else 5000))
    debug = not is_production

    if is_production:
        app.config['DEBUG'] = False
        app.config['ENV'] = 'production'
        app.config['PROPAGATE_EXCEPTIONS'] = False
        logger.info("Application starting in production mode")
    else:
        logger.info("Application starting in development mode")

    app.run(host='0.0.0.0', port=port, debug=debug)
