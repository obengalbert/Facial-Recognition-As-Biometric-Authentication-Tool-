// Face Recognition Web App - Frontend JavaScript

class FaceRecognitionApp {
    constructor() {
        this.video = document.getElementById('video');
        this.canvas = document.getElementById('canvas');
        this.ctx = this.canvas.getContext('2d');
        this.overlay = document.getElementById('overlay');
        this.overlayCtx = this.overlay.getContext('2d');
        this.usernameInput = document.getElementById('username');
        this.registerBtn = document.getElementById('registerBtn');
        this.loginBtn = document.getElementById('loginBtn');
        this.stopBtn = document.getElementById('stopBtn');
        this.statusDiv = document.getElementById('status');
        this.scanningDiv = document.getElementById('scanning');
        this.cameraPlaceholder = document.getElementById('cameraPlaceholder');
        this.fpsDiv = document.getElementById('fps');
        
        this.stream = null;
        this.isStreaming = false;
        this.currentMode = null; // 'register' or 'login'
        this.animationFrame = null;
        this.faceDetectionInterval = null;
        this.fps = 0;
        this.fpsStartTime = Date.now();
        this.fpsFrameCount = 0;
        this.faceDetectionCount = 0;
        this.loginMatchCount = 0;
        this.isProcessing = false;
        this.currentFaces = []; // Store current face detections
        this.lastMatchResult = null; // Store last match result for visualization
        
        this.init();
    }
    
