# Requirements Document

## Introduction

This feature enhances the financial analytics dashboard to include salary expenses in the expense distribution and converts all currency displays from US dollars to Indian rupees (INR) to better serve the Indian healthcare market.

## Requirements

### Requirement 1

**User Story:** As a financial administrator, I want to see salary expenses included in the expense distribution chart, so that I can get a complete view of all organizational expenses.

#### Acceptance Criteria

1. WHEN viewing the financial analytics page THEN the expense distribution chart SHALL include salary expenses as a separate category
2. WHEN salary transactions exist THEN they SHALL be aggregated and displayed as "Employee Salaries" in the expense distribution
3. WHEN no salary expenses exist THEN the chart SHALL display other expense categories without errors

### Requirement 2

**User Story:** As a hospital administrator in India, I want all currency displays to show Indian rupees instead of US dollars, so that the financial data is relevant to our local currency.

#### Acceptance Criteria

1. WHEN viewing any financial amount on the analytics page THEN it SHALL be displayed with the ₹ symbol instead of $
2. WHEN viewing KPI cards THEN all monetary values SHALL show in INR format
3. WHEN viewing charts and tooltips THEN all currency formatting SHALL use INR symbol
4. WHEN viewing transaction lists THEN all amounts SHALL be displayed in INR format
5. WHEN viewing expense and revenue data THEN all values SHALL be formatted as Indian rupees

### Requirement 3

**User Story:** As a financial administrator, I want the expense distribution to properly categorize salary expenses, so that I can analyze payroll costs separately from other operational expenses.

#### Acceptance Criteria

1. WHEN salary transactions are processed THEN they SHALL be included in the monthly expense calculations
2. WHEN generating expense summaries THEN salary expenses SHALL be grouped under "Employee Salaries" category
3. WHEN calculating total expenses THEN salary amounts SHALL be included in the overall expense totals