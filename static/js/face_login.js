
// Optimized Face Login with Real-time Quality Feedback
// Uses BlazeFace + ArcFace backend

class OptimizedFaceLoginApp {
    constructor() {
        this.video = document.getElementById('video');
        this.canvas = document.getElementById('canvas');
        this.ctx = this.canvas.getContext('2d');
        this.overlay = document.getElementById('overlay');
        this.overlayCtx = this.overlay.getContext('2d');
        this.userIdInput = document.getElementById('user_id');
        this.startBtn = document.getElementById('startFaceLoginBtn');
        this.stopBtn = document.getElementById('stopBtn');
        this.statusMessage = document.getElementById('statusMessage');
        this.scanningDiv = document.getElementById('scanning');
        this.cameraPlaceholder = document.getElementById('cameraPlaceholder');
        this.fpsDiv = document.getElementById('fps');
        this.roleButtons = document.querySelectorAll('.role-btn');
        this.selectedRoleInput = document.getElementById('selectedRole');

        // Ensure user_id input is enabled
        this.ensureUserIdEnabled();

        // Add confidence meter dynamically
        this.createConfidenceMeter();

        this.stream = null;
        this.isStreaming = false;
        this.isProcessing = false;
        this.faceDetectionInterval = null;
        this.currentFaces = [];
        this.loginMatchCount = 0;
        this.consecutiveMatches = 0;
        this.fps = 0;
        this.fpsStartTime = Date.now();
        this.fpsFrameCount = 0;
        this.lastConfidence = 0;

        // Optimized settings
        this.PROCESS_INTERVAL = 100; // Process every 100ms (10 FPS for detection)
        this.MATCH_THRESHOLD = 80; // 80% confidence required
        this.REQUIRED_MATCHES = 3; // 3 consecutive matches for login

        this.init();
    }

    ensureUserIdEnabled() {
        if (this.userIdInput) {
            // Remove any disabled attributes
            this.userIdInput.removeAttribute('disabled');
            this.userIdInput.removeAttribute('readonly');
            
            // Force enable styling
            this.userIdInput.style.backgroundColor = 'white';
            this.userIdInput.style.color = '#333';
            this.userIdInput.style.pointerEvents = 'auto';
            this.userIdInput.style.opacity = '1';
            this.userIdInput.style.cursor = 'text';
            this.userIdInput.style.border = '2px solid #e0e0e0';
            
            console.log('User ID input enabled successfully');
        }
    }

    createConfidenceMeter() {
        const meter = document.createElement('div');
        meter.className = 'confidence-meter';
        meter.id = 'confidenceMeter';
        meter.innerHTML = `
            <div style="color: white; font-weight: 600; font-size: 14px; margin-bottom: 5px;">
                <span id="confidenceText">Confidence: 0%</span>
            </div>
            <div class="confidence-bar">
                <div class="confidence-fill" id="confidenceFill" style="width: 0%;"></div>
            </div>
        `;
        document.querySelector('.camera-panel').appendChild(meter);
        this.confidenceMeter = meter;
        this.confidenceText = document.getElementById('confidenceText');
        this.confidenceFill = document.getElementById('confidenceFill');
    }

    init() {
        // Role selection
        this.roleButtons.forEach(btn => {
            btn.addEventListener('click', () => {
                this.roleButtons.forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                this.selectedRoleInput.value = btn.dataset.role;
            });
        });

        // Event listeners
        this.startBtn.addEventListener('click', () => this.startFaceLogin());
        this.stopBtn.addEventListener('click', () => this.stopCamera());

        // Get role from URL
        const urlParams = new URLSearchParams(window.location.search);
        const role = urlParams.get('role');
        if (role) {
            this.selectedRoleInput.value = role;
            this.roleButtons.forEach(btn => {
                if (btn.dataset.role === role) {
                    btn.classList.add('active');
                } else {
                    btn.classList.remove('active');
                }
            });
        }

        // Double-check user_id is enabled
        setTimeout(() => this.ensureUserIdEnabled(), 100);
    }

