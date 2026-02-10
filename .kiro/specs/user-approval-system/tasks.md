# User Approval System Implementation Plan

- [x] 1. Update User model with approval status fields


  - Add approval_status enum field with PENDING, APPROVED, REJECTED values
  - Add created_by foreign key to track who created the user
  - Add approved_by foreign key to track who approved the user
  - Add approved_at timestamp field
  - Update model relationships and methods
  - _Requirements: 1.1, 2.1, 2.2, 2.5_

- [x] 2. Create approval status enum and supporting models

  - Create ApprovalStatus enum class
  - Create UserApprovalLog model for tracking approval history
  - Create PendingNotification model for admin notifications
  - Add database migration for new fields and tables
  - _Requirements: 2.1, 2.2, 2.5, 6.3_

- [x] 3. Implement user creation service with approval logic


  - Create UserCreationService class with role-based approval logic
  - Implement automatic approval for admin-created users
  - Implement automatic approval for reception-created doctors/patients
  - Implement pending status for self-registered users
  - Add validation to prevent unauthorized role creation
  - _Requirements: 1.1, 1.2, 1.3, 1.4, 2.1, 2.2_

- [x] 4. Update authentication system to check approval status


  - Modify login route to validate approval status
  - Add approval status checks to login form validation
  - Create custom error messages for different approval states
  - Update user session handling to include approval status
  - Prevent login for pending, rejected, or inactive users
  - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.5_

- [x] 5. Create approval management service

  - Implement ApprovalService class with approve/reject methods
  - Add approval status transition validation
  - Create approval logging functionality
  - Implement user notification system for status changes
  - Add bulk approval operations for admin efficiency
  - _Requirements: 2.3, 2.4, 2.5, 6.5_

- [x] 6. Update registration forms and routes

  - Modify registration form to handle approval status
  - Update registration route to use UserCreationService
  - Add approval pending confirmation page
  - Update registration success messages
  - Implement role-specific registration validation
  - _Requirements: 5.1, 5.2, 5.3, 5.4_

- [x] 7. Create admin approval interface



  - Create pending approvals dashboard widget
  - Build user approval management page with list view
  - Add approve/reject action buttons and forms
  - Implement approval history view
  - Add search and filtering for pending users
  - _Requirements: 4.1, 4.2, 4.3, 4.4_

- [x] 8. Implement notification system for admins





  - Add pending approval count to admin dashboard
  - Create notification badge for pending approvals
  - Implement notification creation on user registration
  - Add notification management and marking as read
  - Create overdue approval highlighting
  - _Requirements: 6.1, 6.2, 6.4, 4.5_

- [x] 9. Update user creation forms for staff





  - Modify admin user creation to set approved status
  - Update reception manager user creation forms
  - Add role validation to prevent unauthorized user creation
  - Update user creation routes with approval logic
  - Add success messages indicating immediate activation
  - _Requirements: 1.1, 1.2, 1.3_

- [x] 10. Create approval audit trail and logging





  - Implement UserApprovalLog creation for all approval actions
  - Add logging for user creation, approval, and rejection
  - Create approval history display in user profiles
  - Add audit trail viewing for admins
  - Implement action tracking with timestamps and performers
  - _Requirements: 2.5, 6.3, 6.5_

- [x] 11. Update login templates with approval status messages





  - Add approval status error messages to login template
  - Create pending approval information page
  - Update login form to display appropriate status messages
  - Add links to contact admin for rejected users
  - Style approval status messages appropriately
  - _Requirements: 3.2, 3.3, 3.5, 5.4_

- [x] 12. Implement user profile approval status display





  - Add approval status display to user profiles
  - Show approval history in user detail pages
  - Add approval status badges and indicators
  - Display creator and approver information
  - Show approval timestamps and reasons
  - _Requirements: 2.5, 4.2_

- [x] 13. Create database migration and update existing users










  - Write database migration for new approval fields
  - Set existing users to APPROVED status by default
  - Update admin and system users to approved status
  - Migrate existing user creation tracking
  - Test migration with sample data
  - _Requirements: 1.1, 2.1, 2.2_

- [x] 14. Add approval system tests












  - Write unit tests for approval status transitions
  - Test user creation with different creator roles
  - Test login validation with different approval statuses
  - Test admin approval interface functionality
  - Test notification system and audit logging
  - _Requirements: All requirements validation_

- [x] 15. Implement user account disabling functionality





  - Add disable/enable user methods to User model
  - Create admin interface for disabling/enabling users
  - Update login validation to check is_active status
  - Add disabled user status messages to login
  - Implement bulk disable/enable operations for admins
  - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5_

- [ ] 16. Update user management interface with approval features
  - Add approval status column to user lists
  - Implement approval status filtering and sorting
  - Add bulk approval actions for multiple users
  - Update user detail pages with approval information
  - Add approval status change forms for admins
  - Add disable/enable toggle buttons for user management
  - _Requirements: 4.1, 4.2, 4.3, 4.4, 6.5_