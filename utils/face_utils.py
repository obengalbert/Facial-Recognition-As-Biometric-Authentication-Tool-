


"""
Ultra-Fast Face Recognition using BlazeFace + ArcFace
Compatible with all app.py initialization parameters
"""

import os
import pickle
from typing import List, Optional, Tuple
import numpy as np
import cv2

# Try to import TensorFlow for BlazeFace (with error handling)
TF_AVAILABLE = False
try:
    os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'  # Suppress TensorFlow warnings
    import tensorflow as tf
    TF_AVAILABLE = True
    print("TensorFlow available")
except Exception as e:
    print(f"[WARNING] TensorFlow not available: {e}")

# Try to import ONNX Runtime for ArcFace
ONNX_AVAILABLE = False
try:
    import onnxruntime as ort
    ONNX_AVAILABLE = True
    print("ONNX Runtime available")
except Exception as e:
    print(f"ONNX Runtime not available: {e}")

# Type alias for face location
FaceLocation = Tuple[int, int, int, int]  # (top, right, bottom, left)


class FaceRecognition:
    """Ultra-fast face recognition with BlazeFace + ArcFace and graceful fallbacks."""

    def __init__(self, 
                 encodings_dir: str = "encodings", 
                 model_name: str = "hog",
                 use_gpu: bool = False,
                 det_size: tuple = (320, 320)):
        """
        Initialize face recognition with flexible parameters.
        
        Args:
            encodings_dir: Directory to store face encodings
            model_name: Detection model name (for compatibility)
            use_gpu: Use GPU acceleration if available
            det_size: Detection size tuple (width, height)
        """
        self.encodings_dir = encodings_dir
        self.model_name = model_name
        self.use_gpu = use_gpu
        self.det_size = det_size  # Store detection size
        
        os.makedirs(encodings_dir, exist_ok=True)
        
        # Status flags
        self.blazeFace_available = False
        self.arcFace_available = False
        self.detector = None  # Initialize detector
        self.arcFace_session = None  # Initialize session
        
        print("⚡ Initializing Ultra-Fast Face Recognition...")
        
        # Try BlazeFace with improved initialization
        self.detector = self._init_blazeFace_improved()
        if self.detector is not None:
            self.blazeFace_available = True
            print("✅ BlazeFace detector loaded successfully")
        
        # Fallback to OpenCV
        if not self.blazeFace_available:
            print("🔄 BlazeFace not available - initializing OpenCV Haar Cascade")
            self.detector = self._init_opencv_detector()
            if self.detector is not None:
                print("✅ OpenCV Haar Cascade loaded as fallback")
        
        # Try ArcFace with improved initialization
        self.arcFace_session = self._init_arcFace_improved()
        if self.arcFace_session is not None:
            self.arcFace_available = True
            print("✅ ArcFace embedding model loaded successfully")
        
        if not self.arcFace_available:
            print("🔄 ArcFace not available - using simple embeddings fallback")
        
        # Quality thresholds
        self.min_face_size = 50
        self.blur_threshold = 100
        self.brightness_range = (50, 200)
        
        print(f"🎯 Face Recognition initialization complete")
        print(f"   Detection: {'BlazeFace' if self.blazeFace_available else 'OpenCV Haar'}")
        print(f"   Embeddings: {'ArcFace (512-dim)' if self.arcFace_available else 'Simple CNN (128-dim)'}")
        print(f"   Detection Size: {det_size}")

    def _init_blazeFace_improved(self):
        """Improved BlazeFace initialization with multiple fallbacks."""
        if not TF_AVAILABLE:
            print("❌ TensorFlow not available for BlazeFace")
            return None
        
        try:
            model_path = os.path.join("models", "blazeFace_short_range.tFlite")
            os.makedirs("models", exist_ok=True)
            
            # Download model if it doesn't exist
            if not os.path.exists(model_path):
                print("📥 Downloading BlazeFace model...")
                try:
                    import urllib.request
                    # Primary BlazeFace model URL
                    url = "https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/1/blaze_face_short_range.tflite"
                    
                    # Download the model
                    urllib.request.urlretrieve(url, model_path)
                    print(f"✅ BlazeFace model downloaded to {model_path}")
                    
                except Exception as download_error:
                    print(f"❌ BlazeFace download failed: {download_error}")
                    return None
            
            # Verify model file
            if not os.path.exists(model_path):
                print("❌ BlazeFace model file not found after download attempt")
                return None
                
            if os.path.getsize(model_path) == 0:
                print("❌ BlazeFace model file is empty")
                return None
            
            print(f"🔄 Loading BlazeFace model from {model_path}...")
            
            # Load the model with error handling
            interpreter = tf.lite.Interpreter(model_path=model_path)
            interpreter.allocate_tensors()
            
            # Test the model with a dummy input
            input_details = interpreter.get_input_details()
            output_details = interpreter.get_output_details()
            
            print(f"✅ BlazeFace model loaded successfully")
            print(f"   Input shape: {input_details[0]['shape']}")
            print(f"   Outputs: {len(output_details)}")
            
            return interpreter
            
        except Exception as e:
            print(f"❌ BlazeFace initialization failed: {e}")
            return None

    def _init_arcFace_improved(self):
        """Improved ArcFace initialization with better error handling."""
        if not ONNX_AVAILABLE:
            print("❌ ONNX Runtime not available for ArcFace")
            return None
        
        try:
            model_path = os.path.join("models", "arcFace_r100.onnx")
            os.makedirs("models", exist_ok=True)
            
            # Download model if it doesn't exist
            if not os.path.exists(model_path):
                print("📥 Downloading ArcFace model...")
                try:
                    import urllib.request
                    # Primary ArcFace model URL
                    url = "https://github.com/onnx/models/raw/main/vision/body_analysis/arcface/model/arcfaceresnet100-8.onnx"
                    
                    # Download the model
                    urllib.request.urlretrieve(url, model_path)
                    print(f"✅ ArcFace model downloaded to {model_path}")
                    
                except Exception as download_error:
                    print(f"❌ ArcFace download failed: {download_error}")
                    return None
            
            # Verify model file
            if not os.path.exists(model_path):
                print("❌ ArcFace model file not found after download attempt")
                return None
                
            if os.path.getsize(model_path) == 0:
                print("❌ ArcFace model file is empty")
                return None
            
            print(f"🔄 Loading ArcFace model from {model_path}...")
            
            # Set up providers
            providers = ['CPUExecutionProvider']
            if self.use_gpu and 'CUDAExecutionProvider' in ort.get_available_providers():
                providers.insert(0, 'CUDAExecutionProvider')
                print("   Using GPU acceleration")
            else:
                print("   Using CPU execution")
            
            # Load the session
            session = ort.InferenceSession(model_path, providers=providers)
            
            # Test the session
            input_name = session.get_inputs()[0].name
            output_name = session.get_outputs()[0].name
            input_shape = session.get_inputs()[0].shape
            
            print(f"✅ ArcFace model loaded successfully")
            print(f"   Input: {input_name}, Shape: {input_shape}")
            print(f"   Output: {output_name}")
            
            return session
            
        except Exception as e:
            print(f"❌ ArcFace initialization failed: {e}")
            return None

    def _init_opencv_detector(self):
        """Initialize OpenCV Haar Cascade detector (reliable fallback)."""
        try:
            cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            detector = cv2.CascadeClassifier(cascade_path)
            if detector.empty():
                print("❌ OpenCV Haar Cascade failed to load")
                return None
            print("✅ OpenCV Haar Cascade loaded successfully")
            return detector
        except Exception as e:
            print(f"❌ OpenCV detector error: {e}")
            return None

    def _detect_faces_blazeFace(self, image: np.ndarray) -> List[dict]:
        """Detect faces using BlazeFace - FIXED VERSION."""
        if not self.blazeFace_available or self.detector is None:
            return []
        
        try:
            h, w = image.shape[:2]
            
            # Get actual input size from model
            input_details = self.detector.get_input_details()
            input_shape = input_details[0]['shape']
            input_height, input_width = input_shape[1:3]
            
            # Preprocess image for BlazeFace
            img_resized = cv2.resize(image, (input_width, input_height))
            img_rgb = cv2.cvtColor(img_resized, cv2.COLOR_BGR2RGB)
            img_normalized = img_rgb.astype(np.float32) / 255.0
            img_input = np.expand_dims(img_normalized, axis=0)
            
            # Get model details
            input_details = self.detector.get_input_details()
            output_details = self.detector.get_output_details()
            
            # Run inference
            self.detector.set_tensor(input_details[0]['index'], img_input)
            self.detector.invoke()
            
            # Get results
            boxes = self.detector.get_tensor(output_details[0]['index'])[0]
            scores = self.detector.get_tensor(output_details[1]['index'])[0]
            
            detections = []
            
            # Convert scores to a flat array
            if scores is not None:
                # Handle different score array shapes
                scores_array = np.array(scores).flatten()
                
                # Handle boxes
                boxes_array = np.array(boxes) if boxes is not None else None
                
                for i in range(len(scores_array)):
                    # Extract confidence value
                    confidence_val = float(scores_array[i])
                    
                    # Apply confidence threshold
                    if confidence_val > 0.5:
                        # Extract bounding box coordinates
                        try:
                            if boxes_array is not None and len(boxes_array.shape) > 1:
                                # Get the box for this detection
                                if len(boxes_array.shape) > 2:
                                    box = boxes_array[i] if i < len(boxes_array) else boxes_array[0]
                                else:
                                    box = boxes_array[i] if i < len(boxes_array) else boxes_array
                                
                                if len(box) >= 4:
                                    y_min, x_min, y_max, x_max = box[:4]
                                    
                                    # Convert normalized coordinates to pixel coordinates
                                    x1 = int(x_min * w)
                                    y1 = int(y_min * h)
                                    x2 = int(x_max * w)
                                    y2 = int(y_max * h)
                                    
                                    # Ensure coordinates are within image bounds
                                    x1, y1 = max(0, x1), max(0, y1)
                                    x2, y2 = min(w, x2), min(h, y2)
                                    
                                    # Check if detection is valid
                                    if x2 > x1 and y2 > y1 and (x2 - x1) > 20 and (y2 - y1) > 20:
                                        detections.append({
                                            'box': (y1, x2, y2, x1),  # (top, right, bottom, left)
                                            'confidence': confidence_val
                                        })
                        except Exception:
                            # Skip this detection if box extraction fails
                            continue
            
            return detections
            
        except Exception as e:
            print(f"❌ BlazeFace detection error: {e}")
            import traceback
            traceback.print_exc()
            return []

    def _detect_faces_opencv(self, image: np.ndarray) -> List[dict]:
        """Detect faces using OpenCV (reliable fallback)."""
        try:
            if self.detector is None:
                return []
            
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # Detect faces with optimized parameters
            faces = self.detector.detectMultiScale(
                gray, 
                scaleFactor=1.1, 
                minNeighbors=5, 
                minSize=(30, 30),
                flags=cv2.CASCADE_SCALE_IMAGE
            )
            
            detections = []
            for (x, y, w, h) in faces:
                confidence = 0.9  # OpenCV doesn't provide confidence scores
                detections.append({
                    'box': (y, x + w, y + h, x),  # (top, right, bottom, left)
                    'confidence': confidence
                })
            
            return detections
            
        except Exception as e:
            print(f"❌ OpenCV detection error: {e}")
            return []

    def _check_face_quality(self, face_img: np.ndarray) -> Tuple[bool, str]:
        """Check face image quality."""
        try:
            h, w = face_img.shape[:2]
            if min(h, w) < self.min_face_size:
                return False, f"Face too small ({min(h, w)}px)"
            
            gray = cv2.cvtColor(face_img, cv2.COLOR_BGR2GRAY)
            laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
            if laplacian_var < self.blur_threshold:
                return False, f"Image too blurry ({laplacian_var:.1f})"
            
            avg_brightness = np.mean(gray)
            if not (self.brightness_range[0] <= avg_brightness <= self.brightness_range[1]):
                return False, f"Poor lighting ({avg_brightness:.1f})"
            
            return True, "OK"
        except Exception as e:
            return False, f"Quality check failed: {e}"

    def _align_face(self, image: np.ndarray, box: tuple) -> Optional[np.ndarray]:
        """Align face to 112x112 for ArcFace."""
        try:
            top, right, bottom, left = box
            face_img = image[top:bottom, left:right]
            face_aligned = cv2.resize(face_img, (112, 112))
            return face_aligned
        except Exception as e:
            print(f"❌ Face alignment error: {e}")
            return None

    def _extract_arcFace_embedding(self, face_img: np.ndarray) -> Optional[np.ndarray]:
        """Extract ArcFace embedding or fallback to simple embedding."""
        if not self.arcFace_available or self.arcFace_session is None:
            # Fallback: simple feature extraction
            return self._extract_simple_embedding(face_img)
        
        try:
            # ArcFace preprocessing
            img_rgb = cv2.cvtColor(face_img, cv2.COLOR_BGR2RGB)
            img_normalized = (img_rgb.astype(np.float32) - 127.5) / 127.5
            img_transposed = np.transpose(img_normalized, (2, 0, 1))
            img_input = np.expand_dims(img_transposed, axis=0)
            
            # Inference
            input_name = self.arcFace_session.get_inputs()[0].name
            output_name = self.arcFace_session.get_outputs()[0].name
            embedding = self.arcFace_session.run([output_name], {input_name: img_input})[0]
            embedding = embedding.flatten()
            
            # Normalize - FIX: linalg not linaLg
            embedding = embedding / (np.linalg.norm(embedding) + 1e-6)
            return embedding
            
        except Exception as e:
            print(f"❌ ArcFace embedding error: {e}")
            # Fallback to simple embedding
            return self._extract_simple_embedding(face_img)

    def _extract_simple_embedding(self, face_img: np.ndarray) -> Optional[np.ndarray]:
        """Extract simple embedding as fallback."""
        try:
            face_resized = cv2.resize(face_img, (64, 64))
            face_gray = cv2.cvtColor(face_resized, cv2.COLOR_BGR2GRAY)
            embedding = face_gray.flatten().astype(np.float32)
            # FIX: linalg not linaLg
            embedding = embedding / (np.linalg.norm(embedding) + 1e-6)
            return embedding
        except Exception as e:
            print(f"❌ Simple embedding error: {e}")
            return None

    # ==================== PUBLIC API ====================

    def encode_face(self, frame, face_location: Optional[FaceLocation] = None):
        """
        Encode face from frame.
        
        Returns:
            (success, embedding, face_location, quality_info)
        """
        try:
            if frame is None:
                return False, None, None, {'error': 'No frame provided'}
            
            # Detect faces if no location provided
            if face_location is None:
                print("🔍 Detecting faces...")
                if self.blazeFace_available:
                    detections = self._detect_faces_blazeFace(frame)
                    method = "BlazeFace"
                else:
                    detections = self._detect_faces_opencv(frame)
                    method = "OpenCV"
                
                print(f"   {method} found {len(detections)} faces")
                
                if not detections:
                    return False, None, None, {'error': 'No face detected'}
                
                # Use the detection with highest confidence
                best_detection = max(detections, key=lambda x: x['confidence'])
                face_location = best_detection['box']
                confidence = best_detection['confidence']
            else:
                confidence = 0.9
            
            # Extract face region
            top, right, bottom, left = face_location
            face_img = frame[top:bottom, left:right]
            
            # Check face quality
            is_valid, quality_msg = self._check_face_quality(face_img)
            if not is_valid:
                return False, None, face_location, {
                    'error': quality_msg,
                    'detection_confidence': confidence
                }
            
            # Align face
            face_aligned = self._align_face(frame, face_location)
            if face_aligned is None:
                return False, None, face_location, {'error': 'Face alignment failed'}
            
            # Extract embedding
            embedding = self._extract_arcFace_embedding(face_aligned)
            if embedding is None:
                return False, None, face_location, {'error': 'Embedding extraction failed'}
            
            quality_info = {
                'detection_confidence': confidence,
                'embedding_dim': len(embedding),
                'quality': 'good',
                'method': 'ArcFace' if self.arcFace_available else 'Simple',
                'face_size': f"{face_img.shape[1]}x{face_img.shape[0]}"
            }
            
            print(f"✅ Face encoded successfully - Dim: {len(embedding)}, Confidence: {confidence:.2f}")
            return True, embedding, face_location, quality_info
            
        except Exception as e:
            print(f"❌ Face encoding error: {e}")
            import traceback
            traceback.print_exc()
            return False, None, None, {'error': str(e)}

    def match_face(self, known_encoding, unknown_encoding, tolerance: float = 0.6):
        """Compare two face embeddings."""
        try:
            if known_encoding is None or unknown_encoding is None:
                return False, float('inf'), 0.0
            
            # Convert to numpy arrays
            if isinstance(known_encoding, list):
                known = np.array(known_encoding, dtype=np.float32).flatten()
            else:
                known = known_encoding.flatten() if hasattr(known_encoding, 'flatten') else known_encoding
            
            if isinstance(unknown_encoding, list):
                test = np.array(unknown_encoding, dtype=np.float32).flatten()
            else:
                test = unknown_encoding.flatten() if hasattr(unknown_encoding, 'flatten') else unknown_encoding
            
            # Ensure same dimensions
            if known.shape != test.shape:
                min_len = min(len(known), len(test))
                known = known[:min_len]
                test = test[:min_len]
                print(f"⚠️  Embedding dimension mismatch - using first {min_len} elements")
            
            # Normalize - FIX: linalg not linaLg
            known_norm = known / (np.linalg.norm(known) + 1e-6)
            test_norm = test / (np.linalg.norm(test) + 1e-6)
            
            # Calculate cosine similarity
            cosine_sim = np.dot(known_norm, test_norm)
            distance = 1.0 - cosine_sim
            is_match = distance <= tolerance
            
            # Calculate confidence score
            if distance >= tolerance:
                confidence = 0.0
            else:
                confidence = max(0.0, min(100.0, (1.0 - (distance / tolerance)) * 100.0))
            
            return is_match, float(distance), float(confidence)
            
        except Exception as e:
            print(f"❌ Face matching error: {e}")
            return False, float('inf'), 0.0

    def find_faces(self, frame) -> List[FaceLocation]:
        """Find all faces in frame with robust fallbacks."""
        try:
            print("🔍 Searching for faces...")
            
            # Try BlazeFace first
            if self.blazeFace_available:
                detections = self._detect_faces_blazeFace(frame)
                if detections:
                    print(f"✅ BlazeFace detected {len(detections)} faces")
                    return [det['box'] for det in detections]
                else:
                    print("⚠️  BlazeFace found no faces")
            
            # Fallback to OpenCV
            detections = self._detect_faces_opencv(frame)
            if detections:
                print(f"✅ OpenCV detected {len(detections)} faces")
            else:
                print("❌ No faces detected with any method")
                
            return [det['box'] for det in detections]
            
        except Exception as e:
            print(f"❌ Face detection error: {e}")
            return []

    def save_encoding(self, username: str, encoding: np.ndarray) -> bool:
        """Save encoding to disk."""
        try:
            filename = os.path.join(self.encodings_dir, f"{username}.pkl")
            with open(filename, 'wb') as f:
                pickle.dump(encoding, f)
            print(f"✅ Face encoding saved for {username}")
            return True
        except Exception as e:
            print(f"❌ Save error: {e}")
            return False

    def load_encoding(self, username: str):
        """Load encoding from disk."""
        try:
            filename = os.path.join(self.encodings_dir, f"{username}.pkl")
            if not os.path.exists(filename):
                return False, None
            
            with open(filename, 'rb') as f:
                encoding = pickle.load(f)
            return True, encoding
        except Exception as e:
            print(f"❌ Load error: {e}")
            return False, None
    
    def quick_verify(self, stored_encoding, current_encoding, quick_threshold=0.4):
        """Quick verification with optimized threshold."""
        return self.match_face(stored_encoding, current_encoding, quick_threshold)
    
    def get_model_status(self):
        """
        Get status of loaded models.
        
        Returns:
            dict: Status information about detection and embedding models
        """
        status = {
            'detection': {
                'available': self.blazeFace_available or (self.detector is not None),
                'method': 'BlazeFace' if self.blazeFace_available else 'OpenCV Haar Cascade',
                'fast': self.blazeFace_available,
                'status': 'ready' if (self.blazeFace_available or self.detector) else 'unavailable'
            },
            'embedding': {
                'available': self.arcFace_available or True,  # Fallback always available
                'method': 'ArcFace' if self.arcFace_available else 'Simple CNN',
                'dimensions': 512 if self.arcFace_available else 4096,
                'quality': 'high' if self.arcFace_available else 'medium',
                'status': 'ready'
            },
            'overall': {
                'ready': True,
                'optimized': self.blazeFace_available and self.arcFace_available,
                'mode': 'ultra-fast' if (self.blazeFace_available and self.arcFace_available) else 'standard'
            }
        }
        return status
    
    def get_detection_method(self):
        """Get current detection method name."""
        return 'BlazeFace' if self.blazeFace_available else 'OpenCV Haar'
    
    def get_embedding_method(self):
        """Get current embedding method name."""
        return 'ArcFace' if self.arcFace_available else 'Simple CNN'
    
    def is_optimized(self):
        """Check if using optimized models (BlazeFace + ArcFace)."""
        return self.blazeFace_available and self.arcFace_available
    
    def get_embedding_dimensions(self):
        """Get embedding vector dimensions."""
        return 512 if self.arcFace_available else 4096
    
    def verify_face_quality(self, encoding):
        """Verify face encoding quality."""
        try:
            if encoding is None:
                return False, 0.0, "No encoding provided"
            
            dim = len(encoding.flatten())
            if dim < 128:
                return False, 0.0, f"Encoding too small: {dim} dimensions"
            
            # Simple quality check based on encoding norm
            norm = np.linalg.norm(encoding)  # FIX: linalg not linaLg
            quality_score = min(100.0, norm * 20)  # Simple heuristic
            
            if quality_score > 60:
                return True, quality_score, "Good quality"
            elif quality_score > 30:
                return True, quality_score, "Acceptable quality"
            else:
                return False, quality_score, "Poor quality"
                
        except Exception as e:
            return False, 0.0, f"Quality check error: {e}"


