# Implementation Plan

- [x] 1. Update financial utilities to ensure salary expenses are properly included





  - Modify `get_expense_summary()` function to ensure salary transactions are included in expense calculations
  - Verify salary expenses are grouped under consistent "Employee Salaries" category
  - _Requirements: 1.1, 1.2, 3.1, 3.2, 3.3_

- [x] 2. Enhance analytics route to include salary expenses in expense distribution





  - Update the analytics route to ensure salary expenses are included in expense distribution data
  - Modify expense distribution calculation to include "Staff Salary" category transactions
  - Ensure salary expenses are properly aggregated and passed to the template
  - _Requirements: 1.1, 1.2, 3.1, 3.2, 3.3_

- [x] 3. Convert all currency symbols from USD to INR in analytics template





  - Replace all `$` symbols with `₹` (Indian Rupee symbol) in the analytics template
  - Update KPI cards to display INR currency formatting
  - Update all monetary value displays throughout the template
  - _Requirements: 2.1, 2.2, 2.4, 2.5_

- [x] 4. Update JavaScript chart formatting to use INR currency





  - Modify Chart.js tooltip callbacks to display ₹ symbol instead of $
  - Update chart axis formatting to use INR symbol
  - Ensure consistent INR formatting across all chart types
  - _Requirements: 2.3, 2.5_

- [x] 5. Test salary expense inclusion and currency formatting





  - Create test to verify salary expenses appear in expense distribution
  - Test analytics page renders correctly with salary data included
  - Verify all currency displays show INR symbol
  - Test graceful handling when no salary data exists
  - _Requirements: 1.1, 1.2, 1.3, 2.1, 2.2, 2.3, 2.4, 2.5_