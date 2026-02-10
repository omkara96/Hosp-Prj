"""
Admin Blueprint - Administrative functionality

This blueprint handles administrative features including
user management, system configuration, and administrative dashboards.
"""

from flask import Blueprint

bp = Blueprint('admin', __name__)

from app.admin import routes