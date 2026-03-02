class LecturerDashboard {
    constructor() {
        this.activeSessions = new Map();
        this.init();
    }

    init() {
        this.bindEvents();
        this.loadActiveSessions();
        this.setupRealTimeUpdates();
    }

    bindEvents() {
        // Start Session
        document.getElementById('startSessionBtn').addEventListener('click', () => {
            this.startSession();
        });

        // Stop Session
        document.getElementById('stopSessionBtn').addEventListener('click', () => {
            this.stopSession();
        });

        // Refresh sessions
        document.getElementById('refreshSessionsBtn')?.addEventListener('click', () => {
            this.loadActiveSessions();
        });
    }

    async startSession() {
        const course = document.getElementById('course').value.trim();
        const sessionName = document.getElementById('sessionName').value.trim();

        if (!course) {
            this.showNotification('Error', 'Course code is required', 'error');
            return;
        }

        try {
            const response = await fetch('/lecturer/start_session', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    course: course,
                    session_name: sessionName
                })
            });

            const data = await response.json();

            if (data.success) {
                this.showNotification('Success', 'Session started successfully', 'success');
                this.loadActiveSessions();
                
                // Clear form
                document.getElementById('sessionName').value = '';
            } else {
                this.showNotification('Error', data.message, 'error');
            }
        } catch (error) {
            console.error('Error starting session:', error);
            this.showNotification('Error', 'Failed to start session', 'error');
        }
    }

    async stopSession() {
        const course = document.getElementById('course').value.trim();
        const sessionSelect = document.getElementById('sessionSelect');
        const sessionId = sessionSelect?.value;

        if (!sessionId) {
            this.showNotification('Error', 'Please select a session to stop', 'error');
            return;
        }

        try {
            const response = await fetch('/lecturer/api/stop_session', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    course: course,
                    session_id: sessionId
                })
            });

            const data = await response.json();

            if (data.success) {
                this.showNotification('Success', 'Session stopped successfully', 'success');
                this.loadActiveSessions();
            } else {
                this.showNotification('Error', data.message, 'error');
            }
        } catch (error) {
            console.error('Error stopping session:', error);
            this.showNotification('Error', 'Failed to stop session', 'error');
        }
    }

    async loadActiveSessions() {
        try {
            const response = await fetch('/lecturer_dashboard');
            const text = await response.text();
            
            // Parse HTML to extract session data
            const parser = new DOMParser();
            const doc = parser.parseFromString(text, 'text/html');
            const sessionsContainer = doc.getElementById('activeSessions');
            
            if (sessionsContainer) {
                document.getElementById('activeSessions').innerHTML = sessionsContainer.innerHTML;
                this.updateSessionControls();
            }
        } catch (error) {
            console.error('Error loading sessions:', error);
        }
    }

    updateSessionControls() {
        const sessionItems = document.querySelectorAll('.session-detail');
        const sessionSelect = document.getElementById('sessionSelect');
        
        if (sessionSelect) {
            // Clear existing options
            sessionSelect.innerHTML = '<option value="">Select session to stop...</option>';
            
            sessionItems.forEach(item => {
                const course = item.dataset.course;
                const sessionId = item.dataset.sessionId;
                const status = item.dataset.status;
                
                if (status === 'active') {
                    const option = document.createElement('option');
                    option.value = sessionId;
                    option.textContent = `${course} - ${sessionId}`;
                    sessionSelect.appendChild(option);
                }
            });
        }
    }

    setupRealTimeUpdates() {
        // Simulate real-time updates (replace with WebSocket if needed)
        setInterval(() => {
            this.loadActiveSessions();
        }, 30000); // Update every 30 seconds
    }

    showNotification(title, message, type = 'info') {
        // Create toast notification
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        toast.innerHTML = `
            <div class="toast-icon">
                ${type === 'success' ? '✓' : type === 'error' ? '⚠' : 'ℹ'}
            </div>
            <div class="toast-content">
                <div class="toast-title">${title}</div>
                <div class="toast-message">${message}</div>
            </div>
        `;

        const container = document.getElementById('toast-container') || this.createToastContainer();
        container.appendChild(toast);

        // Auto remove after 5 seconds
        setTimeout(() => {
            toast.remove();
        }, 5000);
    }

    createToastContainer() {
        const container = document.createElement('div');
        container.id = 'toast-container';
        container.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            z-index: 1000;
            max-width: 400px;
        `;
        document.body.appendChild(container);
        return container;
    }
}

// Initialize dashboard when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    new LecturerDashboard();
});