    init() {
        // Event listeners
        this.registerBtn.addEventListener('click', () => this.startRegister());
        this.loginBtn.addEventListener('click', () => this.startLogin());
        this.stopBtn.addEventListener('click', () => this.stopCamera());
        
        // Prevent form submission on Enter key
        this.usernameInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                e.preventDefault();
            }
        });
        
        // Handle window resize
        window.addEventListener('resize', () => {
            if (this.isStreaming) {
                this.updateOverlaySize();
            }
        });
    }
    
    async startRegister() {
        const username = this.usernameInput.value.trim();
        if (!username) {
            this.updateStatus('Please enter a User ID', 'error');
            return;
        }
        
        // Check if user already exists
        const exists = await this.checkUser(username);
        if (exists) {
            if (!confirm(`User "${username}" already exists. Overwrite?`)) {
                return;
            }
        }
        
        this.currentMode = 'register';
        this.faceDetectionCount = 0;
        this.updateStatus(`Registering face for: ${username}`, 'info');
        await this.startCamera();
    }
    
    async startLogin() {
        const username = this.usernameInput.value.trim();
        if (!username) {
            this.updateStatus('Please enter a User ID', 'error');
            return;
        }
        
        // Check if user exists
        const exists = await this.checkUser(username);
        if (!exists) {
            this.updateStatus(`User "${username}" not found. Please register first.`, 'error');
            return;
        }
        
        this.currentMode = 'login';
        this.loginMatchCount = 0;
        this.updateStatus(`Logging in as: ${username}`, 'info');
        await this.startCamera();
    }
    
    async startCamera() {
        try {
            // Request camera access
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
                
                // Set overlay canvas size to match video display size
                this.video.addEventListener('loadeddata', () => {
                    this.updateOverlaySize();
                });
                this.updateOverlaySize();
                
                this.isStreaming = true;
                this.cameraPlaceholder.style.display = 'none';
                this.fpsDiv.style.display = 'block';
                this.stopBtn.style.display = 'block';
                this.registerBtn.disabled = true;
                this.loginBtn.disabled = true;
                
                // Start processing frames
                this.startFrameProcessing();
                this.startOverlayUpdate();
            });
            
        } catch (error) {
            console.error('Error accessing camera:', error);
            this.updateStatus('Error accessing camera. Please check permissions.', 'error');
        }
    }
    
    stopCamera() {
        this.isStreaming = false;
        this.currentMode = null;
        this.faceDetectionCount = 0;
        this.loginMatchCount = 0;
        
        // Stop video stream
        if (this.stream) {
            this.stream.getTracks().forEach(track => track.stop());
            this.stream = null;
        }
        
        // Cancel animation frame
        if (this.animationFrame) {
            cancelAnimationFrame(this.animationFrame);
            this.animationFrame = null;
        }
        
        // Clear intervals
        if (this.faceDetectionInterval) {
            clearInterval(this.faceDetectionInterval);
            this.faceDetectionInterval = null;
        }
        
        // Reset UI
        this.video.srcObject = null;
        this.cameraPlaceholder.style.display = 'block';
        this.fpsDiv.style.display = 'none';
        this.stopBtn.style.display = 'none';
        this.registerBtn.disabled = false;
        this.loginBtn.disabled = false;
        this.scanningDiv.style.display = 'none';
        this.updateStatus('Ready', '');
        
        // Clear canvases
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
        this.clearOverlay();
        this.currentFaces = [];
        this.lastMatchResult = null;
    }
    
    updateOverlaySize() {
        if (!this.video.videoWidth || !this.video.videoHeight) return;
        
        // Match overlay size to video's actual dimensions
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
        // Clear overlay
        this.clearOverlay();
        
        if (!this.video.videoWidth || !this.video.videoHeight || this.currentFaces.length === 0) {
            return;
        }
        
        // Draw face boxes directly using video dimensions (no scaling needed)
        this.currentFaces.forEach(face => {
            const left = face.left;
            const top = face.top;
            const width = face.right - face.left;
            const height = face.bottom - face.top;
            
            // Determine color based on mode and match result
            let color = '#0f0'; // Green for detection
            if (this.currentMode === 'login' && this.lastMatchResult) {
                if (this.lastMatchResult.confidence >= 90) {
                    color = '#0f0'; // Green for match
                } else {
                    color = '#f00'; // Red for no match
                }
            }
            
            // Draw rectangle
            this.overlayCtx.strokeStyle = color;
            this.overlayCtx.lineWidth = 3;
            this.overlayCtx.strokeRect(left, top, width, height);
            
            // Draw label
            if (this.lastMatchResult && this.currentMode === 'login') {
                const label = this.lastMatchResult.confidence >= 90 
                    ? `Match! ${this.lastMatchResult.confidence.toFixed(1)}%`
                    : `No Match ${this.lastMatchResult.confidence.toFixed(1)}%`;
                
                this.overlayCtx.fillStyle = 'rgba(0, 0, 0, 0.7)';
                this.overlayCtx.fillRect(left, top - 25, Math.max(width, 150), 25);
                this.overlayCtx.fillStyle = color;
                this.overlayCtx.font = 'bold 14px Arial';
                this.overlayCtx.fillText(label, left + 5, top - 8);
            } else if (this.currentMode === 'register') {
                this.overlayCtx.fillStyle = 'rgba(0, 0, 0, 0.7)';
                this.overlayCtx.fillRect(left, top - 25, Math.max(width, 120), 25);
                this.overlayCtx.fillStyle = '#0f0';
                this.overlayCtx.font = 'bold 14px Arial';
                this.overlayCtx.fillText('Face Detected', left + 5, top - 8);
            }
        });
    }
    
    clearOverlay() {
        if (this.overlay.width && this.overlay.height) {
            this.overlayCtx.clearRect(0, 0, this.overlay.width, this.overlay.height);
        }
    }
    
    startFrameProcessing() {
        if (!this.isStreaming) return;
        
        // Process frames for face detection (every 200ms to reduce load)
        this.faceDetectionInterval = setInterval(() => {
            if (!this.isProcessing && this.isStreaming) {
                this.processFrame();
            }
        }, 200);
        
        // Update FPS counter
        this.updateFPS();
    }
    
    updateFPS() {
        if (!this.isStreaming) return;
        
        this.fpsFrameCount++;
        const now = Date.now();
        const elapsed = now - this.fpsStartTime;
        
        if (elapsed >= 1000) {
            this.fps = Math.round((this.fpsFrameCount * 1000) / elapsed);
            this.fpsDiv.textContent = `FPS: ${this.fps}`;
            this.fpsFrameCount = 0;
            this.fpsStartTime = now;
        }
        
        requestAnimationFrame(() => this.updateFPS());
    }
    
    async processFrame() {
        if (!this.isStreaming || this.isProcessing) return;
        
        this.isProcessing = true;
        
        try {
            // Draw video frame to canvas
            this.ctx.save();
            this.ctx.scale(-1, 1); // Mirror the canvas
            this.ctx.drawImage(this.video, -this.canvas.width, 0, this.canvas.width, this.canvas.height);
            this.ctx.restore();
            
            // Convert canvas to base64
            const imageData = this.canvas.toDataURL('image/jpeg', 0.8);
            
            if (this.currentMode === 'register') {
                await this.processRegister(imageData);
            } else if (this.currentMode === 'login') {
                await this.processLogin(imageData);
            }
            
            // Also detect faces for visualization
            await this.detectFaces(imageData);
            
        } catch (error) {
            console.error('Error processing frame:', error);
        } finally {
            this.isProcessing = false;
        }
    }
    
    async detectFaces(imageData) {
        try {
            const response = await fetch('/api/detect', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ image: imageData })
            });
            
            const data = await response.json();
            
            if (data.success && data.faces.length > 0) {
                // Store faces for overlay rendering
                this.currentFaces = data.faces;
            } else {
                this.currentFaces = [];
            }
            
        } catch (error) {
            console.error('Error detecting faces:', error);
            this.currentFaces = [];
        }
    }
    
    async processRegister(imageData) {
        try {
            // Wait for stable face detection (3 consecutive detections)
            const response = await fetch('/api/detect', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ image: imageData })
            });
            
            const data = await response.json();
            
            if (data.success && data.faces.length > 0) {
                this.faceDetectionCount++;
                this.lastMatchResult = null; // Clear login result
                this.updateStatus(
                    `Face detected. Capturing in ${Math.max(1, 4 - Math.floor(this.faceDetectionCount / 3))}...`,
                    'info'
                );
                this.scanningDiv.style.display = 'flex';
                
                // After 12 detections (about 2.4 seconds), capture
                if (this.faceDetectionCount >= 12) {
                    await this.captureForRegister(imageData);
                }
            } else {
                this.faceDetectionCount = 0;
                this.lastMatchResult = null;
                this.updateStatus('No face detected. Please position your face in front of camera.', 'warning');
                this.scanningDiv.style.display = 'none';
            }
            
        } catch (error) {
            console.error('Error in processRegister:', error);
            this.updateStatus('Error processing registration', 'error');
        }
    }
    
    async captureForRegister(imageData) {
        const username = this.usernameInput.value.trim();
        
        try {
            this.scanningDiv.style.display = 'flex';
            this.updateStatus('Capturing face...', 'info');
            
            const response = await fetch('/api/register', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    username: username,
                    image: imageData
                })
            });
            
            const data = await response.json();
            
            if (data.success) {
                this.updateStatus(data.message, 'success');
                this.scanningDiv.style.display = 'none';
                alert(`Success: ${data.message}`);
                this.stopCamera();
            } else {
                this.updateStatus(data.message, 'error');
                this.scanningDiv.style.display = 'none';
                this.faceDetectionCount = 0; // Reset for retry
            }
            
        } catch (error) {
            console.error('Error registering face:', error);
            this.updateStatus('Error registering face', 'error');
            this.scanningDiv.style.display = 'none';
            this.faceDetectionCount = 0;
        }
    }
    
    async processLogin(imageData) {
        const username = this.usernameInput.value.trim();
        
        try {
            const response = await fetch('/api/login', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    username: username,
                    image: imageData
                })
            });
            
            const data = await response.json();
            
            // Store match result for visualization
            this.lastMatchResult = data;
            
            if (data.success && data.confidence >= 90) {
                this.loginMatchCount++;
                this.updateStatus(
                    `Match! Confidence: ${data.confidence.toFixed(1)}%`,
                    'success'
                );
                this.scanningDiv.style.display = 'flex';
                
                // After 5 consecutive matches, complete login
                if (this.loginMatchCount >= 5) {
                    this.completeLogin(data);
                }
            } else {
                this.loginMatchCount = 0;
                if (response.status === 401) {
                    this.updateStatus(
                        `No match (Confidence: ${data.confidence?.toFixed(1) || 0}%)`,
                        'error'
                    );
                } else {
                    this.updateStatus(data.message || 'Processing...', 'warning');
                }
                this.scanningDiv.style.display = 'none';
            }
            
        } catch (error) {
            console.error('Error in processLogin:', error);
            this.updateStatus('Error processing login', 'error');
            this.loginMatchCount = 0;
        }
    }
    
    completeLogin(data) {
        this.scanningDiv.style.display = 'none';
        this.updateStatus(
            `Login Successful! Welcome, ${this.usernameInput.value.trim()}. Confidence: ${data.confidence.toFixed(1)}%`,
            'success'
        );
        alert(`Login Successful!\nWelcome, ${this.usernameInput.value.trim()}!\nConfidence: ${data.confidence.toFixed(1)}%`);
        this.stopCamera();
    }
    
    async checkUser(username) {
        try {
            const response = await fetch('/api/check-user', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ username: username })
            });
            
            const data = await response.json();
            return data.exists;
            
        } catch (error) {
            console.error('Error checking user:', error);
            return false;
        }
    }
    
    updateStatus(message, type = '') {
        this.statusDiv.textContent = message;
        this.statusDiv.className = 'status';
        if (type) {
            this.statusDiv.classList.add(type);
        }
    }
}

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    new FaceRecognitionApp();
});

