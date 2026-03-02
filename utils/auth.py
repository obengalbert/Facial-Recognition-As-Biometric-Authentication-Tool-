"""
Authentication module with optimized BlazeFace + ArcFace support.
Updated thresholds and enhanced security.
"""

import numpy as np
from flask import session
from utils.user_manager import UserManager
from utils.face_utils import FaceRecognition


class Auth:
    """Handles authentication operations with optimized face matching."""
    
    # Optimized thresholds for ArcFace (more accurate)
    CONFIDENCE_THRESHOLD = 75.0  # 75% confidence required - REDUCED for better matching
    DISTANCE_TOLERANCE = 0.6     # Cosine distance threshold
    
    # Fallback thresholds for simple embeddings
    FALLBACK_CONFIDENCE_THRESHOLD = 65.0  # REDUCED
    FALLBACK_DISTANCE_TOLERANCE = 0.7
    
    @staticmethod
    def login(user_id, password):
        """
        Authenticate user with password.
        
        Args:
            user_id: User identifier
            password: Plain text password
        
        Returns:
            dict: User data if authenticated, None otherwise
        """
        return UserManager.authenticate(user_id, password)
    
    @staticmethod
    def face_login(user_id, face_encoding, quality_info=None, tolerance=None):
        """
        Authenticate user with face recognition - FIXED VERSION.
        
        Args:
            user_id: User identifier
            face_encoding: Face encoding from captured image
            quality_info: Optional quality information
            tolerance: Optional custom tolerance
        
        Returns:
            tuple: (success, user_data, confidence)
        """
        try:
            # Get user's stored face encoding
            stored_encoding = UserManager.get_user_face_encoding(user_id)
            if not stored_encoding:
                print(f"❌ No face encoding found for user: {user_id}")
                return False, None, 0.0
            
            # Convert to numpy arrays
            if isinstance(stored_encoding, list):
                stored_encoding = np.array(stored_encoding, dtype=np.float32)
            
            if isinstance(face_encoding, list):
                face_encoding = np.array(face_encoding, dtype=np.float32)
            
            # Check embedding dimensions to determine which thresholds to use
            embedding_dim = len(face_encoding.flatten())
            is_arcface = embedding_dim >= 512  # ArcFace uses 512-dim
            
            # Select appropriate thresholds
            if tolerance is not None:
                # Use custom tolerance if provided
                confidence_threshold = Auth.CONFIDENCE_THRESHOLD
                used_tolerance = tolerance
                method = "Custom"
            elif is_arcface:
                confidence_threshold = Auth.CONFIDENCE_THRESHOLD
                used_tolerance = Auth.DISTANCE_TOLERANCE
                method = "ArcFace"
            else:
                confidence_threshold = Auth.FALLBACK_CONFIDENCE_THRESHOLD
                used_tolerance = Auth.FALLBACK_DISTANCE_TOLERANCE
                method = "Fallback"
            
            # Match faces
            face_recognition_util = FaceRecognition()
            match, distance, confidence = face_recognition_util.match_face(
                stored_encoding,
                face_encoding,
                tolerance=used_tolerance
            )
            
            # Detailed logging
            print(f"🔐 Face login attempt for: {user_id}")
            print(f"   Method: {method} ({embedding_dim}-dim)")
            print(f"   Match: {match}")
            print(f"   Distance: {distance:.4f} (tolerance: {used_tolerance})")
            print(f"   Confidence: {confidence:.2f}% (threshold: {confidence_threshold}%)")
            
            if quality_info:
                print(f"   Quality: {quality_info.get('quality', 'N/A')}")
            
            # Check if confidence meets threshold
            if match and confidence >= confidence_threshold:
                user = UserManager.get_user(user_id)
                if user:
                    # Remove sensitive data
                    user_data = user.copy()
                    user_data.pop('password_hash', None)
                    user_data.pop('face_encoding', None)
                    
                    print(f"✅ Face login SUCCESS for {user_id}")
                    print(f"   Final confidence: {confidence:.2f}%")
                    return True, user_data, confidence
                else:
                    print(f"❌ User {user_id} not found in database")
            else:
                print(f"❌ Face login FAILED for {user_id}")
                print(f"   Confidence too low: {confidence:.2f}% < {confidence_threshold}%")
            
            return False, None, confidence
            
        except Exception as e:
            print(f"❌ Face login error: {e}")
            import traceback
            traceback.print_exc()
            return False, None, 0.0
    
    @staticmethod
    def set_session(user_data):
        """
        Set user session.
        
        Args:
            user_data: User data dictionary
        """
        session['user_id'] = user_data.get('user_id')
        session['email'] = user_data.get('email')
        session['role'] = user_data.get('role')
        session['name'] = user_data.get('name')
        session['logged_in'] = True
        print(f"✅ Session created for: {user_data.get('user_id')} ({user_data.get('role')})")
    
    @staticmethod
    def clear_session():
        """Clear user session."""
        if 'user_id' in session:
            print(f"🔓 Session cleared for: {session.get('user_id')}")
        session.clear()
    
    @staticmethod
    def is_logged_in():
        """Check if user is logged in."""
        return session.get('logged_in', False)
    
    @staticmethod
    def get_current_user():
        """Get current logged in user data."""
        if not Auth.is_logged_in():
            return None
        
        return {
            'user_id': session.get('user_id'),
            'email': session.get('email'),
            'role': session.get('role'),
            'name': session.get('name')
        }
    
    @staticmethod
    def require_role(role):
        """
        Decorator to require specific role.
        
        Args:
            role: Required role or list of roles
        
        Returns:
            decorator function
        """
        def decorator(f):
            def wrapper(*args, **kwargs):
                if not Auth.is_logged_in():
                    return {'error': 'Not authenticated'}, 401
                
                user_role = session.get('role')
                if isinstance(role, list):
                    if user_role not in role:
                        return {'error': 'Insufficient permissions'}, 403
                else:
                    if user_role != role:
                        return {'error': 'Insufficient permissions'}, 403
                
                return f(*args, **kwargs)
            wrapper.__name__ = f.__name__
            return wrapper
        return decorator
    
    @staticmethod
    def require_admin():
        """Check if current user is admin."""
        if not Auth.is_logged_in():
            return False
        return session.get('role') == 'admin'
    
    @staticmethod
    def verify_face_quality(face_encoding, quality_info):
        """
        Verify face encoding quality before authentication.
        
        Args:
            face_encoding: Face encoding array
            quality_info: Quality information from encoding process
            
        Returns:
            tuple: (is_valid, message)
        """
        if face_encoding is None:
            return False, "No face encoding provided"
        
        # Check for errors in quality info
        if quality_info and 'error' in quality_info:
            return False, quality_info['error']
        
        # Check embedding dimension
        try:
            dim = len(face_encoding.flatten())
            if dim < 128:
                return False, f"Invalid embedding dimension: {dim}"
        except:
            return False, "Invalid face encoding format"
        
        # Check detection confidence
        if quality_info:
            detection_conf = quality_info.get('detection_confidence', 0)
            if detection_conf < 0.5:  # REDUCED threshold
                return False, f"Low detection confidence: {detection_conf:.2f}"
        
        return True, "Quality OK"
    
    @staticmethod
    def identify_student_from_face(face_encoding, tolerance=0.6):
        """
        Identify student from face encoding - FIXED VERSION.
        
        Args:
            face_encoding: Face encoding to identify
            tolerance: Matching tolerance
            
        Returns:
            tuple: (student_id, confidence, distance)
        """
        try:
            students = UserManager.get_all_users(role='student')
            best_match = None
            best_confidence = 0.0
            best_distance = float('inf')
            
            face_recognition_util = FaceRecognition()
            
            for student_id, student_data in students.items():
                if not isinstance(student_data, dict):
                    continue
                
                # Skip students without registered face encodings
                if not student_data.get('has_face_encoding'):
                    continue
                
                stored_encoding = UserManager.get_user_face_encoding(student_id)
                if stored_encoding is None:
                    continue
                
                # Match faces
                match, distance, confidence = face_recognition_util.match_face(
                    stored_encoding,
                    face_encoding,
                    tolerance=tolerance
                )
                
                if match and confidence > best_confidence:
                    best_match = student_id
                    best_confidence = confidence
                    best_distance = distance
            
            return best_match, best_confidence, best_distance
            
        except Exception as e:
            print(f"❌ Student identification error: {e}")
            return None, 0.0, float('inf')
    
    @staticmethod
    def verify_face_for_registration(encoding):
        """
        Verify face quality for registration.
        
        Args:
            encoding: Face encoding
            
        Returns:
            tuple: (is_valid, quality_score, message)
        """
        try:
            if encoding is None:
                return False, 0.0, "No encoding provided"
            
            # Check encoding dimensions
            dim = len(encoding.flatten())
            if dim < 128:
                return False, 0.0, f"Encoding too small: {dim} dimensions"
            
            # Check encoding norm (basic quality indicator)
            norm = np.linalg.norm(encoding)
            quality_score = min(100.0, norm * 25)  # Adjusted heuristic
            
            if quality_score > 70:
                return True, quality_score, "Excellent quality"
            elif quality_score > 50:
                return True, quality_score, "Good quality"
            elif quality_score > 30:
                return True, quality_score, "Acceptable quality"
            else:
                return False, quality_score, "Poor quality - please retake"
                
        except Exception as e:
            return False, 0.0, f"Quality check error: {e}"