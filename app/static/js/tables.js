/**
 * Enhanced Table Functionality
 * Provides sorting, filtering, pagination, and interactive features for data tables
 */

class EnhancedTable {
    constructor(tableElement, options = {}) {
        this.table = tableElement;
        this.tbody = this.table.querySelector('tbody');
        this.thead = this.table.querySelector('thead');
        this.originalRows = Array.from(this.tbody.querySelectorAll('tr'));
        this.filteredRows = [...this.originalRows];
        
        this.options = {
            sortable: true,
            searchable: true,
            filterable: true,
            paginated: true,
            pageSize: 10,
            bulkActions: false,
            expandable: false,
            responsive: true,
            ...options
        };
        
        this.currentPage = 1;
        this.sortColumn = null;
        this.sortDirection = 'asc';
        this.searchTerm = '';
        this.filters = {};
        this.selectedRows = new Set();
        
        this.init();
    }
    
    init() {
        this.setupTableStructure();
        
        if (this.options.sortable) {
            this.setupSorting();
        }
        
        if (this.options.searchable) {
            this.setupSearch();
        }
        
        if (this.options.filterable) {
            this.setupFilters();
        }
        
        if (this.options.paginated) {
            this.setupPagination();
        }
        
        if (this.options.bulkActions) {
            this.setupBulkActions();
        }
        
        if (this.options.expandable) {
            this.setupExpandableRows();
        }
        
        if (this.options.responsive) {
            this.setupResponsiveFeatures();
        }
        
        this.render();
    }
    
    setupTableStructure() {
        // Wrap table in responsive container if not already wrapped
        if (!this.table.closest('.table-responsive')) {
            const wrapper = document.createElement('div');
            wrapper.className = 'table-responsive';
            this.table.parentNode.insertBefore(wrapper, this.table);
            wrapper.appendChild(this.table);
        }
        
        // Create table controls container
        this.controlsContainer = document.createElement('div');
        this.controlsContainer.className = 'table-controls';
        this.table.parentNode.insertBefore(this.controlsContainer, this.table);
        
        // Create pagination container
        this.paginationContainer = document.createElement('div');
        this.paginationContainer.className = 'table-pagination';
        this.table.parentNode.appendChild(this.paginationContainer);
        
        // Add table classes
        this.table.classList.add('table', 'table-hover', 'table-striped');
        
        // Add data labels for responsive stacking
        this.addDataLabels();
    }
    
    addDataLabels() {
        const headers = Array.from(this.thead.querySelectorAll('th')).map(th => th.textContent.trim());
        
        this.originalRows.forEach(row => {
            const cells = row.querySelectorAll('td');
            cells.forEach((cell, index) => {
                if (headers[index]) {
                    cell.setAttribute('data-label', headers[index]);
                }
            });
        });
    }
    
    setupSorting() {
        const headers = this.thead.querySelectorAll('th[data-sortable]');
        
        headers.forEach((header, index) => {
            header.classList.add('sortable');
            header.style.cursor = 'pointer';
            
            header.addEventListener('click', () => {
                this.sort(index, header.dataset.sortable);
            });
        });
    }
    
    setupSearch() {
        const searchContainer = document.createElement('div');
        searchContainer.className = 'table-controls-left';
        
        const searchWrapper = document.createElement('div');
        searchWrapper.className = 'table-search';
        
        const searchInput = document.createElement('input');
        searchInput.type = 'text';
        searchInput.className = 'form-control';
        searchInput.placeholder = 'Search table...';
        
        const searchIcon = document.createElement('i');
        searchIcon.className = 'fas fa-search search-icon';
        
        const clearButton = document.createElement('button');
        clearButton.type = 'button';
        clearButton.className = 'clear-search';
        clearButton.innerHTML = '<i class="fas fa-times"></i>';
        clearButton.style.display = 'none';
        
        searchWrapper.appendChild(searchIcon);
        searchWrapper.appendChild(searchInput);
        searchWrapper.appendChild(clearButton);
        searchContainer.appendChild(searchWrapper);
        
        this.controlsContainer.appendChild(searchContainer);
        
        // Search functionality
        let searchTimeout;
        searchInput.addEventListener('input', (e) => {
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(() => {
                this.search(e.target.value);
                clearButton.style.display = e.target.value ? 'block' : 'none';
            }, 300);
        });
        
        clearButton.addEventListener('click', () => {
            searchInput.value = '';
            this.search('');
            clearButton.style.display = 'none';
        });
        
        this.searchInput = searchInput;
    }
    
