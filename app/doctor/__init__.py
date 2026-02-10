"""
Doctor Blueprint - Doctor-specific functionality

This blueprint handles doctor-related features including
appointment management, patient records, and doctor dashboard.
"""

from flask import Blueprint

bp = Blueprint('doctor', __name__)

from app.doctor import routes