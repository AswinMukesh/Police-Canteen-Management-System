// static/script.js

// Utility Functions
function formatCurrency(amount) {
    return '₹' + parseFloat(amount).toFixed(2);
}

function formatDate(date) {
    return new Date(date).toLocaleDateString('en-IN', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

function showLoading(show = true) {
    const loader = document.getElementById('loader') || createLoader();
    loader.style.display = show ? 'flex' : 'none';
}

function createLoader() {
    const loader = document.createElement('div');
    loader.id = 'loader';
    loader.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: rgba(255,255,255,0.8);
        display: none;
        justify-content: center;
        align-items: center;
        z-index: 9999;
    `;
    loader.innerHTML = '<div class="spinner"></div>';
    document.body.appendChild(loader);
    return loader;
}

// Show Notification
function showNotification(message, type = 'success') {
    const notification = document.createElement('div');
    notification.className = `alert alert-${type}`;
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        z-index: 9999;
        min-width: 300px;
        animation: slideIn 0.3s ease;
    `;
    notification.textContent = message;
    
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

// Add animation styles
const style = document.createElement('style');
style.textContent = `
    @keyframes slideIn {
        from {
            transform: translateX(100%);
            opacity: 0;
        }
        to {
            transform: translateX(0);
            opacity: 1;
        }
    }
    
    @keyframes slideOut {
        from {
            transform: translateX(0);
            opacity: 1;
        }
        to {
            transform: translateX(100%);
            opacity: 0;
        }
    }
`;
document.head.appendChild(style);

// Form Validation
function validateForm(formId) {
    const form = document.getElementById(formId);
    if (!form) return true;
    
    const inputs = form.querySelectorAll('input[required], select[required]');
    let isValid = true;
    
    inputs.forEach(input => {
        if (!input.value.trim()) {
            input.style.borderColor = '#f44336';
            isValid = false;
            
            // Add error message
            let errorMsg = input.parentNode.querySelector('.error-message');
            if (!errorMsg) {
                errorMsg = document.createElement('small');
                errorMsg.className = 'error-message';
                errorMsg.style.color = '#f44336';
                errorMsg.style.fontSize = '0.8rem';
                errorMsg.style.marginTop = '0.2rem';
                errorMsg.style.display = 'block';
                input.parentNode.appendChild(errorMsg);
            }
            errorMsg.textContent = 'This field is required';
        } else {
            input.style.borderColor = '#e0e0e0';
            const errorMsg = input.parentNode.querySelector('.error-message');
            if (errorMsg) errorMsg.remove();
        }
    });
    
    return isValid;
}

// AJAX Request Helper
async function ajaxRequest(url, method = 'GET', data = null) {
    showLoading(true);
    
    const options = {
        method: method,
        headers: {
            'Content-Type': 'application/json',
        }
    };
    
    if (data) {
        options.body = JSON.stringify(data);
    }
    
    try {
        const response = await fetch(url, options);
        const result = await response.json();
        showLoading(false);
        return result;
    } catch (error) {
        showLoading(false);
        showNotification('An error occurred: ' + error.message, 'danger');
        throw error;
    }
}

// Search and Filter Functions
function filterTable(tableId, searchTerm) {
    const table = document.getElementById(tableId);
    if (!table) return;
    
    const rows = table.getElementsByTagName('tr');
    searchTerm = searchTerm.toLowerCase();
    
    for (let i = 1; i < rows.length; i++) {
        const cells = rows[i].getElementsByTagName('td');
        let found = false;
        
        for (let j = 0; j < cells.length; j++) {
            const cellValue = cells[j].textContent || cells[j].innerText;
            if (cellValue.toLowerCase().indexOf(searchTerm) > -1) {
                found = true;
                break;
            }
        }
        
        rows[i].style.display = found ? '' : 'none';
    }
}

// Export to CSV
function exportToCSV(tableId, filename = 'export.csv') {
    const table = document.getElementById(tableId);
    if (!table) return;
    
    const rows = table.querySelectorAll('tr');
    const csvData = [];
    
    rows.forEach(row => {
        const rowData = [];
        const cols = row.querySelectorAll('td, th');
        
        cols.forEach(col => {
            let text = col.textContent || col.innerText;
            text = text.replace(/"/g, '""'); // Escape quotes
            rowData.push('"' + text + '"');
        });
        
        csvData.push(rowData.join(','));
    });
    
    const csvContent = csvData.join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    
    a.href = url;
    a.download = filename;
    a.click();
    
    window.URL.revokeObjectURL(url);
}

// Print Function
function printElement(elementId) {
    const element = document.getElementById(elementId);
    if (!element) return;
    
    const printWindow = window.open('', '_blank');
    printWindow.document.write(`
        <html>
            <head>
                <title>Print</title>
                <link rel="stylesheet" href="/static/style.css">
            </head>
            <body>
                ${element.innerHTML}
            </body>
        </html>
    `);
    
    printWindow.document.close();
    printWindow.focus();
    printWindow.print();
    printWindow.close();
}

// Date Range Picker Helper
class DateRangePicker {
    constructor(startInputId, endInputId) {
        this.startInput = document.getElementById(startInputId);
        this.endInput = document.getElementById(endInputId);
        this.init();
    }
    
    init() {
        if (this.startInput && this.endInput) {
            this.startInput.addEventListener('change', () => this.validate());
            this.endInput.addEventListener('change', () => this.validate());
        }
    }
    
    validate() {
        if (this.startInput.value && this.endInput.value) {
            const start = new Date(this.startInput.value);
            const end = new Date(this.endInput.value);
            
            if (start > end) {
                this.endInput.setCustomValidity('End date must be after start date');
                showNotification('End date must be after start date', 'warning');
            } else {
                this.endInput.setCustomValidity('');
            }
        }
    }
    
    getDates() {
        return {
            start: this.startInput.value,
            end: this.endInput.value
        };
    }
}

// AutoComplete Input
class AutoComplete {
    constructor(inputId, data, onSelect) {
        this.input = document.getElementById(inputId);
        this.data = data;
        this.onSelect = onSelect;
        this.suggestions = [];
        this.init();
    }
    
    init() {
        this.input.addEventListener('input', () => this.search());
        this.input.addEventListener('blur', () => this.hideSuggestions());
    }
    
    search() {
        const value = this.input.value.toLowerCase();
        if (value.length < 2) {
            this.hideSuggestions();
            return;
        }
        
        this.suggestions = this.data.filter(item => 
            item.toLowerCase().includes(value)
        ).slice(0, 5);
        