    setupFilters() {
        const filtersContainer = document.createElement('div');
        filtersContainer.className = 'table-controls-right';
        
        const filtersWrapper = document.createElement('div');
        filtersWrapper.className = 'table-filters';
        
        // Get filterable columns
        const filterableHeaders = this.thead.querySelectorAll('th[data-filter]');
        
        filterableHeaders.forEach((header, index) => {
            const filterType = header.dataset.filter;
            const columnIndex = Array.from(header.parentNode.children).indexOf(header);
            
            if (filterType === 'select') {
                const select = this.createSelectFilter(columnIndex, header.textContent.trim());
                filtersWrapper.appendChild(select);
            }
        });
        
        if (filtersWrapper.children.length > 0) {
            filtersContainer.appendChild(filtersWrapper);
            this.controlsContainer.appendChild(filtersContainer);
        }
    }
    
    createSelectFilter(columnIndex, label) {
        const select = document.createElement('select');
        select.className = 'form-select form-select-sm';
        
        // Get unique values from column
        const values = new Set();
        this.originalRows.forEach(row => {
            const cell = row.cells[columnIndex];
            if (cell) {
                const value = cell.textContent.trim();
                if (value) values.add(value);
            }
        });
        
        // Create options
        const defaultOption = document.createElement('option');
        defaultOption.value = '';
        defaultOption.textContent = `All ${label}`;
        select.appendChild(defaultOption);
        
        Array.from(values).sort().forEach(value => {
            const option = document.createElement('option');
            option.value = value;
            option.textContent = value;
            select.appendChild(option);
        });
        
        select.addEventListener('change', (e) => {
            this.filter(columnIndex, e.target.value);
        });
        
        return select;
    }
    
    setupPagination() {
        this.renderPagination();
    }
    
    setupBulkActions() {
        // Add select all checkbox to header
        const firstHeader = this.thead.querySelector('th');
        if (firstHeader) {
            const selectAllContainer = document.createElement('div');
            selectAllContainer.className = 'd-flex align-items-center gap-2';
            
            const selectAllCheckbox = document.createElement('input');
            selectAllCheckbox.type = 'checkbox';
            selectAllCheckbox.className = 'form-check-input select-all-checkbox';
            
            const originalContent = firstHeader.innerHTML;
            selectAllContainer.appendChild(selectAllCheckbox);
            selectAllContainer.appendChild(document.createTextNode(originalContent));
            
            firstHeader.innerHTML = '';
            firstHeader.appendChild(selectAllContainer);
            
            selectAllCheckbox.addEventListener('change', (e) => {
                this.selectAll(e.target.checked);
            });
        }
        
        // Add checkboxes to each row
        this.originalRows.forEach(row => {
            const firstCell = row.querySelector('td');
            if (firstCell) {
                const checkbox = document.createElement('input');
                checkbox.type = 'checkbox';
                checkbox.className = 'form-check-input row-checkbox';
                checkbox.value = row.dataset.id || '';
                
                const checkboxContainer = document.createElement('div');
                checkboxContainer.className = 'd-flex align-items-center gap-2';
                
                const originalContent = firstCell.innerHTML;
                checkboxContainer.appendChild(checkbox);
                checkboxContainer.appendChild(document.createTextNode(originalContent));
                
                firstCell.innerHTML = '';
                firstCell.appendChild(checkboxContainer);
                
                checkbox.addEventListener('change', (e) => {
                    this.selectRow(row, e.target.checked);
                });
            }
        });
        
        // Create bulk actions bar
        this.bulkActionsBar = document.createElement('div');
        this.bulkActionsBar.className = 'bulk-actions';
        this.bulkActionsBar.innerHTML = `
            <span class="bulk-actions-count">0 items selected</span>
            <div class="bulk-actions-buttons">
                <button type="button" class="btn btn-sm btn-outline-light" data-action="delete">
                    <i class="fas fa-trash me-1"></i> Delete
                </button>
                <button type="button" class="btn btn-sm btn-outline-light" data-action="export">
                    <i class="fas fa-download me-1"></i> Export
                </button>
            </div>
        `;
        
        this.table.parentNode.insertBefore(this.bulkActionsBar, this.table);
        
        // Bulk action handlers
        this.bulkActionsBar.addEventListener('click', (e) => {
            const button = e.target.closest('[data-action]');
            if (button) {
                const action = button.dataset.action;
                this.handleBulkAction(action);
            }
        });
    }
    
