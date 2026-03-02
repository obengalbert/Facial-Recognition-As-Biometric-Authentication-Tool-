"""
Facial Recognition Web Application with Authentication System
Flask backend server for face recognition system with user management.
ULTRA-FAST Version with ArcFace + BlazeFace - FIXED VERSION
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_cors import CORS
import cv2
import numpy as np
import base64
import os
import sys
import time
from functools import wraps
from datetime import datetime

# Add utils directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'utils'))

# Initialize Firebase
from utils.firebase_service import FirebaseService
from utils.user_manager import UserManager
from utils.auth import Auth
from utils.attendance import AttendanceManager
from utils.face_utils import FaceRecognition

# Initialize Flask app
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'your-secret-key-change-in-production')
CORS(app)

# Performance optimization settings
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['JSONIFY_PRETTYPRINT_REGULAR'] = False

# Jinja filter for pretty-printing ISO datetime strings
@app.template_filter("pretty_datetime")
def pretty_datetime(value):
    """
    Format ISO datetime strings into a user-friendly form.
    Example: '2025-11-26T23:56:04.550069' -> '26 Nov 2025, 23:56'
    """
    if not value:
        return ""
    try:
        dt = datetime.fromisoformat(value)
        return dt.strftime("%d %b %Y, %H:%M")
    except Exception:
        return str(value)

# Initialize Firebase
print("Initializing Firebase...")
FirebaseService.initialize()

# Initialize face recognition with ULTRA-FAST settings
print("Initializing Ultra-Fast Face Recognition...")
face_recognition = FaceRecognition(det_size=(320, 320))  # Reduced from 640x640 for speed

# Print optimized model status
model_status = face_recognition.get_model_status()
print("Optimized Model Status:", model_status)


def login_required(f):
    """Decorator to require login."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not Auth.is_logged_in():
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    """Decorator to require admin role."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not Auth.is_logged_in():
            return redirect(url_for('login'))
        if not Auth.require_admin():
            return jsonify({'error': 'Admin access required'}), 403
        return f(*args, **kwargs)
    return decorated_function


#def decode_image(image_data):
    #"""
    #ULTRA-FAST base64 image decoding with optimizations.
    #"""
    #try:
        # Remove data URL prefix if present
        #if ',' in image_data:
            #image_data = image_data.split(',')[1]
        
        # Faster base64 decoding

def decode_image(image_data):
    """
    ULTRA-FAST base64 image decoding with optimizations.
    """
    try:
        # Remove data URL prefix if present
        if ',' in image_data:
            image_data = image_data.split(',')[1]
        
        # Decode base64 to bytes
        import base64
        import numpy as np
        import cv2
        
        # Decode base64 string to bytes
        image_bytes = base64.b64decode(image_data)
        
        # Convert bytes to image
        image_array = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
        
        # Auto-resize large images for faster processing
        max_dimension = 800  # Reduced for speed
        height, width = img.shape[:2]
        
        if max(height, width) > max_dimension:
            scale = max_dimension / max(height, width)
            new_width = int(width * scale)
            new_height = int(height * scale)
            img = cv2.resize(img, (new_width, new_height))
        
        return img

    except Exception as e:
        print(f"Fast decode error: {e}")
        return None       
# ==================== AUTHENTICATION ROUTES ====================

