// ClearScan JavaScript functionality

class ClearScan {
    constructor() {
        this.init();
    }

    init() {
        this.initializeEventListeners();
        this.initializeCharts();
        this.initializeFileUpload();
        this.initializeRealTimeUpdates();
    }

    // Initialize event listeners
    initializeEventListeners() {
        // File upload drag and drop
        const fileUploadArea = document.getElementById('fileUploadArea');
        const fileInput = document.getElementById('original_image');
        
        if (fileUploadArea && fileInput) {
            this.setupFileUpload(fileUploadArea, fileInput);
        }

        // Confidence threshold slider
        const confidenceSlider = document.getElementById('confidence_threshold');
        const confidenceValue = document.getElementById('confidenceValue');
        
        if (confidenceSlider && confidenceValue) {
            confidenceSlider.addEventListener('input', (e) => {
                confidenceValue.textContent = e.target.value;
            });
        }

        // Form submissions
        const uploadForm = document.getElementById('uploadForm');
        if (uploadForm) {
            this.setupFormSubmission(uploadForm);
        }

        // Tooltips
        this.initializeTooltips();
    }

    // Setup file upload functionality
    setupFileUpload(area, input) {
        // Prevent default drag behaviors
        ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
            area.addEventListener(eventName, this.preventDefaults, false);
            document.body.addEventListener(eventName, this.preventDefaults, false);
        });

        // Highlight drop area when item is dragged over it
        ['dragenter', 'dragover'].forEach(eventName => {
            area.addEventListener(eventName, () => {
                area.classList.add('drag-over');
            }, false);
        });

        ['dragleave', 'drop'].forEach(eventName => {
            area.addEventListener(eventName, () => {
                area.classList.remove('drag-over');
            }, false);
        });

        // Handle dropped files
        area.addEventListener('drop', (e) => {
            const files = e.dataTransfer.files;
            this.handleFiles(files, input);
        }, false);

        // Handle file selection
        area.addEventListener('click', () => {
            input.click();
        });

        input.addEventListener('change', (e) => {
            this.handleFiles(e.target.files, input);
        });
    }

    // Prevent default drag behaviors
    preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    // Handle uploaded files
    handleFiles(files, input) {
        if (files.length > 0) {
            const file = files[0];
            
            // Validate file type
            if (!file.type.startsWith('image/')) {
                this.showAlert('Please select an image file.', 'danger');
                return;
            }

            // Validate file size (max 50MB)
            if (file.size > 50 * 1024 * 1024) {
                this.showAlert('File size cannot exceed 50MB.', 'danger');
                return;
            }

            // Update UI
            this.updateFileInfo(file);
            
            // Store file for form submission
            if (input) {
                input.files = files;
            }
        }
    }

    // Update file information display
    updateFileInfo(file) {
        const fileInfo = document.getElementById('fileInfo');
        const fileName = document.getElementById('fileName');
        const fileSize = document.getElementById('fileSize');

        if (fileInfo && fileName && fileSize) {
            fileName.textContent = file.name;
            fileSize.textContent = this.formatFileSize(file.size);
            fileInfo.style.display = 'block';
        }
    }

    // Format file size
    formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }

    // Setup form submission with progress
    setupFormSubmission(form) {
        form.addEventListener('submit', (e) => {
            const submitBtn = form.querySelector('button[type="submit"]');
            if (submitBtn) {
                submitBtn.disabled = true;
                submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Processing...';
                
                // Show loading overlay
                this.showLoadingOverlay();
            }
        });
    }

    // Initialize charts
    initializeCharts() {
        // Daily Scans Chart
        const dailyScansCtx = document.getElementById('dailyScansChart');
        if (dailyScansCtx && window.dailyScansData) {
            this.createLineChart(dailyScansCtx, window.dailyScansData, {
                title: 'Daily Scans',
                xLabel: 'Date',
                yLabel: 'Number of Scans'
            });
        }

        // Instrument Distribution Chart
        const instrumentCtx = document.getElementById('instrumentChart');
        if (instrumentCtx && window.instrumentStatsData) {
            this.createPieChart(instrumentCtx, window.instrumentStatsData, {
                title: 'Instrument Distribution'
            });
        }

        // Monthly Jobs Chart
        const monthlyJobsCtx = document.getElementById('monthlyJobsChart');
        if (monthlyJobsCtx && window.monthlyJobsData) {
            this.createBarChart(monthlyJobsCtx, window.monthlyJobsData, {
                title: 'Monthly Training Jobs',
                xLabel: 'Month',
                yLabel: 'Number of Jobs'
            });
        }

        // Job Status Chart
        const jobStatusCtx = document.getElementById('jobStatusChart');
        if (jobStatusCtx && window.jobStatusData) {
            this.createDoughnutChart(jobStatusCtx, window.jobStatusData, {
                title: 'Job Status Distribution'
            });
        }
    }

    // Create line chart
    createLineChart(ctx, data, options) {
        new Chart(ctx, {
            type: 'line',
            data: {
                labels: data.labels,
                datasets: [{
                    label: options.title,
                    data: data.values,
                    borderColor: 'rgb(75, 192, 192)',
                    backgroundColor: 'rgba(75, 192, 192, 0.2)',
                    tension: 0.1,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: false
                    },
                    tooltip: {
                        mode: 'index',
                        intersect: false
                    }
                },
                scales: {
                    x: {
                        display: true,
                        title: {
                            display: true,
                            text: options.xLabel
                        }
                    },
                    y: {
                        display: true,
                        title: {
                            display: true,
                            text: options.yLabel
                        },
                        beginAtZero: true
                    }
                }
            }
        });
    }

    // Create pie chart
    createPieChart(ctx, data, options) {
        new Chart(ctx, {
            type: 'pie',
            data: {
                labels: data.labels,
                datasets: [{
                    data: data.values,
                    backgroundColor: [
                        '#FF6384',
                        '#36A2EB',
                        '#FFCE56',
                        '#4BC0C0',
                        '#9966FF',
                        '#FF9F40',
                        '#FF6384',
                        '#C9CBCF'
                    ]
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom'
                    }
                }
            }
        });
    }

    // Create bar chart
    createBarChart(ctx, data, options) {
        new Chart(ctx, {
            type: 'bar',
            data: {
                labels: data.labels,
                datasets: [{
                    label: options.title,
                    data: data.values,
                    backgroundColor: 'rgba(54, 162, 235, 0.8)',
                    borderColor: 'rgba(54, 162, 235, 1)',
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: false
                    }
                },
                scales: {
                    x: {
                        display: true,
                        title: {
                            display: true,
                            text: options.xLabel
                        }
                    },
                    y: {
                        display: true,
                        title: {
                            display: true,
                            text: options.yLabel
                        },
                        beginAtZero: true
                    }
                }
            }
        });
    }

    // Create doughnut chart
    createDoughnutChart(ctx, data, options) {
        new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: data.labels,
                datasets: [{
                    data: data.values,
                    backgroundColor: [
                        '#28a745',
                        '#ffc107',
                        '#dc3545',
                        '#6c757d',
                        '#17a2b8'
                    ]
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom'
                    }
                }
            }
        });
    }

    // Initialize tooltips
    initializeTooltips() {
        const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
        tooltipTriggerList.map(function (tooltipTriggerEl) {
            return new bootstrap.Tooltip(tooltipTriggerEl);
        });
    }

    // Real-time updates
    initializeRealTimeUpdates() {
        // Poll for training job progress
        const progressElements = document.querySelectorAll('[data-job-id]');
        if (progressElements.length > 0) {
            this.pollJobProgress();
        }
    }

    // Poll job progress
    pollJobProgress() {
        setInterval(() => {
            const jobIds = Array.from(document.querySelectorAll('[data-job-id]'))
                .map(el => el.getAttribute('data-job-id'));
            
            if (jobIds.length > 0) {
                this.fetchJobProgress(jobIds);
            }
        }, 5000); // Poll every 5 seconds
    }

    // Fetch job progress from API
    fetchJobProgress(jobIds) {
        fetch(`/training/api/jobs/progress/?job_ids=${jobIds.join(',')}`)
            .then(response => response.json())
            .then(data => {
                data.jobs.forEach(job => {
                    this.updateJobProgress(job);
                });
            })
            .catch(error => {
                console.error('Error fetching job progress:', error);
            });
    }

    // Update job progress UI
    updateJobProgress(job) {
        const progressBar = document.querySelector(`[data-job-id="${job.id}"] .progress-bar`);
        const statusText = document.querySelector(`[data-job-id="${job.id}"] .status-text`);
        
        if (progressBar) {
            progressBar.style.width = `${job.progress}%`;
            progressBar.setAttribute('aria-valuenow', job.progress);
            progressBar.textContent = `${job.progress.toFixed(1)}%`;
        }
        
        if (statusText) {
            statusText.textContent = job.status;
        }
    }

    // Show loading overlay
    showLoadingOverlay() {
        const overlay = document.createElement('div');
        overlay.className = 'loading-overlay';
        overlay.innerHTML = `
            <div class="text-center">
                <div class="spinner-border text-primary" role="status">
                    <span class="visually-hidden">Loading...</span>
                </div>
                <p class="mt-2">Processing your scan...</p>
            </div>
        `;
        document.body.appendChild(overlay);
    }

    // Hide loading overlay
    hideLoadingOverlay() {
        const overlay = document.querySelector('.loading-overlay');
        if (overlay) {
            overlay.remove();
        }
    }

    // Show alert message
    showAlert(message, type = 'info') {
        const alertDiv = document.createElement('div');
        alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
        alertDiv.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        const container = document.querySelector('.container-fluid');
        if (container) {
            container.insertBefore(alertDiv, container.firstChild);
            
            // Auto dismiss after 5 seconds
            setTimeout(() => {
                alertDiv.remove();
            }, 5000);
        }
    }

    // Format date
    formatDate(dateString) {
        const date = new Date(dateString);
        return date.toLocaleDateString('en-US', {
            year: 'numeric',
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
    }

    // Copy to clipboard
    copyToClipboard(text) {
        navigator.clipboard.writeText(text).then(() => {
            this.showAlert('Copied to clipboard!', 'success');
        }).catch(err => {
            console.error('Failed to copy: ', err);
            this.showAlert('Failed to copy to clipboard', 'danger');
        });
    }

    // Download file
    downloadFile(url, filename) {
        const link = document.createElement('a');
        link.href = url;
        link.download = filename;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    }

    // Animate elements
    animateElement(element, animationClass) {
        element.classList.add(animationClass);
        setTimeout(() => {
            element.classList.remove(animationClass);
        }, 1000);
    }
}

// Initialize ClearScan when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.clearScan = new ClearScan();
});

