const API_BASE = 'http://localhost:8000';

class ProductImportApp {
    constructor() {
        this.currentJobId = null;
        this.pollingInterval = null;
        this.currentPage = 1;
        this.init();
    }

    init() {
        this.setupEventListeners();
        this.loadProducts();
        this.loadWebhooks();
    }

    setupEventListeners() {
        // Tab navigation
        document.querySelectorAll('.nav-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                this.switchTab(e.target.dataset.tab);
            });
        });

        // File upload
        const fileInput = document.getElementById('csvFile');
        const uploadArea = document.getElementById('uploadArea');

        fileInput.addEventListener('change', (e) => {
            if (e.target.files.length > 0) {
                this.uploadFile(e.target.files[0]);
            }
        });

        // Drag and drop
        uploadArea.addEventListener('dragover', (e) => {
            e.preventDefault();
            uploadArea.classList.add('dragover');
        });

        uploadArea.addEventListener('dragleave', () => {
            uploadArea.classList.remove('dragover');
        });

        uploadArea.addEventListener('drop', (e) => {
            e.preventDefault();
            uploadArea.classList.remove('dragover');
            if (e.dataTransfer.files.length > 0) {
                this.uploadFile(e.dataTransfer.files[0]);
            }
        });

        // Product management
        document.getElementById('searchInput').addEventListener('input', (e) => {
            this.loadProducts(1, e.target.value);
        });

        document.getElementById('bulkDeleteBtn').addEventListener('click', () => {
            this.bulkDeleteProducts();
        });

        // Webhooks
        document.getElementById('addWebhookBtn').addEventListener('click', () => {
            this.showAddWebhookModal();
        });
    }

    switchTab(tabName) {
        // Update active tab button
        document.querySelectorAll('.nav-btn').forEach(btn => {
            btn.classList.remove('active');
        });
        document.querySelector(`[data-tab="${tabName}"]`).classList.add('active');

        // Show active tab content
        document.querySelectorAll('.tab-content').forEach(content => {
            content.classList.remove('active');
        });
        document.getElementById(tabName).classList.add('active');

        // Refresh data when switching to products or webhooks tab
        if (tabName === 'products') {
            this.loadProducts();
        } else if (tabName === 'webhooks') {
            this.loadWebhooks();
        }
    }

    async uploadFile(file) {
        const formData = new FormData();
        formData.append('file', file);

        const uploadArea = document.getElementById('uploadArea');
        const uploadProgress = document.getElementById('uploadProgress');
        const progressFill = document.getElementById('progressFill');
        const progressText = document.getElementById('progressText');

        uploadArea.querySelector('.upload-placeholder').style.display = 'none';
        uploadProgress.style.display = 'block';
        progressText.textContent = 'Uploading...';

        try {
            const response = await fetch(`${API_BASE}/api/uploads/upload`, {
                method: 'POST',
                body: formData
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || `Upload failed: ${response.statusText}`);
            }

            const result = await response.json();
            this.currentJobId = result.job_id;
            
            uploadProgress.style.display = 'none';
            this.showJobStatus();
            this.startJobPolling();

        } catch (error) {
            progressText.textContent = `Upload failed: ${error.message}`;
            progressFill.style.backgroundColor = '#e74c3c';
            console.error('Upload error:', error);
        }
    }

    showJobStatus() {
        const jobStatus = document.getElementById('jobStatus');
        jobStatus.style.display = 'block';
    }

    startJobPolling() {
        // Clear any existing interval
        if (this.pollingInterval) {
            clearInterval(this.pollingInterval);
        }

        this.pollingInterval = setInterval(async () => {
            await this.updateJobStatus();
        }, 2000);
    }

    async updateJobStatus() {
        if (!this.currentJobId) return;

        try {
            const response = await fetch(`${API_BASE}/api/uploads/${this.currentJobId}/status`);
            if (!response.ok) {
                throw new Error('Failed to fetch job status');
            }

            const status = await response.json();
            this.updateProgressUI(status);

            if (status.status === 'completed' || status.status === 'failed') {
                clearInterval(this.pollingInterval);
                this.loadProducts(); // Refresh product list
            }

        } catch (error) {
            console.error('Failed to fetch job status:', error);
        }
    }

    updateProgressUI(status) {
        const progressFill = document.getElementById('jobProgressFill');
        const jobProgress = document.getElementById('jobProgress');
        const jobStatusText = document.getElementById('jobStatusText');
        const processedRows = document.getElementById('processedRows');
        const totalRows = document.getElementById('totalRows');
        const errorCount = document.getElementById('errorCount');

        jobStatusText.textContent = this.formatStatus(status.status);
        processedRows.textContent = status.processed_rows || 0;
        totalRows.textContent = status.total_rows || 0;
        errorCount.textContent = status.error_count || 0;

        const progress = status.total_rows > 0 ? 
            Math.round((status.processed_rows / status.total_rows) * 100) : 0;
        
        progressFill.style.width = `${progress}%`;
        jobProgress.textContent = `${progress}%`;

        // Update progress bar color based on status
        if (status.status === 'failed') {
            progressFill.style.backgroundColor = '#e74c3c';
        } else if (status.status === 'completed') {
            progressFill.style.backgroundColor = '#27ae60';
        }
    }

    formatStatus(status) {
        const statusMap = {
            'uploading': 'Uploading',
            'queued': 'Queued',
            'parsing': 'Parsing CSV',
            'validating': 'Validating Data',
            'upserting': 'Updating Database',
            'completed': 'Completed',
            'failed': 'Failed'
        };
        return statusMap[status] || status;
    }

    async loadProducts(page = 1, search = '') {
        this.currentPage = page;
        
        try {
            const params = new URLSearchParams({
                skip: ((page - 1) * 20).toString(),
                limit: '20'
            });
            
            if (search) {
                params.append('search', search);
            }

            const response = await fetch(`${API_BASE}/api/products?${params}`);
            if (!response.ok) {
                throw new Error('Failed to load products');
            }

            const result = await response.json();
            this.renderProductsTable(result.products);
            this.renderPagination(page, Math.ceil(result.total / 20));

        } catch (error) {
            console.error('Failed to load products:', error);
            document.getElementById('productsTable').innerHTML = '<p>Error loading products</p>';
        }
    }

    renderProductsTable(products) {
        const table = document.getElementById('productsTable');
        
        if (!products || products.length === 0) {
            table.innerHTML = '<p>No products found</p>';
            return;
        }

        let html = `
            <table>
                <thead>
                    <tr>
                        <th><input type="checkbox" id="selectAll"></th>
                        <th>SKU</th>
                        <th>Name</th>
                        <th>Description</th>
                        <th>Status</th>
                        <th>Actions</th>
                    </tr>
                </thead>
                <tbody>
        `;

        products.forEach(product => {
            html += `
                <tr>
                    <td><input type="checkbox" class="product-checkbox" data-id="${product.id}"></td>
                    <td>${this.escapeHtml(product.sku)}</td>
                    <td>${this.escapeHtml(product.name)}</td>
                    <td>${this.escapeHtml(product.description || '')}</td>
                    <td><span class="status-badge ${product.active ? 'status-active' : 'status-inactive'}">${product.active ? 'Active' : 'Inactive'}</span></td>
                    <td>
                        <button class="btn-secondary" onclick="app.deleteProduct(${product.id})">Delete</button>
                    </td>
                </tr>
            `;
        });

        html += '</tbody></table>';
        table.innerHTML = html;

        // Select all checkbox
        document.getElementById('selectAll').addEventListener('change', (e) => {
            document.querySelectorAll('.product-checkbox').forEach(checkbox => {
                checkbox.checked = e.target.checked;
            });
            this.updateBulkDeleteButton();
        });

        // Individual checkboxes
        document.querySelectorAll('.product-checkbox').forEach(checkbox => {
            checkbox.addEventListener('change', () => this.updateBulkDeleteButton());
        });
    }

    updateBulkDeleteButton() {
        const selectedCount = document.querySelectorAll('.product-checkbox:checked').length;
        const bulkDeleteBtn = document.getElementById('bulkDeleteBtn');
        
        bulkDeleteBtn.disabled = selectedCount === 0;
        bulkDeleteBtn.textContent = `Delete Selected (${selectedCount})`;
    }

    async deleteProduct(productId) {
        if (!confirm('Are you sure you want to delete this product?')) {
            return;
        }

        try {
            const response = await fetch(`${API_BASE}/api/products/${productId}`, {
                method: 'DELETE'
            });

            if (response.ok) {
                this.loadProducts(this.currentPage);
            } else {
                alert('Failed to delete product');
            }
        } catch (error) {
            console.error('Delete failed:', error);
            alert('Delete failed');
        }
    }

    async bulkDeleteProducts() {
        const selectedIds = Array.from(document.querySelectorAll('.product-checkbox:checked'))
            .map(checkbox => parseInt(checkbox.dataset.id));

        if (!selectedIds.length || !confirm(`Delete ${selectedIds.length} products? This action cannot be undone.`)) {
            return;
        }

        try {
            const response = await fetch(`${API_BASE}/api/products/bulk-delete`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(selectedIds)
            });

            if (response.ok) {
                this.loadProducts(this.currentPage);
            } else {
                alert('Failed to delete products');
            }
        } catch (error) {
            console.error('Bulk delete failed:', error);
            alert('Bulk delete failed');
        }
    }

    renderPagination(currentPage, totalPages) {
        const pagination = document.getElementById('pagination');
        
        if (totalPages <= 1) {
            pagination.innerHTML = '';
            return;
        }

        let html = '';
        
        // Previous button
        if (currentPage > 1) {
            html += `<button class="page-btn" onclick="app.loadProducts(${currentPage - 1})">Previous</button>`;
        }

        // Page numbers
        for (let i = 1; i <= totalPages; i++) {
            if (i === currentPage) {
                html += `<button class="page-btn active">${i}</button>`;
            } else {
                html += `<button class="page-btn" onclick="app.loadProducts(${i})">${i}</button>`;
            }
        }

        // Next button
        if (currentPage < totalPages) {
            html += `<button class="page-btn" onclick="app.loadProducts(${currentPage + 1})">Next</button>`;
        }

        pagination.innerHTML = html;
    }

    async loadWebhooks() {
        try {
            const response = await fetch(`${API_BASE}/api/webhooks`);
            if (!response.ok) {
                throw new Error('Failed to load webhooks');
            }

            const result = await response.json();
            this.renderWebhooksList(result.webhooks);

        } catch (error) {
            console.error('Failed to load webhooks:', error);
            document.getElementById('webhooksList').innerHTML = '<p>Error loading webhooks</p>';
        }
    }

    renderWebhooksList(webhooks) {
        const container = document.getElementById('webhooksList');
        
        if (!webhooks || webhooks.length === 0) {
            container.innerHTML = '<p>No webhooks configured</p>';
            return;
        }

        let html = '';
        
        webhooks.forEach(webhook => {
            html += `
                <div class="webhook-card">
                    <div class="webhook-header">
                        <div>
                            <div class="webhook-url">${this.escapeHtml(webhook.url)}</div>
                            <div>Events: ${webhook.events.join(', ')}</div>
                        </div>
                        <span class="status-badge ${webhook.active ? 'status-active' : 'status-inactive'}">
                            ${webhook.active ? 'Active' : 'Inactive'}
                        </span>
                    </div>
                </div>
            `;
        });

        container.innerHTML = html;
    }

    showAddWebhookModal() {
        const url = prompt('Enter webhook URL:');
        if (!url) return;

        const events = prompt('Enter events (comma-separated):', 'import.complete,product.created');
        if (!events) return;

        this.createWebhook({
            url: url,
            events: events.split(',').map(e => e.trim()),
            active: true
        });
    }

    async createWebhook(webhookData) {
        try {
            const response = await fetch(`${API_BASE}/api/webhooks`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(webhookData)
            });

            if (response.ok) {
                this.loadWebhooks();
            } else {
                alert('Failed to create webhook');
            }
        } catch (error) {
            console.error('Create webhook failed:', error);
            alert('Create webhook failed');
        }
    }

    escapeHtml(unsafe) {
        return unsafe
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
    }
}

// Initialize the application
const app = new ProductImportApp();