@app.route('/')
def index():
    """Redirect to login page."""
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page - traditional and face login options."""
    if request.method == 'POST':
        data = request.get_json()
        user_id = data.get('user_id', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '').strip()
        role = data.get('role', '').strip().lower()
        
        if not user_id or not password:
            return jsonify({
                'success': False,
                'message': 'User ID and password are required'
            }), 400
        
        # Authenticate user
        user = Auth.login(user_id, password)
        if user:
            # Verify role if provided
            if role and user.get('role') != role:
                return jsonify({
                    'success': False,
                    'message': f'Invalid role. Expected {role}, got {user.get("role")}'
                }), 401
            
            # Set session
            Auth.set_session(user)
            
            # Redirect based on role
            role_dashboards = {
                'student': 'student_dashboard',
                'lecturer': 'lecturer_dashboard',
                'staff': 'staff_dashboard',
                'admin': 'admin_dashboard'
            }
            dashboard = role_dashboards.get(user.get('role'), 'login')
            
            return jsonify({
                'success': True,
                'message': 'Login successful',
                'user': user,
                'redirect': url_for(dashboard)
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Invalid credentials'
            }), 401
    
    # GET request - show login page
    return render_template('login.html')


@app.route('/face_login', methods=['GET'])
def face_login_page():
    """Face login page."""
    return render_template('face_login.html')


@app.route('/api/check_face_login', methods=['POST'])
def check_face_login():
    """ULTRA-FAST face encoding and login - FIXED VERSION."""
    start_time = time.time()
    try:
        data = request.get_json()
        user_id = data.get('user_id', '').strip()
        image_data = data.get('image', '')
        role = data.get('role', '').strip().lower()
        
        if not user_id or not image_data:
            return jsonify({
                'success': False,
                'message': 'User ID and image data required'
            }), 400
        
        print(f"FAST Face login attempt for user: {user_id}")
        
        # Fast image decoding
        frame = decode_image(image_data)
        if frame is None:
            return jsonify({
                'success': False,
                'message': 'Failed to decode image'
            }), 400
        
        # Ultra-fast face encoding - FIXED: Now handles 4 return values
        success, encoding, face_location, quality_info = face_recognition.encode_face(frame)
        if not success:
            error_msg = quality_info.get('error', 'No face detected')
            return jsonify({
                'success': False,
                'message': f'Face detection failed: {error_msg}'
            }), 400
        
        # Fast authentication with balanced tolerance
        auth_success, user, confidence = Auth.face_login(user_id, encoding, quality_info, tolerance=0.5)
        
        processing_time = time.time() - start_time
        
        if auth_success and user:
            # Verify role if provided
            if role and user.get('role') != role:
                return jsonify({
                    'success': False,
                    'message': f'Invalid role. Expected {role}, got {user.get("role")}'
                }), 401
            
            # Set session
            Auth.set_session(user)
            
            # Redirect based on role
            role_dashboards = {
                'student': 'student_dashboard',
                'lecturer': 'lecturer_dashboard',
                'staff': 'staff_dashboard',
                'admin': 'admin_dashboard'
            }
            dashboard = role_dashboards.get(user.get('role'), 'login')
            
            print(f"FAST Face login successful for {user_id} - Confidence: {confidence:.1f}% - Time: {processing_time:.3f}s")
            
            return jsonify({
                'success': True,
                'message': 'Fast face login successful!',
                'user': user,
                'confidence': round(confidence, 2),
                'processing_time': round(processing_time, 3),
                'redirect': url_for(dashboard)
            })
        else:
            print(f"FAST Face login failed for {user_id} - Confidence: {confidence:.1f}%")
            return jsonify({
                'success': False,
                'message': 'Face not recognized. Please try again or use password login.',
                'confidence': round(confidence, 2) if 'confidence' in locals() else 0.0,
                'processing_time': round(processing_time, 3)
            }), 401
            
    except Exception as e:
        processing_time = time.time() - start_time
        print(f"Error in check_face_login: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'Server error: {str(e)}',
            'processing_time': round(processing_time, 3)
        }), 500


@app.route('/logout')
def logout():
    """Logout user."""
    Auth.clear_session()
    return redirect(url_for('login'))


# ==================== ADMIN ROUTES ====================

@app.route('/admin/face_capture')
@login_required
@admin_required
def admin_face_capture():
    """Admin face capture page."""
    return render_template('admin_face_capture.html')


@app.route('/admin/api/capture_face', methods=['POST'])
@login_required
@admin_required
def admin_capture_face():
    """ULTRA-FAST face encoding for user - FIXED VERSION."""
    start_time = time.time()
    try:
        data = request.get_json()
        user_id = data.get('user_id', '').strip()
        image_data = data.get('image', '')
        
        if not user_id:
            return jsonify({
                'success': False,
                'message': 'User ID is required'
            }), 400
        
        if not image_data:
            return jsonify({
                'success': False,
                'message': 'Image data is required'
            }), 400
        
        print(f"FAST Face capture attempt for user: {user_id}")
        
        # Check if user exists
        user = UserManager.get_user(user_id)
        if not user:
            return jsonify({
                'success': False,
                'message': f'User "{user_id}" not found'
            }), 404
        
        # Fast image decoding
        frame = decode_image(image_data)
        if frame is None:
            return jsonify({
                'success': False,
                'message': 'Failed to decode image'
            }), 400
        
        # Ultra-fast face encoding - FIXED: Now handles 4 return values
        success, encoding, face_location, quality_info = face_recognition.encode_face(frame)
        if not success:
            error_msg = quality_info.get('error', 'No face detected')
            return jsonify({
                'success': False,
                'message': f'Face detection failed: {error_msg}'
            }), 400
        
        # Save face encoding
        if UserManager.register_face(user_id, encoding):
            processing_time = time.time() - start_time
            print(f"FAST Face encoding saved for {user_id} in {processing_time:.3f}s")
            
            return jsonify({
                'success': True,
                'message': f'Fast face encoding saved successfully for user: {user_id}',
                'processing_time': round(processing_time, 3),
                'encoding_dim': len(encoding)
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Failed to save face encoding to database'
            }), 500
            
    except Exception as e:
        processing_time = time.time() - start_time
        print(f"Error in admin_capture_face: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'Server error: {str(e)}',
            'processing_time': round(processing_time, 3)
        }), 500


@app.route('/admin/api/add_user', methods=['POST'])
@login_required
@admin_required
def admin_add_user():
    """Add new user."""
    try:
        data = request.get_json()
        user_id = data.get('user_id', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '').strip()
        role = data.get('role', '').strip().lower()
        name = data.get('name', '').strip()
        
        if not user_id or not email or not password or not role:
            return jsonify({
                'success': False,
                'message': 'User ID, email, password, and role are required'
            }), 400
        
        if role not in UserManager.ROLES:
            return jsonify({
                'success': False,
                'message': f'Invalid role. Must be one of: {", ".join(UserManager.ROLES)}'
            }), 400
        
        # Create user
        user = UserManager.create_user(user_id, email, password, role, name)
        if user:
            # Remove sensitive data
            user.pop('password_hash', None)
            user.pop('face_encoding', None)
            return jsonify({
                'success': True,
                'message': f'User "{user_id}" created successfully',
                'user': user
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Failed to create user. User may already exist.'
            }), 400
            
    except Exception as e:
        print(f"Error in admin_add_user: {e}")
        return jsonify({
            'success': False,
            'message': f'Server error: {str(e)}'
        }), 500


@app.route('/admin/api/update_user', methods=['POST'])
@login_required
@admin_required
def admin_update_user():
    """Update existing user."""
    try:
        data = request.get_json()
        user_id = data.get('user_id', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '').strip()
        role = data.get('role', '').strip().lower()
        name = data.get('name', '').strip()
        
        if not user_id:
            return jsonify({
                'success': False,
                'message': 'User ID is required'
            }), 400
        
        # Check if user exists
        user = UserManager.get_user(user_id)
        if not user:
            return jsonify({
                'success': False,
                'message': f'User "{user_id}" not found'
            }), 404
        
        # Update user
        update_data = {}
        if email:
            update_data['email'] = email
        if password:
            update_data['password'] = password
        if role:
            if role not in UserManager.ROLES:
                return jsonify({
                    'success': False,
                    'message': f'Invalid role. Must be one of: {", ".join(UserManager.ROLES)}'
                }), 400
            update_data['role'] = role
        if name:
            update_data['name'] = name
        
        if UserManager.update_user(user_id, **update_data):
            return jsonify({
                'success': True,
                'message': f'User "{user_id}" updated successfully'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Failed to update user'
            }), 500
            
    except Exception as e:
        print(f"Error in admin_update_user: {e}")
        return jsonify({
            'success': False,
            'message': f'Server error: {str(e)}'
        }), 500


@app.route('/admin/api/delete_user', methods=['POST'])
@login_required
@admin_required
def admin_delete_user():
    """Delete user."""
    try:
        data = request.get_json()
        user_id = data.get('user_id', '').strip()
        
        if not user_id:
            return jsonify({
                'success': False,
                'message': 'User ID is required'
            }), 400
        
        # Check if user exists
        user = UserManager.get_user(user_id)
        if not user:
            return jsonify({
                'success': False,
                'message': f'User "{user_id}" not found'
            }), 404
        
        # Delete user
        if UserManager.delete_user(user_id):
            return jsonify({
                'success': True,
                'message': f'User "{user_id}" deleted successfully'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Failed to delete user'
            }), 500
            
    except Exception as e:
        print(f"Error in admin_delete_user: {e}")
        return jsonify({
            'success': False,
            'message': f'Server error: {str(e)}'
        }), 500


@app.route('/admin/api/get_users', methods=['GET'])
@login_required
@admin_required
def admin_get_users():
    """Get all users."""
    try:
        role = request.args.get('role', '').strip().lower()
        users = UserManager.get_all_users(role=role if role else None)
        
        # Remove sensitive data
        for user_id, user_data in users.items():
            if isinstance(user_data, dict):
                user_data.pop('password_hash', None)
                user_data.pop('face_encoding', None)
        
        return jsonify({
            'success': True,
            'users': users,
            'count': len(users)
        })
    except Exception as e:
        print(f"Error in admin_get_users: {e}")
        return jsonify({
            'success': False,
            'message': f'Server error: {str(e)}'
        }), 500


# ==================== DASHBOARD ROUTES ====================

@app.route('/student_dashboard')
@login_required
def student_dashboard():
    """Student dashboard."""
    user = Auth.get_current_user()
    if user.get('role') != 'student':
        return redirect(url_for('login'))
    
    # Get student attendance
    attendance = AttendanceManager.get_student_attendance(user.get('user_id'))
    
    # Convert attendance dict to a more template-friendly format
    attendance_list = []
    if attendance:
        for date, courses in attendance.items():
            for course, students in courses.items():
                if isinstance(students, dict):
                    for student_id, sessions in students.items():
                        if isinstance(sessions, dict):
                            for session_id, session_data in sessions.items():
                                if isinstance(session_data, dict):
                                    attendance_list.append({
                                        'date': date,
                                        'course': course,
                                        'session_id': session_id,
                                        'time': session_data.get('time', 'N/A'),
                                        'timestamp': session_data.get('timestamp', 'N/A')
                                    })
    
    return render_template('student_dashboard.html', user=user, attendance=attendance_list)


@app.route('/lecturer_dashboard')
@login_required
def lecturer_dashboard():
    """Lecturer dashboard."""
    user = Auth.get_current_user()
    if user.get('role') != 'lecturer':
        return redirect(url_for('login'))
    
    # Get active sessions
    active_sessions = AttendanceManager.get_active_sessions(lecturer_id=user.get('user_id'))
    
    return render_template('lecturer_dashboard.html', user=user, active_sessions=active_sessions)


@app.route('/staff_dashboard')
@login_required
def staff_dashboard():
    """Staff dashboard."""
    user = Auth.get_current_user()
    if user.get('role') != 'staff':
        return redirect(url_for('login'))
    
    return render_template('staff_dashboard.html', user=user)


@app.route('/admin_dashboard')
@login_required
@admin_required
def admin_dashboard():
    """Admin dashboard."""
    user = Auth.get_current_user()
    users = UserManager.get_all_users()
    
    # Remove sensitive data
    for user_id, user_data in users.items():
        if isinstance(user_data, dict):
            user_data.pop('password_hash', None)
            user_data.pop('face_encoding', None)
    
    # Get model status for admin dashboard
    model_status = face_recognition.get_model_status()
    
    return render_template('admin_dashboard.html', user=user, users=users, model_status=model_status)


# ==================== ATTENDANCE ROUTES ====================

@app.route('/api/mark_attendance', methods=['POST'])
@login_required
def mark_attendance():
    """Mark attendance for a student (lecturer only)."""
    try:
        user = Auth.get_current_user()
        data = request.get_json()
        student_id = data.get('student_id')
        course = data.get('course', 'default')
        session_id = data.get('session_id')
        
        # Only lecturers can mark attendance
        if user.get('role') != 'lecturer':
            return jsonify({
                'success': False,
                'message': 'Only lecturers can mark attendance'
            }), 403
        
        if not student_id:
            return jsonify({
                'success': False,
                'message': 'Student ID is required'
            }), 400
        
        # Verify student exists
        student = UserManager.get_user(student_id)
        if not student:
            return jsonify({
                'success': False,
                'message': f'Student "{student_id}" not found'
            }), 404
        
        if student.get('role') != 'student':
            return jsonify({
                'success': False,
                'message': f'User "{student_id}" is not a student'
            }), 400
        
        attendance = AttendanceManager.mark_attendance(
            student_id=student_id,
            course=course,
            session_id=session_id
        )
        
        if attendance:
            return jsonify({
                'success': True,
                'message': f'Attendance marked successfully for {student_id}',
                'attendance': attendance,
                'student_name': student.get('name', student_id)
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Failed to mark attendance'
            }), 500
            
    except Exception as e:
        print(f"Error in mark_attendance: {e}")
        return jsonify({
            'success': False,
            'message': f'Server error: {str(e)}'
        }), 500


@app.route('/lecturer/mark_attendance')
@login_required
def lecturer_mark_attendance():
    """Mark attendance page for lecturers."""
    user = Auth.get_current_user()
    if user.get('role') != 'lecturer':
        return redirect(url_for('login'))
    
    # Get active sessions
    active_sessions = AttendanceManager.get_active_sessions(lecturer_id=user.get('user_id'))
    
    return render_template('lecturer_mark_attendance.html', user=user, active_sessions=active_sessions)


@app.route('/lecturer/view_attendance')
@login_required
def lecturer_view_attendance():
    """View attendance records for lecturers."""
    user = Auth.get_current_user()
    if user.get('role') != 'lecturer':
        return redirect(url_for('login'))
    
    # Get date filter if provided
    date = request.args.get('date')
    course = request.args.get('course', 'default')
    
    # Get attendance records
    attendance = AttendanceManager.get_course_attendance(course=course, date=date)
    
    # Get today's attendance list for the mark attendance page
    from datetime import datetime
    today = datetime.now().strftime('%Y-%m-%d')
    todays_students = AttendanceManager.get_todays_attendance_list(course=course) if not date or date == today else []
    
    return render_template('lecturer_view_attendance.html', user=user, attendance=attendance, date=date, course=course, todays_students=todays_students)


@app.route('/lecturer/api/get_todays_attendance')
@login_required
def get_todays_attendance():
    """Get today's attendance list for a course."""
    try:
        user = Auth.get_current_user()
        if user.get('role') != 'lecturer':
            return jsonify({
                'success': False,
                'message': 'Only lecturers can view attendance'
            }), 403
        
        course = request.args.get('course', 'default')
        todays_students = AttendanceManager.get_todays_attendance_list(course=course)
        
        # Get student details
        students_data = []
        for student_id in todays_students:
            student = UserManager.get_user(student_id)
            if student:
                students_data.append({
                    'student_id': student_id,
                    'name': student.get('name', student_id)
                })
        
        return jsonify({
            'success': True,
            'students': students_data,
            'count': len(students_data)
        })
    except Exception as e:
        print(f"Error in get_todays_attendance: {e}")
        return jsonify({
            'success': False,
            'message': f'Server error: {str(e)}'
        }), 500


