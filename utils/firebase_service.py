"""
Firebase service module - Compatible with BlazeFace + ArcFace.
Handles storage of variable-size embeddings (128-dim to 512-dim).
"""

import firebase_admin
from firebase_admin import credentials, db
import os
import json


class FirebaseService:
    """Handles Firebase database operations with enhanced logging."""
    
    _initialized = False
    _db_ref = None
    
    @classmethod
    def initialize(cls, service_account_path=None, database_url=None):
        """
        Initialize Firebase Admin SDK.
        
        Args:
            service_account_path: Path to service account JSON file
            database_url: Firebase database URL
        """
        if cls._initialized:
            print("ℹFirebase already initialized")
            return
        
        try:
            if service_account_path is None:
                service_account_path = os.path.join(
                    os.path.dirname(os.path.dirname(__file__)),
                    'ServiceAccountKey.json'
                )
            
            if database_url is None:
                database_url = "https://facialrecognition-812d6-default-rtdb.firebaseio.com/"
            
            # Check if service account file exists
            if not os.path.exists(service_account_path):
                print(f"Service account file not found: {service_account_path}")
                raise FileNotFoundError(f"ServiceAccountKey.json not found at {service_account_path}")
            
            # Initialize Firebase Admin
            if not firebase_admin._apps:
                cred = credentials.Certificate(service_account_path)
                firebase_admin.initialize_app(cred, {
                    'databaseURL': database_url
                })
                print(f"Firebase initialized with database: {database_url}")
            
            cls._db_ref = db.reference()
            cls._initialized = True
            print("Firebase service ready")
            
        except Exception as e:
            print(f"Error initializing Firebase: {e}")
            raise
    
    @classmethod
    def get_ref(cls, path=None):
        """
        Get database reference.
        
        Args:
            path: Database path (e.g., 'users', 'attendance')
        
        Returns:
            Database reference
        """
        if not cls._initialized:
            cls.initialize()
        
        if path:
            return cls._db_ref.child(path)
        return cls._db_ref
    
    @classmethod
    def get_user(cls, user_id):
        """Get user by user_id."""
        try:
            users_ref = cls.get_ref('users')
            user_data = users_ref.child(user_id).get()
            return user_data
        except Exception as e:
            print(f"Error getting user {user_id}: {e}")
            return None
    
    @classmethod
    def create_user(cls, user_id, user_data):
        """Create a new user."""
        try:
            users_ref = cls.get_ref('users')
            users_ref.child(user_id).set(user_data)
            return True
        except Exception as e:
            print(f"Error creating user {user_id}: {e}")
            return False
    
    @classmethod
    def update_user(cls, user_id, user_data):
        """Update user data."""
        try:
            users_ref = cls.get_ref('users')
            users_ref.child(user_id).update(user_data)
            return True
        except Exception as e:
            print(f"Error updating user {user_id}: {e}")
            return False
    
    @classmethod
    def delete_user(cls, user_id):
        """Delete a user."""
        try:
            users_ref = cls.get_ref('users')
            users_ref.child(user_id).delete()
            return True
        except Exception as e:
            print(f"Error deleting user {user_id}: {e}")
            return False
    
    @classmethod
    def get_all_users(cls):
        """Get all users."""
        try:
            users_ref = cls.get_ref('users')
            users = users_ref.get() or {}
            return users
        except Exception as e:
            print(f"Error getting all users: {e}")
            return {}
    
    @classmethod
    def save_face_encoding(cls, user_id, encoding):
        """
        Save face encoding for a user.
        Compatible with variable-size embeddings (128-dim, 512-dim, etc.)
        
        Args:
            user_id: User identifier
            encoding: Face encoding (list or numpy array)
        
        Returns:
            bool: True if successful
        """
        try:
            import numpy as np
            
            # Convert to list if numpy array
            if isinstance(encoding, np.ndarray):
                encoding_list = encoding.tolist()
            elif hasattr(encoding, 'tolist'):
                encoding_list = encoding.tolist()
            else:
                encoding_list = encoding
            
            # Get encoding dimension for logging
            dim = len(encoding_list) if isinstance(encoding_list, list) else "unknown"
            
            # Update user record
            users_ref = cls.get_ref('users').child(user_id)
            users_ref.update({
                'face_encoding': encoding_list,
                'has_face_encoding': True,
                'encoding_dimension': dim,  # Store dimension for reference
                'encoding_updated_at': str(datetime.now())
            })
            
            print(f"Face encoding saved for {user_id} ({dim}-dim)")
            return True
            
        except Exception as e:
            print(f"Error saving face encoding for {user_id}: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    @classmethod
    def get_face_encoding(cls, user_id):
        """
        Get face encoding for a user.
        
        Args:
            user_id: User identifier
        
        Returns:
            Face encoding (list) or None
        """
        try:
            users_ref = cls.get_ref('users').child(user_id)
            user_data = users_ref.get()
            
            if user_data and user_data.get('has_face_encoding'):
                encoding = user_data.get('face_encoding')
                dim = len(encoding) if isinstance(encoding, list) else "unknown"
                return encoding
            
            return None
            
        except Exception as e:
            print(f"Error getting face encoding for {user_id}: {e}")
            return None
    
    @classmethod
    def mark_attendance(cls, date, course, student_id, session_id, attendance_data):
        """Mark attendance for a student."""
        try:
            attendance_ref = cls.get_ref('Attendance') \
                .child(date).child(course).child(student_id).child(session_id)
            attendance_ref.set(attendance_data)
            return True
        except Exception as e:
            print(f"Error marking attendance: {e}")
            return False
    
    @classmethod
    def get_attendance(cls, date=None, course=None, student_id=None):
        """Get attendance records."""
        try:
            attendance_ref = cls.get_ref('Attendance')
            
            if date:
                attendance_ref = attendance_ref.child(date)
                if course:
                    attendance_ref = attendance_ref.child(course)
                    if student_id:
                        attendance_ref = attendance_ref.child(student_id)
            
            return attendance_ref.get() or {}
        except Exception as e:
            print(f"Error getting attendance: {e}")
            return {}
    
    @classmethod
    def create_session(cls, lecturer_id, course, session_data):
        """Create a class session."""
        try:
            sessions_ref = cls.get_ref('sessions') \
                .child(lecturer_id).child(course)
            session_ref = sessions_ref.push(session_data)
            return session_ref.key
        except Exception as e:
            print(f"Error creating session: {e}")
            return None
    
    @classmethod
    def get_active_sessions(cls, lecturer_id=None):
        """Get active sessions."""
        try:
            sessions_ref = cls.get_ref('sessions')
            if lecturer_id:
                sessions_ref = sessions_ref.child(lecturer_id)
            return sessions_ref.get() or {}
        except Exception as e:
            print(f"Error getting sessions: {e}")
            return {}


# Import datetime for timestamp
from datetime import datetime