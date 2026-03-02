"""
Utils package for optimized face recognition app.
BlazeFace + ArcFace Integration
"""

from .camera import Camera
from .face_utils import FaceRecognition
from .firebase_service import FirebaseService
from .user_manager import UserManager
from .auth import Auth
from .attendance import AttendanceManager

__all__ = [
    'Camera', 
    'FaceRecognition', 
    'FirebaseService', 
    'UserManager', 
    'Auth', 
    'AttendanceManager'
]

# Version info
__version__ = '2.0.0'
__author__ = 'Face Recognition Team'
__description__ = 'Optimized Face Recognition with BlazeFace + ArcFace'

# Print initialization message
print(f"Face Recognition Utils v{__version__} loaded successfully")
print(" Backend: BlazeFace (Detection) + ArcFace (Embeddings)")