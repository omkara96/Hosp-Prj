# Design Document

## Overview

This design restructures the hospital management system to remove patient login capabilities, treat patients as data entities managed by staff, add auto-incrementing IDs to all tables, introduce a nurse role, and provide comprehensive printing functionality for patient documents.

## Architecture

### Database Schema Changes

#### Auto-Incrementing IDs
- Add `id` column as primary key with AUTO_INCREMENT to all tables lacking it
- Migrate existing data to preserve relationships
- Update foreign key references to use new auto-incrementing IDs

#### Patient Model Restructure
- Remove User relationship from Patient model
- Add direct patient fields: name, email, phone, address, date_of_birth, gender
- Maintain relationships to appointments, billing, medical records
- Add patient_id as unique identifier separate from user system

#### User Role Enhancement
- Add NURSE role to UserRole enum
- Update role-based access control to include nurse permissions
- Maintain existing ADMIN, DOCTOR, RECEPTION, FINANCIAL roles

### Components and Interfaces

#### Patient Management Service
```python
class PatientService:
    def create_patient(patient_data: dict) -> Patient
    def update_patient(patient_id: int, patient_data: dict) -> Patient
    def get_patient(patient_id: int) -> Patient
    def search_patients(criteria: dict) -> List[Patient]
    def delete_patient(patient_id: int) -> bool
```

#### Authentication Changes
- Remove patient authentication routes
- Disable patient login functionality
- Redirect patient URLs to staff interfaces
- Update middleware to reject patient access attempts

#### Printing Service
```python
class PrintingService:
    def generate_patient_profile(patient_id: int) -> str
    def generate_medical_history(patient_id: int) -> str
    def generate_billing_report(patient_id: int) -> str
    def generate_prescription(appointment_id: int) -> str
    def format_for_print(content: str, document_type: str) -> str
```

## Data Models

### Updated Patient Model
```python
class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    patient_id = db.Column(db.String(20), unique=True, nullable=False)  # P001, P002, etc.
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(120), nullable=True)
    phone = db.Column(db.String(20), nullable=False)
    address = db.Column(db.Text, nullable=True)
    date_of_birth = db.Column(db.Date, nullable=False)
    gender = db.Column(db.Enum(Gender), nullable=False)
    emergency_contact = db.Column(db.String(100), nullable=True)
    emergency_phone = db.Column(db.String(20), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    appointments = db.relationship('Appointment', backref='patient', lazy=True)
    medical_records = db.relationship('MedicalRecord', backref='patient', lazy=True)
    billings = db.relationship('Billing', backref='patient', lazy=True)
```

### Updated User Model
```python
class UserRole(Enum):
    ADMIN = "admin"
    DOCTOR = "doctor"
    NURSE = "nurse"  # New role
    RECEPTION = "reception"
    FINANCIAL = "financial"

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    # ... existing fields
    role = db.Column(db.Enum(UserRole), nullable=False)
```

### Auto-Increment Migration Strategy
```sql
-- Example for tables without auto-increment IDs
ALTER TABLE existing_table ADD COLUMN id INT AUTO_INCREMENT PRIMARY KEY FIRST;
UPDATE foreign_key_table SET table_id = (SELECT id FROM existing_table WHERE existing_table.old_key = foreign_key_table.old_key);
```

## Error Handling

### Patient Access Prevention
- Middleware to intercept patient route access
- Custom error pages for disabled patient functionality
- Graceful handling of existing patient session data

### Migration Error Handling
- Rollback capabilities for failed migrations
- Data validation before and after migration
- Backup creation before structural changes

### Printing Error Handling
- Fallback for missing patient data
- Error handling for PDF generation failures
- Validation of print-ready content

## Testing Strategy

### Unit Tests
- Patient service CRUD operations
- User role validation and permissions
- Printing service document generation
- Migration script validation

### Integration Tests
- Patient workflow without login functionality
- Staff access to patient management features
- End-to-end printing functionality
- Role-based access control with nurse role

### Migration Tests
- Data integrity validation
- Foreign key relationship preservation
- Auto-increment ID assignment
- Patient-to-data-entity conversion

## Implementation Phases

### Phase 1: Database Schema Updates
1. Create migration scripts for auto-incrementing IDs
2. Add nurse role to user system
3. Update Patient model structure
4. Test migration with sample data

### Phase 2: Authentication System Changes
1. Disable patient login routes
2. Remove patient authentication middleware
3. Update role-based access control
4. Redirect patient URLs to staff interfaces

### Phase 3: Patient Management Interface
1. Update patient creation/editing forms
2. Modify patient listing and search functionality
3. Update appointment booking to work with new patient model
4. Test staff workflows with new patient system

### Phase 4: Printing Functionality
1. Create print-friendly templates
2. Implement printing service
3. Add print buttons to relevant interfaces
4. Test document generation and formatting

### Phase 5: Data Migration and Cleanup
1. Migrate existing patient users to patient entities
2. Clean up unused patient authentication code
3. Update all references to old patient model
4. Comprehensive testing of entire system