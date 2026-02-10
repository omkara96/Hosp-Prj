"""
Logging configuration for the Hospital Management System.
"""

import logging
import logging.handlers
import os
from datetime import datetime
from flask import request, has_request_context
from flask_login import current_user


class AuditLogger:
    """Audit logger for tracking critical operations."""
    
    def __init__(self, app=None):
        self.app = app
        if app is not None:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize audit logging with Flask app."""
        self.app = app
        
        # Create logs directory if it doesn't exist
        logs_dir = app.config.get('LOGS_DIR', 'logs')
        if not os.path.exists(logs_dir):
            os.makedirs(logs_dir)
        
        # Setup audit logger
        self.audit_logger = logging.getLogger('audit')
        self.audit_logger.setLevel(logging.INFO)
        
        # Create audit log file handler
        audit_handler = logging.handlers.RotatingFileHandler(
            os.path.join(logs_dir, 'audit.log'),
            maxBytes=10*1024*1024,  # 10MB
            backupCount=5
        )
        
        # Create audit log formatter
        audit_formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s'
        )
        audit_handler.setFormatter(audit_formatter)
        
        # Add handler to audit logger
        if not self.audit_logger.handlers:
            self.audit_logger.addHandler(audit_handler)
    
    def log_user_action(self, action, details=None, user_id=None):
        """Log user actions for audit trail."""
        try:
            if has_request_context():
                ip_address = request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr)
                user_agent = request.headers.get('User-Agent', 'Unknown')
                endpoint = request.endpoint
                method = request.method
                
                if current_user and current_user.is_authenticated:
                    user_info = f"User:{current_user.id}({current_user.username})"
                elif user_id:
                    user_info = f"User:{user_id}"
                else:
                    user_info = "Anonymous"
                
                log_message = (
                    f"ACTION:{action} | {user_info} | "
                    f"IP:{ip_address} | METHOD:{method} | "
                    f"ENDPOINT:{endpoint}"
                )
                
                if details:
                    log_message += f" | DETAILS:{details}"
                
                log_message += f" | USER_AGENT:{user_agent}"
                
                self.audit_logger.info(log_message)
            else:
                # Log without request context
                user_info = f"User:{user_id}" if user_id else "System"
                log_message = f"ACTION:{action} | {user_info}"
                if details:
                    log_message += f" | DETAILS:{details}"
                
                self.audit_logger.info(log_message)
                
        except Exception as e:
            # Fallback logging if audit logging fails
            logging.error(f"Audit logging failed: {str(e)}")
    
    def log_login_attempt(self, username, success=True, reason=None):
        """Log login attempts."""
        status = "SUCCESS" if success else "FAILED"
        details = f"Username:{username}"
        if reason:
            details += f" | Reason:{reason}"
        
        self.log_user_action(f"LOGIN_{status}", details)
    
    def log_logout(self, user_id, username):
        """Log logout events."""
        details = f"Username:{username}"
        self.log_user_action("LOGOUT", details, user_id)
    
    def log_appointment_action(self, action, appointment_id, patient_id=None, doctor_id=None):
        """Log appointment-related actions."""
        details = f"AppointmentID:{appointment_id}"
        if patient_id:
            details += f" | PatientID:{patient_id}"
        if doctor_id:
            details += f" | DoctorID:{doctor_id}"
        
        self.log_user_action(f"APPOINTMENT_{action.upper()}", details)
    
    def log_financial_transaction(self, action, transaction_id, amount=None):
        """Log financial transactions."""
        details = f"TransactionID:{transaction_id}"
        if amount:
            details += f" | Amount:{amount}"
        
        self.log_user_action(f"FINANCIAL_{action.upper()}", details)
    
    def log_user_management(self, action, target_user_id, target_username=None):
        """Log user management actions."""
        details = f"TargetUserID:{target_user_id}"
        if target_username:
            details += f" | TargetUsername:{target_username}"
        
        self.log_user_action(f"USER_{action.upper()}", details)
    
    def log_medical_record_access(self, action, record_id, patient_id):
        """Log medical record access."""
        details = f"RecordID:{record_id} | PatientID:{patient_id}"
        self.log_user_action(f"MEDICAL_RECORD_{action.upper()}", details)


def setup_logging(app):
    """Setup comprehensive logging for the application."""
    
    # Create logs directory
    logs_dir = app.config.get('LOGS_DIR', 'logs')
    if not os.path.exists(logs_dir):
        os.makedirs(logs_dir)
    
    # Configure root logger
    logging.basicConfig(
        level=app.config.get('LOG_LEVEL', logging.INFO),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Setup application logger
    app_logger = logging.getLogger('hospital_management')
    app_logger.setLevel(app.config.get('LOG_LEVEL', logging.INFO))
    
    # Create file handler for application logs
    app_handler = logging.handlers.RotatingFileHandler(
        os.path.join(logs_dir, 'application.log'),
        maxBytes=10*1024*1024,  # 10MB
        backupCount=5
    )
    
    # Create error file handler
    error_handler = logging.handlers.RotatingFileHandler(
        os.path.join(logs_dir, 'errors.log'),
        maxBytes=10*1024*1024,  # 10MB
        backupCount=5
    )
    error_handler.setLevel(logging.ERROR)
    
    # Create formatters
    detailed_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s'
    )
    
    simple_formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # Set formatters
    app_handler.setFormatter(detailed_formatter)
    error_handler.setFormatter(detailed_formatter)
    
    # Add handlers to loggers
    if not app_logger.handlers:
        app_logger.addHandler(app_handler)
        app_logger.addHandler(error_handler)
    
    # Setup SQLAlchemy logging in development
    if app.debug:
        logging.getLogger('sqlalchemy.engine').setLevel(logging.INFO)
    
    # Setup security logger
    security_logger = logging.getLogger('security')
    security_handler = logging.handlers.RotatingFileHandler(
        os.path.join(logs_dir, 'security.log'),
        maxBytes=10*1024*1024,  # 10MB
        backupCount=10
    )
    security_handler.setFormatter(detailed_formatter)
    
    if not security_logger.handlers:
        security_logger.addHandler(security_handler)
        security_logger.setLevel(logging.WARNING)
    
    # Initialize audit logger
    audit_logger = AuditLogger(app)
    app.audit_logger = audit_logger
    
    return app_logger


def log_request_info():
    """Log request information for debugging."""
    if has_request_context():
        logger = logging.getLogger('hospital_management.requests')
        logger.debug(
            f"Request: {request.method} {request.url} | "
            f"IP: {request.environ.get('HTTP_X_FORWARDED_FOR', request.remote_addr)} | "
            f"User-Agent: {request.headers.get('User-Agent', 'Unknown')}"
        )


def log_performance(func_name, execution_time):
    """Log performance metrics."""
    logger = logging.getLogger('hospital_management.performance')
    if execution_time > 1.0:  # Log slow operations (>1 second)
        logger.warning(f"Slow operation: {func_name} took {execution_time:.2f} seconds")
    else:
        logger.debug(f"Operation: {func_name} took {execution_time:.2f} seconds")


class PerformanceLogger:
    """Context manager for logging function performance."""
    
    def __init__(self, func_name):
        self.func_name = func_name
        self.start_time = None
    
    def __enter__(self):
        self.start_time = datetime.now()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.start_time:
            execution_time = (datetime.now() - self.start_time).total_seconds()
            log_performance(self.func_name, execution_time)