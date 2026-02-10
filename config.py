import os
import logging
from datetime import timedelta
from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, '.env'))


class Config:
    """Base configuration class with common settings."""
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Application settings
    APP_NAME = 'Hospital Management System'
    
    # Logging configuration
    LOGS_DIR = os.path.join(basedir, 'logs')
    LOG_LEVEL = logging.INFO
    
    # CSRF Protection
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600  # 1 hour
    WTF_CSRF_SSL_STRICT = False  # Set to True in production with HTTPS
    
    # Session configuration
    PERMANENT_SESSION_LIFETIME = timedelta(hours=1)
    SESSION_COOKIE_SECURE = False  # Set to True in production with HTTPS
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_NAME = 'hospital_session'
    
    # Security settings
    SECURITY_PASSWORD_SALT = os.environ.get('SECURITY_PASSWORD_SALT') or 'hospital-salt-change-in-production'
    
    # Rate limiting settings
    RATELIMIT_STORAGE_URL = 'memory://'
    RATELIMIT_DEFAULT = '100 per hour'
    
    # Login attempt limits
    MAX_LOGIN_ATTEMPTS = 5
    LOGIN_ATTEMPT_WINDOW = 15  # minutes
    LOGIN_BLOCK_DURATION = 30  # minutes


class DevelopmentConfig(Config):
    """Development environment configuration."""
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.environ.get('DEV_DATABASE_URL') or \
        'mysql+pymysql://root:root@localhost:3306/hospital_dev'
    
    # Development logging
    LOG_LEVEL = logging.DEBUG
    
    # Relaxed security for development
    WTF_CSRF_TIME_LIMIT = None
    SESSION_COOKIE_SECURE = False


class TestingConfig(Config):
    """Testing environment configuration."""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = os.environ.get('TEST_DATABASE_URL') or 'mysql+pymysql://root:root@localhost:3306/hospital_test'
    WTF_CSRF_ENABLED = False
    SESSION_COOKIE_SECURE = False
    
    # Testing logging
    LOG_LEVEL = logging.WARNING
    
    # Faster rate limits for testing
    MAX_LOGIN_ATTEMPTS = 3
    LOGIN_ATTEMPT_WINDOW = 1  # 1 minute
    LOGIN_BLOCK_DURATION = 2  # 2 minutes


class ProductionConfig(Config):
    """Production environment configuration."""
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'mysql+pymysql://root:root@localhost:3306/hospital_prod'
    
    # Production logging
    LOG_LEVEL = logging.WARNING
    
    # Enhanced security for production
    SESSION_COOKIE_SECURE = True  # Requires HTTPS
    WTF_CSRF_SSL_STRICT = True
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)  # Shorter session timeout
    
    # Stricter rate limits for production
    MAX_LOGIN_ATTEMPTS = 3
    LOGIN_ATTEMPT_WINDOW = 10  # minutes
    LOGIN_BLOCK_DURATION = 60  # minutes


config = {
    'development': DevelopmentConfig,
    'testing': TestingConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}