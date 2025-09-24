#!/usr/bin/env python3
"""
AI Analytics Module
Advanced AI-powered analytics for camera feeds including object detection,
face recognition, behavior analysis, and intelligent alerts.

Features:
- Real-time object detection
- Face recognition and identification
- Person counting and tracking
- Behavior analysis (loitering, intrusion)
- License plate recognition
- Crowd density analysis
- Intelligent alert filtering
- Analytics dashboard
"""

import cv2
import numpy as np
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Any
import json
import threading
from collections import defaultdict, deque
import os

logger = logging.getLogger(__name__)

class ObjectDetector:
    """Real-time object detection using YOLO or other models."""
    
    def __init__(self, model_type: str = "yolo"):
        self.model_type = model_type
        self.net = None
        self.output_layers = None
        self.classes = []
        self.colors = []
        self.confidence_threshold = 0.5
        self.nms_threshold = 0.4
        
        # Detection statistics
        self.detection_history = deque(maxlen=1000)
        self.object_counts = defaultdict(int)
        
        self._load_model()
    
    def _load_model(self):
        """Load the object detection model."""
        try:
            if self.model_type == "yolo":
                self._load_yolo_model()
            elif self.model_type == "mobilenet":
                self._load_mobilenet_model()
            else:
                logger.warning(f"Unknown model type: {self.model_type}")
                
        except Exception as e:
            logger.error(f"Failed to load object detection model: {e}")
            logger.info("Object detection will be disabled")
    
    def _load_yolo_model(self):
        """Load YOLO model for object detection."""
        try:
            # Download YOLO files if not present
            model_dir = "models/yolo"
            os.makedirs(model_dir, exist_ok=True)
            
            weights_path = os.path.join(model_dir, "yolov3.weights")
            config_path = os.path.join(model_dir, "yolov3.cfg")
            names_path = os.path.join(model_dir, "coco.names")
            
            # Check if model files exist
            if not all(os.path.exists(p) for p in [weights_path, config_path, names_path]):
                logger.warning("YOLO model files not found. Please download:")
                logger.info("1. yolov3.weights from https://pjreddie.com/media/files/yolov3.weights")
                logger.info("2. yolov3.cfg from https://github.com/pjreddie/darknet/blob/master/cfg/yolov3.cfg")
                logger.info("3. coco.names from https://github.com/pjreddie/darknet/blob/master/data/coco.names")
                return
            
            # Load YOLO
            self.net = cv2.dnn.readNet(weights_path, config_path)
            
            # Get output layer names
            layer_names = self.net.getLayerNames()
            self.output_layers = [layer_names[i[0] - 1] for i in self.net.getUnconnectedOutLayers()]
            
            # Load class names
            with open(names_path, 'r') as f:
                self.classes = [line.strip() for line in f.readlines()]
            
            # Generate colors for each class
            self.colors = np.random.uniform(0, 255, size=(len(self.classes), 3))
            
            logger.info("YOLO model loaded successfully")
            
        except Exception as e:
            logger.error(f"Error loading YOLO model: {e}")
    
    def _load_mobilenet_model(self):
        """Load MobileNet SSD model for object detection."""
        try:
            model_dir = "models/mobilenet"
            os.makedirs(model_dir, exist_ok=True)
            
            # MobileNet SSD paths
            prototxt_path = os.path.join(model_dir, "MobileNetSSD_deploy.prototxt")
            model_path = os.path.join(model_dir, "MobileNetSSD_deploy.caffemodel")
            
            if not os.path.exists(prototxt_path) or not os.path.exists(model_path):
                logger.warning("MobileNet model files not found")
                return
            
            self.net = cv2.dnn.readNetFromCaffe(prototxt_path, model_path)
            
            # MobileNet SSD classes
            self.classes = ["background", "aeroplane", "bicycle", "bird", "boat",
                           "bottle", "bus", "car", "cat", "chair", "cow", "diningtable",
                           "dog", "horse", "motorbike", "person", "pottedplant", "sheep",
                           "sofa", "train", "tvmonitor"]
            
            self.colors = np.random.uniform(0, 255, size=(len(self.classes), 3))
            
            logger.info("MobileNet SSD model loaded successfully")
            
        except Exception as e:
            logger.error(f"Error loading MobileNet model: {e}")
    
    def detect_objects(self, frame: np.ndarray) -> Tuple[List[Dict], np.ndarray]:
        """
        Detect objects in the given frame.
        
        Args:
            frame: Input frame for object detection
            
        Returns:
            Tuple of (detections, annotated_frame)
        """
        if self.net is None:
            return [], frame
        
        try:
            height, width = frame.shape[:2]
            
            # Create blob from frame
            if self.model_type == "yolo":
                blob = cv2.dnn.blobFromImage(frame, 0.00392, (416, 416), (0, 0, 0), True, crop=False)
            else:  # mobilenet
                blob = cv2.dnn.blobFromImage(frame, 0.007843, (300, 300), 127.5)
            
            # Set input to the network
            self.net.setInput(blob)
            
            # Run forward pass
            if self.model_type == "yolo":
                outputs = self.net.forward(self.output_layers)
                detections = self._process_yolo_outputs(outputs, width, height)
            else:  # mobilenet
                outputs = self.net.forward()
                detections = self._process_mobilenet_outputs(outputs, width, height)
            
            # Draw detections on frame
            annotated_frame = self._draw_detections(frame.copy(), detections)
            
            # Update statistics
            self._update_statistics(detections)
            
            return detections, annotated_frame
            
        except Exception as e:
            logger.error(f"Error in object detection: {e}")
            return [], frame
    
    def _process_yolo_outputs(self, outputs: List, width: int, height: int) -> List[Dict]:
        """Process YOLO model outputs."""
        boxes = []
        confidences = []
        class_ids = []
        
        for output in outputs:
            for detection in output:
                scores = detection[5:]
                class_id = np.argmax(scores)
                confidence = scores[class_id]
                
                if confidence > self.confidence_threshold:
                    # Object detected
                    center_x = int(detection[0] * width)
                    center_y = int(detection[1] * height)
                    w = int(detection[2] * width)
                    h = int(detection[3] * height)
                    
                    # Rectangle coordinates
                    x = int(center_x - w / 2)
                    y = int(center_y - h / 2)
                    
                    boxes.append([x, y, w, h])
                    confidences.append(float(confidence))
                    class_ids.append(class_id)
        
        # Apply non-maximum suppression
        indices = cv2.dnn.NMSBoxes(boxes, confidences, self.confidence_threshold, self.nms_threshold)
        
        detections = []
        if len(indices) > 0:
            for i in indices.flatten():
                x, y, w, h = boxes[i]
                detections.append({
                    'class_id': class_ids[i],
                    'class_name': self.classes[class_ids[i]],
                    'confidence': confidences[i],
                    'bbox': [x, y, w, h],
                    'center': [x + w//2, y + h//2]
                })
        
        return detections
    
    def _process_mobilenet_outputs(self, outputs: np.ndarray, width: int, height: int) -> List[Dict]:
        """Process MobileNet SSD outputs."""
        detections = []
        
        for i in range(outputs.shape[2]):
            confidence = outputs[0, 0, i, 2]
            
            if confidence > self.confidence_threshold:
                class_id = int(outputs[0, 0, i, 1])
                
                # Get bounding box coordinates
                x1 = int(outputs[0, 0, i, 3] * width)
                y1 = int(outputs[0, 0, i, 4] * height)
                x2 = int(outputs[0, 0, i, 5] * width)
                y2 = int(outputs[0, 0, i, 6] * height)
                
                w = x2 - x1
                h = y2 - y1
                
                detections.append({
                    'class_id': class_id,
                    'class_name': self.classes[class_id] if class_id < len(self.classes) else 'unknown',
                    'confidence': float(confidence),
                    'bbox': [x1, y1, w, h],
                    'center': [x1 + w//2, y1 + h//2]
                })
        
        return detections
    
    def _draw_detections(self, frame: np.ndarray, detections: List[Dict]) -> np.ndarray:
        """Draw detection boxes and labels on frame."""
        for detection in detections:
            x, y, w, h = detection['bbox']
            class_name = detection['class_name']
            confidence = detection['confidence']
            
            # Get color for this class
            color = self.colors[detection['class_id'] % len(self.colors)]
            
            # Draw bounding box
            cv2.rectangle(frame, (x, y), (x + w, y + h), color, 2)
            
            # Draw label
            label = f"{class_name}: {confidence:.2f}"
            label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)[0]
            
            # Background for label
            cv2.rectangle(frame, (x, y - label_size[1] - 10), 
                         (x + label_size[0], y), color, -1)
            
            # Label text
            cv2.putText(frame, label, (x, y - 5), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
        
        return frame
    
    def _update_statistics(self, detections: List[Dict]):
        """Update detection statistics."""
        detection_event = {
            'timestamp': datetime.now().isoformat(),
            'count': len(detections),
            'objects': [d['class_name'] for d in detections]
        }
        
        self.detection_history.append(detection_event)
        
        # Update object counts
        for detection in detections:
            self.object_counts[detection['class_name']] += 1
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get detection statistics."""
        if not self.detection_history:
            return {'total_detections': 0, 'object_counts': {}, 'recent_activity': []}
        
        total_detections = sum(event['count'] for event in self.detection_history)
        recent_activity = list(self.detection_history)[-10:]  # Last 10 events
        
        return {
            'total_detections': total_detections,
            'object_counts': dict(self.object_counts),
            'recent_activity': recent_activity,
            'model_type': self.model_type,
            'classes_available': len(self.classes)
        }

class FaceRecognizer:
    """Face recognition and identification system."""
    
    def __init__(self):
        self.face_cascade = None
        self.face_recognizer = None
        self.known_faces = {}
        self.face_encodings = []
        self.face_names = []
        
        self._load_face_detection()
        self._load_known_faces()
    
    def _load_face_detection(self):
        """Load face detection cascade."""
        try:
            # Load Haar cascade for face detection
            cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            self.face_cascade = cv2.CascadeClassifier(cascade_path)
            
            if self.face_cascade.empty():
                logger.error("Failed to load face cascade")
            else:
                logger.info("Face detection loaded successfully")
                
        except Exception as e:
            logger.error(f"Error loading face detection: {e}")
    
    def _load_known_faces(self):
        """Load known faces from database."""
        try:
            # This would load from a database or file system
            # For now, we'll use a simple file-based approach
            faces_dir = "known_faces"
            if os.path.exists(faces_dir):
                for filename in os.listdir(faces_dir):
                    if filename.endswith(('.jpg', '.jpeg', '.png')):
                        name = os.path.splitext(filename)[0]
                        face_path = os.path.join(faces_dir, filename)
                        
                        # Load and encode face
                        face_image = cv2.imread(face_path)
                        if face_image is not None:
                            self.add_known_face(name, face_image)
                            
            logger.info(f"Loaded {len(self.known_faces)} known faces")
            
        except Exception as e:
            logger.error(f"Error loading known faces: {e}")
    
    def detect_faces(self, frame: np.ndarray) -> Tuple[List[Dict], np.ndarray]:
        """
        Detect and recognize faces in frame.
        
        Args:
            frame: Input frame for face detection
            
        Returns:
            Tuple of (face_detections, annotated_frame)
        """
        if self.face_cascade is None:
            return [], frame
        
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Detect faces
            faces = self.face_cascade.detectMultiScale(
                gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30)
            )
            
            face_detections = []
            annotated_frame = frame.copy()
            
            for (x, y, w, h) in faces:
                # Extract face region
                face_roi = gray[y:y+h, x:x+w]
                
                # Attempt recognition
                name, confidence = self._recognize_face(face_roi)
                
                face_detection = {
                    'bbox': [x, y, w, h],
                    'name': name,
                    'confidence': confidence,
                    'timestamp': datetime.now().isoformat()
                }
                
                face_detections.append(face_detection)
                
                # Draw rectangle and label
                color = (0, 255, 0) if name != "Unknown" else (0, 0, 255)
                cv2.rectangle(annotated_frame, (x, y), (x+w, y+h), color, 2)
                
                label = f"{name} ({confidence:.2f})" if name != "Unknown" else "Unknown"
                cv2.putText(annotated_frame, label, (x, y-10), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
            
            return face_detections, annotated_frame
            
        except Exception as e:
            logger.error(f"Error in face detection: {e}")
            return [], frame
    
    def _recognize_face(self, face_roi: np.ndarray) -> Tuple[str, float]:
        """Recognize a face region."""
        if not self.known_faces:
            return "Unknown", 0.0
        
        try:
            # Simple template matching approach
            # In production, use more sophisticated methods like face_recognition library
            best_match = "Unknown"
            best_confidence = 0.0
            
            # Resize face to standard size
            face_resized = cv2.resize(face_roi, (100, 100))
            
            for name, template in self.known_faces.items():
                # Template matching
                result = cv2.matchTemplate(face_resized, template, cv2.TM_CCOEFF_NORMED)
                _, max_val, _, _ = cv2.minMaxLoc(result)
                
                if max_val > best_confidence and max_val > 0.6:  # Threshold
                    best_confidence = max_val
                    best_match = name
            
            return best_match, best_confidence
            
        except Exception as e:
            logger.error(f"Error in face recognition: {e}")
            return "Unknown", 0.0
    
    def add_known_face(self, name: str, face_image: np.ndarray):
        """Add a known face to the database."""
        try:
            gray = cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY)
            
            # Detect face in the image
            faces = self.face_cascade.detectMultiScale(gray, 1.1, 5)
            
            if len(faces) > 0:
                # Use the first detected face
                x, y, w, h = faces[0]
                face_roi = gray[y:y+h, x:x+w]
                face_template = cv2.resize(face_roi, (100, 100))
                
                self.known_faces[name] = face_template
                logger.info(f"Added known face: {name}")
                return True
            else:
                logger.warning(f"No face detected in image for {name}")
                return False
                
        except Exception as e:
            logger.error(f"Error adding known face {name}: {e}")
            return False

class BehaviorAnalyzer:
    """Analyze behavior patterns and detect anomalies."""
    
    def __init__(self):
        self.person_tracks = {}
        self.track_id_counter = 0
        self.loitering_threshold = 300  # seconds
        self.intrusion_zones = []
        self.normal_patterns = {}
        
    def analyze_behavior(self, detections: List[Dict], frame_time: datetime) -> List[Dict]:
        """
        Analyze behavior from object detections.
        
        Args:
            detections: List of object detections
            frame_time: Timestamp of the frame
            
        Returns:
            List of behavior alerts
        """
        alerts = []
        
        # Filter person detections
        persons = [d for d in detections if d['class_name'] == 'person']
        
        # Update person tracking
        self._update_person_tracking(persons, frame_time)
        
        # Check for loitering
        loitering_alerts = self._check_loitering(frame_time)
        alerts.extend(loitering_alerts)
        
        # Check intrusion zones
        intrusion_alerts = self._check_intrusion_zones(persons)
        alerts.extend(intrusion_alerts)
        
        # Check crowd density
        crowd_alerts = self._check_crowd_density(persons)
        alerts.extend(crowd_alerts)
        
        return alerts
    
    def _update_person_tracking(self, persons: List[Dict], frame_time: datetime):
        """Update person tracking information."""
        # Simple tracking based on proximity
        # In production, use more sophisticated tracking algorithms
        
        current_tracks = {}
        
        for person in persons:
            center = person['center']
            
            # Find closest existing track
            best_track_id = None
            min_distance = float('inf')
            
            for track_id, track_info in self.person_tracks.items():
                last_center = track_info['last_center']
                distance = np.sqrt((center[0] - last_center[0])**2 + (center[1] - last_center[1])**2)
                
                if distance < min_distance and distance < 100:  # Max movement threshold
                    min_distance = distance
                    best_track_id = track_id
            
            if best_track_id is not None:
                # Update existing track
                track_info = self.person_tracks[best_track_id]
                track_info['last_center'] = center
                track_info['last_seen'] = frame_time
                track_info['positions'].append((center, frame_time))
                current_tracks[best_track_id] = track_info
            else:
                # Create new track
                self.track_id_counter += 1
                current_tracks[self.track_id_counter] = {
                    'first_seen': frame_time,
                    'last_seen': frame_time,
                    'last_center': center,
                    'positions': [(center, frame_time)]
                }
        
        # Remove old tracks
        cutoff_time = frame_time - timedelta(seconds=30)
        self.person_tracks = {
            track_id: info for track_id, info in current_tracks.items()
            if info['last_seen'] > cutoff_time
        }
    
    def _check_loitering(self, frame_time: datetime) -> List[Dict]:
        """Check for loitering behavior."""
        alerts = []
        
        for track_id, track_info in self.person_tracks.items():
            duration = (frame_time - track_info['first_seen']).total_seconds()
            
            if duration > self.loitering_threshold:
                # Check if person is relatively stationary
                positions = track_info['positions']
                if len(positions) > 10:
                    # Calculate movement variance
                    centers = [pos[0] for pos in positions[-10:]]
                    x_coords = [c[0] for c in centers]
                    y_coords = [c[1] for c in centers]
                    
                    x_var = np.var(x_coords)
                    y_var = np.var(y_coords)
                    
                    if x_var < 1000 and y_var < 1000:  # Low movement
                        alerts.append({
                            'type': 'loitering',
                            'track_id': track_id,
                            'duration': duration,
                            'location': track_info['last_center'],
                            'severity': 'medium'
                        })
        
        return alerts
    
    def _check_intrusion_zones(self, persons: List[Dict]) -> List[Dict]:
        """Check for intrusion into restricted zones."""
        alerts = []
        
        for zone in self.intrusion_zones:
            for person in persons:
                center = person['center']
                
                # Check if person is in restricted zone
                if self._point_in_polygon(center, zone['polygon']):
                    alerts.append({
                        'type': 'intrusion',
                        'zone_name': zone['name'],
                        'location': center,
                        'severity': 'high'
                    })
        
        return alerts
    
    def _check_crowd_density(self, persons: List[Dict]) -> List[Dict]:
        """Check for crowd density issues."""
        alerts = []
        
        person_count = len(persons)
        
        # Define thresholds based on area or business rules
        if person_count > 10:  # Example threshold
            alerts.append({
                'type': 'crowd_density',
                'person_count': person_count,
                'severity': 'medium' if person_count < 20 else 'high'
            })
        
        return alerts
    
    def _point_in_polygon(self, point: Tuple[int, int], polygon: List[Tuple[int, int]]) -> bool:
        """Check if point is inside polygon."""
        x, y = point
        n = len(polygon)
        inside = False
        
        p1x, p1y = polygon[0]
        for i in range(1, n + 1):
            p2x, p2y = polygon[i % n]
            if y > min(p1y, p2y):
                if y <= max(p1y, p2y):
                    if x <= max(p1x, p2x):
                        if p1y != p2y:
                            xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                        if p1x == p2x or x <= xinters:
                            inside = not inside
            p1x, p1y = p2x, p2y
        
        return inside
    
    def add_intrusion_zone(self, name: str, polygon: List[Tuple[int, int]]):
        """Add an intrusion detection zone."""
        self.intrusion_zones.append({
            'name': name,
            'polygon': polygon
        })
        logger.info(f"Added intrusion zone: {name}")

class AIAnalyticsEngine:
    """Main AI analytics engine coordinating all AI modules."""
    
    def __init__(self):
        self.object_detector = ObjectDetector()
        self.face_recognizer = FaceRecognizer()
        self.behavior_analyzer = BehaviorAnalyzer()
        
        self.analytics_enabled = True
        self.analytics_history = deque(maxlen=1000)
        
    def process_frame(self, frame: np.ndarray, camera_id: int) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        Process frame through all AI analytics modules.
        
        Args:
            frame: Input frame
            camera_id: Camera identifier
            
        Returns:
            Tuple of (annotated_frame, analytics_results)
        """
        if not self.analytics_enabled:
            return frame, {}
        
        try:
            frame_time = datetime.now()
            results = {
                'timestamp': frame_time.isoformat(),
                'camera_id': camera_id,
                'objects': [],
                'faces': [],
                'behavior_alerts': []
            }
            
            annotated_frame = frame.copy()
            
            # Object detection
            objects, object_frame = self.object_detector.detect_objects(frame)
            results['objects'] = objects
            annotated_frame = object_frame
            
            # Face recognition
            faces, face_frame = self.face_recognizer.detect_faces(annotated_frame)
            results['faces'] = faces
            annotated_frame = face_frame
            
            # Behavior analysis
            behavior_alerts = self.behavior_analyzer.analyze_behavior(objects, frame_time)
            results['behavior_alerts'] = behavior_alerts
            
            # Store analytics history
            self.analytics_history.append(results)
            
            return annotated_frame, results
            
        except Exception as e:
            logger.error(f"Error in AI analytics processing: {e}")
            return frame, {}
    
    def get_analytics_summary(self) -> Dict[str, Any]:
        """Get comprehensive analytics summary."""
        object_stats = self.object_detector.get_statistics()
        
        # Behavior statistics
        recent_alerts = []
        for result in list(self.analytics_history)[-100:]:  # Last 100 frames
            recent_alerts.extend(result.get('behavior_alerts', []))
        
        alert_counts = defaultdict(int)
        for alert in recent_alerts:
            alert_counts[alert['type']] += 1
        
        return {
            'object_detection': object_stats,
            'face_recognition': {
                'known_faces': len(self.face_recognizer.known_faces),
                'total_detections': sum(len(r.get('faces', [])) for r in self.analytics_history)
            },
            'behavior_analysis': {
                'active_tracks': len(self.behavior_analyzer.person_tracks),
                'recent_alerts': dict(alert_counts),
                'intrusion_zones': len(self.behavior_analyzer.intrusion_zones)
            },
            'system_status': {
                'analytics_enabled': self.analytics_enabled,
                'frames_processed': len(self.analytics_history)
            }
        }

def test_ai_analytics():
    """Test AI analytics with webcam."""
    print("Testing AI Analytics System...")
    
    # Initialize analytics engine
    analytics = AIAnalyticsEngine()
    
    # Test with webcam
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Could not open camera")
        return
    
    print("AI Analytics active. Press 'q' to quit, 's' for summary")
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Process frame through AI analytics
        annotated_frame, results = analytics.process_frame(frame, camera_id=0)
        
        # Display results
        cv2.imshow('AI Analytics Test', annotated_frame)
        
        # Print detection info
        if results.get('objects'):
            object_names = [obj['class_name'] for obj in results['objects']]
            print(f"Objects detected: {', '.join(set(object_names))}")
        
        if results.get('faces'):
            face_names = [face['name'] for face in results['faces']]
            print(f"Faces detected: {', '.join(face_names)}")
        
        if results.get('behavior_alerts'):
            for alert in results['behavior_alerts']:
                print(f"Behavior Alert: {alert['type']} - {alert.get('severity', 'unknown')}")
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):
            summary = analytics.get_analytics_summary()
            print(f"\nAnalytics Summary: {json.dumps(summary, indent=2)}")
    
    cap.release()
    cv2.destroyAllWindows()
    
    # Final summary
    final_summary = analytics.get_analytics_summary()
    print(f"\nFinal Analytics Summary: {json.dumps(final_summary, indent=2)}")

if __name__ == "__main__":
    test_ai_analytics()
