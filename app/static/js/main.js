/**
 * Hospital Management System - Enhanced Form Interactions
 * Provides client-side validation, real-time feedback, and improved UX
 */

// Form validation and enhancement utilities
class FormEnhancer {
    constructor() {
        this.init();
    }

    init() {
        this.setupFormValidation();
        this.setupRealTimeValidation();
        this.setupFormSubmissionHandling();
        this.setupPasswordStrengthIndicator();
        this.setupDateTimeValidation();
        this.setupPhoneNumberFormatting();
        this.setupFormSections();
        this.setupTooltips();
    }

    // Enhanced form validation with Bootstrap classes
    setupFormValidation() {
        const forms = document.querySelectorAll('.needs-validation');
        
        forms.forEach(form => {
            form.addEventListener('submit', (event) => {
                if (!form.checkValidity()) {
                    event.preventDefault();
                    event.stopPropagation();
                    this.showValidationErrors(form);
                } else {
                    this.showFormLoading(form);
                }
                form.classList.add('was-validated');
            });
        });
    }

    // Real-time validation as user types
    setupRealTimeValidation() {
        const inputs = document.querySelectorAll('.form-control, .form-select');
        
        inputs.forEach(input => {
            // Validate on blur for better UX
            input.addEventListener('blur', () => {
                this.validateField(input);
            });

            // Clear validation state on focus
            input.addEventListener('focus', () => {
                this.clearFieldValidation(input);
            });

            // Special handling for different input types
            if (input.type === 'email') {
                input.addEventListener('input', this.debounce(() => {
                    this.validateEmail(input);
                }, 500));
            }

            if (input.type === 'password') {
                input.addEventListener('input', () => {
                    this.validatePassword(input);
                });
            }

            if (input.type === 'tel') {
                input.addEventListener('input', () => {
                    this.formatPhoneNumber(input);
                });
            }
        });
    }

    // Form submission handling with loading states
    setupFormSubmissionHandling() {
        const forms = document.querySelectorAll('form');
        
        forms.forEach(form => {
            form.addEventListener('submit', (event) => {
                const submitBtn = form.querySelector('button[type="submit"], input[type="submit"]');
                if (submitBtn && form.checkValidity()) {
                    this.showButtonLoading(submitBtn);
                }
            });
        });
    }

    // Password strength indicator
    setupPasswordStrengthIndicator() {
        const passwordInputs = document.querySelectorAll('input[type="password"]');
        
        passwordInputs.forEach(input => {
            if (input.name === 'password' || input.id.includes('password')) {
                this.createPasswordStrengthIndicator(input);
            }
        });
    }

    // Date and time validation
    setupDateTimeValidation() {
        const dateInputs = document.querySelectorAll('input[type="date"]');
        const timeInputs = document.querySelectorAll('input[type="time"]');
        
        dateInputs.forEach(input => {
            // Set minimum date to today for appointment dates
            if (input.name.includes('appointment') || input.id.includes('appointment')) {
                const today = new Date().toISOString().split('T')[0];
                input.min = today;
            }
            
            input.addEventListener('change', () => {
                this.validateDate(input);
            });
        });

        timeInputs.forEach(input => {
            input.addEventListener('change', () => {
                this.validateTime(input);
            });
        });
    }

    // Phone number formatting
    setupPhoneNumberFormatting() {
        const phoneInputs = document.querySelectorAll('input[type="tel"], input[name*="phone"]');
        
        phoneInputs.forEach(input => {
            input.addEventListener('input', () => {
                this.formatPhoneNumber(input);
            });
        });
    }

    // Collapsible form sections
    setupFormSections() {
        const sectionToggles = document.querySelectorAll('[data-bs-toggle="collapse"]');
        
        sectionToggles.forEach(toggle => {
            toggle.addEventListener('click', () => {
                const target = document.querySelector(toggle.getAttribute('data-bs-target'));
                if (target) {
                    this.handleSectionToggle(toggle, target);
                }
            });
        });
    }

    // Enhanced tooltips for form help
    setupTooltips() {
        const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
        tooltipTriggerList.map(function (tooltipTriggerEl) {
            return new bootstrap.Tooltip(tooltipTriggerEl, {
                placement: 'top',
                trigger: 'hover focus'
            });
        });
    }

