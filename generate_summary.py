from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# Create a new Document
doc = Document()

# Set default font
style = doc.styles['Normal']
style.font.name = 'Calibri'
style.font.size = Pt(11)

# Add title
title = doc.add_heading('Hospital Management System', 0)
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
title_format = title.runs[0].font
title_format.color.rgb = RGBColor(0, 51, 102)

# Add subtitle
subtitle = doc.add_heading('Project Analysis & Summary Report', level=2)
subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
subtitle.runs[0].font.color.rgb = RGBColor(0, 102, 153)

# Add date
doc.add_paragraph('January 12, 2026').alignment = WD_ALIGN_PARAGRAPH.CENTER

doc.add_paragraph()  # Blank line

# PROJECT OVERVIEW
doc.add_heading('PROJECT OVERVIEW', level=1)
p = doc.add_paragraph(
    'Your project is a comprehensive web-based hospital management platform built with Flask that streamlines hospital operations. '
    'It is a production-ready, multi-role system designed for managing patient care, appointments, medical records, and financial operations across different user types.'
)

# ARCHITECTURE & TECHNOLOGY STACK
doc.add_heading('ARCHITECTURE & TECHNOLOGY STACK', level=1)

# Create a table for tech stack
table = doc.add_table(rows=1, cols=2)
table.style = 'Light Grid Accent 1'
header_cells = table.rows[0].cells
header_cells[0].text = 'Aspect'
header_cells[1].text = 'Details'

# Make header bold
for cell in header_cells:
    for paragraph in cell.paragraphs:
        for run in paragraph.runs:
            run.font.bold = True

# Add rows
tech_data = [
    ('Backend Framework', 'Flask 2.3+ with Python 3.8+'),
    ('ORM & Database', 'SQLAlchemy with MariaDB/MySQL 10.3+ (PostgreSQL ready)'),
    ('Authentication', 'Flask-Login with Werkzeug secure password hashing'),
    ('Database Migrations', 'Flask-Migrate (Alembic) for version control'),
    ('Forms & Validation', 'Flask-WTF with WTForms'),
    ('Frontend', 'Bootstrap 5.3+, custom CSS/JavaScript'),
    ('Testing Framework', 'pytest, pytest-flask, pytest-cov, factory-boy'),
    ('Security', 'CSRF protection, session management, role-based access control'),
    ('Deployment', 'Development, Testing, and Production configurations'),
]

for aspect, details in tech_data:
    row_cells = table.add_row().cells
    row_cells[0].text = aspect
    row_cells[1].text = details

doc.add_paragraph()  # Blank line

# CORE FEATURES
doc.add_heading('CORE FEATURES', level=1)

# User Management
doc.add_heading('1. User Management & Authentication', level=2)
features = [
    '4 User Roles: Admin, Doctor, Patient, Reception Manager',
    'Role-based access control with decorators',
    'User approval workflow (PENDING → APPROVED/REJECTED)',
    'Secure password hashing and reset tokens',
    'Login attempt limiting and account blocking',
    'Session security with timeout controls',
    'User account enable/disable functionality',
]
for feature in features:
    doc.add_paragraph(feature, style='List Bullet')

# Appointment Management
doc.add_heading('2. Appointment Management', level=2)
features = [
    'Full appointment lifecycle: SCHEDULED → COMPLETED/CANCELLED/NO_SHOW',
    'Doctor availability tracking (JSON-based hours)',
    'Appointment fee management',
    'Additional billing items per appointment',
    'Appointment notes and documentation',
    'Multi-user access control (doctor, patient, reception)',
]
for feature in features:
    doc.add_paragraph(feature, style='List Bullet')

# Financial Management
doc.add_heading('3. Financial Management', level=2)
doc.add_paragraph('Transaction Tracking: Income/Expense categorization', style='List Bullet 2')
doc.add_paragraph('Patient Billing System:', style='List Bullet')
billing_items = [
    'Total amount, paid amount, outstanding balance tracking',
    'Multiple payment statuses (PENDING, PARTIAL, PAID, OVERDUE, CANCELLED)',
    'Billing date and due date management',
]
for item in billing_items:
    doc.add_paragraph(item, style='List Bullet 2')

