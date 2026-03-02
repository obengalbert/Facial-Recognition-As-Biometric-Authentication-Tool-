"""
Optimized camera utility module with performance improvements.
Compatible with BlazeFace + ArcFace processing pipeline.
"""

import cv2
import time
import numpy as np


class Camera:
    """
    Handles camera initialization, frame capture, and cleanup.
    Optimized for face recognition pipeline.
    """
    
    def __init__(self, camera_index=0, target_fps=30):
        """
        Initialize camera with optimized settings.
        
        Args:
            camera_index (int): Index of the camera device (default: 0)
            target_fps (int): Target frames per second (default: 30)
        """
        self.camera_index = camera_index
        self.target_fps = target_fps
        self.cap = None
        self.is_open = False
        
        # Performance tracking
        self.fps_start_time = time.time()
        self.fps_frame_count = 0
        self.current_fps = 0
        
        # Frame buffer for optimization
        self.frame_buffer = None
        self.last_frame_time = 0
        self.min_frame_interval = 1.0 / target_fps if target_fps > 0 else 0
        
    def open(self):
        """Open camera connection with optimized settings."""
        try:
            self.cap = cv2.VideoCapture(self.camera_index)
            
            if not self.cap.isOpened():
                print(f"❌ Failed to open camera {self.camera_index}")
                return False
            
            # Set optimal camera properties
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            self.cap.set(cv2.CAP_PROP_FPS, self.target_fps)
            
            # Enable auto-exposure and auto-white-balance if available
            self.cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 3)  # Auto mode
            
            # Buffer settings for lower latency
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            
            self.is_open = True
            self.fps_start_time = time.time()
            self.fps_frame_count = 0
            
            # Get actual settings
            actual_width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            actual_height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            actual_fps = int(self.cap.get(cv2.CAP_PROP_FPS))
            
            print(f"✅ Camera opened successfully")
            print(f"   Resolution: {actual_width}x{actual_height}")
            print(f"   FPS: {actual_fps}")
            
            return True
            
        except Exception as e:
            print(f"❌ Error opening camera: {e}")
            return False
    
    def read_frame(self, skip_if_too_fast=False):
        """
        Read a frame from the camera with optional frame skipping.
        
        Args:
            skip_if_too_fast (bool): Skip frames if reading too fast
        
        Returns:
            tuple: (success, frame) where success is bool and frame is numpy array
        """
        if not self.is_open or self.cap is None:
            return False, None
        
        # Check if we should skip this frame
        if skip_if_too_fast:
            current_time = time.time()
            if current_time - self.last_frame_time < self.min_frame_interval:
                if self.frame_buffer is not None:
                    return True, self.frame_buffer.copy()
                return False, None
        
        # Read frame
        ret, frame = self.cap.read()
        
        if ret and frame is not None:
            # Update FPS counter
            self.fps_frame_count += 1
            current_time = time.time()
            elapsed = current_time - self.fps_start_time
            
            if elapsed >= 1.0:  # Update FPS every second
                self.current_fps = self.fps_frame_count / elapsed
                self.fps_frame_count = 0
                self.fps_start_time = current_time
            
            # Update frame buffer and timestamp
            self.frame_buffer = frame
            self.last_frame_time = current_time
        
        return ret, frame
    
    def read_frame_optimized(self):
        """
        Read frame with automatic quality optimization.
        Applies preprocessing suitable for face recognition.
        
        Returns:
            tuple: (success, frame, preprocessed_frame)
        """
        ret, frame = self.read_frame()
        
        if not ret or frame is None:
            return False, None, None
        
        try:
            # Create preprocessed version
            preprocessed = frame.copy()
            
            # Apply slight blur to reduce noise (helps with face detection)
            preprocessed = cv2.GaussianBlur(preprocessed, (3, 3), 0)
            
            # Enhance contrast (helps in poor lighting)
            lab = cv2.cvtColor(preprocessed, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            l = clahe.apply(l)
            preprocessed = cv2.merge([l, a, b])
            preprocessed = cv2.cvtColor(preprocessed, cv2.COLOR_LAB2BGR)
            
            return True, frame, preprocessed
            
        except Exception as e:
            print(f"⚠️  Preprocessing error: {e}")
            return True, frame, frame
    
    def get_fps(self):
        """Get current FPS."""
        return round(self.current_fps, 1)
    
    def close(self):
        """Close camera connection and release resources."""
        if self.cap is not None:
            self.cap.release()
            self.is_open = False
            self.frame_buffer = None
            print("📷 Camera closed")
    
    def is_available(self):
        """Check if camera is available."""
        return self.is_open and self.cap is not None
    
    def get_resolution(self):
        """Get current camera resolution."""
        if not self.is_available():
            return None, None
        
        width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        return width, height
    
    def adjust_brightness(self, brightness_delta):
        """
        Adjust camera brightness.
        
        Args:
            brightness_delta (int): Change in brightness (-100 to 100)
        """
        if not self.is_available():
            return False
        
        try:
            current = self.cap.get(cv2.CAP_PROP_BRIGHTNESS)
            new_brightness = max(0, min(100, current + brightness_delta))
            self.cap.set(cv2.CAP_PROP_BRIGHTNESS, new_brightness)
            return True
        except Exception as e:
            print(f"⚠️  Brightness adjustment failed: {e}")
            return False
    
    def __del__(self):
        """Cleanup when object is destroyed."""
        self.close()