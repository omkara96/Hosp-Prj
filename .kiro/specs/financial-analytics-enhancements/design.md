# Design Document

## Overview

This design document outlines the enhancements to the financial analytics dashboard to include salary expenses in expense distribution and convert all currency displays from USD to Indian Rupees (INR). The changes will be implemented in the financial routes, analytics template, and utility functions.

## Architecture

The enhancement involves modifications to three main components:

1. **Backend Analytics Route** (`app/financial/routes.py`): Update the analytics route to include salary expenses in expense calculations
2. **Frontend Template** (`app/templates/financial/analytics.html`): Update currency symbols and formatting throughout the template
3. **Utility Functions** (`app/financial/utils.py`): Ensure salary expenses are properly categorized and included in expense summaries

## Components and Interfaces

### Backend Changes

#### Financial Routes (`app/financial/routes.py`)

**Modified Function: `analytics()`**
- Update expense distribution calculation to include salary transactions
- Ensure salary expenses are grouped under "Employee Salaries" category
- Modify all currency formatting to use INR symbol (₹)

**Key Changes:**
- Include salary transactions in `get_expense_summary()` call
- Ensure salary expenses are properly categorized in expense distribution data
- Update monthly expense calculations to include salary transactions

#### Financial Utils (`app/financial/utils.py`)

**Modified Function: `get_expense_summary()`**
- Ensure salary transactions with category "Staff Salary" are included in expense summaries
- Group salary expenses under a consistent "Employee Salaries" category name

### Frontend Changes

#### Analytics Template (`app/templates/financial/analytics.html`)

**Currency Symbol Updates:**
- Replace all `$` symbols with `₹` (Indian Rupee symbol)
- Update JavaScript chart formatting to use INR symbol
- Ensure consistent INR formatting across all monetary displays

**Chart Updates:**
- Update Chart.js tooltip callbacks to display INR symbol
- Ensure expense distribution chart includes salary data
- Update chart legends and labels for clarity

## Data Models

No changes to existing data models are required. The current `Transaction` model with `TransactionType.EXPENSE` and category "Staff Salary" already supports the required functionality.

**Existing Models Used:**
- `Transaction`: For salary expense transactions
- `Salary`: For salary record tracking
- `PatientBilling`: For revenue calculations

## Error Handling

**Salary Data Handling:**
- Handle cases where no salary data exists gracefully
- Ensure expense distribution chart renders correctly with or without salary data
- Provide fallback values for empty salary categories

**Currency Formatting:**
- Ensure all numeric values are properly formatted as INR
- Handle decimal precision consistently (2 decimal places)
- Maintain proper number formatting for Indian numbering system if needed

## Testing Strategy

**Unit Tests:**
- Test `get_expense_summary()` includes salary expenses
- Test analytics route returns salary data in expense distribution
- Test currency formatting functions

**Integration Tests:**
- Test analytics page renders with salary expenses included
- Test expense distribution chart displays salary category
- Test all currency symbols display as INR

**Manual Testing:**
- Verify analytics page shows salary expenses in distribution chart
- Verify all monetary values display with ₹ symbol
- Verify expense calculations include salary amounts
- Test with and without salary data to ensure graceful handling

## Implementation Notes

**Currency Conversion:**
- This implementation changes display symbols only ($ to ₹)
- No actual currency conversion calculations are performed
- Assumes existing amounts are already in INR equivalent values

**Salary Expense Integration:**
- Salary expenses are already recorded as transactions with category "Staff Salary"
- The enhancement ensures these are included in analytics calculations
- No changes to salary processing logic are required

**Chart.js Integration:**
- Update chart tooltip formatters to use INR symbol
- Ensure consistent formatting across all chart types
- Maintain existing chart functionality while updating currency display