@app.route('/lecturer/start_session', methods=['POST'])
@login_required
def start_session():
    """Start class session."""
    try:
        user = Auth.get_current_user()
        if user.get('role') != 'lecturer':
            return jsonify({
                'success': False,
                'message': 'Only lecturers can start sessions'
            }), 403
        
        data = request.get_json()
        course = data.get('course', 'default')
        session_name = data.get('session_name')
        
        if not course or course.strip() == '':
            return jsonify({
                'success': False,
                'message': 'Course code is required'
            }), 400
        
        session_id = AttendanceManager.create_session(
            lecturer_id=user.get('user_id'),
            course=course,
            session_name=session_name
        )
        
        if session_id:
            return jsonify({
                'success': True,
                'message': 'Session started successfully',
                'session_id': session_id,
                'course': course
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Failed to start session'
            }), 500
            
    except Exception as e:
        print(f"Error in start_session: {e}")
        return jsonify({
            'success': False,
            'message': f'Server error: {str(e)}'
        }), 500


@app.route('/lecturer/stop_session', methods=['POST'])
@login_required
def stop_session():
    """Stop class session."""
    try:
        user = Auth.get_current_user()
        if user.get('role') != 'lecturer':
            return jsonify({
                'success': False,
                'message': 'Only lecturers can stop sessions'
            }), 403
        
        data = request.get_json()
        course = data.get('course', 'default')
        session_id = data.get('session_id')
        
        if not session_id:
            return jsonify({
                'success': False,
                'message': 'Session ID is required'
            }), 400
        
        if not course or course.strip() == '':
            return jsonify({
                'success': False,
                'message': 'Course code is required'
            }), 400
        
        if AttendanceManager.stop_session(
            lecturer_id=user.get('user_id'),
            course=course,
            session_id=session_id
        ):
            return jsonify({
                'success': True,
                'message': 'Session stopped successfully'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Failed to stop session'
            }), 500
            
    except Exception as e:
        print(f"Error in stop_session: {e}")
        return jsonify({
            'success': False,
            'message': f'Server error: {str(e)}'
        }), 500


