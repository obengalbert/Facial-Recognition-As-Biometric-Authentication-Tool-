// Admin Face Capture JavaScript

class AdminFaceCaptureApp {
    constructor() {
        this.video = document.getElementById('video');
        this.canvas = document.getElementById('canvas');
        this.ctx = this.canvas.getContext('2d');
        this.overlay = document.getElementById('overlay');
        this.overlayCtx = this.overlay.getContext('2d');
        this.userIdInput = document.getElementById('user_id');
        this.captureUserIdInput = document.getElementById('capture_user_id');
        this.nameInput = document.getElementById('name');
        this.emailInput = document.getElementById('email');
        this.passwordInput = document.getElementById('password');
        this.roleSelect = document.getElementById('role');
        this.addUserBtn = document.getElementById('addUserBtn');
        this.updateUserBtn = document.getElementById('updateUserBtn');
        this.deleteUserBtn = document.getElementById('deleteUserBtn');
        this.startCameraBtn = document.getElementById('startCameraBtn');
        this.captureFaceBtn = document.getElementById('captureFaceBtn');
        this.stopBtn = document.getElementById('stopBtn');
        this.statusMessage = document.getElementById('statusMessage');
        this.scanningDiv = document.getElementById('scanning');
        this.cameraPlaceholder = document.getElementById('cameraPlaceholder');

        this.stream = null;
        this.isStreaming = false;
        this.isProcessing = false;
        this.faceDetectionCount = 0;
        this.currentFaces = [];

        this.init();
    }

    init() {
        this.addUserBtn.addEventListener('click', () => this.addUser());
        this.updateUserBtn.addEventListener('click', () => this.updateUser());
        this.deleteUserBtn.addEventListener('click', () => this.deleteUser());
        this.startCameraBtn.addEventListener('click', () => this.startCamera());
        this.captureFaceBtn.addEventListener('click', () => this.captureFace());
        this.stopBtn.addEventListener('click', () => this.stopCamera());
    }

