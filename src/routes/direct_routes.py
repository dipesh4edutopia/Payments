from flask import Blueprint, jsonify
from src.utils.error_handler import success_response
import logging

logger = logging.getLogger(__name__)
direct_routes_bp = Blueprint('direct_routes', __name__)


@direct_routes_bp.route('/')
def health_check():
    """Health check for load balancer"""
    return success_response(
        data={'status': 'healthy', 'service': 'psychology_booking_system'},
        message="Service is healthy"
    )


@direct_routes_bp.route('/_ah/warmup')
def warmup():
    """App Engine warmup handler"""
    # Just return an empty response
    return '', 200, {}


@direct_routes_bp.route('/api/health')
def health_check_api():
    """API health check"""
    return success_response(
        data={'status': 'healthy', 'service': 'psychology_booking_system', 'version': '2.0'},
        message="API is healthy"
    )