@app.route('/lecturer/api/stop_session', methods=['POST'])
@login_required
def lecturer_api_stop_session():
    """Stop class session via AJAX API."""
    try:
        user = Auth.get_current_user()
        if user.get('role') != 'lecturer':
            return jsonify({
                'success': False,
                'message': 'Only lecturers can stop sessions'
            }), 403

        data = request.get_json() or {}
        course = data.get('course', 'default')
        session_id = data.get('session_id')

        if not session_id:
            return jsonify({
                'success': False,
                'message': 'Session ID is required'
            }), 400

        if not course or course.strip() == '':
            return jsonify({
                'success': False,
                'message': 'Course code is required'
            }), 400

        if AttendanceManager.stop_session(
            lecturer_id=user.get('user_id'),
            course=course,
            session_id=session_id
        ):
            return jsonify({
                'success': True,
                'message': 'Session stopped successfully'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Failed to stop session'
            }), 500

    except Exception as e:
        print(f"Error in lecturer_api_stop_session: {e}")
        return jsonify({
            'success': False,
            'message': f'Server error: {str(e)}'
        }), 500


@app.route('/lecturer/api/identify_student', methods=['POST'])
@login_required
def identify_student():
    """ULTRA-FAST student identification by face recognition - FIXED VERSION."""
    start_time = time.time()
    try:
        user = Auth.get_current_user()
        if user.get('role') != 'lecturer':
            return jsonify({
                'success': False,
                'message': 'Only lecturers can identify students'
            }), 403
        
        data = request.get_json()
        image_data = data.get('image', '')
        
        if not image_data:
            return jsonify({
                'success': False,
                'message': 'Image data is required'
            }), 400
        
        print("👨‍🎓 FAST Identifying student from face...")
        
        # Fast image decoding
        frame = decode_image(image_data)
        if frame is None:
            return jsonify({
                'success': False,
                'message': 'Failed to decode image'
            }), 400
        
        # Ultra-fast face encoding - FIXED: Now handles 4 return values
        success, encoding, face_location, quality_info = face_recognition.encode_face(frame)
        if not success:
            error_msg = quality_info.get('error', 'No face detected')
            return jsonify({
                'success': False,
                'message': f'Face detection failed: {error_msg}'
            }), 400
        
        # Get all students
        students = UserManager.get_all_users(role='student')

        # Fast matching with optimized parameters
        best_match = None
        best_confidence = 0.0
        best_distance = float('inf')

        for student_id, student_data in students.items():
            if not isinstance(student_data, dict):
                continue

            # Skip students without registered face encodings
            if not student_data.get('has_face_encoding'):
                continue

            stored_encoding = UserManager.get_user_face_encoding(student_id)
            if stored_encoding is None:
                continue

            # Ultra-fast matching
            match, distance, confidence = face_recognition.match_face(
                stored_encoding,
                encoding,
                tolerance=0.5  # Balanced tolerance for speed and accuracy
            )

            if match and confidence > best_confidence:
                best_match = student_id
                best_confidence = confidence
                best_distance = distance

        # Optimized confidence threshold
        CONFIDENCE_THRESHOLD = 70  # percent (reduced for better matching)

        processing_time = time.time() - start_time

        if best_match and best_confidence >= CONFIDENCE_THRESHOLD:
            student = UserManager.get_user(best_match)
            print(f"FAST Student identified: {best_match} - Confidence: {best_confidence:.1f}% - Time: {processing_time:.3f}s")
            
            return jsonify({
                'success': True,
                'student_id': best_match,
                'student_name': student.get('name', best_match) if student else best_match,
                'confidence': round(best_confidence, 2),
                'distance': round(best_distance, 4),
                'processing_time': round(processing_time, 3),
                'threshold': CONFIDENCE_THRESHOLD
            })
        elif best_match:
            print(f"FAST Low confidence match: {best_match} - Confidence: {best_confidence:.1f}%")
            return jsonify({
                'success': False,
                'message': f'Low confidence match ({best_confidence:.1f}%). Please try again.',
                'confidence': round(best_confidence, 2),
                'best_candidate': best_match,
                'threshold': CONFIDENCE_THRESHOLD,
                'processing_time': round(processing_time, 3)
            }), 400
        else:
            print(f"FAST No student match found - Time: {processing_time:.3f}s")
            return jsonify({
                'success': False,
                'message': 'Student not recognized. Please ensure student has registered face data.',
                'confidence': 0.0,
                'processing_time': round(processing_time, 3)
            }), 404
            
    except Exception as e:
        processing_time = time.time() - start_time
        print(f"Error in identify_student: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'Server error: {str(e)}',
            'processing_time': round(processing_time, 3)
        }), 500


