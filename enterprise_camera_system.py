#!/usr/bin/env python3
"""
Enterprise Camera System - Complete Integration
The ultimate camera monitoring solution with AI analytics, cloud integration,
business intelligence, and comprehensive security features.

This module integrates all components into a unified enterprise-grade system.
"""

import os
import sys
import time
import json
import logging
import threading
from datetime import datetime
from typing import Dict, List, Any, Optional
import cv2
import numpy as np

# Import our custom modules
try:
    from camera_system import CameraSystem
    from motion_detection import MotionDetector
    from ai_analytics import AIAnalyticsEngine
    from cloud_integration import CloudIntegrationManager
    from business_intelligence import BusinessIntelligenceEngine
    from config_manager import ConfigManager
    from secure_web_server import SecureWebServer
except ImportError as e:
    print(f"Warning: Some modules not available: {e}")
    print("Please ensure all required files are in the same directory")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('enterprise_camera_system.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class EnterpriseCameraSystem:
    """
    Complete enterprise camera monitoring system with all advanced features.
    
    Features:
    - Multi-camera support with automatic discovery
    - Real-time AI analytics and object detection
    - Motion detection with intelligent alerts
    - Cloud storage and analytics integration
    - Business intelligence and reporting
    - Secure web interface with authentication
    - Mobile app support
    - Advanced security monitoring
    - Performance monitoring and optimization
    """
    
    def __init__(self, config_path: str = "config/enterprise_config.json"):
        self.config_path = config_path
        self.config = None
        self.running = False
        
        # Core components
        self.camera_system = None
        self.motion_detector = None
        self.ai_analytics = None
        self.cloud_manager = None
        self.bi_engine = None
        self.web_server = None
        self.config_manager = None
        
        # Threading
        self.main_thread = None
        self.web_thread = None
        
        # Statistics
        self.stats = {
            'start_time': None,
            'frames_processed': 0,
            'detections_count': 0,
            'motion_events': 0,
            'alerts_sent': 0,
            'uptime_seconds': 0
        }
        
        self._initialize_system()
    
    def _initialize_system(self):
        """Initialize all system components."""
        try:
            logger.info("Initializing Enterprise Camera System...")
            
            # Load configuration
            self._load_configuration()
            
            # Initialize core components
            self._initialize_camera_system()
            self._initialize_motion_detection()
            self._initialize_ai_analytics()
            self._initialize_cloud_integration()
            self._initialize_business_intelligence()
            self._initialize_web_server()
            
            logger.info("Enterprise Camera System initialized successfully")
            
        except Exception as e:
            logger.error(f"System initialization failed: {e}")
            raise
    
    def _load_configuration(self):
        """Load system configuration."""
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r') as f:
                    self.config = json.load(f)
            else:
                # Create default configuration
                self.config = self._create_default_config()
                os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
                with open(self.config_path, 'w') as f:
                    json.dump(self.config, f, indent=4)
                logger.info(f"Created default configuration: {self.config_path}")
            
            # Initialize config manager
            self.config_manager = ConfigManager()
            
        except Exception as e:
            logger.error(f"Configuration loading failed: {e}")
            raise
    
    def _create_default_config(self) -> Dict[str, Any]:
        """Create default system configuration."""
        return {
            "system": {
                "name": "Enterprise Camera System",
                "version": "1.0.0",
                "debug": False,
                "max_cameras": 10,
                "frame_rate": 30,
                "recording_enabled": True,
                "recording_path": "recordings",
                "snapshot_path": "snapshots"
            },
            "cameras": {
                "auto_discovery": True,
                "ip_camera_scan": True,
                "rtsp_timeout": 10,
                "reconnect_attempts": 3,
                "quality": "high"
            },
            "motion_detection": {
                "enabled": True,
                "sensitivity": 0.3,
                "min_area": 500,
                "recording_duration": 30,
                "alert_cooldown": 60
            },
            "ai_analytics": {
                "enabled": True,
                "object_detection": True,
                "face_recognition": True,
                "behavior_analysis": True,
                "model_type": "yolo"
            },
            "cloud_integration": {
                "enabled": False,
                "auto_upload": True,
                "storage_providers": ["aws", "gcp"],
                "analytics_providers": ["google_vision"]
            },
            "business_intelligence": {
                "enabled": True,
                "real_time_analytics": True,
                "daily_reports": True,
                "weekly_reports": True,
                "dashboard_refresh": 30
            },
            "web_server": {
                "enabled": True,
                "host": "0.0.0.0",
                "port": 5000,
                "ssl_enabled": False,
                "authentication": True,
                "session_timeout": 3600
            },
            "security": {
                "encryption_enabled": True,
                "audit_logging": True,
                "intrusion_detection": True,
                "alert_notifications": True
            },
            "notifications": {
                "email_enabled": False,
                "sms_enabled": False,
                "webhook_enabled": True,
                "push_notifications": False
            }
        }
    
    def _initialize_camera_system(self):
        """Initialize camera system."""
        try:
            camera_config = self.config.get('cameras', {})
            self.camera_system = IPCameraSystem(
                max_cameras=self.config['system']['max_cameras'],
                auto_discovery=camera_config.get('auto_discovery', True),
                ip_cameras=camera_config.get('ip_cameras', [])
            )
            logger.info("Camera system initialized")
        except Exception as e:
            logger.error(f"Camera system initialization failed: {e}")
    
    def _initialize_motion_detection(self):
        """Initialize motion detection."""
        try:
            if self.config['motion_detection']['enabled']:
                motion_config = self.config['motion_detection']
                self.motion_detector = MotionDetector(
                    sensitivity=motion_config.get('sensitivity', 0.3),
                    min_area=motion_config.get('min_area', 500)
                )
                logger.info("Motion detection initialized")
        except Exception as e:
            logger.error(f"Motion detection initialization failed: {e}")
    
    def _initialize_ai_analytics(self):
        """Initialize AI analytics."""
        try:
            if self.config['ai_analytics']['enabled']:
                self.ai_analytics = AIAnalyticsEngine()
                logger.info("AI analytics initialized")
        except Exception as e:
            logger.error(f"AI analytics initialization failed: {e}")
    
    def _initialize_cloud_integration(self):
        """Initialize cloud integration."""
        try:
            if self.config['cloud_integration']['enabled']:
                self.cloud_manager = CloudIntegrationManager()
                logger.info("Cloud integration initialized")
        except Exception as e:
            logger.error(f"Cloud integration initialization failed: {e}")
    
    def _initialize_business_intelligence(self):
        """Initialize business intelligence."""
        try:
            if self.config['business_intelligence']['enabled']:
                self.bi_engine = BusinessIntelligenceEngine()
                logger.info("Business intelligence initialized")
        except Exception as e:
            logger.error(f"Business intelligence initialization failed: {e}")
    
    def _initialize_web_server(self):
        """Initialize web server."""
        try:
            if self.config['web_server']['enabled']:
                web_config = self.config['web_server']
                self.web_server = SecureWebServer(
                    host=web_config.get('host', '0.0.0.0'),
                    port=web_config.get('port', 5000),
                    ssl_enabled=web_config.get('ssl_enabled', False)
                )
                logger.info("Web server initialized")
        except Exception as e:
            logger.error(f"Web server initialization failed: {e}")
    
    def start(self):
        """Start the enterprise camera system."""
        try:
            if self.running:
                logger.warning("System is already running")
                return
            
            logger.info("Starting Enterprise Camera System...")
            self.running = True
            self.stats['start_time'] = datetime.now()
            
            # Start web server in separate thread
            if self.web_server:
                self.web_thread = threading.Thread(target=self._start_web_server, daemon=True)
                self.web_thread.start()
            
            # Start main processing loop
            self.main_thread = threading.Thread(target=self._main_processing_loop, daemon=True)
            self.main_thread.start()
            
            logger.info("Enterprise Camera System started successfully")
            
            # Keep main thread alive
            try:
                while self.running:
                    time.sleep(1)
                    self._update_stats()
            except KeyboardInterrupt:
                logger.info("Shutdown requested by user")
                self.stop()
            
        except Exception as e:
            logger.error(f"System start failed: {e}")
            self.stop()
    
    def _start_web_server(self):
        """Start web server in separate thread."""
        try:
            if self.web_server:
                self.web_server.run()
        except Exception as e:
            logger.error(f"Web server error: {e}")
    
    def _main_processing_loop(self):
        """Main processing loop for camera feeds."""
        try:
            while self.running:
                if not self.camera_system:
                    time.sleep(1)
                    continue
                
                # Process each camera
                for camera_id, camera_info in self.camera_system.cameras.items():
                    if not camera_info.get('active', False):
                        continue
                    
                    try:
                        # Capture frame
                        cap = camera_info.get('capture')
                        if cap and cap.isOpened():
                            ret, frame = cap.read()
                            if ret:
                                self._process_frame(camera_id, frame)
                                self.stats['frames_processed'] += 1
                    
                    except Exception as e:
                        logger.error(f"Error processing camera {camera_id}: {e}")
                
                # Small delay to prevent excessive CPU usage
                time.sleep(0.1)
                
        except Exception as e:
            logger.error(f"Main processing loop error: {e}")
    
    def _process_frame(self, camera_id: int, frame: np.ndarray):
        """Process individual camera frame through all analytics."""
        try:
            results = {
                'camera_id': camera_id,
                'timestamp': datetime.now(),
                'detections': [],
                'motion_data': None,
                'ai_results': None
            }
            
            # Motion detection
            if self.motion_detector:
                motion_detected, motion_data = self.motion_detector.detect_motion(frame, camera_id)
                if motion_detected:
                    results['motion_data'] = motion_data
                    self.stats['motion_events'] += 1
                    
                    # Trigger recording if enabled
                    if self.config['system']['recording_enabled']:
                        self._trigger_recording(camera_id, frame, motion_data)
            
            # AI Analytics
            if self.ai_analytics:
                annotated_frame, ai_results = self.ai_analytics.process_frame(frame, camera_id)
                results['ai_results'] = ai_results
                results['detections'] = ai_results.get('objects', [])
                
                if results['detections']:
                    self.stats['detections_count'] += len(results['detections'])
            
            # Business Intelligence
            if self.bi_engine:
                self.bi_engine.process_camera_data(
                    camera_id, 
                    results['detections'], 
                    results['motion_data']
                )
            
            # Cloud Integration
            if self.cloud_manager and results['motion_data']:
                self._handle_cloud_upload(camera_id, frame, results)
            
            # Alert Processing
            self._process_alerts(results)
            
        except Exception as e:
            logger.error(f"Frame processing error for camera {camera_id}: {e}")
    
    def _trigger_recording(self, camera_id: int, frame: np.ndarray, motion_data: Dict):
        """Trigger video recording for motion event."""
        try:
            recording_path = self.config['system']['recording_path']
            os.makedirs(recording_path, exist_ok=True)
            
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"motion_cam{camera_id}_{timestamp}.avi"
            filepath = os.path.join(recording_path, filename)
            
            # This would implement actual video recording
            # For now, save a snapshot
            snapshot_path = filepath.replace('.avi', '.jpg')
            cv2.imwrite(snapshot_path, frame)
            
            logger.info(f"Motion recording triggered: {snapshot_path}")
            
        except Exception as e:
            logger.error(f"Recording trigger failed: {e}")
    
    def _handle_cloud_upload(self, camera_id: int, frame: np.ndarray, results: Dict):
        """Handle cloud upload for motion events."""
        try:
            if self.cloud_manager:
                # Save snapshot for upload
                timestamp = results['timestamp']
                snapshot_path = f"temp_snapshot_cam{camera_id}_{timestamp.strftime('%Y%m%d_%H%M%S')}.jpg"
                cv2.imwrite(snapshot_path, frame)
                
                # Upload to cloud
                self.cloud_manager.upload_snapshot(snapshot_path, camera_id, timestamp)
                
                # Analyze with cloud AI
                if self.config['cloud_integration'].get('analytics_providers'):
                    analysis_results = self.cloud_manager.analyze_motion_event(snapshot_path)
                    logger.info(f"Cloud analysis results: {analysis_results}")
                
                # Clean up temp file
                if os.path.exists(snapshot_path):
                    os.remove(snapshot_path)
                    
        except Exception as e:
            logger.error(f"Cloud upload handling failed: {e}")
    
    def _process_alerts(self, results: Dict):
        """Process and send alerts based on detection results."""
        try:
            alerts = []
            
            # Motion alerts
            if results['motion_data']:
                alerts.append({
                    'type': 'motion',
                    'camera_id': results['camera_id'],
                    'timestamp': results['timestamp'],
                    'data': results['motion_data']
                })
            
            # AI detection alerts
            if results['ai_results'] and results['ai_results'].get('behavior_alerts'):
                for alert in results['ai_results']['behavior_alerts']:
                    alerts.append({
                        'type': 'behavior',
                        'camera_id': results['camera_id'],
                        'timestamp': results['timestamp'],
                        'data': alert
                    })
            
            # Send alerts
            for alert in alerts:
                self._send_alert(alert)
                self.stats['alerts_sent'] += 1
                
        except Exception as e:
            logger.error(f"Alert processing failed: {e}")
    
    def _send_alert(self, alert: Dict):
        """Send alert through configured channels."""
        try:
            # Cloud notifications
            if self.cloud_manager:
                self.cloud_manager.send_motion_alert(
                    alert['camera_id'], 
                    alert['data']
                )
            
            # Log alert
            logger.warning(f"ALERT: {alert['type']} on camera {alert['camera_id']} at {alert['timestamp']}")
            
        except Exception as e:
            logger.error(f"Alert sending failed: {e}")
    
    def _update_stats(self):
        """Update system statistics."""
        if self.stats['start_time']:
            self.stats['uptime_seconds'] = (datetime.now() - self.stats['start_time']).total_seconds()
    
    def stop(self):
        """Stop the enterprise camera system."""
        try:
            logger.info("Stopping Enterprise Camera System...")
            self.running = False
            
            # Stop camera system
            if self.camera_system:
                self.camera_system.cleanup()
            
            # Stop web server
            if self.web_server:
                self.web_server.stop()
            
            logger.info("Enterprise Camera System stopped")
            
        except Exception as e:
            logger.error(f"System stop error: {e}")
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status."""
        try:
            status = {
                'running': self.running,
                'stats': self.stats.copy(),
                'cameras': {},
                'components': {
                    'camera_system': self.camera_system is not None,
                    'motion_detection': self.motion_detector is not None,
                    'ai_analytics': self.ai_analytics is not None,
                    'cloud_integration': self.cloud_manager is not None,
                    'business_intelligence': self.bi_engine is not None,
                    'web_server': self.web_server is not None
                }
            }
            
            # Camera status
            if self.camera_system:
                status['cameras'] = {
                    'total': len(self.camera_system.cameras),
                    'active': sum(1 for cam in self.camera_system.cameras.values() if cam.get('active', False)),
                    'details': self.camera_system.get_camera_status()
                }
            
            # AI Analytics status
            if self.ai_analytics:
                status['ai_analytics'] = self.ai_analytics.get_analytics_summary()
            
            # Business Intelligence status
            if self.bi_engine:
                status['dashboard_data'] = self.bi_engine.get_dashboard_data()
            
            return status
            
        except Exception as e:
            logger.error(f"Status retrieval failed: {e}")
            return {'error': str(e)}

def main():
    """Main entry point for the enterprise camera system."""
    print("🎥 Enterprise Camera System v1.0.0")
    print("=" * 50)
    print("Complete AI-powered camera monitoring solution")
    print("Features: Multi-camera, AI Analytics, Cloud Integration, Business Intelligence")
    print("=" * 50)
    
    try:
        # Initialize and start the system
        system = EnterpriseCameraSystem()
        
        print(f"\n✅ System initialized successfully!")
        print(f"📊 Web interface: http://localhost:{system.config['web_server']['port']}")
        print(f"🔧 Configuration: {system.config_path}")
        print(f"📝 Logs: enterprise_camera_system.log")
        print("\nPress Ctrl+C to stop the system")
        print("-" * 50)
        
        # Start the system
        system.start()
        
    except KeyboardInterrupt:
        print("\n\n🛑 Shutdown requested by user")
    except Exception as e:
        print(f"\n❌ System error: {e}")
        logger.error(f"System error: {e}")
    finally:
        print("👋 Enterprise Camera System shutdown complete")

if __name__ == "__main__":
    main()