    // Validation methods
    validateField(field) {
        const value = field.value.trim();
        const isRequired = field.hasAttribute('required');
        
        if (isRequired && !value) {
            this.setFieldInvalid(field, 'This field is required');
            return false;
        }

        if (value) {
            switch (field.type) {
                case 'email':
                    return this.validateEmail(field);
                case 'tel':
                    return this.validatePhone(field);
                case 'date':
                    return this.validateDate(field);
                case 'time':
                    return this.validateTime(field);
                case 'password':
                    return this.validatePassword(field);
                default:
                    this.setFieldValid(field);
                    return true;
            }
        }

        this.clearFieldValidation(field);
        return true;
    }

    validateEmail(field) {
        const email = field.value.trim();
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        
        if (email && !emailRegex.test(email)) {
            this.setFieldInvalid(field, 'Please enter a valid email address');
            return false;
        }
        
        if (email) {
            this.setFieldValid(field);
        }
        return true;
    }

    validatePhone(field) {
        const phone = field.value.replace(/\D/g, '');
        
        if (phone && phone.length < 10) {
            this.setFieldInvalid(field, 'Please enter a valid phone number');
            return false;
        }
        
        if (phone) {
            this.setFieldValid(field);
        }
        return true;
    }

    validateDate(field) {
        const date = new Date(field.value);
        const today = new Date();
        today.setHours(0, 0, 0, 0);
        
        if (field.name.includes('appointment') && date < today) {
            this.setFieldInvalid(field, 'Appointment date cannot be in the past');
            return false;
        }
        
        if (field.name.includes('birth') && date > today) {
            this.setFieldInvalid(field, 'Birth date cannot be in the future');
            return false;
        }
        
        this.setFieldValid(field);
        return true;
    }

    validateTime(field) {
        const appointmentDate = document.querySelector('input[name="appointment_date"]');
        
        if (appointmentDate && appointmentDate.value) {
            const selectedDate = new Date(appointmentDate.value);
            const today = new Date();
            
            if (selectedDate.toDateString() === today.toDateString()) {
                const selectedTime = field.value;
                const currentTime = today.toTimeString().slice(0, 5);
                
                if (selectedTime <= currentTime) {
                    this.setFieldInvalid(field, 'Appointment time must be in the future');
                    return false;
                }
            }
        }
        
        this.setFieldValid(field);
        return true;
    }

