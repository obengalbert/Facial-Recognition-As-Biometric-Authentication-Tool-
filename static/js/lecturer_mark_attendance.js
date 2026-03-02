class OptimizedFaceDetector {
    constructor() {
        this.detectionInterval = null;
        this.lastDetectionTime = 0;
        this.minDetectionInterval = 300; // ms between detections
        this.confidenceThreshold = 75; // Higher confidence requirement
        this.isDetecting = false;
    }

    startOptimizedDetection(videoElement, callback) {
        // Clear any existing interval
        this.stopDetection();
        
        this.isDetecting = true;

        // Start optimized detection loop
        this.detectionInterval = setInterval(() => {
            const currentTime = Date.now();
            if (currentTime - this.lastDetectionTime >= this.minDetectionInterval) {
                this.detectSingleFace(videoElement, callback);
                this.lastDetectionTime = currentTime;
            }
        }, 100); // Check every 100ms but only process every 300ms
    }

    async detectSingleFace(videoElement, callback) {
        try {
            // Capture frame only if video is ready
            if (videoElement.readyState !== videoElement.HAVE_ENOUGH_DATA) {
                return;
            }

            const canvas = document.createElement('canvas');
            const ctx = canvas.getContext('2d');
            canvas.width = videoElement.videoWidth;
            canvas.height = videoElement.videoHeight;
            ctx.drawImage(videoElement, 0, 0, canvas.width, canvas.height);
            
            const imageData = canvas.toDataURL('image/jpeg', 0.8); // Lower quality for speed

            // Send to server for fast detection
            const response = await fetch('/api/detect', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    image: imageData,
                    fast_mode: true // Signal for optimized processing
                })
            });

            const data = await response.json();
            
            if (data.success && data.faces && data.faces.length > 0) {
                callback(data.faces[0]); // Only use the first face
            }
        } catch (error) {
            console.error('Detection error:', error);
        }
    }

    stopDetection() {
        if (this.detectionInterval) {
            clearInterval(this.detectionInterval);
            this.detectionInterval = null;
        }
        this.isDetecting = false;
    }
}

class LecturerMarkAttendance {
    constructor() {
        this.isCameraActive = false;
        this.stream = null;
        this.video = null;
        this.canvas = null;
        this.overlay = null;
        this.currentStudent = null;
        this.faceRecognitionActive = false;
        this.isProcessing = false;
        this.faceDetector = new OptimizedFaceDetector();
        this.init();
    }

    init() {
        this.video = document.getElementById('video');
        this.canvas = document.getElementById('canvas');
        this.overlay = document.getElementById('overlay');
        
        this.bindEvents();
        this.setupCourseSelection();
        this.loadTodaysAttendance();
    }

    bindEvents() {
        document.getElementById('startCameraBtn').addEventListener('click', () => this.startCamera());
        document.getElementById('stopBtn').addEventListener('click', () => this.stopCamera());
        document.getElementById('identifyBtn').addEventListener('click', () => this.identifyStudent());
        document.getElementById('markAttendanceBtn').addEventListener('click', () => this.markAttendance());
        
        // Course selection change
        document.getElementById('courseSelect').addEventListener('change', (e) => {
            this.updateCourseFromSelection(e.target);
        });
    }

    setupCourseSelection() {
        const courseSelect = document.getElementById('courseSelect');
        courseSelect.addEventListener('change', (e) => {
            this.updateSessionDropdown(e.target);
        });
    }

    updateCourseFromSelection(selectElement) {
        const courseInput = document.getElementById('course');
        if (selectElement.value) {
            courseInput.value = selectElement.value;
            this.updateSessionDropdown(selectElement);
        }
    }

    updateSessionDropdown(selectElement) {
        const sessionSelect = document.getElementById('sessionSelect');
        const selectedOption = selectElement.options[selectElement.selectedIndex];
        const sessions = selectedOption.dataset.sessions ? JSON.parse(selectedOption.dataset.sessions) : {};
        
        sessionSelect.innerHTML = '<option value="">Select session...</option>';
        
        for (const [sessionId, sessionData] of Object.entries(sessions)) {
            if (sessionData.status === 'active') {
                const option = document.createElement('option');
                option.value = sessionId;
                option.textContent = `${sessionId} (Active)`;
                sessionSelect.appendChild(option);
            }
        }
    }