    async startFaceLogin() {
        const userId = this.userIdInput.value.trim();
        if (!userId) {
            this.showStatus('Please enter a User ID', 'error');
            this.userIdInput.focus();
            return;
        }

        this.loginMatchCount = 0;
        this.consecutiveMatches = 0;
        this.showStatus(`Initializing face recognition for user: ${userId}`, 'info');
        await this.startCamera();
    }

    async startCamera() {
        try {
            this.stream = await navigator.mediaDevices.getUserMedia({
                video: {
                    width: { ideal: 640 },
                    height: { ideal: 480 },
                    facingMode: 'user',
                    frameRate: { ideal: 30 }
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
                this.fpsDiv.style.display = 'block';
                this.stopBtn.style.display = 'block';
                this.startBtn.style.display = 'none';
                this.confidenceMeter.classList.add('active');

                this.showStatus('Position your face in the frame', 'info');
                this.startFrameProcessing();
                this.startOverlayUpdate();
            });

        } catch (error) {
            console.error('Error accessing camera:', error);
            this.showStatus('Camera access denied. Please check permissions.', 'error');
        }
    }

    stopCamera() {
        this.isStreaming = false;
        this.loginMatchCount = 0;
        this.consecutiveMatches = 0;

        if (this.stream) {
            this.stream.getTracks().forEach(track => track.stop());
            this.stream = null;
        }

        if (this.faceDetectionInterval) {
            clearInterval(this.faceDetectionInterval);
            this.faceDetectionInterval = null;
        }

        this.video.srcObject = null;
        this.cameraPlaceholder.style.display = 'block';
        this.fpsDiv.style.display = 'none';
        this.stopBtn.style.display = 'none';
        this.startBtn.style.display = 'block';
        this.scanningDiv.style.display = 'none';
        this.confidenceMeter.classList.remove('active');
        this.clearOverlay();
        this.currentFaces = [];
        this.updateConfidence(0);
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

            // Determine color based on confidence
            let color = '#00ff00'; // Green for good
            if (this.lastConfidence >= this.MATCH_THRESHOLD) {
                color = '#00ff00';
            } else if (this.lastConfidence >= 60) {
                color = '#ffaa00'; // Orange for medium
            } else {
                color = '#ff0000'; // Red for low
            }

            // Draw animated box
            this.overlayCtx.strokeStyle = color;
            this.overlayCtx.lineWidth = 4;
            this.overlayCtx.shadowColor = color;
            this.overlayCtx.shadowBlur = 15;
            this.overlayCtx.strokeRect(left, top, width, height);
            this.overlayCtx.shadowBlur = 0;

            // Draw corner accents
            const cornerLength = 20;
            this.overlayCtx.lineWidth = 5;
            
            // Top-left
            this.overlayCtx.beginPath();
            this.overlayCtx.moveTo(left, top + cornerLength);
            this.overlayCtx.lineTo(left, top);
            this.overlayCtx.lineTo(left + cornerLength, top);
            this.overlayCtx.stroke();

            // Top-right
            this.overlayCtx.beginPath();
            this.overlayCtx.moveTo(left + width - cornerLength, top);
            this.overlayCtx.lineTo(left + width, top);
            this.overlayCtx.lineTo(left + width, top + cornerLength);
            this.overlayCtx.stroke();

            // Bottom-left
            this.overlayCtx.beginPath();
            this.overlayCtx.moveTo(left, top + height - cornerLength);
            this.overlayCtx.lineTo(left, top + height);
            this.overlayCtx.lineTo(left + cornerLength, top + height);
            this.overlayCtx.stroke();

            // Bottom-right
            this.overlayCtx.beginPath();
            this.overlayCtx.moveTo(left + width - cornerLength, top + height);
            this.overlayCtx.lineTo(left + width, top + height);
            this.overlayCtx.lineTo(left + width, top + height - cornerLength);
            this.overlayCtx.stroke();

            // Draw label
            const label = this.lastConfidence >= this.MATCH_THRESHOLD 
                ? `✓ MATCH ${this.lastConfidence.toFixed(1)}%`
                : `Scanning... ${this.lastConfidence.toFixed(1)}%`;
            
            this.overlayCtx.fillStyle = 'rgba(0, 0, 0, 0.8)';
            this.overlayCtx.fillRect(left, top - 35, Math.max(width, 180), 30);
            this.overlayCtx.fillStyle = color;
            this.overlayCtx.font = 'bold 16px Arial';
            this.overlayCtx.fillText(label, left + 8, top - 12);
        });
    }

    clearOverlay() {
        if (this.overlay.width && this.overlay.height) {
            this.overlayCtx.clearRect(0, 0, this.overlay.width, this.overlay.height);
        }
    }

    startFrameProcessing() {
        if (!this.isStreaming) return;

        // Process frames at optimized interval
        this.faceDetectionInterval = setInterval(() => {
            if (!this.isProcessing && this.isStreaming) {
                this.processFrame();
            }
        }, this.PROCESS_INTERVAL);

        this.updateFPS();
    }

    updateFPS() {
        if (!this.isStreaming) return;

        this.fpsFrameCount++;
        const now = Date.now();
        const elapsed = now - this.fpsStartTime;

        if (elapsed >= 1000) {
            this.fps = Math.round((this.fpsFrameCount * 1000) / elapsed);
            this.fpsDiv.textContent = `FPS: ${this.fps} | BlazeFace`;
            this.fpsDiv.style.background = 'rgba(0, 255, 0, 0.2)';
            this.fpsFrameCount = 0;
            this.fpsStartTime = now;
        }

        requestAnimationFrame(() => this.updateFPS());
    }

    async processFrame() {
        if (!this.isStreaming || this.isProcessing) return;

        this.isProcessing = true;

        try {
            // Capture frame
            this.ctx.save();
            this.ctx.scale(-1, 1);
            this.ctx.drawImage(this.video, -this.canvas.width, 0, this.canvas.width, this.canvas.height);
            this.ctx.restore();

            const imageData = this.canvas.toDataURL('image/jpeg', 0.85);

            // Detect faces for visualization
            await this.detectFaces(imageData);

            // Process login
            await this.processLogin(imageData);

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
                this.currentFaces = data.faces;
            } else {
                this.currentFaces = [];
                this.updateConfidence(0);
                this.showStatus('No face detected. Please position your face in the frame.', 'warning');
            }
        } catch (error) {
            console.error('Error detecting faces:', error);
            this.currentFaces = [];
        }
    }

    async processLogin(imageData) {
        const userId = this.userIdInput.value.trim();
        const role = this.selectedRoleInput.value;

        try {
            const response = await fetch('/api/check_face_login', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    user_id: userId,
                    image: imageData,
                    role: role
                })
            });

            const data = await response.json();
            const confidence = data.confidence || 0;
            this.lastConfidence = confidence;
            this.updateConfidence(confidence);

            if (data.success && confidence >= this.MATCH_THRESHOLD) {
                this.consecutiveMatches++;
                this.loginMatchCount++;
                
                this.showStatus(
                    `✓ Match! Confidence: ${confidence.toFixed(1)}% (${this.consecutiveMatches}/${this.REQUIRED_MATCHES})`,
                    'success'
                );
                this.scanningDiv.style.display = 'flex';

                // Success after required consecutive matches
                if (this.consecutiveMatches >= this.REQUIRED_MATCHES) {
                    this.completeLogin(data);
                }
            } else {
                // Reset on failed match
                this.consecutiveMatches = 0;
                this.loginMatchCount = 0;
                
                if (response.status === 401) {
                    this.showStatus(
                        `❌ No match (Confidence: ${confidence.toFixed(1)}%). Please try again.`,
                        'error'
                    );
                } else if (this.currentFaces.length > 0) {
                    this.showStatus(
                        `Analyzing... ${confidence.toFixed(1)}%`,
                        'info'
                    );
                }
                this.scanningDiv.style.display = 'none';
            }
        } catch (error) {
            console.error('Error in processLogin:', error);
            this.showStatus('Connection error. Please try again.', 'error');
            this.consecutiveMatches = 0;
        }
    }

    updateConfidence(confidence) {
        if (this.confidenceText && this.confidenceFill) {
            this.confidenceText.textContent = `Confidence: ${confidence.toFixed(1)}%`;
            this.confidenceFill.style.width = `${Math.min(100, confidence)}%`;
            
            // Color coding
            if (confidence >= 80) {
                this.confidenceFill.style.background = 'linear-gradient(90deg, #10b981, #059669)';
            } else if (confidence >= 60) {
                this.confidenceFill.style.background = 'linear-gradient(90deg, #f59e0b, #d97706)';
            } else {
                this.confidenceFill.style.background = 'linear-gradient(90deg, #ef4444, #dc2626)';
            }
        }
    }

    completeLogin(data) {
        this.scanningDiv.style.display = 'none';
        this.showStatus(
            `🎉 Login Successful! Welcome back!`,
            'success'
        );
        
        // Success animation
        const card = document.querySelector('.auth-card');
        card.classList.add('success-animation');
        
        // Play success sound (optional)
        this.playSuccessSound();
        
        // Redirect after short delay
        setTimeout(() => {
            window.location.href = data.redirect || '/';
        }, 1500);
    }

    playSuccessSound() {
        // Create a simple success beep
        try {
            const audioContext = new (window.AudioContext || window.webkitAudioContext)();
            const oscillator = audioContext.createOscillator();
            const gainNode = audioContext.createGain();
            
            oscillator.connect(gainNode);
            gainNode.connect(audioContext.destination);
            
            oscillator.frequency.value = 800;
            oscillator.type = 'sine';
            
            gainNode.gain.setValueAtTime(0.3, audioContext.currentTime);
            gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.5);
            
            oscillator.start(audioContext.currentTime);
            oscillator.stop(audioContext.currentTime + 0.5);
        } catch (e) {
            // Silently fail if audio not supported
        }
    }

    showStatus(message, type) {
        this.statusMessage.textContent = message;
        this.statusMessage.className = `status-message ${type}`;
        this.statusMessage.style.display = 'block';
        
        // Auto-hide success messages
        if (type === 'success') {
            setTimeout(() => {
                if (this.statusMessage.textContent === message) {
                    this.statusMessage.style.display = 'none';
                }
            }, 5000);
        }
    }
}

