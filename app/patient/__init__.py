"""
Patient Blueprint - Patient-specific functionality

This blueprint handles patient-related features including
appointment booking, medical history viewing, and patient dashboard.
"""

from flask import Blueprint

bp = Blueprint('patient', __name__)

from app.patient import routes