# ==================== SYSTEM STATUS ROUTES ====================

@app.route('/api/system_status')
def system_status():
    """Get system status and model information."""
    try:
        model_status = face_recognition.get_model_status()
        
        return jsonify({
            'success': True,
            'system': 'ULTRA-FAST Facial Recognition System',
            'version': '3.0 - Optimized Speed',
            'models': model_status,
            'status': 'operational' if model_status.get('overall', {}).get('ready', False) else 'degraded'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error getting system status: {str(e)}'
        }), 500


# ==================== LEGACY ROUTES (for compatibility) ====================

@app.route('/api/register', methods=['POST'])
def register_face():
    """Legacy route for face registration (now requires admin)."""
    user = Auth.get_current_user()
    if not user or user.get('role') != 'admin':
        return jsonify({
            'success': False,
            'message': 'Admin access required'
        }), 403
    
    return admin_capture_face()


@app.route('/api/login', methods=['POST'])
def api_login():
    """Legacy API login route."""
    return login()


@app.route('/api/detect', methods=['POST'])
def detect_face():
    """Detect faces in an image."""
    try:
        data = request.get_json()
        image_data = data.get('image', '')
        
        if not image_data:
            return jsonify({
                'success': False,
                'message': 'Image data is required'
            }), 400
        
        # Decode image
        frame = decode_image(image_data)
        if frame is None:
            return jsonify({
                'success': False,
                'message': 'Failed to decode image'
            }), 400
        
        # Find faces
        face_locations = face_recognition.find_faces(frame)
        
        # Convert face locations to list of dicts
        faces = []
        for top, right, bottom, left in face_locations:
            faces.append({
                'top': int(top),
                'right': int(right),
                'bottom': int(bottom),
                'left': int(left)
            })
        
        return jsonify({
            'success': True,
            'faces': faces,
            'count': len(faces)
        })
        
    except Exception as e:
        print(f"Error in detect_face: {e}")
        return jsonify({
            'success': False,
            'message': f'Server error: {str(e)}'
        }), 500


