"""
Main Blueprint - Core application routes and functionality

This blueprint handles the main application routes including
the home page, dashboard routing, and general application features.
"""

from flask import Blueprint

bp = Blueprint('main', __name__)

from app.main import routes