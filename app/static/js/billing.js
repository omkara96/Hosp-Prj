/**
 * Enhanced Billing Form JavaScript
 * Handles dynamic billing items, calculations, validation, and error recovery
 */

class BillingManager {
    constructor() {
        this.billingItemIndex = 0;
        this.maxBillingItems = 10;
        this.validationErrors = new Map();
        this.isDirty = false;
        this.originalData = {};
        this.init();
    }

    init() {
        this.bindElements();
        this.attachEventListeners();
        this.initializeExistingItems();
        this.calculateTotal();
        this.saveOriginalData();
        this.setupAutoSave();
        // Ensure submit button is enabled on initialization
        this.restoreSubmitButton();
    }

    bindElements() {
        this.consultationFeeInput = document.getElementById('consultationFee');
        this.totalAmountInput = document.getElementById('totalAmount');
        this.addBillingItemBtn = document.getElementById('addBillingItem');
        this.billingItemsContainer = document.getElementById('billingItemsContainer');
        this.billingItemTemplate = document.getElementById('billingItemTemplate');
        this.form = document.getElementById('appointmentCompleteForm');
        this.submitBtn = document.getElementById('completeAppointmentBtn');
        
        // Summary elements
        this.summaryConsultationFee = document.getElementById('summaryConsultationFee');
        this.summaryAdditionalItems = document.getElementById('summaryAdditionalItems');
        this.summaryTotal = document.getElementById('summaryTotal');
        
        // Validation elements
        this.validationSummary = document.getElementById('validationSummary');
        this.errorContainer = document.getElementById('errorContainer');
    }

    attachEventListeners() {
        if (this.consultationFeeInput) {
            this.consultationFeeInput.addEventListener('input', () => {
                this.validateConsultationFee();
                this.calculateTotal();
                this.markDirty();
            });
            this.consultationFeeInput.addEventListener('blur', () => this.validateConsultationFee());
        }
        
        if (this.addBillingItemBtn) {
            this.addBillingItemBtn.addEventListener('click', () => this.addBillingItem());
        }
        
        if (this.form) {
            this.form.addEventListener('submit', (e) => this.handleFormSubmit(e));
            this.form.addEventListener('input', () => this.markDirty());
        }
        
        // Medical fields validation
        const medicalFields = ['diagnosis', 'treatment', 'prescription', 'notes', 'follow_up_notes'];
        medicalFields.forEach(fieldName => {
            const field = document.getElementById(fieldName);
            if (field) {
                field.addEventListener('blur', () => this.validateMedicalField(field));
                field.addEventListener('input', () => this.markDirty());
            }
        });
        
        // Follow-up validation
        const followUpSelect = document.getElementById('followUpSelect');
        if (followUpSelect) {
            followUpSelect.addEventListener('change', () => this.validateFollowUp());
        }
        
        // Prevent accidental navigation
        window.addEventListener('beforeunload', (e) => this.handleBeforeUnload(e));
    }

    saveOriginalData() {
        this.originalData = {
            consultationFee: this.consultationFeeInput?.value || '',
            billingItems: this.getBillingItemsData(),
            diagnosis: document.getElementById('diagnosis')?.value || '',
            treatment: document.getElementById('treatment')?.value || '',
            prescription: document.getElementById('prescription')?.value || '',
            notes: document.getElementById('notes')?.value || '',
            followUpRequired: document.getElementById('followUpSelect')?.value || 'no',
            followUpNotes: document.getElementById('follow_up_notes')?.value || ''
        };
    }

    setupAutoSave() {
        // Auto-save draft every 30 seconds
        setInterval(() => {
            if (this.isDirty) {
                this.saveDraft();
            }
        }, 30000);
    }