doc.add_paragraph('Staff Salary Management:', style='List Bullet')
salary_items = [
    'Base salary, bonuses, deductions',
    'Pay period tracking',
    'Salary payment status tracking',
]
for item in salary_items:
    doc.add_paragraph(item, style='List Bullet 2')

doc.add_paragraph('Comprehensive Billing Utilities: Calculate totals, track additional items', style='List Bullet 2')

# Medical Records Management
doc.add_heading('4. Medical Records Management', level=2)
features = [
    'Digital patient medical history',
    'Doctor-created medical records linked to appointments',
    'Diagnosis, treatment, prescription tracking',
    'Follow-up management with dates',
    'Medical document storage with file attachment support',
    'Document type categorization and metadata',
]
for feature in features:
    doc.add_paragraph(feature, style='List Bullet')

# Patient Management
doc.add_heading('5. Patient Management', level=2)
doc.add_paragraph('Comprehensive patient profiles with:', style='List Bullet')
profile_items = [
    'Date of birth, gender, contact info',
    'Address and emergency contact',
    'Medical history text field',
]
for item in profile_items:
    doc.add_paragraph(item, style='List Bullet 2')

doc.add_paragraph('Patient-specific data access control', style='List Bullet')
doc.add_paragraph('Appointment history tracking', style='List Bullet')
doc.add_paragraph('Billing and payment records', style='List Bullet')

# Doctor Management
doc.add_heading('6. Doctor Management', level=2)
features = [
    'Doctor specialization tracking',
    'License number management (unique)',
    'Consultation fee setup',
    'Available hours JSON storage',
    'Doctor-patient relationship tracking',
    'Medical records created by doctors',
]
for feature in features:
    doc.add_paragraph(feature, style='List Bullet')

# Reception Manager
doc.add_heading('7. Reception Manager Features', level=2)
features = [
    'Appointment booking and management',
    'Patient registration',
    'Billing oversight',
    'User approval processes',
    'System administration support',
]
for feature in features:
    doc.add_paragraph(feature, style='List Bullet')

# Admin Dashboard
doc.add_heading('8. Admin Dashboard', level=2)
features = [
    'Complete system oversight',
    'User management and approval',
    'Financial analytics',
    'Database health monitoring',
    'System configuration',
]
for feature in features:
    doc.add_paragraph(feature, style='List Bullet')

# Data Security
doc.add_heading('9. Data Security & Compliance', level=2)
features = [
    'CSRF protection on all forms',
    'Secure password reset tokens (1-hour expiry)',
    'Session cookie security (HttpOnly, SameSite)',
    'Audit logging for user approvals',
    'Data validation on forms',
    'SQL injection protection via ORM',
]
for feature in features:
    doc.add_paragraph(feature, style='List Bullet')

doc.add_page_break()

# DATABASE MODELS
doc.add_heading('DATABASE MODELS', level=1)

doc.add_heading('Core Tables', level=2)
core_tables = [
    'users: Base authentication & roles',
    'doctors: Doctor profiles with specialization',
    'patients: Patient demographics & history',
    'appointments: Appointment scheduling',
    'appointment_billing_items: Additional charges per appointment',
]
for table in core_tables:
    doc.add_paragraph(table, style='List Bullet')

doc.add_heading('Financial Tables', level=2)
fin_tables = [
    'transactions: Income/expense tracking',
    'salaries: Staff salary management',
    'patient_billing: Patient billing & payment tracking',
]
for table in fin_tables:
    doc.add_paragraph(table, style='List Bullet')

doc.add_heading('Medical Tables', level=2)
med_tables = [
    'medical_records: Patient medical history',
    'medical_documents: Document attachments',
    'approval: User approval workflow logging',
]
for table in med_tables:
    doc.add_paragraph(table, style='List Bullet')

# PROJECT STRUCTURE
doc.add_heading('PROJECT STRUCTURE', level=1)

structure_text = '''app/
├── admin/           # Admin dashboard & user management
├── appointment/     # Appointment scheduling & management
├── auth/            # Login, registration, authentication
├── doctor/          # Doctor-specific features
├── financial/       # Financial analytics & reporting
├── main/            # Core application routes
├── models/          # Database models (user, appointment, medical, financial)
├── patient/         # Patient features
├── reception/       # Reception manager features
├── services/        # Business logic (notifications, user creation)
├── static/          # CSS, JavaScript, images
├── templates/       # HTML templates organized by feature
└── utils/           # Decorators, helpers, security, logging'''