    validatePassword(field) {
        const password = field.value;
        const minLength = 8;
        const hasUpperCase = /[A-Z]/.test(password);
        const hasLowerCase = /[a-z]/.test(password);
        const hasNumbers = /\d/.test(password);
        const hasSpecialChar = /[!@#$%^&*(),.?":{}|<>]/.test(password);
        
        let strength = 0;
        let message = '';
        
        if (password.length >= minLength) strength++;
        if (hasUpperCase) strength++;
        if (hasLowerCase) strength++;
        if (hasNumbers) strength++;
        if (hasSpecialChar) strength++;
        
        const strengthIndicator = field.parentNode.querySelector('.password-strength');
        if (strengthIndicator) {
            this.updatePasswordStrength(strengthIndicator, strength, password.length);
        }
        
        if (password.length > 0 && password.length < minLength) {
            this.setFieldInvalid(field, `Password must be at least ${minLength} characters long`);
            return false;
        }
        
        if (password.length >= minLength) {
            this.setFieldValid(field);
        }
        
        return true;
    }

    // UI state methods
    setFieldValid(field) {
        field.classList.remove('is-invalid');
        field.classList.add('is-valid');
        this.clearFieldError(field);
    }

    setFieldInvalid(field, message) {
        field.classList.remove('is-valid');
        field.classList.add('is-invalid');
        this.showFieldError(field, message);
    }

    clearFieldValidation(field) {
        field.classList.remove('is-valid', 'is-invalid');
        this.clearFieldError(field);
    }

    showFieldError(field, message) {
        let errorDiv = field.parentNode.querySelector('.invalid-feedback');
        if (!errorDiv) {
            errorDiv = document.createElement('div');
            errorDiv.className = 'invalid-feedback';
            field.parentNode.appendChild(errorDiv);
        }
        errorDiv.textContent = message;
    }

    clearFieldError(field) {
        const errorDiv = field.parentNode.querySelector('.invalid-feedback');
        if (errorDiv) {
            errorDiv.textContent = '';
        }
    }

    showValidationErrors(form) {
        const firstInvalidField = form.querySelector('.form-control:invalid, .form-select:invalid');
        if (firstInvalidField) {
            firstInvalidField.focus();
            firstInvalidField.scrollIntoView({ behavior: 'smooth', block: 'center' });
        }
    }

    showFormLoading(form) {
        form.classList.add('form-loading');
        const spinner = document.createElement('div');
        spinner.className = 'spinner-border text-primary';
        spinner.setAttribute('role', 'status');
        spinner.innerHTML = '<span class="visually-hidden">Loading...</span>';
        form.appendChild(spinner);
    }

    showButtonLoading(button) {
        const originalText = button.textContent;
        button.disabled = true;
        button.innerHTML = `
            <span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>
            Loading...
        `;
        
        // Store original text for restoration if needed
        button.dataset.originalText = originalText;
    }

    // Password strength indicator
    createPasswordStrengthIndicator(input) {
        const strengthDiv = document.createElement('div');
        strengthDiv.className = 'password-strength mt-2';
        strengthDiv.innerHTML = `
            <div class="progress" style="height: 5px;">
                <div class="progress-bar" role="progressbar" style="width: 0%"></div>
            </div>
            <small class="form-text text-muted mt-1">Password strength: <span class="strength-text">Enter password</span></small>
        `;
        input.parentNode.appendChild(strengthDiv);
    }

    updatePasswordStrength(strengthIndicator, strength, length) {
        const progressBar = strengthIndicator.querySelector('.progress-bar');
        const strengthText = strengthIndicator.querySelector('.strength-text');
        
        const percentage = (strength / 5) * 100;
        progressBar.style.width = `${percentage}%`;
        
        // Remove existing classes
        progressBar.classList.remove('bg-danger', 'bg-warning', 'bg-info', 'bg-success');
        
        if (length === 0) {
            strengthText.textContent = 'Enter password';
            progressBar.style.width = '0%';
        } else if (strength <= 2) {
            progressBar.classList.add('bg-danger');
            strengthText.textContent = 'Weak';
        } else if (strength <= 3) {
            progressBar.classList.add('bg-warning');
            strengthText.textContent = 'Fair';
        } else if (strength <= 4) {
            progressBar.classList.add('bg-info');
            strengthText.textContent = 'Good';
        } else {
            progressBar.classList.add('bg-success');
            strengthText.textContent = 'Strong';
        }
    }

    // Phone number formatting
    formatPhoneNumber(input) {
        let value = input.value.replace(/\D/g, '');
        
        if (value.length >= 6) {
            value = value.replace(/(\d{3})(\d{3})(\d{4})/, '($1) $2-$3');
        } else if (value.length >= 3) {
            value = value.replace(/(\d{3})(\d{0,3})/, '($1) $2');
        }
        
        input.value = value;
    }

    // Section toggle handling
    handleSectionToggle(toggle, target) {
        const icon = toggle.querySelector('i');
        if (icon) {
            target.addEventListener('shown.bs.collapse', () => {
                icon.classList.remove('fa-chevron-down');
                icon.classList.add('fa-chevron-up');
            });
            
            target.addEventListener('hidden.bs.collapse', () => {
                icon.classList.remove('fa-chevron-up');
                icon.classList.add('fa-chevron-down');
            });
        }
    }

    // Utility methods
    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }
}

// Enhanced appointment booking functionality
class AppointmentBooking {
    constructor() {
        this.init();
    }

    init() {
        this.setupDoctorAvailability();
        this.setupPatientSearch();
        this.setupFeeCalculation();
    }

    setupDoctorAvailability() {
        const doctorSelect = document.getElementById('doctorSelect') || document.querySelector('select[name="doctor_id"]');
        const dateInput = document.getElementById('appointmentDate') || document.querySelector('input[name="appointment_date"]');
        const timeInput = document.getElementById('appointmentTime') || document.querySelector('input[name="appointment_time"]');
        
        if (doctorSelect && dateInput && timeInput) {
            const updateAvailability = this.debounce(() => {
                this.fetchDoctorAvailability(doctorSelect.value, dateInput.value, timeInput);
            }, 300);
            
            doctorSelect.addEventListener('change', updateAvailability);
            dateInput.addEventListener('change', updateAvailability);
        }
    }

    setupPatientSearch() {
        const patientSearch = document.querySelector('input[name="search_term"]');
        const patientSelect = document.querySelector('select[name="patient_id"]');
        
        if (patientSearch && patientSelect) {
            patientSearch.addEventListener('input', this.debounce((e) => {
                this.searchPatients(e.target.value, patientSelect);
            }, 300));
        }
    }