    saveDraft() {
        const draftData = {
            consultationFee: this.consultationFeeInput?.value || '',
            billingItems: this.getBillingItemsData(),
            diagnosis: document.getElementById('diagnosis')?.value || '',
            treatment: document.getElementById('treatment')?.value || '',
            prescription: document.getElementById('prescription')?.value || '',
            notes: document.getElementById('notes')?.value || '',
            followUpRequired: document.getElementById('followUpSelect')?.value || 'no',
            followUpNotes: document.getElementById('follow_up_notes')?.value || '',
            timestamp: new Date().toISOString()
        };
        
        localStorage.setItem('appointmentCompletionDraft', JSON.stringify(draftData));
    }

    loadDraft() {
        const draftData = localStorage.getItem('appointmentCompletionDraft');
        if (draftData) {
            try {
                const data = JSON.parse(draftData);
                const draftAge = new Date() - new Date(data.timestamp);
                
                // Only load drafts less than 1 hour old
                if (draftAge < 3600000) {
                    if (confirm('A draft of this form was found. Would you like to restore it?')) {
                        this.restoreDraft(data);
                    }
                }
            } catch (e) {
                console.error('Error loading draft:', e);
            }
        }
    }

    restoreDraft(data) {
        if (this.consultationFeeInput) this.consultationFeeInput.value = data.consultationFee;
        if (document.getElementById('diagnosis')) document.getElementById('diagnosis').value = data.diagnosis;
        if (document.getElementById('treatment')) document.getElementById('treatment').value = data.treatment;
        if (document.getElementById('prescription')) document.getElementById('prescription').value = data.prescription;
        if (document.getElementById('notes')) document.getElementById('notes').value = data.notes;
        if (document.getElementById('followUpSelect')) document.getElementById('followUpSelect').value = data.followUpRequired;
        if (document.getElementById('follow_up_notes')) document.getElementById('follow_up_notes').value = data.followUpNotes;
        
        // Restore billing items
        this.clearBillingItems();
        data.billingItems.forEach(item => {
            if (item.description || item.amount) {
                this.addBillingItem(item.description, item.amount);
            }
        });
        
        this.calculateTotal();
        this.showAlert('Draft restored successfully.', 'info');
    }

    clearDraft() {
        localStorage.removeItem('appointmentCompletionDraft');
    }

    markDirty() {
        this.isDirty = true;
    }

    handleBeforeUnload(e) {
        if (this.isDirty && this.hasUnsavedChanges()) {
            e.preventDefault();
            e.returnValue = 'You have unsaved changes. Are you sure you want to leave?';
            return e.returnValue;
        }
    }

    hasUnsavedChanges() {
        const currentData = {
            consultationFee: this.consultationFeeInput?.value || '',
            billingItems: this.getBillingItemsData(),
            diagnosis: document.getElementById('diagnosis')?.value || '',
            treatment: document.getElementById('treatment')?.value || '',
            prescription: document.getElementById('prescription')?.value || '',
            notes: document.getElementById('notes')?.value || '',
            followUpRequired: document.getElementById('followUpSelect')?.value || 'no',
            followUpNotes: document.getElementById('follow_up_notes')?.value || ''
        };
        
        return JSON.stringify(currentData) !== JSON.stringify(this.originalData);
    }

    initializeExistingItems() {
        const existingItems = this.billingItemsContainer.querySelectorAll('.billing-item-row');
        this.billingItemIndex = existingItems.length;
        
        existingItems.forEach((item, index) => {
            this.attachItemEventListeners(item);
            item.setAttribute('data-index', index);
        });
        
        // Load draft if available
        this.loadDraft();
    }

    addBillingItem(description = '', amount = '') {
        if (this.billingItemIndex >= this.maxBillingItems) {
            this.showAlert(`Maximum ${this.maxBillingItems} additional billing items allowed.`, 'warning');
            return;
        }

        const template = this.billingItemTemplate.innerHTML;
        const newItem = template.replace(/__INDEX__/g, this.billingItemIndex);
        
        const itemDiv = document.createElement('div');
        itemDiv.innerHTML = newItem;
        const itemRow = itemDiv.firstElementChild;
        itemRow.setAttribute('data-index', this.billingItemIndex);
        
        this.billingItemsContainer.appendChild(itemRow);
        this.attachItemEventListeners(itemRow);
        
        // Set values if provided
        if (description) {
            const descInput = itemRow.querySelector('input[name*="description"]');
            if (descInput) descInput.value = description;
        }
        if (amount) {
            const amountInput = itemRow.querySelector('input[name*="amount"]');
            if (amountInput) amountInput.value = amount;
        }
        
        // Focus on the description field of the new item
        const descriptionInput = itemRow.querySelector('input[name*="description"]');
        if (descriptionInput && !description) {
            descriptionInput.focus();
        }
        
        this.billingItemIndex++;
        this.calculateTotal();
        this.updateAddButtonState();
        this.markDirty();
    }

