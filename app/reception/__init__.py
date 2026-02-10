"""
Reception Blueprint - Reception manager functionality

This blueprint handles reception-related features including
appointment management, patient fee tracking, and reception dashboard.
"""

from flask import Blueprint

bp = Blueprint('reception', __name__)

from app.reception import routes