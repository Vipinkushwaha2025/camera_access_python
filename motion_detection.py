#!/usr/bin/env python3
"""
Motion Detection Module
Advanced motion detection and alert system for camera monitoring.

Features:
- Background subtraction for motion detection
- Configurable sensitivity levels
- Motion area highlighting
- Alert notifications
- Recording triggers
"""

import cv2
import numpy as np
import time
import logging
from datetime import datetime
from typing import Dict, List, Tuple, Optional
import json
import os

logger = logging.getLogger(__name__)

class MotionDetector:
    """Advanced motion detection with configurable parameters."""
    
    def __init__(self, camera_id: int, sensitivity: float = 0.3):
        self.camera_id = camera_id
        self.sensitivity = sensitivity
        self.background_subtractor = cv2.createBackgroundSubtractorMOG2(
            detectShadows=True, varThreshold=16, history=500
        )
        
        # Motion detection parameters
        self.min_contour_area = 500
        self.motion_threshold = 1000
        self.motion_detected = False
        self.last_motion_time = 0
        self.motion_cooldown = 2.0  # seconds
        
        # Motion history
        self.motion_history: List[Dict] = []
        self.max_history = 100
        
        # Alert settings
        self.alert_enabled = True
        self.recording_enabled = True
        
    def detect_motion(self, frame: np.ndarray) -> Tuple[bool, np.ndarray, List[Tuple]]:
        """
        Detect motion in the given frame.
        
        Args:
            frame: Input frame for motion detection
            
        Returns:
            Tuple of (motion_detected, processed_frame, motion_areas)
        """
        current_time = time.time()
        
        # Apply background subtraction
        fg_mask = self.background_subtractor.apply(frame)
        
        # Remove noise
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel)
        
        # Find contours
        contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Filter contours by area
        motion_contours = [c for c in contours if cv2.contourArea(c) > self.min_contour_area]
        
        # Calculate total motion area
        total_motion_area = sum(cv2.contourArea(c) for c in motion_contours)
        
        # Determine if motion is detected
        motion_detected = total_motion_area > self.motion_threshold
        
        # Apply cooldown
        if motion_detected and (current_time - self.last_motion_time) > self.motion_cooldown:
            self.motion_detected = True
            self.last_motion_time = current_time
            
            # Record motion event
            motion_event = {
                'timestamp': datetime.now().isoformat(),
                'camera_id': self.camera_id,
                'motion_area': total_motion_area,
                'contour_count': len(motion_contours)
            }
            self.motion_history.append(motion_event)
            
            # Limit history size
            if len(self.motion_history) > self.max_history:
                self.motion_history.pop(0)
                
            logger.info(f"Motion detected on camera {self.camera_id}: area={total_motion_area}")
        else:
            self.motion_detected = False
        
        # Draw motion areas on frame
        result_frame = frame.copy()
        motion_areas = []
        
        for contour in motion_contours:
            # Get bounding rectangle
            x, y, w, h = cv2.boundingRect(contour)
            motion_areas.append((x, y, w, h))
            
            # Draw bounding box
            cv2.rectangle(result_frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            
            # Draw contour
            cv2.drawContours(result_frame, [contour], -1, (0, 255, 255), 1)
        
        # Add motion status text
        status_text = "MOTION DETECTED" if self.motion_detected else "NO MOTION"
        status_color = (0, 0, 255) if self.motion_detected else (0, 255, 0)
        
        cv2.putText(result_frame, status_text, (10, result_frame.shape[0] - 10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, status_color, 2)
        
        # Add motion area info
        if total_motion_area > 0:
            area_text = f"Motion Area: {int(total_motion_area)}"
            cv2.putText(result_frame, area_text, (10, result_frame.shape[0] - 40),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        return self.motion_detected, result_frame, motion_areas
    
    def get_motion_statistics(self) -> Dict:
        """Get motion detection statistics."""
        if not self.motion_history:
            return {'total_events': 0, 'last_motion': None, 'average_area': 0}
        
        total_events = len(self.motion_history)
        last_motion = self.motion_history[-1]['timestamp']
        average_area = sum(event['motion_area'] for event in self.motion_history) / total_events
        
        return {
            'total_events': total_events,
            'last_motion': last_motion,
            'average_area': average_area,
            'sensitivity': self.sensitivity,
            'threshold': self.motion_threshold
        }
    
    def adjust_sensitivity(self, sensitivity: float):
        """Adjust motion detection sensitivity."""
        self.sensitivity = max(0.1, min(1.0, sensitivity))
        self.motion_threshold = int(1000 * (1.0 - self.sensitivity))
        logger.info(f"Motion sensitivity adjusted to {self.sensitivity} (threshold: {self.motion_threshold})")
    
    def reset_background(self):
        """Reset the background model."""
        self.background_subtractor = cv2.createBackgroundSubtractorMOG2(
            detectShadows=True, varThreshold=16, history=500
        )
        logger.info(f"Background model reset for camera {self.camera_id}")

class VideoRecorder:
    """Video recording with motion-triggered recording."""
    
    def __init__(self, camera_id: int, output_dir: str = "recordings"):
        self.camera_id = camera_id
        self.output_dir = output_dir
        self.is_recording = False
        self.video_writer = None
        self.current_filename = None
        
        # Recording parameters
        self.fps = 20.0
        self.codec = cv2.VideoWriter_fourcc(*'mp4v')
        self.frame_size = (640, 480)
        
        # Motion-triggered recording
        self.motion_recording = False
        self.pre_motion_buffer = []
        self.post_motion_frames = 0
        self.post_motion_duration = 100  # frames to record after motion stops
        
        # Create output directory
        os.makedirs(output_dir, exist_ok=True)
    
    def start_recording(self, frame_size: Tuple[int, int] = None):
        """Start continuous recording."""
        if self.is_recording:
            return False
        
        if frame_size:
            self.frame_size = frame_size
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.current_filename = f"camera_{self.camera_id}_{timestamp}.mp4"
        filepath = os.path.join(self.output_dir, self.current_filename)
        
        self.video_writer = cv2.VideoWriter(filepath, self.codec, self.fps, self.frame_size)
        
        if self.video_writer.isOpened():
            self.is_recording = True
            logger.info(f"Started recording: {filepath}")
            return True
        else:
            logger.error(f"Failed to start recording: {filepath}")
            return False
    
    def stop_recording(self):
        """Stop recording."""
        if not self.is_recording:
            return
        
        if self.video_writer:
            self.video_writer.release()
            self.video_writer = None
        
        self.is_recording = False
        logger.info(f"Stopped recording: {self.current_filename}")
        self.current_filename = None
    
    def write_frame(self, frame: np.ndarray):
        """Write a frame to the recording."""
        if self.is_recording and self.video_writer:
            # Resize frame if necessary
            if frame.shape[:2][::-1] != self.frame_size:
                frame = cv2.resize(frame, self.frame_size)
            
            self.video_writer.write(frame)
    
    def motion_triggered_record(self, frame: np.ndarray, motion_detected: bool):
        """Handle motion-triggered recording."""
        # Maintain pre-motion buffer
        self.pre_motion_buffer.append(frame.copy())
        if len(self.pre_motion_buffer) > 50:  # Keep last 50 frames
            self.pre_motion_buffer.pop(0)
        
        if motion_detected and not self.motion_recording:
            # Start motion recording
            self.motion_recording = True
            self.post_motion_frames = 0
            
            if not self.is_recording:
                self.start_recording(frame.shape[:2][::-1])
                
                # Write pre-motion buffer
                for buffered_frame in self.pre_motion_buffer:
                    self.write_frame(buffered_frame)
            
            logger.info(f"Motion-triggered recording started for camera {self.camera_id}")
        
        elif self.motion_recording:
            if motion_detected:
                self.post_motion_frames = 0  # Reset counter
            else:
                self.post_motion_frames += 1
            
            # Continue recording
            if self.is_recording:
                self.write_frame(frame)
            
            # Stop recording after post-motion duration
            if self.post_motion_frames >= self.post_motion_duration:
                self.motion_recording = False
                self.stop_recording()
                logger.info(f"Motion-triggered recording stopped for camera {self.camera_id}")

class AlertSystem:
    """Alert and notification system for motion detection."""
    
    def __init__(self):
        self.alerts_enabled = True
        self.email_alerts = False
        self.sound_alerts = True
        self.log_alerts = True
        
        # Alert history
        self.alert_history: List[Dict] = []
        self.max_alerts = 1000
        
        # Alert cooldown to prevent spam
        self.alert_cooldown = 30.0  # seconds
        self.last_alert_time = {}
    
    def send_alert(self, camera_id: int, motion_area: float, frame: np.ndarray = None):
        """Send motion detection alert."""
        if not self.alerts_enabled:
            return
        
        current_time = time.time()
        
        # Check cooldown
        if camera_id in self.last_alert_time:
            if (current_time - self.last_alert_time[camera_id]) < self.alert_cooldown:
                return
        
        self.last_alert_time[camera_id] = current_time
        
        # Create alert
        alert = {
            'timestamp': datetime.now().isoformat(),
            'camera_id': camera_id,
            'motion_area': motion_area,
            'alert_type': 'motion_detection'
        }
        
        self.alert_history.append(alert)
        
        # Limit history
        if len(self.alert_history) > self.max_alerts:
            self.alert_history.pop(0)
        
        # Log alert
        if self.log_alerts:
            logger.warning(f"MOTION ALERT - Camera {camera_id}: Motion area {motion_area}")
        
        # Sound alert (simple beep)
        if self.sound_alerts:
            try:
                # Cross-platform beep
                if os.name == 'nt':  # Windows
                    import winsound
                    winsound.Beep(1000, 200)
                else:  # Linux/Mac
                    os.system('echo -e "\a"')
            except:
                pass
        
        # Email alert (placeholder)
        if self.email_alerts:
            self.send_email_alert(alert, frame)
    
    def send_email_alert(self, alert: Dict, frame: np.ndarray = None):
        """Send email alert (placeholder implementation)."""
        # This would integrate with email service
        logger.info(f"Email alert would be sent: {alert}")
    
    def get_recent_alerts(self, hours: int = 24) -> List[Dict]:
        """Get recent alerts within specified hours."""
        cutoff_time = time.time() - (hours * 3600)
        
        recent_alerts = []
        for alert in self.alert_history:
            alert_time = datetime.fromisoformat(alert['timestamp']).timestamp()
            if alert_time > cutoff_time:
                recent_alerts.append(alert)
        
        return recent_alerts

def test_motion_detection():
    """Test motion detection with webcam."""
    print("Testing Motion Detection System...")
    
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Could not open camera")
        return
    
    detector = MotionDetector(0, sensitivity=0.5)
    recorder = VideoRecorder(0)
    alert_system = AlertSystem()
    
    print("Motion detection active. Press 'q' to quit, 's' to adjust sensitivity")
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Detect motion
        motion_detected, processed_frame, motion_areas = detector.detect_motion(frame)
        
        # Handle recording
        recorder.motion_triggered_record(frame, motion_detected)
        
        # Send alerts
        if motion_detected:
            total_area = sum(w * h for x, y, w, h in motion_areas)
            alert_system.send_alert(0, total_area, frame)
        
        # Display frame
        cv2.imshow('Motion Detection Test', processed_frame)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):
            # Adjust sensitivity
            new_sensitivity = float(input("Enter new sensitivity (0.1-1.0): "))
            detector.adjust_sensitivity(new_sensitivity)
        elif key == ord('r'):
            # Reset background
            detector.reset_background()
            print("Background model reset")
    
    # Cleanup
    cap.release()
    recorder.stop_recording()
    cv2.destroyAllWindows()
    
    # Print statistics
    stats = detector.get_motion_statistics()
    print(f"\nMotion Detection Statistics: {stats}")
    
    recent_alerts = alert_system.get_recent_alerts(1)
    print(f"Alerts in last hour: {len(recent_alerts)}")

if __name__ == "__main__":
    test_motion_detection()