@app.route('/api/check-user', methods=['POST'])
def check_user():
    """Check if a user exists."""
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        
        if not username:
            return jsonify({
                'exists': False,
                'message': 'Username is required'
            }), 400
        
        user = UserManager.get_user(username)
        
        return jsonify({
            'exists': user is not None,
            'message': f'User "{username}" exists' if user else f'User "{username}" not found'
        })
        
    except Exception as e:
        print(f"Error in check_user: {e}")
        return jsonify({
            'exists': False,
            'message': f'Server error: {str(e)}'
        }), 500


# Enhanced routes
@app.route('/admin/api/check_face_quality', methods=['POST'])
@login_required
@admin_required
def check_face_quality():
    """Check face quality before registration."""
    try:
        data = request.get_json()
        image_data = data.get('image', '')
        
        if not image_data:
            return jsonify({
                'success': False,
                'message': 'Image data is required'
            }), 400
        
        # Decode image
        frame = decode_image(image_data)
        if frame is None:
            return jsonify({
                'success': False,
                'message': 'Failed to decode image'
            }), 400
        
        # Encode face
        success, encoding, face_location, quality_info = face_recognition.encode_face(frame)
        if not success:
            return jsonify({
                'success': False,
                'message': 'No face detected in the image. Please ensure your face is clearly visible.',
                'quality_score': 0.0
            }), 400
        
        # Check quality
        is_good, quality_score, quality_message = Auth.verify_face_for_registration(encoding)
        
        return jsonify({
            'success': is_good,
            'message': quality_message,
            'quality_score': round(quality_score, 1),
            'recommendation': 'Good to proceed' if is_good else 'Please improve face capture quality'
        })
        
    except Exception as e:
        print(f"Error checking face quality: {e}")
        return jsonify({
            'success': False,
            'message': f'Server error: {str(e)}'
        }), 500


