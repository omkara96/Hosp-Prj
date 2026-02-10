# User Approval System Design

## Overview

The user approval system adds an approval workflow to the existing user management system. It introduces approval status tracking, role-based user creation permissions, and an admin interface for managing pending approvals.

## Architecture

### Database Schema Changes

#### User Model Extensions
- Add `approval_status` field (PENDING, APPROVED, REJECTED)
- Add `created_by` field to track who created the user
- Add `approved_by` field to track who approved the user
- Add `approved_at` timestamp
- Modify `is_active` logic to consider approval status

#### New Models
- `UserApprovalLog` - Track approval status changes
- `PendingNotification` - Track admin notifications for pending approvals

### User Creation Flow

```mermaid
flowchart TD
    A[User Creation Request] --> B{Who is creating?}
    B -->|Admin| C[Create with APPROVED status]
    B -->|Reception Manager| D{Target Role?}
    B -->|Self Registration| E[Create with PENDING status]
    
    D -->|Doctor/Patient| F[Create with APPROVED status]
    D -->|Admin/Reception| G[Deny Creation]
    
    C --> H[User can login immediately]
    F --> H
    E --> I[Notify admins]
    I --> J[User waits for approval]
    G --> K[Show error message]
```

### User Disabling Flow

```mermaid
flowchart TD
    A[Admin Action] --> B{Action Type?}
    B -->|Disable User| C[Set is_active = False]
    B -->|Enable User| D[Set is_active = True]
    
    C --> E[Log Disable Action]
    D --> F[Log Enable Action]
    
    E --> G[User Cannot Login]
    F --> H[User Can Login Again]
    
    G --> I[Show Disabled Message]
    H --> J[Normal Login Flow]
```

### Login Flow

```mermaid
flowchart TD
    A[Login Attempt] --> B[Validate Credentials]
    B -->|Invalid| C[Show login error]
    B -->|Valid| D{Check Account Status}
    
    D -->|APPROVED & Active| E[Allow Login]
    D -->|PENDING| F[Show pending message]
    D -->|REJECTED| G[Show rejected message]
    D -->|Inactive/Disabled| H[Show disabled message]
```

## Components and Interfaces

### 1. User Model Updates

```python
class User(db.Model):
    # Existing fields...
    approval_status = db.Column(db.Enum(ApprovalStatus), default=ApprovalStatus.PENDING)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    approved_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    approved_at = db.Column(db.DateTime)
    
    # Relationships
    creator = db.relationship('User', foreign_keys=[created_by], remote_side=[id])
    approver = db.relationship('User', foreign_keys=[approved_by], remote_side=[id])
```

### 2. Approval Status Enum

```python
class ApprovalStatus(Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
```

### 3. User Creation Service

```python
class UserCreationService:
    def create_user(self, user_data, creator=None):
        # Determine approval status based on creator role
        # Create user with appropriate status
        # Send notifications if needed
        # Log creation action
```

### 4. Approval Management Service

```python
class ApprovalService:
    def approve_user(self, user_id, approver):
        # Update user status to APPROVED
        # Set approver and approval timestamp
        # Activate user account
        # Log approval action
        # Send notification to user
    
    def reject_user(self, user_id, approver, reason=None):
        # Update user status to REJECTED
        # Log rejection action
        # Optionally send notification to user
```

### 5. Authentication Updates

- Modify login logic to check approval status
- Add approval status messages to login form
- Update user session handling

### 6. Admin Interface Components

- Pending approvals dashboard widget
- User approval management page
- Bulk approval actions
- Approval history view

## Data Models

### UserApprovalLog
```python
class UserApprovalLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    action = db.Column(db.String(50))  # CREATED, APPROVED, REJECTED
    performed_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    reason = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
```

### PendingNotification
```python
class PendingNotification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    notification_type = db.Column(db.String(50))
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
```

## Error Handling

### User Creation Errors
- Duplicate username/email validation
- Role permission validation
- Required field validation

### Approval Errors
- User not found
- Invalid status transitions
- Permission validation

### Login Errors
- Account pending approval
- Account rejected
- Account inactive

## Testing Strategy

### Unit Tests
- User creation with different creator roles
- Approval status transitions
- Login validation with different statuses
- Permission checks for user creation

### Integration Tests
- Complete registration and approval flow
- Admin approval interface
- Notification system
- Role-based access control

### User Acceptance Tests
- Self-registration flow
- Admin approval workflow
- Reception manager user creation
- Login with different account statuses

## Security Considerations

### Access Control
- Only admins can approve/reject users
- Reception managers limited to creating doctors/patients
- Self-registered users cannot access system until approved

### Audit Trail
- Log all user creation actions
- Track approval/rejection decisions
- Record who performed each action

### Data Validation
- Validate user roles during creation
- Prevent privilege escalation
- Sanitize user input

## Performance Considerations

### Database Optimization
- Index approval_status for quick filtering
- Index created_at for sorting pending approvals
- Optimize queries for admin dashboard

### Caching
- Cache pending approval counts
- Cache user approval status for session

### Scalability
- Batch approval operations
- Pagination for large user lists
- Efficient notification system