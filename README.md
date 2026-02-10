# Hospital Management System

A comprehensive web-based hospital management system built with Flask, designed to streamline hospital operations including patient management, appointment scheduling, financial tracking, and administrative tasks.

## Features

- **User Management**: Role-based access control for Administrators, Doctors, Patients, and Reception Managers
- **Appointment Scheduling**: Efficient appointment booking and management system
- **Patient Records**: Comprehensive patient information and medical history management
- **Financial Management**: Complete financial tracking including billing, expenses, and salary management
- **Medical Records**: Digital medical record management with document storage
- **Responsive Design**: Bootstrap-based responsive UI that works on all devices

## Technology Stack

- **Backend**: Flask 2.3+ with SQLAlchemy ORM
- **Database**: SQLite (development), PostgreSQL (production ready)
- **Authentication**: Flask-Login with secure password hashing
- **Forms**: Flask-WTF with WTForms validation
- **Frontend**: Bootstrap 5.3+ with custom CSS and JavaScript
- **Migration**: Flask-Migrate (Alembic)

## Prerequisites

- **Python 3.8+**
- **MariaDB 10.3+** or **MySQL 5.7+**
- **Git**

### MariaDB Setup

1. **Install MariaDB** on your system
2. **Start MariaDB service** and ensure it's running on `localhost:3306`
3. **Set up root user** with password `root` (or update `config.py` with your credentials)
4. **Create databases**:
   ```bash
   # Run the setup script
   python setup_mariadb.py
   
   # Or manually create databases
   mysql -u root -proot -e "CREATE DATABASE hospital_dev CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
   mysql -u root -proot -e "CREATE DATABASE hospital_prod CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
   mysql -u root -proot -e "CREATE DATABASE hospital_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
   ```

## Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd hospital-management-system
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env file with your configuration
   ```

5. **Initialize the database**
   ```bash
   # Quick setup (recommended for new installations)
   python manage_db.py setup
   
   # Or manual setup
   flask init-db
   flask seed-db  # Optional: Add sample data
   ```

6. **Run the application**
   ```bash
   python run.py
   ```

The application will be available at `http://localhost:5000`

### Default Admin Credentials
- **Username**: admin
- **Password**: admin123
- **Email**: admin@hospital.com

⚠️ **Important**: Change the default admin password after first login!

## Database Management

The system includes comprehensive database management tools:

### Quick Commands
```bash
# Complete database setup
python manage_db.py setup

# Check database status
python manage_db.py status

# Create database backup
python manage_db.py backup

# Reset database (development only)
python manage_db.py reset

# Run migrations
python manage_db.py migrate
```

### Flask CLI Commands
```bash
# Database initialization
flask init-db              # Initialize schema and create admin user
flask seed-db              # Add sample data for development
flask db-info              # Show database information

# Migration management
flask migrate-db           # Run pending migrations
flask create-migration -m "Description"  # Create new migration
flask create-revision -m "Custom"        # Create empty migration

# Database maintenance
flask reset-db             # Reset database (WARNING: Deletes all data)
flask check-billing        # Check billing record consistency
flask fix-billing          # Fix billing inconsistencies
```

### Migration System
The system uses Flask-Migrate (Alembic) for database version control:

1. **Make model changes** in `app/models/`
2. **Generate migration**: `flask create-migration -m "Description"`
3. **Review migration** file in `migrations/versions/`
4. **Apply migration**: `flask migrate-db`

See `migrations/README.md` for detailed migration documentation.

## Project Structure

```
hospital_management/
├── app/                    # Main application package
│   ├── __init__.py        # App factory
│   ├── models/            # Database models
│   ├── auth/              # Authentication blueprint
│   ├── admin/             # Admin dashboard blueprint
│   ├── doctor/            # Doctor dashboard blueprint
│   ├── patient/           # Patient dashboard blueprint
│   ├── reception/         # Reception manager blueprint
│   ├── financial/         # Financial management blueprint
│   ├── templates/         # Jinja2 templates
│   ├── static/            # Static files (CSS, JS, images)
│   └── utils/             # Utility functions and decorators
├── migrations/            # Database migrations
├── config.py             # Configuration settings
├── requirements.txt      # Python dependencies
├── run.py               # Application entry point
└── README.md            # This file
```

## Configuration

The application supports multiple environments:

- **Development**: SQLite database, debug mode enabled
- **Testing**: In-memory database, CSRF disabled
- **Production**: PostgreSQL database, optimized settings

Configure the environment using the `FLASK_CONFIG` environment variable.

## User Roles

1. **Administrator**: Full system access, user management, financial reports
2. **Doctor**: Appointment management, patient records, medical notes
3. **Patient**: Appointment booking, medical history viewing, profile management
4. **Reception Manager**: Appointment management, patient billing, front-desk operations

## Development

### Running Tests
```bash
python -m pytest
```

### Database Migrations
```bash
# Create a new migration
flask db migrate -m "Description of changes"

# Apply migrations
flask db upgrade

# Downgrade migrations
flask db downgrade
```

### Code Style
The project follows PEP 8 style guidelines. Use tools like `flake8` or `black` for code formatting.

## Security Features

- Password hashing using Werkzeug
- CSRF protection on all forms
- Role-based access control
- Secure session management
- Input validation and sanitization

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support and questions, please open an issue in the repository or contact the development team.