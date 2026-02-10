# Design Document

## Overview

This design document outlines the technical approach for enhancing the doctor patient detail page with improved medical history management, better styling, and integrated medical record creation. The solution focuses on maintaining existing functionality while adding new features with proper access controls and improved user experience.

## Architecture

### Component Structure

```
Doctor Patient Detail Page
├── Patient Information Card (existing)
├── Medical History Management Section (enhanced)
│   ├── Add Medical Record Button
│   ├── Medical Records List with Edit Controls
│   └── Medical Record Form Modal/Page
├── Appointment History Table (styling fixes)
└── Medical Records Accordion (enhanced with permissions)
```

### Data Flow

1. **Medical Record Creation Flow**:
   - Doctor clicks "Add Medical Record" → Form displays → Validation → Save with doctor_id → Refresh view
   
2. **Medical Record Edit Flow**:
   - Check ownership → Display edit form → Validation → Update record → Refresh view
   
3. **Appointment Edit with Medical Record**:
   - Edit appointment → Optional medical record section → Save both entities in transaction

## Components and Interfaces

### 1. Medical Record Management Component

#### New Routes Required
```python
# In app/doctor/routes.py
@bp.route('/patients/<int:patient_id>/medical-records/add', methods=['GET', 'POST'])
@bp.route('/medical-records/<int:record_id>/edit', methods=['GET', 'POST'])
@bp.route('/medical-records/<int:record_id>/delete', methods=['POST'])
```

#### Form Classes
```python
# In app/doctor/forms.py
class MedicalRecordForm(FlaskForm):
    diagnosis = TextAreaField('Diagnosis', validators=[DataRequired(), Length(min=10, max=1000)])
    treatment = TextAreaField('Treatment', validators=[Length(max=1000)])
    prescription = TextAreaField('Prescription', validators=[Length(max=500)])
    notes = TextAreaField('Additional Notes', validators=[Length(max=1000)])
    follow_up_required = BooleanField('Follow-up Required')
    follow_up_date = DateField('Follow-up Date', validators=[Optional()])
    follow_up_notes = TextAreaField('Follow-up Notes', validators=[Length(max=500)])
    submit = SubmitField('Save Medical Record')
```

### 2. Enhanced Patient Detail Template

#### Medical Records Section Enhancement
- Add permission-based edit/delete buttons
- Display creating doctor information
- Improve visual hierarchy with cards instead of accordion
- Add "Add Medical Record" call-to-action button

#### Appointment History Table Fixes
- Replace `badge-*` classes with Bootstrap 5 `bg-*` classes
- Ensure proper text contrast for all status badges
- Add responsive table wrapper

### 3. Appointment Edit Integration

#### Enhanced Appointment Edit Form
```python
# In app/appointment/forms.py - Add to existing EditAppointmentForm
class EditAppointmentForm(FlaskForm):
    # ... existing fields ...
    
    # Medical record fields (optional)
    add_medical_record = BooleanField('Add Medical Record')
    diagnosis = TextAreaField('Diagnosis', validators=[Optional(), Length(max=1000)])
    treatment = TextAreaField('Treatment', validators=[Optional(), Length(max=1000)])
    prescription = TextAreaField('Prescription', validators=[Optional(), Length(max=500)])
    medical_notes = TextAreaField('Medical Notes', validators=[Optional(), Length(max=1000)])
```

## Data Models

### Existing Models (No Changes Required)
- `MedicalRecord` model already has all required fields
- `Appointment` model already supports medical record relationship
- `Patient` and `Doctor` models are sufficient

### Permission Logic
```python
def can_edit_medical_record(current_user, medical_record):
    """Check if current user can edit the medical record."""
    return (current_user.role == UserRole.DOCTOR and 
            medical_record.doctor_id == current_user.id)

def can_view_medical_record(current_user, patient_id):
    """Check if current user can view patient's medical records."""
    return (current_user.role == UserRole.DOCTOR and 
            has_treated_patient(current_user.id, patient_id))
```

## Error Handling

### Validation Errors
- Form validation with clear error messages
- Server-side validation for all medical record fields
- Proper error handling for database operations

### Permission Errors
- 403 Forbidden for unauthorized edit attempts
- Clear flash messages for permission violations
- Graceful fallback to read-only view

### Database Errors
- Transaction rollback for failed operations
- Proper error logging
- User-friendly error messages

## Testing Strategy

### Unit Tests
```python
# Test medical record CRUD operations
def test_create_medical_record()
def test_edit_own_medical_record()
def test_cannot_edit_other_doctor_record()
def test_medical_record_form_validation()

# Test appointment integration
def test_add_medical_record_during_appointment_edit()
def test_appointment_medical_record_linking()
```

### Integration Tests
```python
# Test complete workflows
def test_doctor_patient_detail_workflow()
def test_medical_record_permissions_workflow()
def test_appointment_edit_with_medical_record_workflow()
```

### UI Tests
```python
# Test styling and visibility
def test_appointment_status_badge_visibility()
def test_medical_record_edit_buttons_display()
def test_responsive_layout()
```

## Implementation Phases

### Phase 1: Core Medical Record Management
1. Create medical record forms and validation
2. Implement CRUD routes with permission checks
3. Add basic templates for medical record management

### Phase 2: Patient Detail Page Enhancement
1. Update patient detail template with new medical record section
2. Fix appointment status badge styling
3. Add permission-based UI controls

### Phase 3: Appointment Integration
1. Enhance appointment edit form with medical record fields
2. Implement combined save logic
3. Update appointment edit template

### Phase 4: Styling and Polish
1. Improve overall page layout and spacing
2. Add responsive design improvements
3. Implement consistent button styling and icons

## Security Considerations

### Access Control
- Verify doctor can only edit their own medical records
- Ensure doctor has treated the patient before allowing access
- Validate all form inputs server-side

### Data Protection
- Sanitize all text inputs to prevent XSS
- Use CSRF protection on all forms
- Implement proper session management

### Audit Trail
- Log all medical record creation and modifications
- Track which doctor created/modified each record
- Maintain timestamps for all operations