    setupExpandableRows() {
        this.originalRows.forEach(row => {
            const expandableContent = row.dataset.expandable;
            if (expandableContent) {
                const firstCell = row.querySelector('td');
                if (firstCell) {
                    const toggleButton = document.createElement('button');
                    toggleButton.type = 'button';
                    toggleButton.className = 'expand-toggle';
                    toggleButton.innerHTML = '<i class="fas fa-chevron-right"></i>';
                    
                    firstCell.insertBefore(toggleButton, firstCell.firstChild);
                    
                    toggleButton.addEventListener('click', () => {
                        this.toggleRowExpansion(row);
                    });
                }
            }
        });
        
        this.table.classList.add('table-expandable');
    }
    
    setupResponsiveFeatures() {
        // Add responsive classes based on screen size
        const updateResponsiveClass = () => {
            const wrapper = this.table.closest('.table-responsive');
            if (window.innerWidth < 768) {
                wrapper.classList.add('table-responsive-stack');
            } else {
                wrapper.classList.remove('table-responsive-stack');
            }
        };
        
        updateResponsiveClass();
        window.addEventListener('resize', updateResponsiveClass);
        
        // Add scroll indicators for horizontal scrolling
        const wrapper = this.table.closest('.table-responsive');
        const checkScroll = () => {
            if (this.table.scrollWidth > wrapper.clientWidth) {
                wrapper.classList.add('has-scroll');
            } else {
                wrapper.classList.remove('has-scroll');
            }
        };
        
        checkScroll();
        window.addEventListener('resize', checkScroll);
    }
    
    // Core functionality methods
    sort(columnIndex, sortType = 'text') {
        const isCurrentColumn = this.sortColumn === columnIndex;
        const newDirection = isCurrentColumn && this.sortDirection === 'asc' ? 'desc' : 'asc';
        
        // Update header classes
        this.thead.querySelectorAll('th').forEach(th => {
            th.classList.remove('sort-asc', 'sort-desc');
        });
        
        const currentHeader = this.thead.querySelectorAll('th')[columnIndex];
        currentHeader.classList.add(`sort-${newDirection}`);
        
        // Sort rows
        this.filteredRows.sort((a, b) => {
            const aValue = this.getCellValue(a, columnIndex, sortType);
            const bValue = this.getCellValue(b, columnIndex, sortType);
            
            let comparison = 0;
            if (sortType === 'number') {
                comparison = parseFloat(aValue) - parseFloat(bValue);
            } else if (sortType === 'date') {
                comparison = new Date(aValue) - new Date(bValue);
            } else {
                comparison = aValue.localeCompare(bValue);
            }
            
            return newDirection === 'asc' ? comparison : -comparison;
        });
        
        this.sortColumn = columnIndex;
        this.sortDirection = newDirection;
        this.currentPage = 1;
        this.render();
    }
    
    getCellValue(row, columnIndex, sortType) {
        const cell = row.cells[columnIndex];
        if (!cell) return '';
        
        // Check for data-sort attribute first
        if (cell.dataset.sort) {
            return cell.dataset.sort;
        }
        
        let value = cell.textContent.trim();
        
        // Clean up value based on type
        if (sortType === 'number') {
            value = value.replace(/[^0-9.-]/g, '');
        }
        
        return value;
    }
    
    search(term) {
        this.searchTerm = term.toLowerCase();
        this.applyFilters();
    }
    
    filter(columnIndex, value) {
        if (value) {
            this.filters[columnIndex] = value;
        } else {
            delete this.filters[columnIndex];
        }
        this.applyFilters();
    }
    
    applyFilters() {
        this.filteredRows = this.originalRows.filter(row => {
            // Apply search filter
            if (this.searchTerm) {
                const rowText = Array.from(row.cells)
                    .map(cell => cell.textContent.toLowerCase())
                    .join(' ');
                
                if (!rowText.includes(this.searchTerm)) {
                    return false;
                }
            }
            
            // Apply column filters
            for (const [columnIndex, filterValue] of Object.entries(this.filters)) {
                const cell = row.cells[columnIndex];
                if (!cell || cell.textContent.trim() !== filterValue) {
                    return false;
                }
            }
            
            return true;
        });
        
        this.currentPage = 1;
        this.render();
    }
    