// Utility functions
function showLoadingSpinner(element) {
    element.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Loading...';
    element.disabled = true;
}

function hideLoadingSpinner(element, originalText) {
    element.innerHTML = originalText;
    element.disabled = false;
}

function confirmAction(message, callback) {
    if (confirm(message)) {
        callback();
    }
}

// API utilities
class ClearScanAPI {
    constructor(baseURL = '') {
        this.baseURL = baseURL;
    }

    async request(endpoint, options = {}) {
        const url = `${this.baseURL}${endpoint}`;
        const defaultOptions = {
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': this.getCSRFToken()
            }
        };

        const response = await fetch(url, { ...defaultOptions, ...options });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        return response.json();
    }

    getCSRFToken() {
        const cookieValue = document.cookie
            .split('; ')
            .find(row => row.startsWith('csrftoken='))
            ?.split('=')[1];
        return cookieValue;
    }

    async get(endpoint) {
        return this.request(endpoint);
    }

    async post(endpoint, data) {
        return this.request(endpoint, {
            method: 'POST',
            body: JSON.stringify(data)
        });
    }

    async put(endpoint, data) {
        return this.request(endpoint, {
            method: 'PUT',
            body: JSON.stringify(data)
        });
    }

    async delete(endpoint) {
        return this.request(endpoint, {
            method: 'DELETE'
        });
    }
}

// Global API instance
window.clearScanAPI = new ClearScanAPI();

// Chart data window objects (to be set by templates)
window.dailyScansData = null;
window.instrumentStatsData = null;
window.monthlyJobsData = null;
window.jobStatusData = null;