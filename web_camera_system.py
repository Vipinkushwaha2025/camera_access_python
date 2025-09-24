#!/usr/bin/env python3
"""
Web Camera System - Browser-based camera monitoring
A web-only camera system that works without OpenCV display windows.
"""

import cv2
import numpy as np
import time
import threading
import json
import os
from datetime import datetime
from flask import Flask, render_template_string, Response, jsonify
from ip_camera_integration import IPCameraSystem

class WebCameraSystem:
    """Web-based camera system with IP camera support."""

    def __init__(self):
        self.running = False
        self.frame_data = {}
        self.stats = {
            'start_time': datetime.now(),
            'frames_processed': 0,
            'cameras_detected': 0
        }

        # Create directories
        os.makedirs('recordings', exist_ok=True)
        os.makedirs('snapshots', exist_ok=True)

        # Initialize IP camera system
        print("🔍 Initializing camera system with IP camera support...")
        self.ip_camera_system = IPCameraSystem(auto_discovery=True)
        self.cameras = self.ip_camera_system.cameras
        self.stats['cameras_detected'] = len(self.cameras)
        
    def get_camera_info(self):
        """Get camera information for display."""
        camera_info = []

        for key, camera in self.cameras.items():
            info = {
                'id': key,
                'name': camera['name'],
                'type': camera['type'],
                'active': camera['active'],
                'resolution': camera['resolution'],
                'brand': camera.get('brand', 'Unknown')
            }

            if camera['type'] == 'ip':
                info['ip'] = camera.get('ip', 'Unknown')
                info['rtsp_url'] = camera.get('rtsp_url', '')

            camera_info.append(info)

        return camera_info
    
    def start_monitoring(self):
        """Start camera monitoring in background."""
        self.running = True
        print("🚀 Starting camera monitoring...")
        
        def monitor_loop():
            while self.running:
                for camera_key, camera_info in self.cameras.items():
                    if not camera_info['active']:
                        continue

                    try:
                        # Get camera capture
                        cap = self.ip_camera_system.get_camera_capture(camera_key)

                        if cap and cap.isOpened():
                            ret, frame = cap.read()
                            if ret:
                                # Add timestamp and camera info overlay
                                timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                                camera_label = f"{camera_info['name']} - {timestamp}"

                                # Add camera type and IP for IP cameras
                                if camera_info['type'] == 'ip':
                                    camera_label = f"{camera_info['brand']} ({camera_info['ip']}) - {timestamp}"

                                cv2.putText(frame, camera_label, (10, 30),
                                          cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

                                # Add resolution info
                                res_text = f"Resolution: {camera_info['resolution'][0]}x{camera_info['resolution'][1]}"
                                cv2.putText(frame, res_text, (10, 60),
                                          cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

                                self.frame_data[camera_key] = frame
                                self.stats['frames_processed'] += 1
                            else:
                                print(f"⚠️ Lost connection to {camera_info['name']}")
                                camera_info['active'] = False
                        else:
                            # Create a placeholder frame for inactive cameras
                            frame = np.zeros((480, 640, 3), dtype=np.uint8)
                            cv2.putText(frame, f"{camera_info['name']}", (50, 200),
                                      cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                            cv2.putText(frame, "CAMERA OFFLINE", (50, 250),
                                      cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                            self.frame_data[camera_key] = frame

                    except Exception as e:
                        print(f"❌ Error processing {camera_info['name']}: {e}")
                        camera_info['active'] = False

                time.sleep(0.1)  # 10 FPS
        
        monitor_thread = threading.Thread(target=monitor_loop, daemon=True)
        monitor_thread.start()
    
    def stop_monitoring(self):
        """Stop camera monitoring."""
        print("🛑 Stopping camera monitoring...")
        self.running = False
        
        # Release all cameras
        for camera_info in self.cameras.values():
            if 'capture' in camera_info and camera_info['capture']:
                camera_info['capture'].release()
        
        print("✅ Camera monitoring stopped")

# Flask Web Application
app = Flask(__name__)
camera_system = WebCameraSystem()

@app.route('/')
def index():
    """Main page."""
    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Web Camera System</title>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <style>
            body { 
                font-family: Arial, sans-serif; 
                margin: 0; 
                padding: 20px; 
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
            }
            .container { max-width: 1200px; margin: 0 auto; }
            .header { 
                text-align: center; 
                background: rgba(255,255,255,0.1); 
                padding: 30px; 
                border-radius: 15px; 
                margin-bottom: 30px;
                backdrop-filter: blur(10px);
            }
            .status { 
                background: rgba(255,255,255,0.1); 
                padding: 20px; 
                border-radius: 15px; 
                margin-bottom: 30px;
                backdrop-filter: blur(10px);
            }
            .cameras { 
                display: grid; 
                grid-template-columns: repeat(auto-fit, minmax(400px, 1fr)); 
                gap: 20px; 
            }
            .camera { 
                background: rgba(255,255,255,0.1); 
                padding: 20px; 
                border-radius: 15px; 
                text-align: center;
                backdrop-filter: blur(10px);
            }
            .camera img { 
                max-width: 100%; 
                height: auto; 
                border-radius: 10px; 
                border: 2px solid rgba(255,255,255,0.3);
            }
            .stats { 
                display: grid; 
                grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); 
                gap: 15px; 
            }
            .stat { 
                background: rgba(255,255,255,0.2); 
                padding: 20px; 
                border-radius: 10px; 
                text-align: center;
            }
            .stat-value { 
                font-size: 28px; 
                font-weight: bold; 
                color: #fff; 
                text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
            }
            .stat-label { 
                font-size: 14px; 
                color: rgba(255,255,255,0.8); 
                margin-top: 5px;
            }
            .controls {
                text-align: center;
                margin: 20px 0;
            }
            .btn {
                background: rgba(255,255,255,0.2);
                color: white;
                border: 2px solid rgba(255,255,255,0.3);
                padding: 10px 20px;
                border-radius: 25px;
                cursor: pointer;
                margin: 0 10px;
                transition: all 0.3s ease;
            }
            .btn:hover {
                background: rgba(255,255,255,0.3);
                transform: translateY(-2px);
            }
            .status-indicator {
                display: inline-block;
                width: 12px;
                height: 12px;
                border-radius: 50%;
                background: #4CAF50;
                margin-right: 8px;
                animation: pulse 2s infinite;
            }
            @keyframes pulse {
                0% { opacity: 1; }
                50% { opacity: 0.5; }
                100% { opacity: 1; }
            }
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🎥 Web Camera System</h1>
                <p><span class="status-indicator"></span>Real-time camera monitoring via web browser</p>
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
                        <div class="stat-value" id="usb-cameras">0</div>
                        <div class="stat-label">USB Cameras</div>
                    </div>
                    <div class="stat">
                        <div class="stat-value" id="ip-cameras">0</div>
                        <div class="stat-label">IP Cameras</div>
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
                
                <div class="controls">
                    <button class="btn" onclick="saveSnapshots()">📸 Save Snapshots</button>
                    <button class="btn" onclick="toggleFullscreen()">🖥️ Fullscreen</button>
                    <button class="btn" onclick="location.reload()">🔄 Refresh</button>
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
                        document.getElementById('usb-cameras').textContent = data.usb_cameras || 0;
                        document.getElementById('ip-cameras').textContent = data.ip_cameras || 0;
                        document.getElementById('active').textContent = data.active_cameras;
                        document.getElementById('fps').textContent = data.fps.toFixed(1);
                        
                        // Update camera grid
                        const grid = document.getElementById('cameras-grid');
                        grid.innerHTML = '';
                        
                        data.camera_list.forEach(camera => {
                            const cameraDiv = document.createElement('div');
                            cameraDiv.className = 'camera';

                            let cameraIcon = camera.type === 'ip' ? '📡' : '📷';
                            let typeInfo = camera.type === 'ip' ? `IP Camera (${camera.brand})` : 'USB Camera';
                            let ipInfo = camera.type === 'ip' ? `<p style="font-size: 12px; color: rgba(255,255,255,0.6);">IP: ${camera.ip}</p>` : '';

                            cameraDiv.innerHTML = `
                                <h4>${cameraIcon} ${camera.name}</h4>
                                <p style="font-size: 14px; color: rgba(255,255,255,0.8);">${typeInfo}</p>
                                <p>Resolution: ${camera.resolution[0]}x${camera.resolution[1]}</p>
                                ${ipInfo}
                                <img src="/video_feed/${camera.id}" alt="${camera.name} Feed"
                                     onerror="this.src='data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iNDAwIiBoZWlnaHQ9IjMwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMTAwJSIgaGVpZ2h0PSIxMDAlIiBmaWxsPSIjNDQ0Ii8+PHRleHQgeD0iNTAlIiB5PSI1MCUiIGZvbnQtZmFtaWx5PSJBcmlhbCIgZm9udC1zaXplPSIxOCIgZmlsbD0iI2FhYSIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZHk9Ii4zZW0iPkNhbWVyYSBOb3QgQXZhaWxhYmxlPC90ZXh0Pjwvc3ZnPg==';">
                                <p style="font-size: 12px; color: rgba(255,255,255,0.7);">
                                    Status: ${camera.active ? '🟢 Active' : '🔴 Inactive'}
                                </p>
                            `;
                            grid.appendChild(cameraDiv);
                        });
                    })
                    .catch(error => console.error('Error:', error));
            }
            
            function saveSnapshots() {
                fetch('/save_snapshots', {method: 'POST'})
                    .then(response => response.json())
                    .then(data => {
                        alert(data.message || 'Snapshots saved!');
                    })
                    .catch(error => console.error('Error:', error));
            }
            
            function toggleFullscreen() {
                if (!document.fullscreenElement) {
                    document.documentElement.requestFullscreen();
                } else {
                    document.exitFullscreen();
                }
            }
            
            // Update status every 2 seconds
            setInterval(updateStatus, 2000);
            updateStatus(); // Initial load
        </script>
    </body>
    </html>
    ''')

@app.route('/status')
def status():
    """Get system status."""
    uptime = (datetime.now() - camera_system.stats['start_time']).total_seconds()

    camera_list = []
    for camera_key, camera_info in camera_system.cameras.items():
        cam_data = {
            'id': camera_key,
            'name': camera_info['name'],
            'type': camera_info['type'],
            'active': camera_info['active'],
            'resolution': camera_info['resolution'],
            'brand': camera_info.get('brand', 'Unknown')
        }

        if camera_info['type'] == 'ip':
            cam_data['ip'] = camera_info.get('ip', 'Unknown')
            cam_data['rtsp_url'] = camera_info.get('rtsp_url', '')

        camera_list.append(cam_data)

    # Get IP camera system stats
    ip_stats = camera_system.ip_camera_system.stats

    return jsonify({
        'running': camera_system.running,
        'uptime': uptime,
        'cameras': len(camera_system.cameras),
        'usb_cameras': ip_stats['usb_cameras'],
        'ip_cameras': ip_stats['ip_cameras'],
        'active_cameras': sum(1 for c in camera_system.cameras.values() if c['active']),
        'frames_processed': camera_system.stats['frames_processed'],
        'fps': camera_system.stats['frames_processed']/uptime if uptime > 0 else 0,
        'discovery_time': ip_stats['discovery_time'],
        'camera_list': camera_list
    })

@app.route('/video_feed/<int:camera_id>')
def video_feed(camera_id):
    """Video feed for specific camera."""
    def generate_frames():
        while True:
            if camera_id in camera_system.frame_data:
                frame = camera_system.frame_data[camera_id]
                
                # Encode frame as JPEG
                ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
                if ret:
                    frame_bytes = buffer.tobytes()
                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            
            time.sleep(0.1)  # 10 FPS for web
    
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/save_snapshots', methods=['POST'])
def save_snapshots():
    """Save snapshots from all cameras."""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    saved_count = 0
    
    for camera_id, camera_info in camera_system.cameras.items():
        if camera_info['active'] and camera_id in camera_system.frame_data:
            filename = f"snapshots/camera_{camera_id}_{timestamp}.jpg"
            cv2.imwrite(filename, camera_system.frame_data[camera_id])
            saved_count += 1
    
    return jsonify({
        'message': f'Saved {saved_count} snapshots',
        'timestamp': timestamp
    })

def main():
    """Main function."""
    print("🎥 Web Camera System")
    print("=" * 50)
    print("Starting web-based camera monitoring...")
    
    # Start camera monitoring
    camera_system.start_monitoring()
    
    print("🌐 Starting web server...")
    print("📱 Access the camera system at:")
    print("   Local:  http://localhost:5000")
    print("   Network: http://your-ip:5000")
    print("\nPress Ctrl+C to stop")
    
    try:
        app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
    except KeyboardInterrupt:
        print("\n🛑 Shutting down...")
    finally:
        camera_system.stop_monitoring()
        print("👋 Web Camera System stopped")

if __name__ == "__main__":
    main()
