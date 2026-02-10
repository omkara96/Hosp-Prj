"""
Appointment Management Blueprint

This module handles appointment booking, management, and related functionality.
"""

from flask import Blueprint

bp = Blueprint('appointment', __name__, url_prefix='/appointment')

from app.appointment import routes