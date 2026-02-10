"""
Authentication Blueprint - User authentication and session management

This blueprint handles user login, logout, registration,
and password management functionality.
"""

from flask import Blueprint

bp = Blueprint('auth', __name__)

from app.auth import routes