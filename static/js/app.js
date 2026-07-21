/* Kidvive School Report System - App JavaScript */

// Get CSRF token from cookie or DOM element
function getCsrfToken() {
    const csrfInput = document.querySelector('[name=csrfmiddlewaretoken]');
    if (csrfInput) return csrfInput.value;
    const cookies = document.cookie.split(';');
    for (let cookie of cookies) {
        const [name, value] = cookie.trim().split('=');
        if (name === 'csrftoken') return value;
    }
    return '';
}

// Safe Modal Toggle Helper
function showModalById(modalId) {
    const modalEl = document.getElementById(modalId);
    if (!modalEl) return;
    if (typeof bootstrap !== 'undefined' && bootstrap.Modal) {
        try {
            const modalInstance = bootstrap.Modal.getInstance(modalEl) || new bootstrap.Modal(modalEl);
            modalInstance.show();
            return;
        } catch (e) {
            console.warn('Bootstrap Modal init fallback:', e);
        }
    }
    modalEl.classList.add('show');
    modalEl.style.display = 'block';
    modalEl.removeAttribute('aria-hidden');
    document.body.classList.add('modal-open');

    if (!document.querySelector('.modal-backdrop')) {
        const backdrop = document.createElement('div');
        backdrop.className = 'modal-backdrop fade show';
        document.body.appendChild(backdrop);
    }
}

function hideModalById(modalId) {
    const modalEl = document.getElementById(modalId);
    if (!modalEl) return;
    if (typeof bootstrap !== 'undefined' && bootstrap.Modal) {
        try {
            const modalInstance = bootstrap.Modal.getInstance(modalEl);
            if (modalInstance) modalInstance.hide();
        } catch (e) {}
    }
    modalEl.classList.remove('show');
    modalEl.style.display = 'none';
    modalEl.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('modal-open');
    const backdrop = document.querySelector('.modal-backdrop');
    if (backdrop) backdrop.remove();
}

// Toast Notification Helper
function showToast(message, type = 'info') {
    let container = document.getElementById('toast-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'toast-container';
        container.className = 'toast-container position-fixed bottom-0 end-0 p-3';
        container.style.zIndex = '1090';
        document.body.appendChild(container);
    }

    const toastId = 'toast-' + Date.now();
    const bgClass = type === 'success' ? 'bg-success' : type === 'danger' ? 'bg-danger' : type === 'warning' ? 'bg-warning' : 'bg-primary';
    
    const toastHtml = `
        <div id="${toastId}" class="toast align-items-center text-white ${bgClass} border-0 show" role="alert" aria-live="assertive" aria-atomic="true">
            <div class="d-flex">
                <div class="toast-body fs-6 fw-medium">
                    ${message}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" onclick="this.closest('.toast').remove()" aria-label="Close"></button>
            </div>
        </div>
    `;

    container.insertAdjacentHTML('beforeend', toastHtml);
    const toastEl = document.getElementById(toastId);
    if (typeof bootstrap !== 'undefined' && bootstrap.Toast) {
        try {
            const bsToast = new bootstrap.Toast(toastEl, { delay: 4000 });
            bsToast.show();
        } catch (e) {
            setTimeout(() => { if (toastEl) toastEl.remove(); }, 4000);
        }
    } else {
        setTimeout(() => { if (toastEl) toastEl.remove(); }, 4000);
    }
}

// AJAX Form Submit Helper
async function submitFormAjax(formElement, options = {}) {
    const formData = new FormData(formElement);
    const formAction = typeof formElement.getAttribute === 'function' ? formElement.getAttribute('action') : null;
    const formMethod = typeof formElement.getAttribute === 'function' ? formElement.getAttribute('method') : null;
    const url = options.url || (formAction && formAction !== '' ? formAction : window.location.href);
    const method = options.method || formMethod || 'POST';

    const submitBtns = formElement.querySelectorAll('button[type="submit"], input[type="submit"]');
    submitBtns.forEach(btn => btn.disabled = true);

    try {
        const response = await fetch(url, {
            method: method.toUpperCase(),
            headers: {
                'X-CSRFToken': getCsrfToken(),
                'X-Requested-With': 'XMLHttpRequest'
            },
            body: formData
        });

        const data = await response.json();
        
        if (response.ok && data.success) {
            if (options.onSuccess) {
                options.onSuccess(data);
            } else {
                if (data.message) {
                    showToast(data.message, 'success');
                }
                if (data.redirect_url) {
                    setTimeout(() => { window.location.href = data.redirect_url; }, 500);
                } else if (options.reload !== false) {
                    setTimeout(() => { window.location.reload(); }, 500);
                }
            }
        } else {
            const errorMsg = data.error || data.message || 'An error occurred. Please try again.';
            if (options.onError) {
                options.onError(errorMsg, data);
            } else {
                showToast(errorMsg, 'danger');
            }
            submitBtns.forEach(btn => btn.disabled = false);
        }
    } catch (err) {
        console.error('AJAX Submit Error:', err);
        showToast('Network error or invalid submission. Please try again.', 'danger');
        submitBtns.forEach(btn => btn.disabled = false);
    }
}

// Initialize Performance Chart using Chart.js
function renderPerformanceChart(canvasId, labels, dataPoints, labelName = 'Average Score (%)') {
    const ctx = document.getElementById(canvasId);
    if (!ctx || typeof Chart === 'undefined') return;

    return new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: labelName,
                data: dataPoints,
                borderColor: '#4f46e5',
                backgroundColor: 'rgba(79, 70, 229, 0.12)',
                borderWidth: 3,
                fill: true,
                tension: 0.4,
                pointBackgroundColor: '#4f46e5',
                pointRadius: 5,
                pointHoverRadius: 7
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: true, position: 'top' },
                tooltip: {
                    callbacks: {
                        label: function(context) { return `${context.dataset.label}: ${context.parsed.y}%`; }
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    max: 100,
                    grid: { color: '#e2e8f0' }
                },
                x: {
                    grid: { display: false }
                }
            }
        }
    });
}

// Initialize Admin Engagement Bar Chart
function renderBarChart(canvasId, labels, dataPoints, title = 'Engagement') {
    const ctx = document.getElementById(canvasId);
    if (!ctx || typeof Chart === 'undefined') return;

    return new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: title,
                data: dataPoints,
                backgroundColor: [
                    'rgba(79, 70, 229, 0.8)',
                    'rgba(6, 182, 212, 0.8)',
                    'rgba(16, 185, 129, 0.8)',
                    'rgba(245, 158, 11, 0.8)',
                    'rgba(139, 92, 246, 0.8)'
                ],
                borderRadius: 8
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                y: { beginAtZero: true, grid: { color: '#e2e8f0' } },
                x: { grid: { display: false } }
            }
        }
    });
}
