#!/usr/bin/env python3
"""
Hospital Management System - Application Entry Point

This module serves as the entry point for the Flask application.
It creates the Flask app instance using the app factory pattern
and runs the development server.
"""

import os
from app import create_app

# Get configuration from environment variable or default to development
config_name = os.getenv('FLASK_CONFIG', 'development')
app = create_app(config_name)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)