doc.add_paragraph(structure_text, style='Normal')

# KEY TECHNICAL HIGHLIGHTS
doc.add_heading('KEY TECHNICAL HIGHLIGHTS', level=1)

highlights = [
    'Application Factory Pattern: Clean app initialization with config management',
    'Blueprints: Modular route organization',
    'Decorators for RBAC: @role_required, @staff_required, @appointment_access_required',
    'Custom Exceptions: ValidationError, AuthenticationError, AuthorizationError',
    'Comprehensive Testing: Unit & integration tests with fixtures',
    'CLI Commands: Database setup, seeding, migrations, health checks',
    'Logging Configuration: Structured logging with environment-specific levels',
    'Data Migration Tools: Scripts for fixing billing, user approval migration',
    'Database Health Checks: Validation and repair utilities',
    'CRUD Operations: Full Create-Read-Update-Delete on all entities',
]
for i, highlight in enumerate(highlights, 1):
    doc.add_paragraph(f'{i}. {highlight}', style='List Number')

# DEPLOYMENT CONFIGURATIONS
doc.add_heading('DEPLOYMENT CONFIGURATIONS', level=1)

doc.add_paragraph('Development: SQLite/MySQL, DEBUG=True, relaxed security', style='List Bullet')
doc.add_paragraph('Testing: In-memory or test database, CSRF disabled', style='List Bullet')
doc.add_paragraph('Production: MySQL/PostgreSQL, DEBUG=False, enhanced security, shorter sessions', style='List Bullet')

# SCALABILITY & EXTENSIBILITY
doc.add_heading('SCALABILITY & EXTENSIBILITY', level=1)

scalability_items = [
    'Ready for production deployment',
    'Database agnostic (MySQL, PostgreSQL)',
    'Modular blueprint architecture',
    'Comprehensive error handling',
    'Built-in testing framework',
    'Migration support for database changes',
    'Role-based feature toggling',
]
for item in scalability_items:
    doc.add_paragraph('✓ ' + item, style='List Bullet')

doc.add_page_break()

# GENERATION PROMPT
doc.add_heading('GENERATION PROMPT FOR RECREATING THIS PROJECT', level=1)

prompt_intro = doc.add_paragraph(
    'Use this prompt if you want to generate this system again:'
)
prompt_intro.alignment = WD_ALIGN_PARAGRAPH.LEFT