    async startCamera() {
        try {
            this.stream = await navigator.mediaDevices.getUserMedia({ 
                video: { 
                    width: { ideal: 640 },
                    height: { ideal: 480 },
                    frameRate: { ideal: 30 }
                } 
            });
            
            this.video.srcObject = this.stream;
            this.isCameraActive = true;
            
            // Update UI
            document.getElementById('startCameraBtn').style.display = 'none';
            document.getElementById('identifyBtn').style.display = 'inline-block';
            document.getElementById('stopBtn').style.display = 'inline-block';
            document.getElementById('cameraPlaceholder').style.display = 'none';
            
            // Start optimized face detection overlay
            this.startOptimizedFaceDetection();
            
        } catch (error) {
            console.error('Error accessing camera:', error);
            this.showStatus('Error accessing camera. Please check permissions.', 'error');
        }
    }

    stopCamera() {
        if (this.stream) {
            this.stream.getTracks().forEach(track => track.stop());
            this.stream = null;
        }
        
        this.isCameraActive = false;
        this.faceRecognitionActive = false;
        this.faceDetector.stopDetection();
        
        // Update UI
        document.getElementById('startCameraBtn').style.display = 'inline-block';
        document.getElementById('identifyBtn').style.display = 'none';
        document.getElementById('stopBtn').style.display = 'none';
        document.getElementById('cameraPlaceholder').style.display = 'flex';
        
        this.clearOverlay();
    }

    startOptimizedFaceDetection() {
        this.faceRecognitionActive = true;
        this.faceDetector.startOptimizedDetection(this.video, (face) => {
            this.handleDetectedFace(face);
        });
        this.drawDetectionOverlay();
    }

    handleDetectedFace(face) {
        // Draw face box with confidence indicator
        this.drawFaceBox(face);
        
        // Auto-identify when face is well-positioned and confidence is high
        if (this.isFaceWellPositioned(face) && !this.isProcessing) {
            this.attemptAutoIdentification();
        }
    }

    drawFaceBox(face) {
        const ctx = this.overlay.getContext('2d');
        ctx.clearRect(0, 0, this.overlay.width, this.overlay.height);
        
        // Draw detection area
        ctx.strokeStyle = '#667eea';
        ctx.lineWidth = 3;
        ctx.setLineDash([10, 5]);
        ctx.strokeRect(
            this.overlay.width * 0.2,
            this.overlay.height * 0.2,
            this.overlay.width * 0.6,
            this.overlay.height * 0.6
        );

        // Draw face bounding box
        if (face && face.box) {
            const { x, y, width, height } = face.box;
            ctx.strokeStyle = face.confidence >= 75 ? '#48bb78' : '#f56565';
            ctx.lineWidth = 2;
            ctx.setLineDash([]);
            ctx.strokeRect(x, y, width, height);
            
            // Draw confidence indicator
            ctx.fillStyle = face.confidence >= 75 ? '#48bb78' : '#f56565';
            ctx.fillRect(x, y - 20, (width * face.confidence) / 100, 15);
            
            // Confidence text
            ctx.fillStyle = '#fff';
            ctx.font = '12px Inter';
            ctx.fillText(`${face.confidence}%`, x + 5, y - 5);
        }

        // Add guidance text
        ctx.fillStyle = '#667eea';
        ctx.font = '16px Inter';
        ctx.textAlign = 'center';
        ctx.fillText('Position face within this area', this.overlay.width / 2, this.overlay.height * 0.15);

        if (this.faceRecognitionActive) {
            requestAnimationFrame(() => this.drawDetectionOverlay());
        }
    }

    drawDetectionOverlay() {
        const ctx = this.overlay.getContext('2d');
        ctx.clearRect(0, 0, this.overlay.width, this.overlay.height);
        
        // Draw basic detection area (face box will be drawn separately)
        ctx.strokeStyle = '#667eea';
        ctx.lineWidth = 3;
        ctx.setLineDash([10, 5]);
        ctx.strokeRect(
            this.overlay.width * 0.2,
            this.overlay.height * 0.2,
            this.overlay.width * 0.6,
            this.overlay.height * 0.6
        );

        ctx.fillStyle = '#667eea';
        ctx.font = '16px Inter';
        ctx.textAlign = 'center';
        ctx.fillText('Position face within this area', this.overlay.width / 2, this.overlay.height * 0.15);

        if (this.faceRecognitionActive) {
            requestAnimationFrame(() => this.drawDetectionOverlay());
        }
    }

    isFaceWellPositioned(face) {
        if (!face || !face.box) return false;
        
        const { x, y, width, height } = face.box;
        const targetX = this.overlay.width * 0.2;
        const targetY = this.overlay.height * 0.2;
        const targetWidth = this.overlay.width * 0.6;
        const targetHeight = this.overlay.height * 0.6;
        
        // Check if face is within the target area with some tolerance
        const tolerance = 0.1;
        return (
            x >= targetX - (targetWidth * tolerance) &&
            y >= targetY - (targetHeight * tolerance) &&
            x + width <= targetX + targetWidth + (targetWidth * tolerance) &&
            y + height <= targetY + targetHeight + (targetHeight * tolerance) &&
            face.confidence >= this.faceDetector.confidenceThreshold
        );
    }

