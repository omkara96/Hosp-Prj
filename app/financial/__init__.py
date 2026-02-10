"""
Financial Blueprint - Financial management functionality

This blueprint handles financial features including
transaction tracking, salary management, and financial reporting.
"""

from flask import Blueprint

bp = Blueprint('financial', __name__)

from app.financial import routes