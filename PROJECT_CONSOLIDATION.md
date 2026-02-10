# Hospital Management System - Consolidated Project Documentation

**Last Updated**: January 22, 2026  
**Project Status**: In Active Development  
**Current Phase**: Feature Enhancement and Optimization

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [System Overview](#system-overview)
3. [Architecture & Technology Stack](#architecture--technology-stack)
4. [Consolidated Requirements](#consolidated-requirements)
5. [Feature Specifications](#feature-specifications)
6. [Implementation Status](#implementation-status)
7. [Database Schema](#database-schema)
8. [API & Route Structure](#api--route-structure)
9. [Testing & Quality Assurance](#testing--quality-assurance)
10. [Security & Compliance](#security--compliance)
11. [Roadmap & Future Enhancements](#roadmap--future-enhancements)

---

## Executive Summary

The **Hospital Management System** is a comprehensive, production-ready Flask web application designed to streamline hospital operations by integrating patient management, appointment scheduling, financial tracking, medical records management, and administrative controls into a single, unified platform.

### Key Achievements
- ✅ **Core System**: Fully implemented with role-based access control
- ✅ **User Approval System**: Complete workflow with admin dashboard integration
- ✅ **Financial Management**: Comprehensive billing, salary, and expense tracking
- ✅ **Appointment System**: Multi-role booking and management with medical integration
- ✅ **Medical Records**: Doctor-patient digital health records with access controls

### Current Focus Areas
- 🔄 **Appointment UI Enhancements**: Currency display consistency (INR), action button improvements, enhanced billing
- 🔄 **Doctor-Patient Enhancements**: Medical history management, appointment-medical record integration
- 🔄 **Financial Analytics**: Salary expense inclusion, INR formatting consistency

---

## System Overview

### Purpose & Scope

The system serves **four primary user roles** in a hospital setting:

1. **Administrators**: System management, user creation, financial oversight, audit trails
2. **Doctors**: Patient management, appointment scheduling, medical record creation, appointment completion
3. **Patients**: Self-service appointment booking, medical record viewing, appointment management
4. **Reception Managers**: Front-desk operations, patient registration, appointment management, payment processing

### Core Functionalities

#### 1. **User Management & Authentication**
- Role-based access control (RBAC) with 4 distinct user types
- Secure authentication using Flask-Login with session management
- Password hashing with Werkzeug security utilities
- Password reset functionality with secure tokens
- **User Approval System**: Differentiated workflows for staff-created (auto-approved) vs self-registered (pending approval) users

#### 2. **Appointment Management**
- Multi-role appointment booking (patient self-booking, doctor/admin proxy booking)
- Real-time doctor availability checking and time-slot conflict detection
- Appointment lifecycle: Scheduled → Completed/Cancelled with status tracking
- Appointment attribution tracking (who created the appointment)
- Integration with medical records for clinical documentation
- **Enhanced Billing**: Doctors can edit consultation fees and add itemized charges during appointment completion

#### 3. **Patient & Medical Records**
- Comprehensive patient profile management with contact and emergency information
- Doctor-created medical records with full edit/delete permissions
- Medical history tracking with timestamps and doctor attribution
- Medical documents attachment support
- Access control: Doctors can only view/edit records for patients they've treated

#### 4. **Financial Management**
- **Fee Management**: Automatic consultation fee calculation, editable during appointment completion
- **Patient Billing**: Outstanding balance tracking, payment status management (Pending/Partial/Paid)
- **Salary Management**: Staff salary tracking with bonuses, deductions, payment history
- **Expense Tracking**: Operational expenses categorized and aggregated
- **Financial Analytics**: Revenue and expense distribution with charts and KPIs
- **Currency**: All displays use Indian Rupee (₹) symbol for consistency
- **Audit Trail**: Complete transaction logging with timestamps and user attribution

#### 5. **Dashboards & User Interfaces**
- **Admin Dashboard**: User management, financial overview, approval queue
- **Doctor Dashboard**: Appointment overview, patient management, medical records
- **Patient Dashboard**: Appointment booking, medical history viewing, appointment management
- **Reception Dashboard**: Appointment management, patient fee tracking, payment processing
- **Financial Dashboard**: Earnings reports, expense analysis, salary management, budget comparison

---

## Architecture & Technology Stack

### Backend Architecture

**Pattern**: Flask App Factory Pattern with Modular Blueprint Structure

```
hospital_management/
├── app/
│   ├── __init__.py              # App factory & initialization
│   ├── cli.py                   # CLI commands
│   ├── models/                  # SQLAlchemy ORM models
│   │   ├── user.py             # User, Doctor, Patient models
│   │   ├── appointment.py      # Appointment & billing models
│   │   ├── financial.py        # Transaction, Salary, Billing models
│   │   ├── medical.py          # Medical records, notes, documents
│   │   └── approval.py         # Approval logging models
│   ├── blueprints/
│   │   ├── auth/               # Authentication (login, logout, registration)
│   │   ├── admin/              # Admin dashboard & user management
│   │   ├── doctor/             # Doctor interface & patient management
│   │   ├── patient/            # Patient dashboard & appointment booking
│   │   ├── reception/          # Reception management interface
│   │   ├── appointment/        # Appointment CRUD & management
│   │   ├── financial/          # Financial reports & analytics
│   │   └── main/               # Landing pages & main routes
│   ├── services/               # Business logic layer
│   │   ├── user_creation.py   # User creation service with approval logic
│   │   ├── notification.py    # Email/notification system
│   │   └── approval_service.py# Approval management logic
│   ├── utils/                  # Utility functions
│   │   ├── decorators.py       # Role-based access decorators
│   │   ├── error_handlers.py  # Global error handling
│   │   ├── security.py        # Security utilities
│   │   ├── form_validation.py # Form validation logic
│   │   └── logging_config.py  # Logging configuration
│   ├── static/                 # Frontend assets
│   │   ├── css/               # Bootstrap & custom styles
│   │   ├── js/                # Client-side scripts
│   │   └── img/               # Images & icons
│   └── templates/              # Jinja2 templates
│       ├── base.html          # Base template with navigation
│       ├── admin/             # Admin section templates
│       ├── doctor/            # Doctor section templates
│       ├── patient/           # Patient section templates
│       ├── reception/         # Reception section templates
│       ├── appointment/       # Appointment templates
│       ├── financial/         # Financial section templates
│       └── auth/              # Authentication templates
├── migrations/                # Database migrations (Alembic)
├── tests/                     # Test suite
├── config.py                 # Configuration management
├── run.py                    # Application entry point
└── requirements.txt          # Python dependencies
```

### Technology Stack

| Component | Technology | Version |
|-----------|-----------|---------|
| **Web Framework** | Flask | 2.3+ |
| **ORM** | SQLAlchemy | 2.0+ |
| **Database (Dev)** | SQLite | Latest |
| **Database (Prod)** | PostgreSQL / MariaDB | 10.3+ |
| **Authentication** | Flask-Login + Werkzeug | Latest |
| **Forms** | Flask-WTF + WTForms | 1.1+ / 3.0+ |
| **Frontend** | Bootstrap | 5.3+ |
| **Migrations** | Flask-Migrate (Alembic) | 4.0+ |
| **Testing** | pytest + pytest-flask | 7.4+ / 1.3+ |
| **Python Version** | Python | 3.8+ |

---

## Consolidated Requirements

### Core System Requirements (Hospital Management System)

#### **REQ-1: User Management & Administration**
- System SHALL support 4 user roles: Admin, Doctor, Patient, Reception Manager
- Admins can create users with immediate approval and activation
- System SHALL enforce role-based access control on all routes
- Soft-delete capability for users with data preservation
- User modification logging with timestamps and user attribution
- **NEW**: User approval system with approval status (PENDING/APPROVED/REJECTED)
- **NEW**: Differentiated approval workflows: staff-created users auto-approved, self-registered users pending

#### **REQ-2: Doctor Functionality**
- Doctor dashboard with appointment overview and patient management
- View and manage scheduled, completed, and cancelled appointments
- Update appointment status with notification to patients
- Create and edit medical records with complete edit access for own records
- **NEW**: Enhanced billing during appointment completion (fee editing, itemized charges)
- **NEW**: Integrate medical record creation within appointment editing workflow
- Access patient medical records with read-only view for other doctors' records

#### **REQ-3: Patient Functionality**
- Patient dashboard with appointment booking interface
- Self-service appointment booking with doctor availability checking
- View upcoming and past appointments with details
- Cancel appointments with automatic fee refund processing
- Update personal information and medical history
- View and manage own medical records

#### **REQ-4: Reception Manager Functionality**
- Front-desk appointment management with availability checking
- Patient fee and billing management
- Payment processing and transaction recording
- Update patient information and maintain records
- Cannot create admin or other reception managers
- Automatic user approval for doctors and patients created

#### **REQ-5: Authentication & Security**
- Secure credential validation with password hashing (Werkzeug)
- Role-based permission enforcement on all protected routes
- Session management with configurable timeout
- Rate limiting for login attempts
- CSRF protection on all forms (Flask-WTF)
- Password reset functionality with secure token generation (1-hour expiry)
- **NEW**: Login access control based on approval status (approved users only)
- **NEW**: Clear error messages for different denial reasons (pending, rejected, inactive)

#### **REQ-6: Financial Management**
- Appointment fee calculation with automatic and manual adjustment
- Patient billing with outstanding balance tracking
- Payment status tracking: Pending → Partial → Paid
- Staff salary management with bonuses and deductions
- Operational expense tracking with categorization
- Monthly expense summaries and reports
- **NEW**: Enhanced billing with itemized charges during appointment completion
- **NEW**: Financial analytics including salary expenses in distributions
- Financial transaction audit trail with user attribution
- **NEW**: All currency displays in Indian Rupees (₹) with proper formatting

#### **REQ-7: Appointment Management**
- Multi-role booking: Patient self-booking, Doctor/Admin proxy booking on behalf of patients
- Real-time availability checking and time-slot conflict detection
- Appointment lifecycle management: Scheduled → Completed/Cancelled
- Appointment attribution tracking (who created the appointment)
- **NEW**: Appointment completion with medical record integration
- **NEW**: Fee editing and additional billing item management
- Automatic fee calculation based on doctor and appointment type
- Appointment status notifications to relevant parties

#### **REQ-8: Medical Records Management**
- Doctor-created medical records with complete edit/delete permissions
- Medical history tracking with timestamps and doctor attribution
- Read-only access to other doctors' records
- Medical record form validation (diagnosis required)
- **NEW**: Integrated medical record creation during appointment management
- Medical documents attachment support
- Privacy controls for patient medical information

#### **REQ-9: User Interface & Experience**
- Responsive design with Bootstrap 5.3+ for all devices
- Clear navigation with role-specific dashboards
- Consistent styling and layout across application
- User-friendly error messages with guidance
- Intuitive forms with client-side and server-side validation
- **NEW**: Currency display consistency (₹ symbol) throughout application
- **NEW**: Improved action button visibility with labels and tooltips
- **NEW**: Enhanced billing interface with real-time total calculation

#### **REQ-10: System Architecture & Deployment**
- Flask app factory pattern with modular blueprints
- Comprehensive code documentation and comments
- Graceful error handling with user-friendly messages
- Logging of important system events
- Environment-specific configuration (dev/test/prod)
- Scalable architecture supporting additional features and load
- **NEW**: User approval system with notification and audit logging

---

## Feature Specifications

### Feature 1: Hospital Management System (Foundation)

**Status**: ✅ Core Complete | 🔄 Enhancements In Progress

**Specification Files**: 
- `/specs/hospital-management-system/requirements.md`
- `/specs/hospital-management-system/design.md`
- `/specs/hospital-management-system/tasks.md`

**Key Components**:
- User management with role hierarchy
- Appointment scheduling engine
- Financial transaction management
- Medical records system
- Dashboard interfaces for all roles

**Implementation Status**:
- [x] Project structure and Flask app factory
- [x] Database models and relationships
- [x] Authentication and authorization system
- [x] User management functionality
- [x] Appointment management system
- [x] Financial management system
- [x] Role-specific dashboards (Admin, Doctor, Patient, Reception)
- [x] Patient dashboard implementation
- [x] Reception dashboard implementation
- [x] Financial analytics dashboard
- [x] Error handling and logging
- [ ] Comprehensive test suite completion

---

### Feature 2: User Approval System

**Status**: ✅ Complete

**Specification Files**: 
- `/specs/user-approval-system/requirements.md`
- `/specs/user-approval-system/design.md`
- `/specs/user-approval-system/tasks.md`

**Purpose**: Control access by differentiating staff-created users (auto-approved) from self-registered users (pending approval)

**Key Components**:
- User model extensions with approval_status, created_by, approved_by fields
- ApprovalStatus enum (PENDING, APPROVED, REJECTED)
- UserCreationService with role-based approval logic
- ApprovalService for admin approval/rejection workflows
- Authentication modifications for approval status checking
- Admin approval interface with pending queue
- User approval logging and audit trail

**Implementation Details**:

**Database Changes**:
```python
class User(db.Model):
    # New Fields
    approval_status = Column(Enum(ApprovalStatus), default=PENDING)
    created_by = Column(Integer, ForeignKey('users.id'))
    approved_by = Column(Integer, ForeignKey('users.id'))
    approved_at = Column(DateTime)
    
    # New Methods
    def can_login(): # Checks is_active AND approval_status == APPROVED
    def approve(approver_user)
    def reject(approver_user)
    def disable()
    def enable()
```

**Approval Workflows**:
1. **Admin Creates User**: User created → APPROVED status → can login immediately
2. **Reception Creates Doctor/Patient**: User created → APPROVED status → can login immediately
3. **Reception Creates Admin/Reception**: DENIED with error message
4. **Self-Registration**: User created → PENDING status → Admin approval required → Notifies admins

**User Creation Service**:
```python
def create_user(user_data, creator=None):
    # If creator is Admin: approval_status = APPROVED, is_active = True
    # If creator is Reception and target role is Doctor/Patient: approval_status = APPROVED
    # If creator is Reception and target role is Admin/Reception: RAISE ERROR
    # If no creator (self-registration): approval_status = PENDING, is_active = False
```

**Login Logic**:
```python
def login_user():
    # Validate credentials
    # Check: user.can_login() [is_active AND approval_status == APPROVED]
    # If pending: "Your account is pending admin approval"
    # If rejected: "Your account has been rejected"
    # If inactive: "Your account is disabled"
```

**Admin Interface**:
- Pending approvals dashboard widget showing count
- User approval management page with list of pending users
- Approve/Reject buttons with optional reason entry
- Approval history display
- User detail pages show approval status and timestamps

**Implementation Status**:
- [x] User model approval status fields
- [x] ApprovalStatus enum and UserApprovalLog model
- [x] UserCreationService with approval logic
- [x] Authentication system approval status checking
- [x] ApprovalService for admin operations
- [x] Registration form and route updates
- [x] Admin approval interface
- [x] Notification system for admins
- [x] User creation forms for staff
- [x] Approval audit trail and logging
- [x] Login template approval messages
- [x] User profile approval display
- [x] Database migration and user migration
- [x] Approval system tests
- [x] User account disabling functionality
- [ ] User management interface complete enhancements

---

### Feature 3: Appointment UI Enhancements

**Status**: 🔄 In Progress

**Specification Files**: 
- `/specs/appointment-ui-enhancements/requirements.md`
- `/specs/appointment-ui-enhancements/design.md`
- `/specs/appointment-ui-enhancements/tasks.md`

**Purpose**: Improve UI/UX for appointment management with currency consistency, better action buttons, and enhanced billing capabilities

**Sub-Features**:

#### 3.1: Currency Display Consistency
- **Requirement**: All currency displays (₹) instead of ($)
- **Scope**: 
  - Doctor appointments page fee display
  - Appointment complete page fee display
  - All appointment-related pages
- **Status**: ✅ Complete
  - [x] Replace $ with ₹ in doctor appointments template
  - [x] Replace $ with ₹ in appointment complete template
  - [x] Verify consistency across all related templates

#### 3.2: Action Button Visibility Enhancement
- **Requirement**: Improve visibility and clarity of action buttons
- **Scope**:
  - Doctor appointments page action buttons
  - Clear labels with tooltips
  - Proper spacing and responsive sizing
- **Status**: ✅ Complete
  - [x] Add text labels alongside icons
  - [x] Improve button spacing and responsive design
  - [x] Add Bootstrap tooltips with action names
  - [x] Enhance CSS styling for better contrast

#### 3.3: Enhanced Billing Functionality
- **Requirement**: Doctors can edit fees and add itemized charges during appointment completion
- **Scope**:
  - Editable consultation fee during completion
  - Dynamic additional billing items form
  - Itemized billing display
  - Integration with financial system
- **Status**: ✅ Complete
  - [x] Create enhanced appointment complete form with fee editing
  - [x] Create AppointmentBillingItem database model
  - [x] Implement dynamic billing items form with add/remove
  - [x] Add client-side total calculation
  - [x] Update appointment completion backend logic
  - [x] Enhance appointment complete template with billing interface
  - [x] Integrate with financial system
  - [x] Implement comprehensive form validation and error handling
  - [ ] Create unit tests for billing functionality
  - [ ] Update appointment viewing with billing information display

**Implementation Details**:

**Database Model**:
```python
class AppointmentBillingItem(db.Model):
    id = Column(Integer, primary_key=True)
    appointment_id = Column(Integer, ForeignKey('appointment.id'))
    description = Column(String(200), nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
```

**Enhanced Form**:
```python
class EnhancedAppointmentCompleteForm(FlaskForm):
    diagnosis = TextAreaField('Diagnosis')
    treatment = TextAreaField('Treatment')
    prescription = TextAreaField('Prescription')
    notes = TextAreaField('Medical Notes')
    
    # Enhanced billing fields
    consultation_fee = DecimalField('Consultation Fee')
    additional_items = FieldList(FormField(BillingItemForm), min_entries=0)
```

**Billing Item Form**:
```python
class BillingItemForm(FlaskForm):
    description = StringField('Description', validators=[DataRequired()])
    amount = DecimalField('Amount', validators=[DataRequired(), NumberRange(min=0)])
```

---

### Feature 4: Doctor-Patient Detail Enhancements

**Status**: 🔄 In Progress

**Specification Files**: 
- `/specs/doctor-patient-detail-enhancements/requirements.md`
- `/specs/doctor-patient-detail-enhancements/design.md`
- `/specs/doctor-patient-detail-enhancements/tasks.md`

**Purpose**: Enhance doctor patient detail page with medical history management, improved styling, and appointment-medical record integration

**Sub-Features**:

#### 4.1: Medical History Management
- **Requirement**: Doctors can add and edit medical records for patients
- **Scope**:
  - Add Medical Record button on patient detail page
  - Medical record form with validation
  - Edit own records, read-only for others
  - Display creating doctor information
- **Status**: ✅ Complete
  - [x] Create MedicalRecordForm with validation
  - [x] Implement CRUD routes with permission checks
  - [x] Create form templates (add/edit medical records)
  - [x] Implement permission helper functions
  - [x] Add buttons and controls to patient detail page

#### 4.2: Appointment Status Visibility Fix
- **Requirement**: Clear appointment status badges with proper contrast
- **Scope**:
  - COMPLETED: Green badge with dark text
  - SCHEDULED: Blue badge with white text
  - CANCELLED: Red badge with white text
  - NO_SHOW: Yellow badge with dark text
- **Status**: ✅ Complete
  - [x] Update Bootstrap 5 badge classes (replace badge-* with bg-*)
  - [x] Ensure proper text contrast
  - [x] Test visibility on different backgrounds

#### 4.3: Medical Record Integration with Appointment Editing
- **Requirement**: Add medical records while editing/completing appointments
- **Scope**:
  - Optional medical record section in appointment edit
  - Combined save for appointment and medical record
  - Linking records to appointments
  - Display in patient medical records
- **Status**: ✅ Complete
  - [x] Enhance appointment edit form with medical record fields
  - [x] Update appointment edit template
  - [x] Implement combined save logic with transactions
  - [x] Add permission helper functions

#### 4.4: Enhanced Patient Detail Page Layout
- **Requirement**: Improved layout with better accessibility
- **Scope**:
  - Clear action buttons for medical records
  - Permission-based UI controls
  - Empty state messaging
  - Consistent styling
- **Status**: 🔄 In Progress
  - [x] Add edit/delete buttons for own records
  - [x] Display creating doctor name
  - [x] Show empty state message
  - [ ] Improve overall page layout and CSS styling
  - [ ] Add responsive design improvements

#### 4.5: Medical Record Form Validation
- **Requirement**: Proper validation for data quality
- **Scope**:
  - Diagnosis field required
  - Clear error messages
  - Success confirmations
  - Data preservation on errors
- **Status**: 🔄 In Progress
  - [x] Form validation implemented
  - [x] Error message display
  - [x] Success confirmations
  - [ ] Comprehensive error handling completion

---

### Feature 5: Financial Analytics Enhancements

**Status**: 🔄 In Progress

**Specification Files**: 
- `/specs/financial-analytics-enhancements/requirements.md`
- `/specs/financial-analytics-enhancements/design.md`
- `/specs/financial-analytics-enhancements/tasks.md`

**Purpose**: Include salary expenses in analytics and ensure consistent INR currency display

**Sub-Features**:

#### 5.1: Salary Expenses in Distribution
- **Requirement**: Include salary expenses in expense distribution chart
- **Scope**:
  - Aggregate salary transactions
  - Display as "Employee Salaries" category
  - Handle cases without salary data
- **Status**: ✅ Complete
  - [x] Update get_expense_summary() function
  - [x] Modify analytics route to include salary data
  - [x] Verify salary aggregation in expense distribution

#### 5.2: INR Currency Formatting
- **Requirement**: All currency displays use ₹ symbol
- **Scope**:
  - Financial analytics page
  - KPI cards
  - Charts and tooltips
  - Transaction lists
  - Expense and revenue data
- **Status**: ✅ Complete
  - [x] Replace $ with ₹ in analytics template
  - [x] Update KPI card formatting
  - [x] Update Chart.js tooltips for INR
  - [x] Update all monetary displays
  - [x] Test graceful handling without salary data

#### 5.3: Expense Categorization
- **Requirement**: Proper salary expense categorization
- **Scope**:
  - Salary transactions as "Employee Salaries" category
  - Grouping in monthly summaries
  - Inclusion in total expense calculations
- **Status**: ✅ Complete
  - [x] Verify salary category handling
  - [x] Update aggregation logic
  - [x] Test expense summaries

---

## Implementation Status

### Overall Project Completion: ~85%

| Component | Status | Completion |
|-----------|--------|-----------|
| **Core System** | ✅ Complete | 95% |
| **User Approval System** | ✅ Complete | 100% |
| **Appointment UI Enhancements** | ✅ Complete | 100% |
| **Doctor-Patient Enhancements** | 🔄 In Progress | 85% |
| **Financial Analytics Enhancements** | ✅ Complete | 100% |
| **Testing & QA** | 🔄 In Progress | 60% |
| **Documentation** | 🔄 In Progress | 70% |

### Task Breakdown by Feature

#### Hospital Management System
- [x] Project structure and Flask app factory pattern
- [x] Database models and relationships
- [x] Authentication and authorization system
- [x] User management functionality
- [x] Appointment management system
- [x] Financial management system
- [x] Medical records system
- [x] Role-specific dashboards
- [ ] Complete test suite

#### User Approval System
- [x] User model approval status fields
- [x] Approval workflow implementation
- [x] Admin approval interface
- [x] Notification system
- [x] Audit logging
- [x] Account disabling functionality
- [ ] Enhanced user management interface integration

#### Appointment UI Enhancements
- [x] Currency display consistency (₹)
- [x] Action button visibility improvements
- [x] Enhanced billing form and backend
- [x] Billing item database model
- [x] Appointment completion backend
- [x] Appointment complete template
- [x] Financial integration
- [x] Form validation and error handling
- [ ] Unit tests for billing functionality
- [ ] Appointment view update with billing display

#### Doctor-Patient Detail Enhancements
- [x] Medical record CRUD routes
- [x] Medical record form templates
- [x] Appointment status badge fixes
- [x] Patient detail page enhancement
- [x] Appointment edit medical record integration
- [x] Permission helper functions
- [ ] Overall page layout improvements
- [ ] Comprehensive error handling

#### Financial Analytics Enhancements
- [x] Salary expense inclusion
- [x] INR currency formatting
- [x] Analytics route updates
- [x] Chart formatting updates
- [x] Salary data aggregation
- [x] Testing

---

## Database Schema

### User Management

```
users (Base Table)
├── id (PK)
├── username (UNIQUE, INDEX)
├── email (UNIQUE, INDEX)
├── password_hash
├── role (ENUM: ADMIN, DOCTOR, PATIENT, RECEPTION_MANAGER)
├── is_active (BOOLEAN)
├── approval_status (ENUM: PENDING, APPROVED, REJECTED, INDEX)
├── created_by (FK → users.id)
├── approved_by (FK → users.id)
├── approved_at (DATETIME)
├── reset_token (UNIQUE)
├── reset_token_expiry
├── created_at
└── updated_at

doctors (Extends users via role field)
├── id (PK, FK → users.id)
├── specialization
├── license_number
├── phone
├── consultation_fee
├── available_hours (JSON)
└── created_at

patients (Extends users via role field)
├── id (PK, FK → users.id)
├── date_of_birth
├── gender
├── phone
├── address
├── emergency_contact
├── medical_history (TEXT)
└── created_at
```

### Appointment Management

```
appointments
├── id (PK)
├── patient_id (FK → users.id, INDEX)
├── doctor_id (FK → users.id, INDEX)
├── appointment_date (DATETIME, INDEX)
├── duration (INTEGER: minutes)
├── status (ENUM: SCHEDULED, COMPLETED, CANCELLED, NO_SHOW)
├── fee_amount (DECIMAL)
├── notes (TEXT)
├── created_by (FK → users.id)
├── created_at
└── updated_at

appointment_billing_items
├── id (PK)
├── appointment_id (FK → appointments.id)
├── description (VARCHAR 200)
├── amount (DECIMAL 10,2)
└── created_at
```

### Financial Management

```
transactions
├── id (PK)
├── transaction_type (ENUM: INCOME, EXPENSE)
├── category (VARCHAR: e.g., "Consultation", "Staff Salary", "Equipment")
├── amount (DECIMAL)
├── description (TEXT)
├── reference_type (VARCHAR: for polymorphic relationship)
├── reference_id (INTEGER)
├── processed_by (FK → users.id)
├── transaction_date (DATETIME, INDEX)
└── created_at

salaries
├── id (PK)
├── employee_id (FK → users.id, INDEX)
├── base_salary (DECIMAL)
├── bonus (DECIMAL)
├── deductions (DECIMAL)
├── net_salary (DECIMAL)
├── pay_period (VARCHAR)
├── payment_date (DATETIME)
├── status (ENUM: PENDING, PAID)
└── created_at

patient_billing
├── id (PK)
├── patient_id (FK → users.id, INDEX)
├── appointment_id (FK → appointments.id)
├── total_amount (DECIMAL)
├── paid_amount (DECIMAL)
├── outstanding_balance (DECIMAL)
├── payment_status (ENUM: PENDING, PARTIAL, PAID)
├── billing_date (DATETIME)
└── created_at
```

### Medical Records

```
medical_records
├── id (PK)
├── patient_id (FK → users.id, INDEX)
├── doctor_id (FK → users.id)
├── appointment_id (FK → appointments.id, NULLABLE)
├── diagnosis (TEXT)
├── treatment (TEXT)
├── prescription (TEXT)
├── notes (TEXT)
├── follow_up_required (BOOLEAN)
├── follow_up_date (DATE)
├── follow_up_notes (TEXT)
├── created_at
└── updated_at

medical_documents
├── id (PK)
├── medical_record_id (FK → medical_records.id)
├── file_path (VARCHAR)
├── file_name (VARCHAR)
├── document_type (VARCHAR)
└── created_at
```

### Approval & Audit

```
user_approval_logs
├── id (PK)
├── user_id (FK → users.id, INDEX)
├── action (VARCHAR: "CREATED", "APPROVED", "REJECTED", "DISABLED", "ENABLED")
├── performed_by (FK → users.id)
├── reason (TEXT)
├── created_at

pending_notifications
├── id (PK)
├── user_id (FK → users.id, INDEX)
├── notification_type (VARCHAR)
├── is_read (BOOLEAN)
└── created_at
```

---

## API & Route Structure

### Authentication Routes (`/auth`)

```
GET    /login                          # Login page
POST   /login                          # Process login with approval check
GET    /register                       # Registration page
POST   /register                       # Process self-registration (PENDING status)
GET    /logout                         # Logout
GET    /reset-password                 # Reset password request page
POST   /reset-password                 # Process password reset request
GET    /reset-password/<token>         # Reset password form
POST   /reset-password/<token>         # Process password reset with token validation
```

### Admin Routes (`/admin`)

```
GET    /                               # Admin dashboard with approval queue
GET    /users                          # User management list
POST   /users                          # Create new user (auto-approved)
GET    /users/<id>                     # User detail page
POST   /users/<id>/edit                # Edit user
POST   /users/<id>/delete              # Soft delete user
POST   /users/<id>/disable             # Disable user account
POST   /users/<id>/enable              # Enable disabled user
GET    /users/pending-approvals        # Pending approvals list
POST   /users/<id>/approve             # Approve pending user
POST   /users/<id>/reject              # Reject pending user
```

### Doctor Routes (`/doctor`)

```
GET    /                               # Doctor dashboard
GET    /appointments                   # Doctor appointments list
POST   /appointments                   # Create appointment
GET    /appointments/<id>              # View appointment details
POST   /appointments/<id>/edit         # Edit appointment (with medical record)
POST   /appointments/<id>/complete     # Complete appointment with enhanced billing
POST   /appointments/<id>/cancel       # Cancel appointment

GET    /patients                       # Patient list
GET    /patients/<id>                  # Patient detail page with medical records
POST   /patients/<id>/medical-records  # Create medical record
GET    /medical-records/<id>/edit      # Edit medical record (own records only)
POST   /medical-records/<id>/edit      # Save edited medical record
POST   /medical-records/<id>/delete    # Delete medical record (own records only)
```

### Patient Routes (`/patient`)

```
GET    /                               # Patient dashboard
GET    /appointments                   # Patient appointments list
POST   /appointments                   # Create appointment (self-booking)
GET    /appointments/<id>              # View appointment details
POST   /appointments/<id>/cancel       # Cancel appointment
GET    /profile                        # Patient profile
POST   /profile                        # Update patient profile
GET    /medical-records                # Medical records list
GET    /medical-records/<id>           # Medical record details
```

### Reception Routes (`/reception`)

```
GET    /                               # Reception dashboard
GET    /appointments                   # Appointments list
POST   /appointments                   # Create appointment
GET    /appointments/<id>              # View appointment
POST   /appointments/<id>/edit         # Edit appointment
POST   /appointments/<id>/cancel       # Cancel appointment
GET    /patients                       # Patient list
POST   /patients                       # Create patient (auto-approved)
GET    /patients/<id>                  # Patient detail
POST   /patients/<id>/edit             # Edit patient info
GET    /billing                        # Patient billing list
POST   /billing/<id>/process-payment   # Process payment
```

### Appointment Routes (`/appointment`)

```
GET    /complete/<id>                  # Appointment complete form
POST   /complete/<id>                  # Complete appointment with billing
GET    /<id>/medical-records           # Appointment medical records
```

### Financial Routes (`/financial`)

```
GET    /analytics                      # Financial analytics dashboard with salary expenses & INR
GET    /transactions                   # Transaction list
GET    /transactions/<id>              # Transaction details
GET    /earnings                       # Earnings reports
GET    /expenses                       # Expense reports
GET    /salaries                       # Salary management
POST   /salaries                       # Create salary record
POST   /salaries/<id>/pay              # Process salary payment
GET    /billing                        # Patient billing
POST   /billing/<id>/process           # Process payment
```

### Main Routes (`/`)

```
GET    /                               # Landing page / role-based dashboard redirect
GET    /dashboard                      # Role-specific dashboard redirect
GET    /profile                        # Current user profile
POST   /profile                        # Update current user profile
```

---

## Testing & Quality Assurance

### Testing Strategy

#### Unit Testing
- Model tests for all database models
- Service layer tests (UserCreationService, ApprovalService)
- Form validation tests
- Utility function tests
- Permission and authorization tests

#### Integration Testing
- Complete user workflows (registration → approval → login → operations)
- Appointment booking with availability checking
- Financial transaction processing
- Medical record creation and access control
- Appointment completion with billing

#### User Acceptance Testing
- Role-specific workflows for all 4 user types
- Approval workflow testing
- Financial reporting accuracy
- UI/UX consistency testing
- Responsive design testing

#### Test Coverage Targets
- Core models: 90%+
- Service layer: 85%+
- Routes: 80%+
- Overall: 75%+

### Quality Standards

- All code follows PEP 8 style guidelines
- Comprehensive docstrings on all functions and classes
- HTML/CSS validates to W3C standards
- WCAG 2.1 AA accessibility compliance
- Cross-browser testing (Chrome, Firefox, Safari, Edge)
- Mobile responsiveness testing (iOS, Android)

---

## Security & Compliance

### Authentication & Authorization

1. **Password Security**
   - Werkzeug password hashing with salt
   - Minimum 8 characters enforced
   - Special character recommendations

2. **Session Management**
   - Flask-Login session-based authentication
   - Secure session cookie configuration
   - Configurable timeout (default: 30 minutes)
   - Automatic logout on browser close option

3. **Role-Based Access Control**
   - Custom decorators for route protection (`@require_role()`)
   - Resource-level access control (users access only their data)
   - Prevention of privilege escalation
   - Admin-only sensitive operations

4. **CSRF Protection**
   - Flask-WTF CSRF protection on all forms
   - CSRF token validation on all POST/PUT/DELETE requests

### Data Protection

1. **Input Validation**
   - Client-side validation with JavaScript
   - Server-side validation on all forms
   - SQL injection prevention through SQLAlchemy ORM
   - XSS prevention through template escaping

2. **Data Privacy**
   - Soft-delete for data preservation
   - Audit trails for all sensitive operations
   - Doctor-patient relationship verification
   - Medical record access control

3. **Financial Data**
   - Decimal precision for monetary amounts (10,2)
   - Transaction logging with user attribution
   - Salary confidentiality (only own/admin view)
   - Payment status tracking

### Compliance

- **HIPAA-like Privacy**: Medical records access control
- **Financial Controls**: Transaction audit trails
- **User Management**: Approval workflows and audit logs
- **Data Integrity**: Foreign key constraints and cascading rules

### Error Handling

- Global error handlers (400, 403, 404, 500)
- User-friendly error messages
- No sensitive information in error messages
- Proper HTTP status codes
- Logging of all errors with context

---

## Roadmap & Future Enhancements

### Phase 1: Current Implementation (In Progress)

**Timeline**: January 2026
- ✅ Hospital Management System core
- ✅ User Approval System
- ✅ Appointment UI Enhancements
- 🔄 Doctor-Patient Detail Enhancements (85%)
- ✅ Financial Analytics Enhancements

**Deliverables**:
- Fully functional hospital management system
- Approval workflow for new users
- Enhanced appointment management with billing
- Complete financial analytics
- Comprehensive documentation

### Phase 2: Testing & Optimization (Planned)

**Timeline**: February 2026
- Complete unit and integration test suite
- Performance optimization and caching
- Database query optimization
- UI/UX refinement based on testing
- Mobile app responsive design finalization

### Phase 3: Advanced Features (Planned)

**Timeline**: March-April 2026
- Prescription management system
- Lab test order and result tracking
- Medical imaging integration
- Telemedicine/Video consultation support
- SMS/Email notification enhancement
- Advanced analytics and reporting

### Phase 4: Enterprise Features (Future)

**Timeline**: May 2026+
- Multi-hospital support
- Insurance integration
- EDI (Electronic Data Interchange) compliance
- DICOM medical imaging support
- Advanced AI-based analytics
- Mobile applications (iOS/Android)
- API for third-party integrations

---

## Development Guidelines

### Code Standards

1. **Python Code**
   - Follow PEP 8 style guide
   - Use type hints where applicable
   - Comprehensive docstrings (Google style)
   - Max line length: 100 characters

2. **Database**
   - Use SQLAlchemy ORM exclusively
   - Add proper indexes for frequently queried fields
   - Use database migrations for all schema changes
   - Implement referential integrity constraints

3. **Frontend**
   - Bootstrap 5 for responsive design
   - Semantic HTML5 structure
   - CSS follows BEM methodology
   - JavaScript is vanilla with progressive enhancement

4. **Testing**
   - Unit tests for all new features
   - Integration tests for workflows
   - Fixtures for database testing
   - Mock external services

### Git Workflow

1. Feature branches from `main`
2. Branch naming: `feature/description` or `fix/description`
3. Pull requests require code review
4. Tests must pass before merge
5. Semantic commit messages

### Documentation

1. Code comments for complex logic
2. Docstrings for all functions/classes
3. README for setup and usage
4. API documentation for endpoints
5. Database schema documentation
6. Architecture diagrams where helpful

---

## Key Files Reference

### Core Application
- `run.py` - Application entry point
- `config.py` - Configuration management
- `app/__init__.py` - App factory and initialization
- `requirements.txt` - Python dependencies

### Models
- `app/models/user.py` - User, Doctor, Patient models with approval status
- `app/models/appointment.py` - Appointment and billing item models
- `app/models/financial.py` - Transaction, Salary, PatientBilling models
- `app/models/medical.py` - Medical records and documents
- `app/models/approval.py` - Approval logging models

### Blueprints
- `app/auth/routes.py` - Authentication with approval checks
- `app/admin/routes.py` - Admin dashboard and user management with approval interface
- `app/doctor/routes.py` - Doctor interface with medical records and appointment management
- `app/patient/routes.py` - Patient dashboard and appointment booking
- `app/reception/routes.py` - Reception management
- `app/appointment/routes.py` - Appointment management with enhanced billing
- `app/financial/routes.py` - Financial analytics with salary expenses and INR formatting

### Services
- `app/services/user_creation.py` - User creation with approval logic
- `app/services/approval_service.py` - Approval management operations
- `app/services/notification.py` - Email and notification system

### Utilities
- `app/utils/decorators.py` - Role-based access decorators
- `app/utils/error_handlers.py` - Global error handling
- `app/utils/security.py` - Security utilities
- `app/utils/logging_config.py` - Logging configuration

### Templates
- `app/templates/base.html` - Base template with navigation
- `app/templates/auth/` - Authentication templates
- `app/templates/admin/` - Admin interface templates
- `app/templates/doctor/` - Doctor interface templates including patient_detail.html with medical records
- `app/templates/appointment/` - Appointment templates including complete.html with enhanced billing
- `app/templates/financial/` - Financial templates including analytics.html with INR formatting

---

## Maintenance & Support

### Regular Tasks

1. **Database Maintenance**
   - Monitor database size and performance
   - Regular backups of production database
   - Cleanup of soft-deleted records (archival)
   - Index optimization

2. **Security**
   - Regular dependency updates
   - Security patch application
   - Access control audits
   - Password policy enforcement

3. **Monitoring**
   - Application error monitoring
   - Performance monitoring and alerting
   - Database query performance
   - User activity auditing

4. **Documentation**
   - Keep API documentation current
   - Update architecture diagrams as needed
   - Maintain changelog
   - Document troubleshooting procedures

---

## Contact & Support

For questions about specifications or implementation details, refer to the individual specification files:
- Hospital Management System: `.kiro/specs/hospital-management-system/`
- User Approval System: `.kiro/specs/user-approval-system/`
- Appointment UI: `.kiro/specs/appointment-ui-enhancements/`
- Doctor-Patient Enhancements: `.kiro/specs/doctor-patient-detail-enhancements/`
- Financial Analytics: `.kiro/specs/financial-analytics-enhancements/`

---

**Document Version**: 1.0  
**Last Updated**: January 22, 2026  
**Status**: Active Development  
**Next Review**: Upon feature completion or quarterly
