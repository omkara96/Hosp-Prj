# Design Document

## Overview

This design addresses UI improvements and enhanced billing functionality for the appointment management system. The solution focuses on currency consistency, improved action button visibility, and comprehensive billing capabilities during appointment completion.

## Architecture

### Component Structure
```
Appointment UI Enhancements
├── Currency Display Updates
│   ├── Doctor Appointments Template
│   └── Appointment Complete Template
├── Action Button Improvements
│   ├── CSS Enhancements
│   └── Responsive Design Updates
└── Enhanced Billing System
    ├── Fee Editing Interface
    ├── Additional Billing Items
    └── Integration with Financial System
```

### Data Flow
1. **Currency Display**: Template-level changes to replace $ with ₹ symbols
2. **Action Buttons**: CSS and HTML structure improvements for better visibility
3. **Billing Enhancement**: Form extensions to capture additional billing data
4. **Data Persistence**: Integration with existing billing and financial models

## Components and Interfaces

### 1. Currency Display Component

**Purpose**: Ensure consistent INR currency display across appointment templates

**Implementation**:
- Update `app/templates/doctor/appointments.html` fee display
- Update `app/templates/appointment/complete.html` fee display
- Use ₹ symbol consistently in all currency contexts

**Template Changes**:
```html
<!-- Before -->
<td>${{ "%.2f"|format(appointment.fee_amount) }}</td>

<!-- After -->
<td>₹{{ "%.2f"|format(appointment.fee_amount) }}</td>
```

### 2. Action Button Enhancement Component

**Purpose**: Improve visibility and usability of action buttons on doctor appointments page

**CSS Improvements**:
- Ensure proper button spacing and sizing
- Add hover effects for better user feedback
- Improve mobile responsiveness
- Enhance tooltip visibility

**HTML Structure**:
```html
<div class="btn-group btn-group-sm" role="group">
    <a href="..." class="btn btn-outline-primary" title="View Details" data-bs-toggle="tooltip">
        <i class="fas fa-eye"></i>
        <span class="d-none d-md-inline ms-1">View</span>
    </a>
    <!-- Additional buttons with text labels -->
</div>
```

### 3. Enhanced Billing Interface

**Purpose**: Allow doctors to edit fees and add additional billing items during appointment completion

**Form Structure**:
```python
class EnhancedAppointmentCompleteForm(FlaskForm):
    # Existing fields
    diagnosis = TextAreaField('Diagnosis', validators=[DataRequired()])
    treatment = TextAreaField('Treatment')
    prescription = TextAreaField('Prescription')
    notes = TextAreaField('Medical Notes')
    
    # Enhanced billing fields
    consultation_fee = DecimalField('Consultation Fee', validators=[NumberRange(min=0)])
    additional_items = FieldList(FormField(BillingItemForm), min_entries=0)
    
    # Billing item sub-form
    class BillingItemForm(FlaskForm):
        description = StringField('Description', validators=[DataRequired()])
        amount = DecimalField('Amount', validators=[DataRequired(), NumberRange(min=0)])
```

**Interface Design**:
- Collapsible billing section in appointment complete form
- Dynamic add/remove functionality for additional billing items
- Real-time total calculation
- Clear separation between consultation fee and additional charges

### 4. Billing Data Model Extensions

**Database Schema**:
```python
class AppointmentBillingItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointment.id'), nullable=False)
    description = db.Column(db.String(200), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    appointment = db.relationship('Appointment', backref='billing_items')
```

## Data Models

### Enhanced Appointment Model
- Add relationship to billing items
- Update fee calculation methods to include additional charges
- Add methods for total billing amount calculation

### Billing Integration
- Extend existing billing records to include itemized charges
- Update financial reporting to include additional billing items
- Maintain audit trail for billing changes

## Error Handling

### Validation Rules
1. **Fee Amounts**: Must be positive numbers with up to 2 decimal places
2. **Billing Items**: Description required, amount must be positive
3. **Total Calculation**: Prevent overflow and handle edge cases

### Error Messages
- Clear, user-friendly error messages for validation failures
- Contextual help text for billing fields
- Confirmation dialogs for significant billing changes

### Error Recovery
- Auto-save draft billing information
- Ability to revert changes before final submission
- Graceful handling of network errors during form submission

## Testing Strategy

### Unit Tests
- Currency display formatting functions
- Billing calculation logic
- Form validation rules
- Database model relationships

### Integration Tests
- Complete appointment workflow with enhanced billing
- Financial system integration
- Billing report generation with additional items

### UI Tests
- Action button visibility and functionality
- Responsive design on various screen sizes
- Form interaction and validation feedback
- Currency display consistency across pages

### User Acceptance Tests
- Doctor workflow for completing appointments with billing
- Billing accuracy and integration with financial reports
- User interface usability and accessibility

## Implementation Considerations

### Performance
- Minimize database queries for billing item retrieval
- Efficient calculation of totals on client-side
- Optimized form submission handling

### Security
- Validate all billing amounts server-side
- Ensure proper authorization for fee modifications
- Audit trail for all billing changes

### Accessibility
- Proper ARIA labels for dynamic billing forms
- Keyboard navigation support
- Screen reader compatibility for currency displays

### Browser Compatibility
- Cross-browser testing for enhanced UI elements
- Progressive enhancement for older browsers
- Mobile-first responsive design approach