    setupFeeCalculation() {
        const doctorSelect = document.querySelector('select[name="doctor_id"]');
        const durationSelect = document.querySelector('select[name="duration"]');
        const feeDisplay = document.querySelector('.fee-display');
        
        if (doctorSelect && durationSelect && feeDisplay) {
            const updateFee = () => {
                this.calculateFee(doctorSelect.value, durationSelect.value, feeDisplay);
            };
            
            doctorSelect.addEventListener('change', updateFee);
            durationSelect.addEventListener('change', updateFee);
        }
    }

    async fetchDoctorAvailability(doctorId, date, timeInput) {
        if (!doctorId || doctorId === '0' || !date) return;
        
        try {
            const response = await fetch(`/appointment/api/doctor-availability/${doctorId}/${date}`);
            const data = await response.json();
            
            if (data.success) {
                this.updateTimeSlots(timeInput, data.available_slots);
            }
        } catch (error) {
            console.error('Error fetching availability:', error);
            this.showError('Failed to load available time slots');
        }
    }

    updateTimeSlots(timeInput, slots) {
        // Clear existing options
        timeInput.innerHTML = '<option value="">Select Time</option>';
        
        if (slots.length === 0) {
            const option = document.createElement('option');
            option.value = '';
            option.textContent = 'No available slots';
            option.disabled = true;
            timeInput.appendChild(option);
            return;
        }
        
        slots.forEach(slot => {
            const option = document.createElement('option');
            option.value = slot;
            option.textContent = this.formatTimeSlot(slot);
            timeInput.appendChild(option);
        });
    }

    async searchPatients(searchTerm, patientSelect) {
        if (searchTerm.length < 2) return;
        
        try {
            const response = await fetch(`/api/patients/search?q=${encodeURIComponent(searchTerm)}`);
            const data = await response.json();
            
            if (data.success) {
                this.updatePatientOptions(patientSelect, data.patients);
            }
        } catch (error) {
            console.error('Error searching patients:', error);
        }
    }

    updatePatientOptions(select, patients) {
        // Keep the first option (placeholder)
        const firstOption = select.firstElementChild;
        select.innerHTML = '';
        select.appendChild(firstOption);
        
        patients.forEach(patient => {
            const option = document.createElement('option');
            option.value = patient.id;
            option.textContent = `${patient.username} - ${patient.phone || patient.email}`;
            select.appendChild(option);
        });
    }

    async calculateFee(doctorId, duration, feeDisplay) {
        if (!doctorId || doctorId === '0' || !duration) return;
        
        try {
            const response = await fetch(`/api/doctors/${doctorId}/fee?duration=${duration}`);
            const data = await response.json();
            
            if (data.success) {
                feeDisplay.textContent = `Fee: $${data.fee.toFixed(2)}`;
            }
        } catch (error) {
            console.error('Error calculating fee:', error);
        }
    }

    formatTimeSlot(time) {
        const [hours, minutes] = time.split(':');
        const hour = parseInt(hours);
        const ampm = hour >= 12 ? 'PM' : 'AM';
        const displayHour = hour % 12 || 12;
        return `${displayHour}:${minutes} ${ampm}`;
    }

    showError(message) {
        // Create or update error alert
        let alert = document.querySelector('.appointment-error-alert');
        if (!alert) {
            alert = document.createElement('div');
            alert.className = 'alert alert-danger appointment-error-alert';
            alert.setAttribute('role', 'alert');
            document.querySelector('.card-body').prepend(alert);
        }
        alert.textContent = message;
        
        // Auto-hide after 5 seconds
        setTimeout(() => {
            alert.remove();
        }, 5000);
    }

    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }
}

// Initialize form enhancements when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Initialize Bootstrap components first
    initializeBootstrapComponents();
    
    // Initialize form enhancer
    new FormEnhancer();
    
    // Initialize appointment booking if on appointment page
    if (document.querySelector('#appointmentForm') || document.querySelector('form[action*="appointment"]')) {
        new AppointmentBooking();
    }
    
    // Initialize any additional page-specific functionality
    initializePageSpecificFeatures();
    
    // Initialize accessibility features
    initializeAccessibilityFeatures();
    
    // Auto-hide flash messages
    autoHideFlashMessages();
});