@app.route('/admin/api/capture_face_enhanced', methods=['POST'])
@login_required
@admin_required
def admin_capture_face_enhanced():
    """Save face encoding for user with quality checks."""
    try:
        data = request.get_json()
        user_id = data.get('user_id', '').strip()
        image_data = data.get('image', '')
        skip_quality_check = data.get('skip_quality_check', False)
        
        if not user_id:
            return jsonify({
                'success': False,
                'message': 'User ID is required'
            }), 400
        
        if not image_data:
            return jsonify({
                'success': False,
                'message': 'Image data is required'
            }), 400
        
        # Check if user exists
        user = UserManager.get_user(user_id)
        if not user:
            return jsonify({
                'success': False,
                'message': f'User "{user_id}" not found'
            }), 404
        
        # Decode image
        frame = decode_image(image_data)
        if frame is None:
            return jsonify({
                'success': False,
                'message': 'Failed to decode image'
            }), 400
        
        # Encode face
        success, encoding, face_location, quality_info = face_recognition.encode_face(frame)
        if not success:
            return jsonify({
                'success': False,
                'message': 'No face detected in the image. Please ensure face is clearly visible.',
                'quality_score': 0.0
            }), 400
        
        # Quality check
        if not skip_quality_check:
            is_good, quality_score, quality_message = Auth.verify_face_for_registration(encoding)
            
            if not is_good:
                return jsonify({
                    'success': False,
                    'message': f'Face quality insufficient: {quality_message}',
                    'quality_score': round(quality_score, 1),
                    'can_retry': True
                }), 400
        
        # Save face encoding
        if UserManager.register_face(user_id, encoding):
            return jsonify({
                'success': True,
                'message': f'Face encoding saved successfully for user: {user_id}',
                'quality_score': round(quality_score, 1) if not skip_quality_check else 100.0
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Failed to save face encoding'
            }), 500
            
    except Exception as e:
        print(f"Error in admin_capture_face_enhanced: {e}")
        return jsonify({
            'success': False,
            'message': f'Server error: {str(e)}'
        }), 500


@app.route('/lecturer/api/identify_student_enhanced', methods=['POST'])
@login_required
def identify_student_enhanced():
    """Identify student by face recognition with enhanced feedback."""
    try:
        user = Auth.get_current_user()
        if user.get('role') != 'lecturer':
            return jsonify({
                'success': False,
                'message': 'Only lecturers can identify students'
            }), 403
        
        data = request.get_json()
        image_data = data.get('image', '')
        course = data.get('course', 'default')
        
        if not image_data:
            return jsonify({
                'success': False,
                'message': 'Image data is required'
            }), 400
        
        # Decode image
        frame = decode_image(image_data)
        if frame is None:
            return jsonify({
                'success': False,
                'message': 'Failed to decode image'
            }), 400
        
        # Encode face
        success, encoding, face_location, quality_info = face_recognition.encode_face(frame)
        if not success:
            return jsonify({
                'success': False,
                'message': 'No face detected in the image. Please ensure face is clearly visible.',
                'suggestion': 'Move closer to camera and ensure good lighting'
            }), 400
        
        # Identify student using enhanced method
        student_id, confidence, distance = Auth.identify_student_from_face(encoding)
        
        if student_id:
            student = UserManager.get_user(student_id)
            
            # Provide confidence level feedback
            if confidence >= 85:
                confidence_level = 'Excellent'
            elif confidence >= 75:
                confidence_level = 'Very Good'
            elif confidence >= 65:
                confidence_level = 'Good'
            else:
                confidence_level = 'Acceptable'
            
            return jsonify({
                'success': True,
                'student_id': student_id,
                'student_name': student.get('name', student_id) if student else student_id,
                'confidence': round(confidence, 2),
                'confidence_level': confidence_level,
                'distance': round(distance, 4),
                'message': f'Student identified with {confidence_level.lower()} confidence'
            })
        else:
            # Provide helpful feedback
            if confidence > 50:
                suggestion = 'Face partially matched but below threshold. Student may need to re-register.'
            elif confidence > 30:
                suggestion = 'Face detected but no strong match. Verify student is registered.'
            else:
                suggestion = 'No matching student found. Please ensure student is registered.'
            
            return jsonify({
                'success': False,
                'message': 'Student not recognized.',
                'confidence': round(confidence, 2),
                'distance': round(distance, 4) if distance != float('inf') else None,
                'suggestion': suggestion
            }), 404
            
    except Exception as e:
        print(f"Error in identify_student_enhanced: {e}")
        return jsonify({
            'success': False,
            'message': f'Server error: {str(e)}'
        }), 500