    async addUser() {
        const userData = {
            user_id: this.userIdInput.value.trim(),
            name: this.nameInput.value.trim(),
            email: this.emailInput.value.trim(),
            password: this.passwordInput.value,
            role: this.roleSelect.value
        };

        if (!userData.user_id || !userData.email || !userData.password || !userData.role) {
            this.showStatus('Please fill in all required fields', 'error');
            return;
        }

        try {
            const response = await fetch('/admin/api/add_user', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(userData)
            });

            const data = await response.json();

            if (data.success) {
                this.showStatus(data.message, 'success');
                this.clearForm();
            } else {
                this.showStatus(data.message, 'error');
            }
        } catch (error) {
            console.error('Error adding user:', error);
            this.showStatus('An error occurred', 'error');
        }
    }

    async updateUser() {
        const userData = {
            user_id: this.userIdInput.value.trim(),
            name: this.nameInput.value.trim(),
            email: this.emailInput.value.trim(),
            password: this.passwordInput.value,
            role: this.roleSelect.value
        };

        if (!userData.user_id) {
            this.showStatus('User ID is required', 'error');
            return;
        }

        try {
            const response = await fetch('/admin/api/update_user', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(userData)
            });

            const data = await response.json();

            if (data.success) {
                this.showStatus(data.message, 'success');
            } else {
                this.showStatus(data.message, 'error');
            }
        } catch (error) {
            console.error('Error updating user:', error);
            this.showStatus('An error occurred', 'error');
        }
    }

    async deleteUser() {
        const userId = this.userIdInput.value.trim();

        if (!userId) {
            this.showStatus('User ID is required', 'error');
            return;
        }

        if (!confirm(`Are you sure you want to delete user "${userId}"?`)) {
            return;
        }

        try {
            const response = await fetch('/admin/api/delete_user', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ user_id: userId })
            });

            const data = await response.json();

            if (data.success) {
                this.showStatus(data.message, 'success');
                this.clearForm();
            } else {
                this.showStatus(data.message, 'error');
            }
        } catch (error) {
            console.error('Error deleting user:', error);
            this.showStatus('An error occurred', 'error');
        }
    }

    async startCamera() {
        try {
            this.stream = await navigator.mediaDevices.getUserMedia({
                video: {
                    width: { ideal: 640 },
                    height: { ideal: 480 },
                    facingMode: 'user'
                }
            });

            this.video.srcObject = this.stream;
            this.video.play();

            this.video.addEventListener('loadedmetadata', () => {
                this.canvas.width = this.video.videoWidth;
                this.canvas.height = this.video.videoHeight;
                this.updateOverlaySize();

                this.isStreaming = true;
                this.cameraPlaceholder.style.display = 'none';
                this.startCameraBtn.style.display = 'none';
                this.captureFaceBtn.style.display = 'block';
                this.stopBtn.style.display = 'block';

                this.startFrameProcessing();
                this.startOverlayUpdate();
            });

        } catch (error) {
            console.error('Error accessing camera:', error);
            this.showStatus('Error accessing camera. Please check permissions.', 'error');
        }
    }

    stopCamera() {
        this.isStreaming = false;
        this.faceDetectionCount = 0;

        if (this.stream) {
            this.stream.getTracks().forEach(track => track.stop());
            this.stream = null;
        }

        this.video.srcObject = null;
        this.cameraPlaceholder.style.display = 'block';
        this.startCameraBtn.style.display = 'block';
        this.captureFaceBtn.style.display = 'none';
        this.stopBtn.style.display = 'none';
        this.scanningDiv.style.display = 'none';
        this.clearOverlay();
        this.currentFaces = [];
    }

    updateOverlaySize() {
        if (!this.video.videoWidth || !this.video.videoHeight) return;
        this.overlay.width = this.video.videoWidth;
        this.overlay.height = this.video.videoHeight;
    }

    startOverlayUpdate() {
        if (!this.isStreaming) return;

        const update = () => {
            if (this.isStreaming) {
                this.drawOverlay();
                requestAnimationFrame(update);
            }
        };
        update();
    }

    drawOverlay() {
        this.clearOverlay();
        if (!this.video.videoWidth || !this.video.videoHeight || this.currentFaces.length === 0) {
            return;
        }

        this.currentFaces.forEach(face => {
            const left = face.left;
            const top = face.top;
            const width = face.right - face.left;
            const height = face.bottom - face.top;

            this.overlayCtx.strokeStyle = '#0f0';
            this.overlayCtx.lineWidth = 3;
            this.overlayCtx.strokeRect(left, top, width, height);
        });
    }

    clearOverlay() {
        if (this.overlay.width && this.overlay.height) {
            this.overlayCtx.clearRect(0, 0, this.overlay.width, this.overlay.height);
        }
    }

    startFrameProcessing() {
        if (!this.isStreaming) return;

        setInterval(() => {
            if (!this.isProcessing && this.isStreaming) {
                this.detectFaces();
            }
        }, 200);
    }

    async detectFaces() {
        if (!this.isStreaming || this.isProcessing) return;

        this.isProcessing = true;

        try {
            this.ctx.save();
            this.ctx.scale(-1, 1);
            this.ctx.drawImage(this.video, -this.canvas.width, 0, this.canvas.width, this.canvas.height);
            this.ctx.restore();

            const imageData = this.canvas.toDataURL('image/jpeg', 0.8);

            const response = await fetch('/api/detect', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ image: imageData })
            });

            const data = await response.json();
            if (data.success && data.faces.length > 0) {
                this.currentFaces = data.faces;
                this.faceDetectionCount++;
            } else {
                this.currentFaces = [];
                this.faceDetectionCount = 0;
            }
        } catch (error) {
            console.error('Error detecting faces:', error);
        } finally {
            this.isProcessing = false;
        }
    }

    async captureFace() {
        const userId = this.captureUserIdInput.value.trim();

        if (!userId) {
            this.showStatus('Please enter User ID for face registration', 'error');
            return;
        }

        if (!this.isStreaming) {
            this.showStatus('Please start camera first', 'error');
            return;
        }

        if (this.currentFaces.length === 0) {
            this.showStatus('No face detected. Please ensure face is visible.', 'error');
            return;
        }

        try {
            this.scanningDiv.style.display = 'flex';
            this.showStatus('Capturing face...', 'info');

            this.ctx.save();
            this.ctx.scale(-1, 1);
            this.ctx.drawImage(this.video, -this.canvas.width, 0, this.canvas.width, this.canvas.height);
            this.ctx.restore();

            const imageData = this.canvas.toDataURL('image/jpeg', 0.8);

            const response = await fetch('/admin/api/capture_face', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    user_id: userId,
                    image: imageData
                })
            });

            const data = await response.json();

            if (data.success) {
                this.showStatus(data.message, 'success');
            } else {
                this.showStatus(data.message, 'error');
            }
        } catch (error) {
            console.error('Error capturing face:', error);
            this.showStatus('An error occurred', 'error');
        } finally {
            this.scanningDiv.style.display = 'none';
        }
    }

    clearForm() {
        this.userIdInput.value = '';
        this.nameInput.value = '';
        this.emailInput.value = '';
        this.passwordInput.value = '';
        this.roleSelect.value = 'student';
    }

    showStatus(message, type) {
        this.statusMessage.textContent = message;
        this.statusMessage.className = `status-message ${type}`;
        this.statusMessage.style.display = 'block';
    }
}

// Initialize app
document.addEventListener('DOMContentLoaded', () => {
    new AdminFaceCaptureApp();
});