    selectAll(checked) {
        const visibleRows = this.getVisibleRows();
        visibleRows.forEach(row => {
            const checkbox = row.querySelector('.row-checkbox');
            if (checkbox) {
                checkbox.checked = checked;
                this.selectRow(row, checked);
            }
        });
    }
    
    selectRow(row, selected) {
        const rowId = row.dataset.id || row.rowIndex;
        
        if (selected) {
            this.selectedRows.add(rowId);
            row.classList.add('table-row-selected');
        } else {
            this.selectedRows.delete(rowId);
            row.classList.remove('table-row-selected');
        }
        
        this.updateBulkActionsBar();
    }
    
    updateBulkActionsBar() {
        if (!this.options.bulkActions) return;
        
        const count = this.selectedRows.size;
        const countElement = this.bulkActionsBar.querySelector('.bulk-actions-count');
        
        if (count > 0) {
            countElement.textContent = `${count} item${count > 1 ? 's' : ''} selected`;
            this.bulkActionsBar.classList.add('show');
        } else {
            this.bulkActionsBar.classList.remove('show');
        }
    }
    
    handleBulkAction(action) {
        const selectedIds = Array.from(this.selectedRows);
        
        // Emit custom event for handling
        const event = new CustomEvent('bulkAction', {
            detail: { action, selectedIds }
        });
        this.table.dispatchEvent(event);
    }
    
    toggleRowExpansion(row) {
        const toggleButton = row.querySelector('.expand-toggle');
        const isExpanded = toggleButton.classList.contains('expanded');
        
        if (isExpanded) {
            // Collapse
            const expandedRow = row.nextElementSibling;
            if (expandedRow && expandedRow.classList.contains('expanded-content')) {
                expandedRow.remove();
            }
            toggleButton.classList.remove('expanded');
        } else {
            // Expand
            const expandedContent = row.dataset.expandable;
            const expandedRow = document.createElement('tr');
            expandedRow.className = 'expanded-content';
            expandedRow.innerHTML = `<td colspan="${row.cells.length}">${expandedContent}</td>`;
            
            row.parentNode.insertBefore(expandedRow, row.nextSibling);
            toggleButton.classList.add('expanded');
        }
    }
    
    getVisibleRows() {
        if (!this.options.paginated) {
            return this.filteredRows;
        }
        
        const startIndex = (this.currentPage - 1) * this.options.pageSize;
        const endIndex = startIndex + this.options.pageSize;
        return this.filteredRows.slice(startIndex, endIndex);
    }
    
    render() {
        // Show loading state
        this.table.classList.add('table-loading');
        
        setTimeout(() => {
            // Clear current rows
            this.tbody.innerHTML = '';
            
            const visibleRows = this.getVisibleRows();
            
            if (visibleRows.length === 0) {
                this.showEmptyState();
            } else {
                visibleRows.forEach(row => {
                    this.tbody.appendChild(row.cloneNode(true));
                });
            }
            
            if (this.options.paginated) {
                this.renderPagination();
            }
            
            // Remove loading state
            this.table.classList.remove('table-loading');
            
            // Emit render event
            const event = new CustomEvent('tableRender', {
                detail: { 
                    visibleRows: visibleRows.length,
                    totalRows: this.filteredRows.length,
                    page: this.currentPage
                }
            });
            this.table.dispatchEvent(event);
        }, 100);
    }
    
    showEmptyState() {
        const emptyRow = document.createElement('tr');
        const emptyCell = document.createElement('td');
        emptyCell.colSpan = this.thead.querySelectorAll('th').length;
        emptyCell.className = 'table-empty';
        
        emptyCell.innerHTML = `
            <i class="fas fa-inbox"></i>
            <h6>No data found</h6>
            <p>No records match your current search or filter criteria.</p>
        `;
        
        emptyRow.appendChild(emptyCell);
        this.tbody.appendChild(emptyRow);
    }
    