@app.route('/lecturer/api/session_status', methods=['GET'])
@login_required
def get_session_status():
    """Get current session status and statistics."""
    try:
        user = Auth.get_current_user()
        if user.get('role') != 'lecturer':
            return jsonify({
                'success': False,
                'message': 'Only lecturers can view session status'
            }), 403
        
        course = request.args.get('course', 'default')
        
        # Get active sessions
        active_sessions = AttendanceManager.get_active_sessions(lecturer_id=user.get('user_id'))
        
        # Get today's attendance count
        from datetime import datetime
        today = datetime.now().strftime('%Y-%m-%d')
        todays_students = AttendanceManager.get_todays_attendance_list(course=course)
        
        # Session statistics
        session_count = 0
        if course in active_sessions:
            session_count = len(active_sessions[course])
        
        return jsonify({
            'success': True,
            'active_sessions': session_count,
            'attendance_count': len(todays_students),
            'course': course,
            'date': today,
            'students_present': todays_students
        })
        
    except Exception as e:
        print(f"Error getting session status: {e}")
        return jsonify({
            'success': False,
            'message': f'Server error: {str(e)}'
        }), 500


@app.route('/api/face_login_enhanced', methods=['POST'])
def face_login_enhanced():
    """Enhanced face login with quality checks and detailed feedback."""
    try:
        data = request.get_json()
        user_id = data.get('user_id', '').strip()
        image_data = data.get('image', '')
        role = data.get('role', '').strip().lower()
        
        if not user_id:
            return jsonify({
                'success': False,
                'message': 'User ID is required'
            }), 400
        
        if not image_data:
            return jsonify({
                'success': False,
                'message': 'Image data is required'
            }), 400
        
        # Decode image
        frame = decode_image(image_data)
        if frame is None:
            return jsonify({
                'success': False,
                'message': 'Failed to decode image'
            }), 400
        
        # Encode face with quality feedback
        success, encoding, face_location, quality_info = face_recognition.encode_face(frame)
        if not success:
            return jsonify({
                'success': False,
                'message': 'No face detected. Please ensure your face is clearly visible.',
                'suggestions': [
                    'Check lighting - face should be well-lit',
                    'Look directly at camera',
                    'Remove glasses if causing glare',
                    'Ensure face fills a good portion of frame'
                ]
            }), 400
        
        # Authenticate with face
        auth_success, user, confidence = Auth.face_login(user_id, encoding, quality_info)
        
        if auth_success and user:
            # Verify role if provided
            if role and user.get('role') != role:
                return jsonify({
                    'success': False,
                    'message': f'Invalid role. Expected {role}, got {user.get("role")}'
                }), 401
            
            # Set session
            Auth.set_session(user)
            
            # Determine confidence feedback
            if confidence >= 85:
                confidence_msg = 'Excellent match'
            elif confidence >= 75:
                confidence_msg = 'Very good match'
            elif confidence >= 65:
                confidence_msg = 'Good match'
            else:
                confidence_msg = 'Match confirmed'
            
            # Redirect based on role
            role_dashboards = {
                'student': 'student_dashboard',
                'lecturer': 'lecturer_dashboard',
                'staff': 'staff_dashboard',
                'admin': 'admin_dashboard'
            }
            dashboard = role_dashboards.get(user.get('role'), 'login')
            
            return jsonify({
                'success': True,
                'message': f'Face login successful - {confidence_msg}',
                'user': user,
                'confidence': round(confidence, 2),
                'confidence_level': confidence_msg,
                'redirect': url_for(dashboard)
            })
        else:
            # Provide helpful feedback based on confidence
            if confidence >= 50:
                feedback = 'Face partially matched but confidence too low. Please try again with better lighting.'
            elif confidence >= 30:
                feedback = 'Face detected but match uncertain. Ensure you are registered and try again.'
            else:
                feedback = 'Face not recognized. Please verify your User ID and ensure you have registered your face.'
            
            return jsonify({
                'success': False,
                'message': 'Face not recognized.',
                'feedback': feedback,
                'confidence': round(confidence, 2),
                'suggestions': [
                    'Ensure good lighting',
                    'Look directly at camera',
                    'Remove any face coverings',
                    'Contact admin if problem persists'
                ]
            }), 401
            
    except Exception as e:
        print(f"Error in face_login_enhanced: {e}")
        return jsonify({
            'success': False,
            'message': f'Server error: {str(e)}'
        }), 500


if __name__ == '__main__':
    # Create necessary directories
    os.makedirs('encodings', exist_ok=True)
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static', exist_ok=True)
    
    print("Starting ULTRA-FAST Facial Recognition System...")
    print("=" * 60)
    print("Performance Optimizations:")
    print("Fixed BlazeFace detection")
    print("Fixed return value handling")
    print("Reduced confidence thresholds")
    print("Enhanced error handling")
    print("Improved face matching")
    print("Better logging and debugging")
    print("=" * 60)
    
    # Run with performance optimizations
    app.run(
        debug=True, 
        host='0.0.0.0', 
        port=5030, 
        threaded=True
    )