// Initialize app
document.addEventListener('DOMContentLoaded', () => {
    new OptimizedFaceLoginApp();
});

// Add success animation CSS
const style = document.createElement('style');
style.textContent = `
    .success-animation {
        animation: successPulse 0.6s ease-out;
    }
    
    @keyframes successPulse {
        0%, 100% {
            transform: scale(1);
        }
        50% {
            transform: scale(1.02);
            box-shadow: 0 30px 100px rgba(16, 185, 129, 0.4);
        }
    }
`;
document.head.appendChild(style);




// Force enable all input fields - especially user_id
(function() {
    'use strict';
    
    console.log('Input enabler script loaded');
    
    function enableAllInputs() {
        const inputs = document.querySelectorAll('input[type="text"], input[type="email"], input[type="password"]');
        inputs.forEach(input => {
            if (input.id === 'user_id') {
                // Special handling for user_id
                input.removeAttribute('disabled');
                input.removeAttribute('readonly');
                input.style.backgroundColor = 'white';
                input.style.color = '#333';
                input.style.pointerEvents = 'auto';
                input.style.opacity = '1';
                input.style.cursor = 'text';
                input.style.border = '2px solid #e0e0e0';
                
                // Make sure it's in the DOM and visible
                input.style.display = 'block';
                input.style.visibility = 'visible';
                input.hidden = false;
            }
        });
    }
    
    // Run on load
    document.addEventListener('DOMContentLoaded', enableAllInputs);
    
    // Run repeatedly to catch any dynamic disabling
    setInterval(enableAllInputs, 100);
    
    // Also run on any interaction
    document.addEventListener('click', enableAllInputs);
    document.addEventListener('keydown', enableAllInputs);
    document.addEventListener('focus', enableAllInputs, true);
    
    // Override the disabled property
    const originalSetAttribute = Element.prototype.setAttribute;
    Element.prototype.setAttribute = function(name, value) {
        if (name === 'disabled' && this.id === 'user_id') {
            console.log('Prevented disabling of user_id input');
            return; // Don't set disabled attribute
        }
        if (name === 'readonly' && this.id === 'user_id') {
            console.log('Prevented readonly on user_id input');
            return; // Don't set readonly attribute
        }
        return originalSetAttribute.apply(this, arguments);
    };
    
    console.log('Input protection enabled');
})();