    clearBillingItems() {
        const items = this.billingItemsContainer.querySelectorAll('.billing-item-row');
        items.forEach(item => item.remove());
        this.billingItemIndex = 0;
    }

    getBillingItemsData() {
        const items = [];
        const billingRows = this.billingItemsContainer.querySelectorAll('.billing-item-row');
        
        billingRows.forEach(row => {
            const description = row.querySelector('input[name*="description"]')?.value || '';
            const amount = row.querySelector('input[name*="amount"]')?.value || '';
            items.push({ description, amount });
        });
        
        return items;
    }

    attachItemEventListeners(itemRow) {
        const amountInput = itemRow.querySelector('.billing-amount');
        const removeBtn = itemRow.querySelector('.remove-billing-item');
        const descriptionInput = itemRow.querySelector('input[name*="description"]');
        
        if (amountInput) {
            amountInput.addEventListener('input', () => {
                this.calculateTotal();
                this.markDirty();
            });
            amountInput.addEventListener('blur', () => this.validateItemAmount(amountInput));
        }
        
        if (descriptionInput) {
            descriptionInput.addEventListener('blur', () => this.validateItemDescription(itemRow));
            descriptionInput.addEventListener('input', () => this.markDirty());
        }
        
        if (removeBtn) {
            removeBtn.addEventListener('click', () => this.removeBillingItem(itemRow));
        }
    }

    removeBillingItem(itemRow) {
        if (this.confirmRemoval()) {
            itemRow.remove();
            this.calculateTotal();
            this.updateAddButtonState();
            this.markDirty();
        }
    }

    calculateTotal() {
        const consultationFee = this.parseAmount(this.consultationFeeInput?.value) || 0;
        const billingAmounts = document.querySelectorAll('.billing-amount');
        let additionalTotal = 0;
        
        billingAmounts.forEach(input => {
            const amount = this.parseAmount(input.value) || 0;
            additionalTotal += amount;
        });
        
        const total = consultationFee + additionalTotal;
        
        // Update display fields
        if (this.totalAmountInput) {
            this.totalAmountInput.value = this.formatAmount(total);
        }
        
        if (this.summaryConsultationFee) {
            this.summaryConsultationFee.textContent = this.formatAmount(consultationFee);
        }
        
        if (this.summaryAdditionalItems) {
            this.summaryAdditionalItems.textContent = this.formatAmount(additionalTotal);
        }
        
        if (this.summaryTotal) {
            this.summaryTotal.textContent = this.formatAmount(total);
        }
        
        return total;
    }

    handleFormSubmit(event) {
        event.preventDefault();
        
        // Clear previous validation errors
        this.clearAllValidationErrors();
        
        // Perform comprehensive validation
        const validationResult = this.performComprehensiveValidation();
        
        if (!validationResult.isValid) {
            this.displayValidationErrors(validationResult.errors);
            this.restoreSubmitButton();
            return false;
        }
        
        // Show warnings if any
        if (validationResult.warnings.length > 0) {
            if (!this.confirmWithWarnings(validationResult.warnings)) {
                this.restoreSubmitButton();
                return false;
            }
        }
        
        // Final confirmation
        if (!this.confirmSubmission()) {
            this.restoreSubmitButton();
            return false;
        }
        
        // Clear draft and submit
        this.clearDraft();
        this.isDirty = false;
        this.form.submit();
        
        return true;
    }
    
