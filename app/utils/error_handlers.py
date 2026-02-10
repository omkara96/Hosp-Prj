"""
Global error handlers for the Hospital Management System.
"""

import logging
from flask import render_template, request, jsonify, current_app
from werkzeug.exceptions import HTTPException
from sqlalchemy.exc import SQLAlchemyError
from app.utils.exceptions import (
    HospitalManagementError, ValidationError, AuthenticationError,
    AuthorizationError, AppointmentError, UserError, FinancialError,
    MedicalRecordError, DatabaseError, ConfigurationError
)

logger = logging.getLogger(__name__)


def register_error_handlers(app):
    """Register all error handlers with the Flask app."""
    
    @app.errorhandler(400)
    def bad_request_error(error):
        """Handle 400 Bad Request errors."""
        logger.warning(f"Bad request: {request.url} - {error}")
        if request.is_json:
            return jsonify({
                'error': 'Bad Request',
                'message': 'The request could not be understood by the server.'
            }), 400
        return render_template('errors/400.html'), 400
    
    @app.errorhandler(401)
    def unauthorized_error(error):
        """Handle 401 Unauthorized errors."""
        logger.warning(f"Unauthorized access attempt: {request.url}")
        if request.is_json:
            return jsonify({
                'error': 'Unauthorized',
                'message': 'Authentication is required to access this resource.'
            }), 401
        return render_template('errors/401.html'), 401
    
    @app.errorhandler(403)
    def forbidden_error(error):
        """Handle 403 Forbidden errors."""
        logger.warning(f"Forbidden access attempt: {request.url}")
        if request.is_json:
            return jsonify({
                'error': 'Forbidden',
                'message': 'You do not have permission to access this resource.'
            }), 403
        return render_template('errors/403.html'), 403
    
    @app.errorhandler(404)
    def not_found_error(error):
        """Handle 404 Not Found errors."""
        logger.info(f"Page not found: {request.url}")
        if request.is_json:
            return jsonify({
                'error': 'Not Found',
                'message': 'The requested resource was not found.'
            }), 404
        return render_template('errors/404.html'), 404
    
    @app.errorhandler(405)
    def method_not_allowed_error(error):
        """Handle 405 Method Not Allowed errors."""
        logger.warning(f"Method not allowed: {request.method} {request.url}")
        if request.is_json:
            return jsonify({
                'error': 'Method Not Allowed',
                'message': f'The {request.method} method is not allowed for this resource.'
            }), 405
        return render_template('errors/405.html'), 405
    
    @app.errorhandler(429)
    def rate_limit_error(error):
        """Handle 429 Too Many Requests errors."""
        logger.warning(f"Rate limit exceeded: {request.url}")
        if request.is_json:
            return jsonify({
                'error': 'Too Many Requests',
                'message': 'Rate limit exceeded. Please try again later.'
            }), 429
        return render_template('errors/429.html'), 429
    
    @app.errorhandler(500)
    def internal_error(error):
        """Handle 500 Internal Server Error."""
        logger.error(f"Internal server error: {request.url}", exc_info=True)
        if request.is_json:
            return jsonify({
                'error': 'Internal Server Error',
                'message': 'An unexpected error occurred. Please try again later.'
            }), 500
        return render_template('errors/500.html'), 500
    
    @app.errorhandler(ValidationError)
    def validation_error(error):
        """Handle validation errors."""
        logger.warning(f"Validation error: {error.message}")
        if request.is_json:
            return jsonify({
                'error': 'Validation Error',
                'message': error.message,
                'error_code': error.error_code
            }), 400
        return render_template('errors/validation.html', error=error), 400
    
    @app.errorhandler(AuthenticationError)
    def authentication_error(error):
        """Handle authentication errors."""
        logger.warning(f"Authentication error: {error.message}")
        if request.is_json:
            return jsonify({
                'error': 'Authentication Error',
                'message': error.message,
                'error_code': error.error_code
            }), 401
        return render_template('errors/authentication.html', error=error), 401
    
    @app.errorhandler(AuthorizationError)
    def authorization_error(error):
        """Handle authorization errors."""
        logger.warning(f"Authorization error: {error.message}")
        if request.is_json:
            return jsonify({
                'error': 'Authorization Error',
                'message': error.message,
                'error_code': error.error_code
            }), 403
        return render_template('errors/authorization.html', error=error), 403
    
    @app.errorhandler(AppointmentError)
    def appointment_error(error):
        """Handle appointment-related errors."""
        logger.warning(f"Appointment error: {error.message}")
        if request.is_json:
            return jsonify({
                'error': 'Appointment Error',
                'message': error.message,
                'error_code': error.error_code
            }), 400
        return render_template('errors/appointment.html', error=error), 400
    
    @app.errorhandler(UserError)
    def user_error(error):
        """Handle user-related errors."""
        logger.warning(f"User error: {error.message}")
        if request.is_json:
            return jsonify({
                'error': 'User Error',
                'message': error.message,
                'error_code': error.error_code
            }), 400
        return render_template('errors/user.html', error=error), 400
    
    @app.errorhandler(FinancialError)
    def financial_error(error):
        """Handle financial operation errors."""
        logger.warning(f"Financial error: {error.message}")
        if request.is_json:
            return jsonify({
                'error': 'Financial Error',
                'message': error.message,
                'error_code': error.error_code
            }), 400
        return render_template('errors/financial.html', error=error), 400
    
    @app.errorhandler(MedicalRecordError)
    def medical_record_error(error):
        """Handle medical record errors."""
        logger.warning(f"Medical record error: {error.message}")
        if request.is_json:
            return jsonify({
                'error': 'Medical Record Error',
                'message': error.message,
                'error_code': error.error_code
            }), 400
        return render_template('errors/medical_record.html', error=error), 400
    
    @app.errorhandler(DatabaseError)
    def database_error(error):
        """Handle database operation errors."""
        logger.error(f"Database error: {error.message}", exc_info=True)
        if request.is_json:
            return jsonify({
                'error': 'Database Error',
                'message': 'A database error occurred. Please try again later.',
                'error_code': error.error_code
            }), 500
        return render_template('errors/database.html', error=error), 500
    
    @app.errorhandler(SQLAlchemyError)
    def sqlalchemy_error(error):
        """Handle SQLAlchemy database errors."""
        logger.error(f"SQLAlchemy error: {str(error)}", exc_info=True)
        if request.is_json:
            return jsonify({
                'error': 'Database Error',
                'message': 'A database error occurred. Please try again later.'
            }), 500
        return render_template('errors/500.html'), 500
    
    @app.errorhandler(ConfigurationError)
    def configuration_error(error):
        """Handle configuration errors."""
        logger.error(f"Configuration error: {error.message}")
        if request.is_json:
            return jsonify({
                'error': 'Configuration Error',
                'message': 'A system configuration error occurred.',
                'error_code': error.error_code
            }), 500
        return render_template('errors/configuration.html', error=error), 500
    
    @app.errorhandler(Exception)
    def generic_error(error):
        """Handle any unhandled exceptions."""
        if isinstance(error, HTTPException):
            # Let HTTP exceptions be handled by their specific handlers
            return error
        
        logger.error(f"Unhandled exception: {str(error)}", exc_info=True)
        
        if current_app.debug:
            # In debug mode, let the exception bubble up for better debugging
            raise error
        
        if request.is_json:
            return jsonify({
                'error': 'Internal Server Error',
                'message': 'An unexpected error occurred. Please try again later.'
            }), 500
        return render_template('errors/500.html'), 500