prompt_text = '''Create a comprehensive Hospital Management System web application with the following specifications:

CORE REQUIREMENTS
- Framework: Flask 2.3+ with Python 3.8+
- Database: SQLAlchemy ORM with MariaDB/MySQL 10.3+ support
- Authentication: Flask-Login with Werkzeug password hashing
- Frontend: Bootstrap 5.3+ responsive UI

USER ROLES & ACCESS CONTROL
Implement 4 user roles with role-based access control (RBAC):
1. Admin: Full system access, user management, approvals
2. Doctor: Patient care, medical records, appointments, consultation fees
3. Patient: Book appointments, view medical history, billing records
4. Reception Manager: Appointment management, patient registration, user approvals

Add user approval workflow: PENDING → APPROVED/REJECTED status
Include secure password reset tokens with 1-hour expiry
Implement login attempt limiting (5 attempts in 15 minutes blocks for 30 minutes)

APPOINTMENT SYSTEM
- Full lifecycle management: SCHEDULED → COMPLETED/CANCELLED/NO_SHOW
- Doctor availability tracking with JSON storage
- Appointment consultation fees
- Additional billing items per appointment
- Multi-role access control (doctor, patient, reception)
- Appointment notes and documentation

FINANCIAL MANAGEMENT (COMPLETE MODULE)
- Transaction Tracking: Income/Expense categorization with reference IDs
- Patient Billing System:
  • Total amount, paid amount, outstanding balance tracking
  • Payment statuses: PENDING, PARTIAL, PAID, OVERDUE, CANCELLED
  • Billing and due date management
- Staff Salary Management:
  • Base salary, bonuses, deductions, net salary
  • Pay periods (monthly/quarterly)
  • Payment status (PENDING/PAID)
  • Employee salary records

MEDICAL RECORDS & DOCUMENTATION
- Digital patient medical history with diagnosis, treatment, prescriptions
- Doctor-created records linked to appointments
- Follow-up management with dates
- Medical document storage (file attachments)
- Document metadata (type, size, upload date)

PATIENT MANAGEMENT
- Comprehensive profiles: DOB, gender, phone, address, emergency contact
- Medical history text field
- Appointment tracking
- Billing and payment records
- Patient-specific data access control

DOCTOR MANAGEMENT
- Specialization tracking
- License number management (unique constraint)
- Consultation fee setup
- Available hours JSON storage
- Doctor-patient relationships
- Medical records created by doctors

SECURITY FEATURES
- CSRF protection on all forms with customizable time limits
- Session cookie security: HttpOnly, SameSite, Secure (production)
- Secure password hashing with salt
- Session timeout: 1 hour (development), 30 minutes (production)
- Rate limiting settings
- Data validation on all forms
- SQL injection protection via ORM
- Audit logging for user approvals
- Approval action tracking (CREATED, APPROVED, REJECTED, ENABLED, DISABLED)

PROJECT STRUCTURE
- Modular blueprint architecture (admin, appointment, auth, doctor, financial, main, patient, reception)
- Separate models directory for database schema
- Utils module with decorators, helpers, security, logging, exceptions
- Comprehensive error handlers
- Custom form validation
- Template macros for reusable UI components

DATABASE FEATURES
- Flask-Migrate (Alembic) for schema version control
- Multiple environment configurations (dev, test, prod)
- Sample data seeding for development
- Database health checks and validation
- Data migration utilities
- Billing consistency verification

CLI COMMANDS
Implement custom Flask CLI commands:
- flask init-db: Initialize schema and admin user
- flask seed-db: Add sample data
- flask db-info: Database information
- flask migrate-db: Apply migrations
- flask check-billing: Billing consistency check
- flask fix-billing: Billing repair utilities
- flask reset-db: Complete database reset

TESTING FRAMEWORK
- pytest with pytest-flask for integration tests
- factory-boy for test data generation
- Test configuration with separate test database
- Unit tests for models and utilities
- Integration tests for routes
- Authentication/authorization tests
- Coverage reporting with pytest-cov
- Shared fixtures via conftest.py

ADDITIONAL FEATURES
- Comprehensive logging with environment-specific levels
- Health check endpoints
- User creation service
- Notification service (structure for email notifications)
- Data migration system for schema changes
- Uptime tracking
- Custom exceptions with error codes
- HTML error pages (400, 403, 404, 500, etc.)
- Form validation utilities
- Helper functions for templates (currency formatting, age calculation)

CONFIGURATION MANAGEMENT
- Environment-based configuration (development, testing, production)
- .env file support with python-dotenv
- Security settings per environment
- Database URL configuration
- Logging level configuration
- Session timeout customization
- CSRF and cookie security settings

DOCUMENTATION
- Comprehensive README with setup instructions
- MariaDB setup guide
- Database structure documentation
- Sample data documentation
- Migration guide
- Testing framework documentation

DEFAULT SAMPLE DATA
- Admin user: admin/admin123 (admin@hospital.com)
- 3 doctors with different specializations
- 4 patients with medical histories
- 5 sample appointments (various statuses)
- Financial transactions and salary records
- Medical records for completed appointments

PRODUCTION READINESS
- Environment separation (dev/test/prod)
- PostgreSQL compatibility
- Scalable architecture
- Comprehensive error handling
- Security best practices
- Logging and monitoring capabilities
- Data validation and sanitization'''

doc.add_paragraph(prompt_text, style='Normal')

# Add conclusion
doc.add_page_break()
doc.add_heading('CONCLUSION', level=1)

conclusion = doc.add_paragraph(
    'This is a full-featured, production-ready hospital management system that demonstrates professional Flask development with proper architecture, '
    'security, testing, and deployment considerations. The system is designed to handle complex healthcare operations with multiple user roles, comprehensive '
    'financial tracking, and secure medical records management. It provides a solid foundation for hospital operations management and can be extended with '
    'additional features as needed.'
)

# Save the document
output_path = 'd:\\Users\\Hosp_Project\\Hospital_Management_System_Analysis.docx'
doc.save(output_path)
print(f'✅ Word document created successfully: {output_path}')