    restoreSubmitButton() {
        if (this.submitBtn) {
            this.submitBtn.disabled = false;
            // Restore original text if it was stored
            if (this.submitBtn.dataset.originalText) {
                this.submitBtn.innerHTML = this.submitBtn.dataset.originalText;
                delete this.submitBtn.dataset.originalText;
            } else {
                // Default restore text
                this.submitBtn.innerHTML = '<i class="fas fa-check"></i> Complete Appointment';
            }
        }
    }

    performComprehensiveValidation() {
        const result = {
            isValid: true,
            errors: [],
            warnings: []
        };
        
        // Validate medical fields
        const medicalValidation = this.validateAllMedicalFields();
        if (!medicalValidation.isValid) {
            result.isValid = false;
            result.errors.push(...medicalValidation.errors);
        }
        result.warnings.push(...medicalValidation.warnings);
        
        // Validate billing fields
        const billingValidation = this.validateAllBillingFields();
        if (!billingValidation.isValid) {
            result.isValid = false;
            result.errors.push(...billingValidation.errors);
        }
        result.warnings.push(...billingValidation.warnings);
        
        return result;
    }

    validateAllMedicalFields() {
        const result = { isValid: true, errors: [], warnings: [] };
        
        // Validate diagnosis (required)
        const diagnosis = document.getElementById('diagnosis')?.value?.trim();
        if (!diagnosis) {
            result.isValid = false;
            result.errors.push('Diagnosis is required.');
        } else if (diagnosis.length < 3) {
            result.isValid = false;
            result.errors.push('Diagnosis must be at least 3 characters long.');
        } else if (diagnosis.length > 1000) {
            result.isValid = false;
            result.errors.push('Diagnosis cannot exceed 1000 characters.');
        }
        
        // Validate optional fields length
        const optionalFields = [
            { id: 'treatment', name: 'Treatment', maxLength: 1000 },
            { id: 'prescription', name: 'Prescription', maxLength: 500 },
            { id: 'notes', name: 'Additional Notes', maxLength: 1000 },
            { id: 'follow_up_notes', name: 'Follow-up Notes', maxLength: 1000 }
        ];
        
        optionalFields.forEach(field => {
            const value = document.getElementById(field.id)?.value?.trim();
            if (value && value.length > field.maxLength) {
                result.isValid = false;
                result.errors.push(`${field.name} cannot exceed ${field.maxLength} characters.`);
            }
        });
        
        // Validate follow-up consistency
        const followUpRequired = document.getElementById('followUpSelect')?.value;
        const followUpNotes = document.getElementById('follow_up_notes')?.value?.trim();
        
        if (followUpRequired === 'yes' && !followUpNotes) {
            result.isValid = false;
            result.errors.push('Follow-up notes are required when follow-up is marked as needed.');
        } else if (followUpRequired === 'no' && followUpNotes) {
            result.warnings.push('Follow-up notes provided but follow-up is not marked as required.');
        }
        
        return result;
    }

    validateAllBillingFields() {
        const result = { isValid: true, errors: [], warnings: [] };
        
        // Validate consultation fee
        const consultationFee = this.parseAmount(this.consultationFeeInput?.value);
        if (isNaN(consultationFee) || consultationFee < 0) {
            result.isValid = false;
            result.errors.push('Please enter a valid consultation fee (must be 0 or greater).');
        } else if (consultationFee > 99999.99) {
            result.isValid = false;
            result.errors.push('Consultation fee cannot exceed ₹99,999.99.');
        } else if (consultationFee === 0) {
            result.warnings.push('Consultation fee is set to zero.');
        }
        
        // Validate billing items
        const billingRows = document.querySelectorAll('.billing-item-row');
        let itemCount = 0;
        
        for (let i = 0; i < billingRows.length; i++) {
            const row = billingRows[i];
            const description = row.querySelector('input[name*="description"]')?.value?.trim();
            const amount = this.parseAmount(row.querySelector('input[name*="amount"]')?.value);
            
            if (!description && !amount) continue;
            
            itemCount++;
            
            if (description && (isNaN(amount) || amount <= 0)) {
                result.isValid = false;
                result.errors.push(`Billing item ${itemCount}: Please enter a valid amount greater than zero.`);
            }
            
            if (!description && amount > 0) {
                result.isValid = false;
                result.errors.push(`Billing item ${itemCount}: Please enter a description for this amount.`);
            }
            
            if (amount > 99999.99) {
                result.isValid = false;
                result.errors.push(`Billing item ${itemCount}: Amount cannot exceed ₹99,999.99.`);
            }
            
            if (description && description.length > 200) {
                result.isValid = false;
                result.errors.push(`Billing item ${itemCount}: Description cannot exceed 200 characters.`);
            }
        }
        
        if (itemCount > 5) {
            result.warnings.push(`Large number of billing items (${itemCount}) added.`);
        }
        
        return result;
    }

