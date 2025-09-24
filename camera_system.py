#!/usr/bin/env python3
"""
Comprehensive Multi-Camera Access System
A robust Python application for managing multiple cameras with real-time streaming,
error handling, and extensible architecture for remote access.

Author: Camera System Developer
Date: 2025-09-24
"""

import cv2
import numpy as np
import threading
import time
import logging
import os
from datetime import datetime
from typing import List, Dict, Optional, Tuple
import json

# Configuration Section
CONFIG = {
    'max_cameras': 10,  # Maximum number of cameras to detect
    'frame_rate': 30,   # Target frame rate
    'window_width': 640,
    'window_height': 480,
    'save_directory': 'camera_snapshots',
    'log_file': 'camera_system.log',
    'show_timestamp': True,
    'show_camera_info': True,
    'auto_resize': True
}

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(CONFIG['log_file']),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class CameraManager:
    """Manages multiple camera connections and streaming."""
    
    def __init__(self):
        self.cameras: Dict[int, cv2.VideoCapture] = {}
        self.camera_info: Dict[int, Dict] = {}
        self.running = False
        self.threads: List[threading.Thread] = []
        self.frame_buffers: Dict[int, np.ndarray] = {}
        self.last_frame_time: Dict[int, float] = {}
        
        # Create save directory
        os.makedirs(CONFIG['save_directory'], exist_ok=True)
        
    def discover_cameras(self) -> List[int]:
        """
        Discover all available cameras on the system.
        Returns list of camera indices that are working.
        """
        logger.info("Starting camera discovery...")
        available_cameras = []
        
        for i in range(CONFIG['max_cameras']):
            try:
                cap = cv2.VideoCapture(i)
                if cap.isOpened():
                    # Test if we can read a frame
                    ret, frame = cap.read()
                    if ret and frame is not None:
                        # Get camera properties
                        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                        fps = cap.get(cv2.CAP_PROP_FPS)
                        
                        self.camera_info[i] = {
                            'width': width,
                            'height': height,
                            'fps': fps,
                            'name': f"Shop Camera {i + 1}",
                            'status': 'active'
                        }
                        
                        available_cameras.append(i)
                        logger.info(f"Camera {i} detected: {width}x{height} @ {fps}fps")
                    
                cap.release()
                
            except Exception as e:
                logger.warning(f"Error testing camera {i}: {e}")
                continue
                
        logger.info(f"Discovery complete. Found {len(available_cameras)} cameras: {available_cameras}")
        return available_cameras
    
    def initialize_cameras(self, camera_indices: List[int]) -> bool:
        """Initialize cameras for streaming."""
        logger.info("Initializing cameras...")
        
        for idx in camera_indices:
            try:
                cap = cv2.VideoCapture(idx)
                
                if not cap.isOpened():
                    logger.error(f"Failed to open camera {idx}")
                    continue
                
                # Set camera properties
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, CONFIG['window_width'])
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CONFIG['window_height'])
                cap.set(cv2.CAP_PROP_FPS, CONFIG['frame_rate'])
                
                # Verify settings
                actual_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                actual_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                actual_fps = cap.get(cv2.CAP_PROP_FPS)
                
                self.cameras[idx] = cap
                self.camera_info[idx].update({
                    'actual_width': actual_width,
                    'actual_height': actual_height,
                    'actual_fps': actual_fps
                })
                
                logger.info(f"Camera {idx} initialized: {actual_width}x{actual_height} @ {actual_fps}fps")
                
            except Exception as e:
                logger.error(f"Failed to initialize camera {idx}: {e}")
                
        return len(self.cameras) > 0
    
    def add_timestamp_overlay(self, frame: np.ndarray, camera_id: int) -> np.ndarray:
        """Add timestamp and camera info overlay to frame."""
        if not CONFIG['show_timestamp']:
            return frame
            
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        camera_name = self.camera_info[camera_id]['name']
        
        # Add semi-transparent background
        overlay = frame.copy()
        cv2.rectangle(overlay, (10, 10), (400, 80), (0, 0, 0), -1)
        frame = cv2.addWeighted(frame, 0.7, overlay, 0.3, 0)
        
        # Add text
        cv2.putText(frame, camera_name, (20, 35), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(frame, timestamp, (20, 60), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        return frame
    
    def camera_thread(self, camera_id: int):
        """Thread function for individual camera streaming."""
        cap = self.cameras[camera_id]
        window_name = self.camera_info[camera_id]['name']
        
        # Create window
        cv2.namedWindow(window_name, cv2.WINDOW_RESIZABLE)
        
        # Position windows in a grid
        x_offset = (camera_id % 2) * (CONFIG['window_width'] + 50)
        y_offset = (camera_id // 2) * (CONFIG['window_height'] + 100)
        cv2.moveWindow(window_name, x_offset, y_offset)
        
        frame_count = 0
        start_time = time.time()
        
        while self.running:
            try:
                ret, frame = cap.read()
                
                if not ret or frame is None:
                    logger.warning(f"Failed to read frame from camera {camera_id}")
                    # Try to reconnect
                    cap.release()
                    time.sleep(1)
                    cap = cv2.VideoCapture(camera_id)
                    self.cameras[camera_id] = cap
                    continue
                
                # Add overlay
                frame = self.add_timestamp_overlay(frame, camera_id)
                
                # Store frame for snapshot functionality
                self.frame_buffers[camera_id] = frame.copy()
                self.last_frame_time[camera_id] = time.time()
                
                # Display frame
                cv2.imshow(window_name, frame)
                
                # Calculate and display FPS in window title
                frame_count += 1
                if frame_count % 30 == 0:  # Update every 30 frames
                    elapsed = time.time() - start_time
                    fps = frame_count / elapsed
                    info = self.camera_info[camera_id]
                    title = f"{info['name']} - {info['actual_width']}x{info['actual_height']} @ {fps:.1f}fps"
                    cv2.setWindowTitle(window_name, title)
                
                # Control frame rate
                time.sleep(1.0 / CONFIG['frame_rate'])
                
            except Exception as e:
                logger.error(f"Error in camera {camera_id} thread: {e}")
                time.sleep(1)
    
    def save_snapshots(self):
        """Save snapshots from all active cameras."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        for camera_id, frame in self.frame_buffers.items():
            try:
                filename = f"camera_{camera_id}_{timestamp}.jpg"
                filepath = os.path.join(CONFIG['save_directory'], filename)
                cv2.imwrite(filepath, frame)
                logger.info(f"Snapshot saved: {filepath}")
            except Exception as e:
                logger.error(f"Failed to save snapshot for camera {camera_id}: {e}")
    
    def start_streaming(self):
        """Start streaming from all cameras."""
        if not self.cameras:
            logger.error("No cameras available for streaming")
            return False
            
        self.running = True
        logger.info("Starting camera streaming...")
        
        # Start thread for each camera
        for camera_id in self.cameras.keys():
            thread = threading.Thread(target=self.camera_thread, args=(camera_id,))
            thread.daemon = True
            thread.start()
            self.threads.append(thread)
        
        return True
    
    def stop_streaming(self):
        """Stop streaming and cleanup resources."""
        logger.info("Stopping camera streaming...")
        self.running = False
        
        # Wait for threads to finish
        for thread in self.threads:
            thread.join(timeout=2)
        
        # Release cameras
        for cap in self.cameras.values():
            cap.release()
        
        # Close all windows
        cv2.destroyAllWindows()
        
        logger.info("Camera streaming stopped")
    
    def get_system_status(self) -> Dict:
        """Get current system status."""
        status = {
            'active_cameras': len(self.cameras),
            'camera_details': self.camera_info.copy(),
            'running': self.running,
            'last_frame_times': self.last_frame_time.copy()
        }
        return status

def main():
    """Main application entry point."""
    logger.info("=== Camera Access System Starting ===")

    # Print system information
    print("\n" + "="*60)
    print("COMPREHENSIVE CAMERA ACCESS SYSTEM")
    print("="*60)
    print("Controls:")
    print("  'q' - Quit application")
    print("  's' - Save snapshots from all cameras")
    print("  'r' - Restart camera detection")
    print("  'i' - Show system information")
    print("  'm' - Toggle motion detection")
    print("  'f' - Toggle fullscreen mode")
    print("  'p' - Pause/Resume streaming")
    print("="*60 + "\n")

    camera_manager = CameraManager()

    try:
        while True:
            # Discover and initialize cameras
            available_cameras = camera_manager.discover_cameras()

            if not available_cameras:
                logger.warning("No cameras detected. Please check connections.")
                print("\nNo cameras found. Please:")
                print("1. Check camera connections")
                print("2. Ensure cameras are not being used by other applications")
                print("3. Try different USB ports")
                print("4. Check if cameras are compatible")
                print("\nPress 'r' to retry detection or 'q' to quit...")

                key = input().lower()
                if key == 'q':
                    break
                elif key == 'r':
                    continue
                else:
                    continue

            # Initialize cameras
            if not camera_manager.initialize_cameras(available_cameras):
                logger.error("Failed to initialize any cameras")
                continue

            # Start streaming
            if not camera_manager.start_streaming():
                logger.error("Failed to start streaming")
                continue

            print(f"\nStreaming from {len(available_cameras)} cameras...")
            print("Press keys in any camera window for controls")
            print("System ready for monitoring...")

            # Main control loop
            paused = False
            while camera_manager.running:
                key = cv2.waitKey(1) & 0xFF

                if key == ord('q'):
                    logger.info("Quit requested by user")
                    break
                elif key == ord('s'):
                    camera_manager.save_snapshots()
                    print("📸 Snapshots saved!")
                elif key == ord('r'):
                    logger.info("Restart requested by user")
                    camera_manager.stop_streaming()
                    break
                elif key == ord('i'):
                    status = camera_manager.get_system_status()
                    print(f"\n📊 System Status:")
                    print(f"   Active Cameras: {status['active_cameras']}")
                    print(f"   Running: {status['running']}")
                    for cam_id, info in status['camera_details'].items():
                        print(f"   Camera {cam_id}: {info['name']} - {info['status']}")
                elif key == ord('m'):
                    print("🔍 Motion detection toggle (feature coming soon)")
                elif key == ord('f'):
                    print("🖥️  Fullscreen toggle (feature coming soon)")
                elif key == ord('p'):
                    paused = not paused
                    if paused:
                        print("⏸️  Streaming paused")
                    else:
                        print("▶️  Streaming resumed")

            camera_manager.stop_streaming()

            if key == ord('q'):
                break

    except KeyboardInterrupt:
        logger.info("Application interrupted by user")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        camera_manager.stop_streaming()
        logger.info("=== Camera Access System Shutdown ===")

if __name__ == "__main__":
    main()
