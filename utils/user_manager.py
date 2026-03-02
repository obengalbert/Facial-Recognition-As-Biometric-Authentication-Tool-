"""
User management module - Compatible with BlazeFace + ArcFace.
Handles user CRUD operations and face encoding storage.
"""

import hashlib
import uuid
from datetime import datetime
from utils.firebase_service import FirebaseService


class UserManager:
    """Handles user management operations with face encoding support."""
    
    ROLES = ['student', 'lecturer', 'staff', 'admin']
    
    @staticmethod
    def hash_password(password):
        """
        Hash a password using SHA256.
        
        Args:
            password: Plain text password
        
        Returns:
            str: Hashed password
        """
        return hashlib.sha256(password.encode()).hexdigest()
    
    @staticmethod
    def verify_password(password, hashed_password):
        """
        Verify a password against a hash.
        
        Args:
            password: Plain text password
            hashed_password: Hashed password
        
        Returns:
            bool: True if password matches
        """
        return UserManager.hash_password(password) == hashed_password
    
    @staticmethod
    def create_user(user_id, email, password, role, name=None):
        """
        Create a new user.
        
        Args:
            user_id: User identifier
            email: User email
            password: Plain text password
            role: User role (student, lecturer, staff, admin)
            name: User name (optional)
        
        Returns:
            dict: User data or None if error
        """
        if role not in UserManager.ROLES:
            print(f"❌ Invalid role: {role}")
            return None
        
        # Check if user already exists
        existing_user = FirebaseService.get_user(user_id)
        if existing_user:
            print(f"❌ User {user_id} already exists")
            return None
        
        user_data = {
            'user_id': user_id,
            'email': email,
            'password_hash': UserManager.hash_password(password),
            'role': role,
            'name': name or user_id,
            'has_face_encoding': False,
            'face_encoding': None,
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }
        
        if FirebaseService.create_user(user_id, user_data):
            print(f"✅ User created: {user_id} ({role})")
            return user_data
        
        print(f"❌ Failed to create user: {user_id}")
        return None
    
    @staticmethod
    def update_user(user_id, email=None, password=None, role=None, name=None):
        """
        Update user data.
        
        Args:
            user_id: User identifier
            email: New email (optional)
            password: New password (optional)
            role: New role (optional)
            name: New name (optional)
        
        Returns:
            bool: True if successful
        """
        update_data = {
            'updated_at': datetime.now().isoformat()
        }
        
        if email:
            update_data['email'] = email
        if password:
            update_data['password_hash'] = UserManager.hash_password(password)
        if role and role in UserManager.ROLES:
            update_data['role'] = role
        if name:
            update_data['name'] = name
        
        success = FirebaseService.update_user(user_id, update_data)
        if success:
            print(f"✅ User updated: {user_id}")
        else:
            print(f"❌ Failed to update user: {user_id}")
        
        return success
    
    @staticmethod
    def delete_user(user_id):
        """
        Delete a user.
        
        Args:
            user_id: User identifier
        
        Returns:
            bool: True if successful
        """
        success = FirebaseService.delete_user(user_id)
        if success:
            print(f"✅ User deleted: {user_id}")
        else:
            print(f"❌ Failed to delete user: {user_id}")
        
        return success
    
    @staticmethod
    def get_user(user_id):
        """
        Get user by user_id.
        
        Args:
            user_id: User identifier
        
        Returns:
            dict: User data or None
        """
        return FirebaseService.get_user(user_id)
    
    @staticmethod
    def authenticate(user_id, password):
        """
        Authenticate user with password.
        
        Args:
            user_id: User identifier
            password: Plain text password
        
        Returns:
            dict: User data if authenticated, None otherwise
        """
        user = FirebaseService.get_user(user_id)
        if not user:
            print(f"❌ User not found: {user_id}")
            return None
        
        if UserManager.verify_password(password, user.get('password_hash')):
            # Remove password hash from returned data
            user_data = user.copy()
            user_data.pop('password_hash', None)
            user_data.pop('face_encoding', None)
            print(f"✅ Authentication successful: {user_id}")
            return user_data
        
        print(f"❌ Authentication failed: {user_id}")
        return None
    
    @staticmethod
    def register_face(user_id, encoding):
        """
        Register face encoding for a user.
        Compatible with both ArcFace (512-dim) and fallback (128-dim) encodings.
        
        Args:
            user_id: User identifier
            encoding: Face encoding (numpy array or list)
        
        Returns:
            bool: True if successful
        """
        import numpy as np
        
        # Validate encoding
        if encoding is None:
            print(f"❌ No encoding provided for user: {user_id}")
            return False
        
        # Get embedding dimension
        if isinstance(encoding, np.ndarray):
            dim = len(encoding.flatten())
        elif isinstance(encoding, list):
            dim = len(encoding)
        else:
            print(f"❌ Invalid encoding format for user: {user_id}")
            return False
        
        # Log encoding info
        encoding_type = "ArcFace" if dim >= 512 else "Fallback"
        print(f"📝 Registering {encoding_type} face encoding for: {user_id}")
        print(f"   Embedding dimension: {dim}")
        
        # Save to Firebase
        success = FirebaseService.save_face_encoding(user_id, encoding)
        
        if success:
            print(f"✅ Face encoding registered: {user_id}")
        else:
            print(f"❌ Failed to register face encoding: {user_id}")
        
        return success
    
    @staticmethod
    def get_user_face_encoding(user_id):
        """
        Get face encoding for a user.
        
        Args:
            user_id: User identifier
        
        Returns:
            Face encoding (list) or None
        """
        encoding = FirebaseService.get_face_encoding(user_id)
        
        if encoding:
            dim = len(encoding) if isinstance(encoding, list) else "unknown"
            print(f"📥 Retrieved face encoding for {user_id} ({dim}-dim)")
        else:
            print(f"⚠️  No face encoding found for: {user_id}")
        
        return encoding
    
    @staticmethod
    def get_all_users(role=None):
        """
        Get all users, optionally filtered by role.
        
        Args:
            role: Role filter (optional)
        
        Returns:
            dict: Users data
        """
        users = FirebaseService.get_all_users()
        if not users:
            return {}
        
        if role:
            filtered = {uid: user for uid, user in users.items() 
                       if user.get('role') == role}
            print(f"📊 Retrieved {len(filtered)} users with role: {role}")
            return filtered
        
        print(f"📊 Retrieved {len(users)} total users")
        return users