    validateConsultationFee() {
        const fee = this.parseAmount(this.consultationFeeInput?.value);
        const field = this.consultationFeeInput;
        
        if (!field) return true;
        
        this.clearFieldError(field);
        
        if (field.value && (isNaN(fee) || fee < 0)) {
            this.showFieldError(field, 'Please enter a valid amount (0 or greater).');
            return false;
        }
        
        if (fee > 99999.99) {
            this.showFieldError(field, 'Amount cannot exceed ₹99,999.99.');
            return false;
        }
        
        return true;
    }

    validateMedicalField(field) {
        this.clearFieldError(field);
        
        const value = field.value?.trim();
        const fieldName = field.getAttribute('name') || field.id;
        
        // Required field validation
        if (fieldName === 'diagnosis' && !value) {
            this.showFieldError(field, 'Diagnosis is required.');
            return false;
        }
        
        if (fieldName === 'diagnosis' && value && value.length < 3) {
            this.showFieldError(field, 'Diagnosis must be at least 3 characters long.');
            return false;
        }
        
        // Length validation
        const maxLengths = {
            'diagnosis': 1000,
            'treatment': 1000,
            'prescription': 500,
            'notes': 1000,
            'follow_up_notes': 1000
        };
        
        const maxLength = maxLengths[fieldName];
        if (maxLength && value && value.length > maxLength) {
            this.showFieldError(field, `Cannot exceed ${maxLength} characters.`);
            return false;
        }
        
        return true;
    }

    validateFollowUp() {
        const followUpSelect = document.getElementById('followUpSelect');
        const followUpNotes = document.getElementById('follow_up_notes');
        
        if (!followUpSelect || !followUpNotes) return;
        
        this.clearFieldError(followUpNotes);
        
        if (followUpSelect.value === 'yes' && !followUpNotes.value?.trim()) {
            this.showFieldError(followUpNotes, 'Follow-up notes are required when follow-up is needed.');
            return false;
        }
        
        return true;
    }

    validateItemAmount(amountInput) {
        const amount = this.parseAmount(amountInput.value);
        
        this.clearFieldError(amountInput);
        
        if (amountInput.value && (isNaN(amount) || amount < 0)) {
            this.showFieldError(amountInput, 'Please enter a valid amount.');
            return false;
        }
        
        if (amount > 99999.99) {
            this.showFieldError(amountInput, 'Amount cannot exceed ₹99,999.99.');
            return false;
        }
        
        return true;
    }

    validateItemDescription(itemRow) {
        const descriptionInput = itemRow.querySelector('input[name*="description"]');
        const amountInput = itemRow.querySelector('input[name*="amount"]');
        
        if (!descriptionInput || !amountInput) return;
        
        this.clearFieldError(descriptionInput);
        
        const description = descriptionInput.value?.trim();
        const amount = this.parseAmount(amountInput.value);
        
        if (!description && amount > 0) {
            this.showFieldError(descriptionInput, 'Description is required when amount is provided.');
            return false;
        }
        
        if (description && description.length > 200) {
            this.showFieldError(descriptionInput, 'Description cannot exceed 200 characters.');
            return false;
        }
        
        return true;
    }

