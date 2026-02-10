"""
Health check utilities for monitoring system status.
"""

import logging
import os
import time
from datetime import datetime, timedelta
from flask import jsonify, current_app
from sqlalchemy import text
from app import db
from app.models.user import User

logger = logging.getLogger(__name__)


class HealthChecker:
    """System health checker."""
    
    @staticmethod
    def check_database():
        """Check database connectivity and basic operations."""
        try:
            start_time = time.time()
            
            # Test basic database connection
            db.session.execute(text('SELECT 1'))
            
            # Test a simple query
            user_count = User.query.count()
            
            response_time = (time.time() - start_time) * 1000  # Convert to milliseconds
            
            return {
                'status': 'healthy',
                'response_time_ms': round(response_time, 2),
                'user_count': user_count,
                'timestamp': datetime.utcnow().isoformat()
            }
        except Exception as e:
            logger.error(f"Database health check failed: {str(e)}")
            return {
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat()
            }
    
    @staticmethod
    def check_application():
        """Check application-level health."""
        try:
            # Check if Flask app is running
            app_name = current_app.config.get('APP_NAME', 'Hospital Management System')
            debug_mode = current_app.debug
            
            # Check configuration
            required_configs = ['SECRET_KEY', 'SQLALCHEMY_DATABASE_URI']
            missing_configs = [config for config in required_configs 
                             if not current_app.config.get(config)]
            
            if missing_configs:
                return {
                    'status': 'unhealthy',
                    'error': f'Missing required configurations: {missing_configs}',
                    'timestamp': datetime.utcnow().isoformat()
                }
            
            return {
                'status': 'healthy',
                'app_name': app_name,
                'debug_mode': debug_mode,
                'timestamp': datetime.utcnow().isoformat()
            }
        except Exception as e:
            logger.error(f"Application health check failed: {str(e)}")
            return {
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat()
            }
    
    @staticmethod
    def check_system_resources():
        """Check system resource usage."""
        try:
            import psutil
            
            # Get CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # Get memory usage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            
            # Get disk usage
            try:
                if os.name == 'nt':  # Windows
                    disk = psutil.disk_usage('C:\\')
                else:  # Unix-like systems
                    disk = psutil.disk_usage('/')
                disk_percent = (disk.used / disk.total) * 100
            except Exception as disk_error:
                logger.warning(f"Could not get disk usage: {disk_error}")
                disk_percent = 0
            
            # Determine overall status
            status = 'healthy'
            warnings = []
            
            if cpu_percent > 80:
                warnings.append(f'High CPU usage: {cpu_percent}%')
                status = 'warning'
            
            if memory_percent > 80:
                warnings.append(f'High memory usage: {memory_percent}%')
                status = 'warning'
            
            if disk_percent > 90:
                warnings.append(f'High disk usage: {disk_percent}%')
                status = 'warning'
            
            if cpu_percent > 95 or memory_percent > 95 or disk_percent > 95:
                status = 'unhealthy'
            
            return {
                'status': status,
                'cpu_percent': round(cpu_percent, 2),
                'memory_percent': round(memory_percent, 2),
                'disk_percent': round(disk_percent, 2),
                'warnings': warnings,
                'timestamp': datetime.utcnow().isoformat()
            }
        except ImportError:
            # psutil not available
            return {
                'status': 'unknown',
                'error': 'System monitoring not available (psutil not installed)',
                'timestamp': datetime.utcnow().isoformat()
            }
        except Exception as e:
            logger.error(f"System resource check failed: {str(e)}")
            return {
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat()
            }
    
    @staticmethod
    def get_comprehensive_health():
        """Get comprehensive system health status."""
        health_data = {
            'overall_status': 'healthy',
            'timestamp': datetime.utcnow().isoformat(),
            'checks': {}
        }
        
        # Run all health checks
        checks = {
            'database': HealthChecker.check_database(),
            'application': HealthChecker.check_application(),
            'system_resources': HealthChecker.check_system_resources()
        }
        
        health_data['checks'] = checks
        
        # Determine overall status
        statuses = [check['status'] for check in checks.values()]
        
        if 'unhealthy' in statuses:
            health_data['overall_status'] = 'unhealthy'
        elif 'warning' in statuses:
            health_data['overall_status'] = 'warning'
        elif 'unknown' in statuses:
            health_data['overall_status'] = 'degraded'
        
        return health_data


def register_health_endpoints(app):
    """Register health check endpoints with the Flask app."""
    
    @app.route('/health')
    def health_check():
        """Basic health check endpoint."""
        try:
            # Quick database check
            db.session.execute(text('SELECT 1'))
            
            return jsonify({
                'status': 'healthy',
                'timestamp': datetime.utcnow().isoformat(),
                'service': 'Hospital Management System'
            }), 200
        except Exception as e:
            logger.error(f"Health check failed: {str(e)}")
            return jsonify({
                'status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat(),
                'service': 'Hospital Management System'
            }), 503
    
    @app.route('/health/detailed')
    def detailed_health_check():
        """Detailed health check endpoint."""
        try:
            health_data = HealthChecker.get_comprehensive_health()
            
            status_code = 200
            if health_data['overall_status'] == 'unhealthy':
                status_code = 503
            elif health_data['overall_status'] in ['warning', 'degraded']:
                status_code = 200  # Still operational but with warnings
            
            return jsonify(health_data), status_code
        except Exception as e:
            logger.error(f"Detailed health check failed: {str(e)}")
            return jsonify({
                'overall_status': 'unhealthy',
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat()
            }), 503
    
    @app.route('/health/database')
    def database_health_check():
        """Database-specific health check."""
        health_data = HealthChecker.check_database()
        status_code = 200 if health_data['status'] == 'healthy' else 503
        return jsonify(health_data), status_code
    
    @app.route('/health/system')
    def system_health_check():
        """System resources health check."""
        health_data = HealthChecker.check_system_resources()
        status_code = 200
        if health_data['status'] == 'unhealthy':
            status_code = 503
        return jsonify(health_data), status_code
    
    @app.route('/metrics')
    def metrics():
        """Basic metrics endpoint for monitoring systems."""
        try:
            # Get basic application metrics
            user_count = User.query.count()
            
            # Get recent activity (last 24 hours)
            from app.models.appointment import Appointment
            yesterday = datetime.utcnow() - timedelta(days=1)
            recent_appointments = Appointment.query.filter(
                Appointment.created_at >= yesterday
            ).count()
            
            metrics_data = {
                'timestamp': datetime.utcnow().isoformat(),
                'metrics': {
                    'total_users': user_count,
                    'recent_appointments_24h': recent_appointments,
                    'uptime_seconds': time.time() - app.start_time if hasattr(app, 'start_time') else 0
                }
            }
            
            return jsonify(metrics_data), 200
        except Exception as e:
            logger.error(f"Metrics collection failed: {str(e)}")
            return jsonify({
                'error': 'Metrics collection failed',
                'timestamp': datetime.utcnow().isoformat()
            }), 500