    renderPagination() {
        const totalPages = Math.ceil(this.filteredRows.length / this.options.pageSize);
        
        if (totalPages <= 1) {
            this.paginationContainer.innerHTML = '';
            return;
        }
        
        const startItem = (this.currentPage - 1) * this.options.pageSize + 1;
        const endItem = Math.min(this.currentPage * this.options.pageSize, this.filteredRows.length);
        
        this.paginationContainer.innerHTML = `
            <div class="table-info">
                Showing ${startItem} to ${endItem} of ${this.filteredRows.length} entries
            </div>
            <nav aria-label="Table pagination">
                <ul class="pagination pagination-sm">
                    ${this.generatePaginationItems(totalPages)}
                </ul>
            </nav>
        `;
        
        // Add event listeners to pagination links
        this.paginationContainer.addEventListener('click', (e) => {
            const link = e.target.closest('[data-page]');
            if (link) {
                e.preventDefault();
                const page = parseInt(link.dataset.page);
                if (page !== this.currentPage) {
                    this.goToPage(page);
                }
            }
        });
    }
    
    generatePaginationItems(totalPages) {
        let items = '';
        
        // Previous button
        items += `
            <li class="page-item ${this.currentPage === 1 ? 'disabled' : ''}">
                <a class="page-link" href="#" data-page="${this.currentPage - 1}">
                    <i class="fas fa-chevron-left"></i>
                </a>
            </li>
        `;
        
        // Page numbers
        const startPage = Math.max(1, this.currentPage - 2);
        const endPage = Math.min(totalPages, this.currentPage + 2);
        
        if (startPage > 1) {
            items += `<li class="page-item"><a class="page-link" href="#" data-page="1">1</a></li>`;
            if (startPage > 2) {
                items += `<li class="page-item disabled"><span class="page-link">...</span></li>`;
            }
        }
        
        for (let i = startPage; i <= endPage; i++) {
            items += `
                <li class="page-item ${i === this.currentPage ? 'active' : ''}">
                    <a class="page-link" href="#" data-page="${i}">${i}</a>
                </li>
            `;
        }
        
        if (endPage < totalPages) {
            if (endPage < totalPages - 1) {
                items += `<li class="page-item disabled"><span class="page-link">...</span></li>`;
            }
            items += `<li class="page-item"><a class="page-link" href="#" data-page="${totalPages}">${totalPages}</a></li>`;
        }
        
        // Next button
        items += `
            <li class="page-item ${this.currentPage === totalPages ? 'disabled' : ''}">
                <a class="page-link" href="#" data-page="${this.currentPage + 1}">
                    <i class="fas fa-chevron-right"></i>
                </a>
            </li>
        `;
        
        return items;
    }
    
    goToPage(page) {
        this.currentPage = page;
        this.render();
    }
    
    // Public API methods
    refresh() {
        this.originalRows = Array.from(this.tbody.querySelectorAll('tr'));
        this.filteredRows = [...this.originalRows];
        this.addDataLabels();
        this.render();
    }
    
    getSelectedRows() {
        return Array.from(this.selectedRows);
    }
    
    clearSelection() {
        this.selectedRows.clear();
        this.tbody.querySelectorAll('.row-checkbox').forEach(checkbox => {
            checkbox.checked = false;
        });
        this.updateBulkActionsBar();
    }
    
    destroy() {
        // Remove event listeners and clean up
        this.controlsContainer?.remove();
        this.paginationContainer?.remove();
        this.bulkActionsBar?.remove();
        
        // Remove added classes
        this.table.classList.remove('table', 'table-hover', 'table-striped', 'table-expandable');
    }
}

// Auto-initialize tables with data-table attribute
document.addEventListener('DOMContentLoaded', function() {
    const tables = document.querySelectorAll('[data-table]');
    
    tables.forEach(table => {
        const options = {};
        
        // Parse options from data attributes
        if (table.dataset.sortable !== undefined) options.sortable = table.dataset.sortable !== 'false';
        if (table.dataset.searchable !== undefined) options.searchable = table.dataset.searchable !== 'false';
        if (table.dataset.filterable !== undefined) options.filterable = table.dataset.filterable !== 'false';
        if (table.dataset.paginated !== undefined) options.paginated = table.dataset.paginated !== 'false';
        if (table.dataset.pageSize) options.pageSize = parseInt(table.dataset.pageSize);
        if (table.dataset.bulkActions !== undefined) options.bulkActions = table.dataset.bulkActions !== 'false';
        if (table.dataset.expandable !== undefined) options.expandable = table.dataset.expandable !== 'false';
        
        new EnhancedTable(table, options);
    });
});

// Export for use in other modules
window.EnhancedTable = EnhancedTable;