    async attemptAutoIdentification() {
        if (this.isProcessing || !this.isCameraActive) return;
        
        this.isProcessing = true;
        await this.identifyStudent();
        this.isProcessing = false;
    }

    clearOverlay() {
        const ctx = this.overlay.getContext('2d');
        ctx.clearRect(0, 0, this.overlay.width, this.overlay.height);
    }

    async identifyStudent() {
        if (!this.isCameraActive) return;

        this.showScanning(true);
        
        try {
            // Capture frame
            const canvas = document.getElementById('canvas');
            const ctx = canvas.getContext('2d');
            canvas.width = this.video.videoWidth;
            canvas.height = this.video.videoHeight;
            ctx.drawImage(this.video, 0, 0, canvas.width, canvas.height);
            
            const imageData = canvas.toDataURL('image/jpeg');
            
            // Send to server for identification
            const response = await fetch('/lecturer/api/identify_student', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    image: imageData
                })
            });

            const data = await response.json();
            this.showScanning(false);

            if (data.success) {
                this.currentStudent = {
                    student_id: data.student_id,
                    student_name: data.student_name,
                    confidence: data.confidence
                };
                
                this.showIdentificationResult(data);
            } else {
                this.showStatus(data.message, 'error');
            }
        } catch (error) {
            console.error('Error identifying student:', error);
            this.showScanning(false);
            this.showStatus('Error identifying student', 'error');
        }
    }

    showIdentificationResult(data) {
        const resultDiv = document.getElementById('identificationResult');
        const markSection = document.getElementById('markAttendanceSection');
        const studentDetails = document.getElementById('studentDetails');
        
        resultDiv.style.display = 'block';
        resultDiv.className = 'status-message success';
        resultDiv.innerHTML = `
            <strong>Student Identified!</strong><br>
            ID: ${data.student_id}<br>
            Name: ${data.student_name}<br>
            Confidence: ${data.confidence}%
        `;
        
        studentDetails.innerHTML = `
            <strong>${data.student_name}</strong> (${data.student_id})<br>
            Confidence: ${data.confidence}%
        `;
        
        markSection.style.display = 'block';
    }

    async markAttendance() {
        if (!this.currentStudent) return;

        const course = document.getElementById('course').value;
        const sessionId = document.getElementById('sessionId').value || 
                         document.getElementById('sessionSelect').value;

        if (!course) {
            this.showStatus('Course code is required', 'error');
            return;
        }

        try {
            const response = await fetch('/api/mark_attendance', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    student_id: this.currentStudent.student_id,
                    course: course,
                    session_id: sessionId
                })
            });

            const data = await response.json();

            if (data.success) {
                this.showStatus(`Attendance marked for ${this.currentStudent.student_name}`, 'success');
                this.resetIdentification();
                this.loadTodaysAttendance();
            } else {
                this.showStatus(data.message, 'error');
            }
        } catch (error) {
            console.error('Error marking attendance:', error);
            this.showStatus('Error marking attendance', 'error');
        }
    }

    resetIdentification() {
        this.currentStudent = null;
        document.getElementById('identificationResult').style.display = 'none';
        document.getElementById('markAttendanceSection').style.display = 'none';
    }

    async loadTodaysAttendance() {
        const course = document.getElementById('course').value;
        
        try {
            const response = await fetch(`/lecturer/api/get_todays_attendance?course=${encodeURIComponent(course)}`);
            const data = await response.json();

            if (data.success) {
                this.displayTodaysAttendance(data.students);
            }
        } catch (error) {
            console.error('Error loading attendance:', error);
        }
    }

    displayTodaysAttendance(students) {
        const container = document.getElementById('todayAttendance');
        
        if (students.length === 0) {
            container.innerHTML = '<p>No attendance marked today.</p>';
            return;
        }

        const html = students.map(student => `
            <div class="attendance-record">
                <div class="student-info">
                    <strong>${student.name}</strong>
                    <span>${student.student_id}</span>
                </div>
                <div class="attendance-time">${new Date().toLocaleTimeString()}</div>
            </div>
        `).join('');
        
        container.innerHTML = html;
    }

    showScanning(show) {
        const scanning = document.getElementById('scanning');
        scanning.style.display = show ? 'flex' : 'none';
    }

    showStatus(message, type = 'info') {
        const statusDiv = document.getElementById('sessionStatus');
        statusDiv.textContent = message;
        statusDiv.className = `status-message ${type}`;
        statusDiv.style.display = 'block';
        
        setTimeout(() => {
            statusDiv.style.display = 'none';
        }, 5000);
    }
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    new LecturerMarkAttendance();
});