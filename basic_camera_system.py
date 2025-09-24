#!/usr/bin/env python3
"""
Basic Camera System - Working camera monitoring with essential features
A simplified version that works with the installed dependencies.
"""

import cv2
import numpy as np
import time
import threading
import json
import os
from datetime import datetime
from flask import Flask, render_template_string, Response, jsonify

class BasicCameraSystem:
    """Basic camera system with essential features."""
    
    def __init__(self):
        self.cameras = {}
        self.running = False
        self.frame_data = {}
        self.stats = {
            'start_time': None,
            'frames_processed': 0,
            'cameras_detected': 0
        }
        
        # Create directories
        os.makedirs('recordings', exist_ok=True)
        os.makedirs('snapshots', exist_ok=True)
        
        print("🎥 Basic Camera System initialized")
    
    def discover_cameras(self, max_cameras=5):
        """Discover available cameras."""
        print("🔍 Discovering cameras...")
        
        for camera_id in range(max_cameras):
            cap = cv2.VideoCapture(camera_id)
            if cap.isOpened():
                # Test if we can read a frame
                ret, frame = cap.read()
                if ret:
                    self.cameras[camera_id] = {
                        'capture': cap,
                        'active': True,
                        'name': f'Camera {camera_id}',
                        'resolution': (int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), 
                                     int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
                    }
                    print(f"✅ Found Camera {camera_id} - Resolution: {self.cameras[camera_id]['resolution']}")
                    self.stats['cameras_detected'] += 1
                else:
                    cap.release()
            else:
                cap.release()
        
        if not self.cameras:
            print("❌ No cameras found")
            return False
        
        print(f"📊 Total cameras discovered: {len(self.cameras)}")
        return True
    
    def start_monitoring(self):
        """Start camera monitoring."""
        if not self.cameras:
            print("❌ No cameras available for monitoring")
            return
        
        self.running = True
        self.stats['start_time'] = datetime.now()
        
        print("🚀 Starting camera monitoring...")
        print("Press 'q' to quit, 's' to save snapshot, 'i' for info")
        
        try:
            while self.running:
                for camera_id, camera_info in self.cameras.items():
                    if not camera_info['active']:
                        continue
                    
                    cap = camera_info['capture']
                    ret, frame = cap.read()
                    
                    if ret:
                        # Store frame for web interface
                        self.frame_data[camera_id] = frame.copy()
                        
                        # Add timestamp overlay
                        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        cv2.putText(frame, f"Camera {camera_id} - {timestamp}", 
                                  (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                        
                        # Display frame
                        cv2.imshow(f'Camera {camera_id}', frame)
                        self.stats['frames_processed'] += 1
                    
                    else:
                        print(f"⚠️ Lost connection to Camera {camera_id}")
                        camera_info['active'] = False
                
                # Handle keyboard input
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    print("🛑 Quit requested")
                    break
                elif key == ord('s'):
                    self.save_snapshots()
                elif key == ord('i'):
                    self.print_info()
                
                time.sleep(0.03)  # ~30 FPS
                
        except KeyboardInterrupt:
            print("\n🛑 Interrupted by user")
        finally:
            self.stop_monitoring()
    
    def save_snapshots(self):
        """Save snapshots from all active cameras."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        for camera_id, camera_info in self.cameras.items():
            if camera_info['active'] and camera_id in self.frame_data:
                filename = f"snapshots/camera_{camera_id}_{timestamp}.jpg"
                cv2.imwrite(filename, self.frame_data[camera_id])
                print(f"📸 Snapshot saved: {filename}")
    
    def print_info(self):
        """Print system information."""
        uptime = (datetime.now() - self.stats['start_time']).total_seconds() if self.stats['start_time'] else 0
        
        print("\n" + "="*50)
        print("📊 SYSTEM STATUS")
        print("="*50)
        print(f"🕐 Uptime: {uptime:.1f} seconds")
        print(f"📹 Active Cameras: {sum(1 for c in self.cameras.values() if c['active'])}")
        print(f"🎞️ Frames Processed: {self.stats['frames_processed']}")
        print(f"📊 FPS: {self.stats['frames_processed']/uptime:.1f}" if uptime > 0 else "📊 FPS: 0")
        
        for camera_id, camera_info in self.cameras.items():
            status = "🟢 Active" if camera_info['active'] else "🔴 Inactive"
            print(f"📷 {camera_info['name']}: {status} - {camera_info['resolution']}")
        print("="*50 + "\n")
    
    def stop_monitoring(self):
        """Stop camera monitoring."""
        print("🛑 Stopping camera monitoring...")
        self.running = False
        
        # Release all cameras
        for camera_info in self.cameras.values():
            if 'capture' in camera_info:
                camera_info['capture'].release()
        
        cv2.destroyAllWindows()
        print("✅ Camera monitoring stopped")

class WebInterface:
    """Basic web interface for camera system."""
    
    def __init__(self, camera_system):
        self.camera_system = camera_system
        self.app = Flask(__name__)
        self.setup_routes()
    
    def setup_routes(self):
        """Setup Flask routes."""
        
        @self.app.route('/')
        def index():
            return render_template_string(self.get_html_template())
        
        @self.app.route('/status')
        def status():
            uptime = 0
            if self.camera_system.stats['start_time']:
                uptime = (datetime.now() - self.camera_system.stats['start_time']).total_seconds()
            
            return jsonify({
                'running': self.camera_system.running,
                'uptime': uptime,
                'cameras': len(self.camera_system.cameras),
                'active_cameras': sum(1 for c in self.camera_system.cameras.values() if c['active']),
                'frames_processed': self.camera_system.stats['frames_processed'],
                'fps': self.camera_system.stats['frames_processed']/uptime if uptime > 0 else 0
            })
        
        @self.app.route('/video_feed/<int:camera_id>')
        def video_feed(camera_id):
            return Response(self.generate_frames(camera_id),
                          mimetype='multipart/x-mixed-replace; boundary=frame')
    
    def generate_frames(self, camera_id):
        """Generate video frames for streaming."""
        while True:
            if camera_id in self.camera_system.frame_data:
                frame = self.camera_system.frame_data[camera_id]
                
                # Add timestamp
                timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                cv2.putText(frame, f"Camera {camera_id} - {timestamp}", 
                          (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                
                # Encode frame
                ret, buffer = cv2.imencode('.jpg', frame)
                if ret:
                    frame_bytes = buffer.tobytes()
                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            
            time.sleep(0.1)  # 10 FPS for web
    
    def get_html_template(self):
        """Get HTML template for web interface."""
        return '''
        <!DOCTYPE html>
        <html>
        <head>
            <title>Basic Camera System</title>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }
                .container { max-width: 1200px; margin: 0 auto; }
                .header { text-align: center; background: white; padding: 20px; border-radius: 10px; margin-bottom: 20px; }
                .status { background: white; padding: 20px; border-radius: 10px; margin-bottom: 20px; }
                .cameras { display: grid; grid-template-columns: repeat(auto-fit, minmax(400px, 1fr)); gap: 20px; }
                .camera { background: white; padding: 20px; border-radius: 10px; text-align: center; }
                .camera img { max-width: 100%; height: auto; border-radius: 5px; }
                .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; }
                .stat { background: #e9ecef; padding: 15px; border-radius: 5px; text-align: center; }
                .stat-value { font-size: 24px; font-weight: bold; color: #007bff; }
                .stat-label { font-size: 12px; color: #666; }
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>🎥 Basic Camera System</h1>
                    <p>Real-time camera monitoring with web interface</p>
                </div>
                
                <div class="status">
                    <h3>📊 System Status</h3>
                    <div class="stats" id="stats">
                        <div class="stat">
                            <div class="stat-value" id="uptime">0</div>
                            <div class="stat-label">Uptime (seconds)</div>
                        </div>
                        <div class="stat">
                            <div class="stat-value" id="cameras">0</div>
                            <div class="stat-label">Total Cameras</div>
                        </div>
                        <div class="stat">
                            <div class="stat-value" id="active">0</div>
                            <div class="stat-label">Active Cameras</div>
                        </div>
                        <div class="stat">
                            <div class="stat-value" id="fps">0</div>
                            <div class="stat-label">FPS</div>
                        </div>
                    </div>
                </div>
                
                <div class="cameras" id="cameras-grid">
                    <!-- Camera feeds will be loaded here -->
                </div>
            </div>
            
            <script>
                function updateStatus() {
                    fetch('/status')
                        .then(response => response.json())
                        .then(data => {
                            document.getElementById('uptime').textContent = Math.round(data.uptime);
                            document.getElementById('cameras').textContent = data.cameras;
                            document.getElementById('active').textContent = data.active_cameras;
                            document.getElementById('fps').textContent = data.fps.toFixed(1);
                            
                            // Update camera grid
                            const grid = document.getElementById('cameras-grid');
                            grid.innerHTML = '';
                            
                            for (let i = 0; i < data.cameras; i++) {
                                const cameraDiv = document.createElement('div');
                                cameraDiv.className = 'camera';
                                cameraDiv.innerHTML = `
                                    <h4>📷 Camera ${i}</h4>
                                    <img src="/video_feed/${i}" alt="Camera ${i} Feed" onerror="this.src='data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iNDAwIiBoZWlnaHQ9IjMwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMTAwJSIgaGVpZ2h0PSIxMDAlIiBmaWxsPSIjZGRkIi8+PHRleHQgeD0iNTAlIiB5PSI1MCUiIGZvbnQtZmFtaWx5PSJBcmlhbCIgZm9udC1zaXplPSIxOCIgZmlsbD0iIzk5OSIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZHk9Ii4zZW0iPkNhbWVyYSBOb3QgQXZhaWxhYmxlPC90ZXh0Pjwvc3ZnPg==';">
                                `;
                                grid.appendChild(cameraDiv);
                            }
                        })
                        .catch(error => console.error('Error:', error));
                }
                
                // Update status every 2 seconds
                setInterval(updateStatus, 2000);
                updateStatus(); // Initial load
            </script>
        </body>
        </html>
        '''
    
    def run(self, host='0.0.0.0', port=5000):
        """Run the web interface."""
        print(f"🌐 Starting web interface at http://{host}:{port}")
        self.app.run(host=host, port=port, debug=False, threaded=True)

def main():
    """Main function."""
    print("🎥 Basic Camera System")
    print("=" * 50)
    print("Features: Multi-camera monitoring, Web interface, Snapshots")
    print("=" * 50)
    
    # Initialize camera system
    camera_system = BasicCameraSystem()
    
    # Discover cameras
    if not camera_system.discover_cameras():
        print("❌ No cameras found. Please check your camera connections.")
        return
    
    # Ask user for interface preference
    print("\n🎯 Choose interface:")
    print("1. Desktop interface (OpenCV windows)")
    print("2. Web interface (browser-based)")
    print("3. Both interfaces")
    
    choice = input("Enter choice (1-3): ").strip()
    
    if choice == "1":
        # Desktop interface only
        camera_system.start_monitoring()
    
    elif choice == "2":
        # Web interface only
        web_interface = WebInterface(camera_system)
        
        # Start camera monitoring in background
        monitor_thread = threading.Thread(target=camera_system.start_monitoring, daemon=True)
        monitor_thread.start()
        
        # Start web interface
        try:
            web_interface.run()
        except KeyboardInterrupt:
            print("\n🛑 Web interface stopped")
            camera_system.stop_monitoring()
    
    elif choice == "3":
        # Both interfaces
        web_interface = WebInterface(camera_system)
        
        # Start web interface in background
        web_thread = threading.Thread(target=web_interface.run, daemon=True)
        web_thread.start()
        
        print("🌐 Web interface started at http://localhost:5000")
        print("🖥️ Starting desktop interface...")
        time.sleep(2)
        
        # Start desktop monitoring
        camera_system.start_monitoring()
    
    else:
        print("❌ Invalid choice")
        return
    
    print("👋 Basic Camera System shutdown complete")

if __name__ == "__main__":
    main()