// Initialize Bootstrap Components
function initializeBootstrapComponents() {
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl, {
            boundary: 'viewport',
            fallbackPlacements: ['top', 'right', 'bottom', 'left']
        });
    });

    // Initialize popovers
    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl, {
            boundary: 'viewport',
            fallbackPlacements: ['top', 'right', 'bottom', 'left']
        });
    });
}

// Page-specific feature initialization
function initializePageSpecificFeatures() {
    // Medical record integration toggle
    const medicalRecordToggle = document.querySelector('input[name="add_medical_record"]');
    if (medicalRecordToggle) {
        const medicalFields = document.querySelector('#medicalRecordFields');
        
        medicalRecordToggle.addEventListener('change', function() {
            if (this.checked) {
                medicalFields.style.display = 'block';
                medicalFields.querySelectorAll('input, textarea').forEach(field => {
                    field.setAttribute('required', 'required');
                });
            } else {
                medicalFields.style.display = 'none';
                medicalFields.querySelectorAll('input, textarea').forEach(field => {
                    field.removeAttribute('required');
                    field.classList.remove('is-invalid', 'is-valid');
                });
            }
        });
    }
    
    // Auto-save functionality for long forms
    const longForms = document.querySelectorAll('.auto-save-form');
    longForms.forEach(form => {
        setupAutoSave(form);
    });
    
    // Confirmation dialogs for destructive actions
    const destructiveActions = document.querySelectorAll('.btn-danger[type="submit"], .delete-btn');
    destructiveActions.forEach(btn => {
        btn.addEventListener('click', function(e) {
            if (!confirm('Are you sure you want to perform this action? This cannot be undone.')) {
                e.preventDefault();
            }
        });
    });
}

// Auto-save functionality
function setupAutoSave(form) {
    const formId = form.id || 'form_' + Date.now();
    const saveKey = `autosave_${formId}`;
    
    // Load saved data
    const savedData = localStorage.getItem(saveKey);
    if (savedData) {
        try {
            const data = JSON.parse(savedData);
            Object.keys(data).forEach(name => {
                const field = form.querySelector(`[name="${name}"]`);
                if (field && field.type !== 'password') {
                    field.value = data[name];
                }
            });
        } catch (e) {
            console.error('Error loading auto-saved data:', e);
        }
    }
    
    // Save data on input
    const saveData = debounce(() => {
        const formData = new FormData(form);
        const data = {};
        for (let [name, value] of formData.entries()) {
            if (name !== 'csrf_token' && !name.includes('password')) {
                data[name] = value;
            }
        }
        localStorage.setItem(saveKey, JSON.stringify(data));
    }, 1000);
    
    form.addEventListener('input', saveData);
    
    // Clear saved data on successful submission
    form.addEventListener('submit', () => {
        localStorage.removeItem(saveKey);
    });
}

// Initialize accessibility features
function initializeAccessibilityFeatures() {
    // Skip link functionality
    const skipLink = document.querySelector('.visually-hidden-focusable');
    if (skipLink) {
        skipLink.addEventListener('click', function(e) {
            e.preventDefault();
            const target = document.querySelector(skipLink.getAttribute('href'));
            if (target) {
                target.setAttribute('tabindex', '-1');
                target.focus();
            }
        });
    }
    
    // Add ARIA labels to form controls without labels
    const formControls = document.querySelectorAll('input, select, textarea');
    formControls.forEach(function(control) {
        if (!control.getAttribute('aria-label') && !control.getAttribute('aria-labelledby')) {
            const label = document.querySelector(`label[for="${control.id}"]`);
            if (!label && control.placeholder) {
                control.setAttribute('aria-label', control.placeholder);
            }
        }
    });
}

// Auto-hide Flash Messages
function autoHideFlashMessages() {
    setTimeout(function() {
        var alerts = document.querySelectorAll('.alert:not(.alert-permanent)');
        alerts.forEach(function(alert) {
            var bsAlert = new bootstrap.Alert(alert);
            if (bsAlert) {
                alert.style.transition = 'opacity 0.5s ease-out';
                alert.style.opacity = '0';
                setTimeout(function() {
                    try {
                        bsAlert.close();
                    } catch (e) {
                        // Alert might already be closed
                    }
                }, 500);
            }
        });
    }, 5000);
}

// Utility function for debouncing
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// Utility functions for global use
window.HospitalMS = {
    debounce,
    FormEnhancer,
    AppointmentBooking
};