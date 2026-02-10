"""
Hospital Management System - Flask Application Factory

This module implements the Flask application factory pattern,
creating and configuring the Flask app instance with all
necessary extensions and blueprints.
"""

import time
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect
from config import config

# Initialize Flask extensions
db = SQLAlchemy()
login_manager = LoginManager()
migrate = Migrate()
csrf = CSRFProtect()


def create_app(config_name='default'):
    """
    Application factory function that creates and configures Flask app.
    
    Args:
        config_name (str or dict): Configuration environment name or config dict
        
    Returns:
        Flask: Configured Flask application instance
    """
    app = Flask(__name__)
    
    # Record start time for uptime metrics
    app.start_time = time.time()
    
    # Load configuration
    if isinstance(config_name, dict):
        # Direct configuration dictionary (for testing)
        app.config.update(config_name)
    else:
        # Configuration name from config.py
        app.config.from_object(config[config_name])
    
    # Initialize extensions with app
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    
    # Setup logging
    from app.utils.logging_config import setup_logging
    setup_logging(app)
    
    # Configure Flask-Login
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'
    
    # Setup session security
    from app.utils.security import setup_session_security, validate_session
    with app.app_context():
        setup_session_security()
    
    # Add session validation to Flask-Login
    @login_manager.user_loader
    def load_user(user_id):
        from app.models.user import User
        return User.query.get(int(user_id))
    
    # Register template globals for permission checking
    from app.utils.helpers import (
        is_admin, is_doctor, is_nurse, is_patient, is_reception_manager, is_staff,
        can_manage_users, can_manage_appointments, can_view_financial_data,
        can_manage_medical_records, can_access_patient_data, can_book_appointment_for_patient,
        can_edit_medical_record, can_view_medical_record, has_treated_patient,
        format_currency, calculate_age, nl2br, moment
    )
    
    app.jinja_env.globals.update(
        is_admin=is_admin,
        is_doctor=is_doctor,
        is_nurse=is_nurse,
        is_patient=is_patient,
        is_reception_manager=is_reception_manager,
        is_staff=is_staff,
        can_manage_users=can_manage_users,
        can_manage_appointments=can_manage_appointments,
        can_view_financial_data=can_view_financial_data,
        can_manage_medical_records=can_manage_medical_records,
        can_access_patient_data=can_access_patient_data,
        can_book_appointment_for_patient=can_book_appointment_for_patient,
        can_edit_medical_record=can_edit_medical_record,
        can_view_medical_record=can_view_medical_record,
        has_treated_patient=has_treated_patient,
        format_currency=format_currency,
        calculate_age=calculate_age,
        moment=moment
    )
    
    # Register template filters
    app.jinja_env.filters['nl2br'] = nl2br
    
    # Register context processors
    @app.context_processor
    def inject_notification_counts():
        """Inject notification counts for admin users."""
        from flask_login import current_user
        from app.services.notification import NotificationService
        from app.services.user_creation import ApprovalService
        
        if current_user.is_authenticated and current_user.role.value == 'ADMIN':
            try:
                notification_count = NotificationService.get_unread_count()
                pending_approval_count = ApprovalService.get_pending_count()
                return {
                    'notification_count': notification_count,
                    'pending_approval_count': pending_approval_count
                }
            except Exception:
                # In case of database errors, return zero counts
                return {
                    'notification_count': 0,
                    'pending_approval_count': 0
                }
        return {
            'notification_count': 0,
            'pending_approval_count': 0
        }
    
    # Register error handlers
    from app.utils.error_handlers import register_error_handlers
    register_error_handlers(app)
    
    # Register health check endpoints
    from app.utils.health_checks import register_health_endpoints
    register_health_endpoints(app)
    
    # Register blueprints
    from app.main import bp as main_bp
    app.register_blueprint(main_bp)
    
    from app.auth import bp as auth_bp
    app.register_blueprint(auth_bp, url_prefix='/auth')
    
    from app.admin import bp as admin_bp
    app.register_blueprint(admin_bp, url_prefix='/admin')
    
    from app.doctor import bp as doctor_bp
    app.register_blueprint(doctor_bp, url_prefix='/doctor')
    
    # Patient blueprint disabled - patients are now managed by staff
    # from app.patient import bp as patient_bp
    # app.register_blueprint(patient_bp, url_prefix='/patient')
    
    from app.reception import bp as reception_bp
    app.register_blueprint(reception_bp, url_prefix='/reception')
    
    from app.financial import bp as financial_bp
    app.register_blueprint(financial_bp, url_prefix='/financial')
    
    from app.appointment import bp as appointment_bp
    app.register_blueprint(appointment_bp, url_prefix='/appointment')
    
    # Register CLI commands
    from app.cli import init_app as init_cli
    init_cli(app)
    
    # Initialize database on first run (only in development)
    if app.config.get('DEBUG', False):
        with app.app_context():
            from app.utils.database_init import check_database_health, init_database, create_admin_user
            
            try:
                health = check_database_health()
                
                # Initialize database if not connected or tables don't exist
                if not health['database_connected'] or not health['tables_info']:
                    app.logger.info("Initializing database on first run...")
                    if init_database():
                        app.logger.info("Database initialized successfully")
                    else:
                        app.logger.error("Failed to initialize database")
                
                # Create admin user if it doesn't exist
                if not health['admin_user_exists']:
                    app.logger.info("Creating default admin user...")
                    success, user, message = create_admin_user()
                    if success:
                        app.logger.info(f"Admin user created: {message}")
                    else:
                        app.logger.warning(f"Failed to create admin user: {message}")
                        
            except Exception as e:
                app.logger.error(f"Error during database initialization: {str(e)}")
    
    return app


# Import models to ensure they are registered with SQLAlchemy
from app.models import user, appointment, financial, medical, approval