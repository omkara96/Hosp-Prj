# User Approval System Requirements

## Introduction

This feature implements a user approval system to ensure that only authorized users can access the hospital management system. The system differentiates between users created by authorized staff (who can login immediately) and self-registered users (who require admin approval).

## Requirements

### Requirement 1: User Creation Authorization

**User Story:** As a system administrator, I want to control who can create users and set their initial status, so that I can maintain security and proper user management.

#### Acceptance Criteria

1. WHEN an admin creates a user THEN the user SHALL be automatically approved and active
2. WHEN a reception manager creates a doctor or patient THEN the user SHALL be automatically approved and active
3. WHEN a reception manager attempts to create an admin or reception manager THEN the system SHALL prevent this action
4. WHEN a user self-registers THEN the user SHALL be created with pending approval status
5. WHEN a user self-registers THEN the system SHALL notify admins of the pending approval

### Requirement 2: User Approval Status Management

**User Story:** As a system administrator, I want to manage user approval status, so that I can control access to the system.

#### Acceptance Criteria

1. WHEN a user is created by authorized staff THEN the user SHALL have approved status
2. WHEN a user self-registers THEN the user SHALL have pending status
3. WHEN an admin approves a pending user THEN the user status SHALL change to approved
4. WHEN an admin rejects a pending user THEN the user SHALL be marked as rejected
5. WHEN a user status changes THEN the system SHALL log the change with timestamp and approver

### Requirement 3: Login Access Control

**User Story:** As a system user, I want to be able to login only when my account is approved, so that the system maintains proper access control.

#### Acceptance Criteria

1. WHEN an approved user attempts to login THEN the system SHALL allow access
2. WHEN a pending user attempts to login THEN the system SHALL deny access with appropriate message
3. WHEN a rejected user attempts to login THEN the system SHALL deny access with appropriate message
4. WHEN an inactive user attempts to login THEN the system SHALL deny access
5. WHEN a user login is denied THEN the system SHALL display the reason for denial

### Requirement 4: Admin Approval Interface

**User Story:** As an administrator, I want to view and manage pending user approvals, so that I can efficiently process user requests.

#### Acceptance Criteria

1. WHEN an admin accesses the user management page THEN the system SHALL display pending approvals prominently
2. WHEN an admin views pending users THEN the system SHALL show user details, registration date, and requested role
3. WHEN an admin approves a user THEN the system SHALL activate the user and send notification
4. WHEN an admin rejects a user THEN the system SHALL update status and optionally send notification
5. WHEN there are pending approvals THEN the admin dashboard SHALL show a notification badge

### Requirement 5: User Registration Flow

**User Story:** As a potential system user, I want to register for an account and understand the approval process, so that I can gain access to the system.

#### Acceptance Criteria

1. WHEN a user completes registration THEN the system SHALL display approval pending message
2. WHEN a user registration is submitted THEN the system SHALL validate all required fields
3. WHEN a user registers THEN the system SHALL prevent duplicate usernames and emails
4. WHEN a user registration is pending THEN the user SHALL receive confirmation of submission
5. WHEN a user is approved THEN the user SHALL receive notification that they can now login

### Requirement 6: User Account Disabling

**User Story:** As an administrator, I want to disable user accounts to prevent login without deleting the user, so that I can temporarily or permanently restrict access while preserving user data.

#### Acceptance Criteria

1. WHEN an admin disables a user account THEN the user SHALL be unable to login
2. WHEN a disabled user attempts to login THEN the system SHALL deny access with appropriate message
3. WHEN an admin re-enables a disabled user THEN the user SHALL be able to login again
4. WHEN a user is disabled THEN the system SHALL log the action with timestamp and administrator
5. WHEN viewing user lists THEN disabled users SHALL be clearly marked as disabled

### Requirement 7: Notification System

**User Story:** As an administrator, I want to be notified of pending user approvals, so that I can process them promptly.

#### Acceptance Criteria

1. WHEN a user self-registers THEN the system SHALL create a notification for admins
2. WHEN an admin logs in THEN the system SHALL display count of pending approvals
3. WHEN a user is approved or rejected THEN the system SHALL log the action
4. WHEN there are overdue pending approvals THEN the system SHALL highlight them
5. WHEN an approval action is taken THEN the system SHALL record who performed the action