    confirmWithWarnings(warnings) {
        const warningMessage = 'Please review the following warnings:\n\n' + 
                              warnings.map(w => `• ${w}`).join('\n') + 
                              '\n\nDo you want to continue?';
        
        return confirm(warningMessage);
    }

    confirmSubmission() {
        const total = this.calculateTotal();
        const hasChanges = this.hasUnsavedChanges();
        
        let message = `Are you sure you want to complete this appointment?`;
        
        if (total > 0) {
            message += `\n\nTotal billing amount: ₹${this.formatAmount(total)}`;
        }
        
        if (hasChanges) {
            message += `\n\nThis will save all medical records and billing information.`;
        }
        
        return confirm(message);
    }

    confirmRemoval() {
        return confirm('Are you sure you want to remove this billing item?');
    }

    updateAddButtonState() {
        const currentItems = this.billingItemsContainer.querySelectorAll('.billing-item-row').length;
        
        if (this.addBillingItemBtn) {
            if (currentItems >= this.maxBillingItems) {
                this.addBillingItemBtn.disabled = true;
                this.addBillingItemBtn.innerHTML = '<i class="fas fa-plus"></i> Maximum Items Reached';
            } else {
                this.addBillingItemBtn.disabled = false;
                this.addBillingItemBtn.innerHTML = '<i class="fas fa-plus"></i> Add Item';
            }
        }
    }

    clearAllValidationErrors() {
        // Clear form-level errors
        const existingAlerts = document.querySelectorAll('.alert-danger');
        existingAlerts.forEach(alert => alert.remove());
        
        // Clear field-level errors
        const invalidFields = document.querySelectorAll('.is-invalid');
        invalidFields.forEach(field => {
            field.classList.remove('is-invalid');
            this.clearFieldError(field);
        });
    }

    displayValidationErrors(errors) {
        if (errors.length === 0) return;
        
        const errorHtml = `
            <div class="alert alert-danger alert-dismissible fade show" role="alert">
                <h6><i class="fas fa-exclamation-triangle"></i> Please correct the following errors:</h6>
                <ul class="mb-0">
                    ${errors.map(error => `<li>${error}</li>`).join('')}
                </ul>
                <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
            </div>
        `;
        
        // Insert at the top of the form
        if (this.form) {
            this.form.insertAdjacentHTML('afterbegin', errorHtml);
            
            // Scroll to top of form
            this.form.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
    }

    parseAmount(value) {
        if (!value) return 0;
        const parsed = parseFloat(value);
        return isNaN(parsed) ? 0 : Math.round(parsed * 100) / 100; // Round to 2 decimal places
    }

    formatAmount(amount) {
        return amount.toFixed(2);
    }

    showAlert(message, type = 'info') {
        // Create a temporary alert
        const alertDiv = document.createElement('div');
        alertDiv.className = `alert alert-${type === 'error' ? 'danger' : type} alert-dismissible fade show`;
        alertDiv.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        // Insert at the top of the form
        const form = document.getElementById('appointmentCompleteForm');
        if (form) {
            form.insertBefore(alertDiv, form.firstChild);
            
            // Auto-dismiss after 5 seconds
            setTimeout(() => {
                if (alertDiv.parentNode) {
                    alertDiv.remove();
                }
            }, 5000);
        } else {
            alert(message); // Fallback to browser alert
        }
    }

    showFieldError(field, message) {
        this.clearFieldError(field);
        
        field.classList.add('is-invalid');
        
        const errorDiv = document.createElement('div');
        errorDiv.className = 'invalid-feedback';
        errorDiv.textContent = message;
        
        field.parentNode.appendChild(errorDiv);
    }

    clearFieldError(field) {
        field.classList.remove('is-invalid');
        const existingError = field.parentNode.querySelector('.invalid-feedback');
        if (existingError) {
            existingError.remove();
        }
    }
}

// Initialize billing manager when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Only initialize if we're on the enhanced appointment complete page
    if (document.getElementById('appointmentCompleteForm') && document.getElementById('consultationFee')) {
        new BillingManager();
    }
});