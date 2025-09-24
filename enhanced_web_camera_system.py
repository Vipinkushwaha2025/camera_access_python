#!/usr/bin/env python3
"""
Enhanced Web Camera System with Device Toggle
Web-based camera monitoring with individual device camera preview toggles.
"""

import cv2
import numpy as np
import time
import threading
import json
import os
from datetime import datetime
from flask import Flask, render_template_string, Response, jsonify, request

class EnhancedWebCameraSystem:
    """Enhanced web camera system with device-specific controls."""
    
    def __init__(self):
        self.cameras = {}
        self.running = False
        self.frame_data = {}
        self.camera_states = {}  # Track individual camera on/off states
        self.stats = {
            'start_time': datetime.now(),
            'frames_processed': 0,
            'cameras_detected': 0
        }
        
        # Create directories
        os.makedirs('recordings', exist_ok=True)
        os.makedirs('snapshots', exist_ok=True)
        
        # Load camera configuration
        self.load_camera_config()
        
        # Initialize camera states (all off by default)
        for camera_key in self.cameras.keys():
            self.camera_states[camera_key] = False
    
    def load_camera_config(self):
        """Load camera configuration from discovered cameras."""
        config_path = 'config/discovered_cameras.json'
        
        if os.path.exists(config_path):
            try:
                with open(config_path, 'r') as f:
                    config = json.load(f)
                
                print("📁 Loading discovered camera configuration...")
                
                for cam_config in config.get('cameras', {}).get('ip_cameras', []):
                    camera_key = f"ip_{cam_config['ip'].replace('.', '_')}"
                    
                    self.cameras[camera_key] = {
                        'type': 'ip',
                        'name': cam_config['name'],
                        'ip': cam_config['ip'],
                        'username': cam_config['username'],
                        'password': cam_config['password'],
                        'rtsp_url': cam_config['rtsp_url'],
                        'brand': cam_config.get('brand', 'Unknown'),
                        'resolution': tuple(cam_config['resolution']),
                        'fps': cam_config.get('fps', 30),
                        'capture': None,
                        'active': False,  # Start inactive
                        'source': cam_config['rtsp_url']
                    }
                    
                    print(f"✅ Loaded: {cam_config['name']} ({cam_config['ip']})")
                
                self.stats['cameras_detected'] = len(self.cameras)
                print(f"📊 Total cameras loaded: {len(self.cameras)}")
                
            except Exception as e:
                print(f"❌ Error loading camera config: {e}")
                self.create_demo_cameras()
        else:
            print("⚠️ No camera configuration found, creating demo cameras")
            self.create_demo_cameras()
    
    def create_demo_cameras(self):
        """Create demo cameras for testing."""
        # Add USB cameras if available
        for camera_id in range(2):
            try:
                cap = cv2.VideoCapture(camera_id)
                if cap.isOpened():
                    ret, frame = cap.read()
                    if ret:
                        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                        
                        camera_key = f"usb_{camera_id}"
                        self.cameras[camera_key] = {
                            'type': 'usb',
                            'name': f'USB Camera {camera_id}',
                            'capture': cap,
                            'active': False,
                            'resolution': (width, height),
                            'source': camera_id,
                            'brand': 'USB'
                        }
                        print(f"✅ Found USB Camera {camera_id}")
                    else:
                        cap.release()
                else:
                    cap.release()
            except:
                pass
        
        # Add demo IP camera for testing
        if not self.cameras:
            self.cameras['demo_camera'] = {
                'type': 'demo',
                'name': 'Demo Camera (No cameras found)',
                'active': False,
                'resolution': (640, 480),
                'source': 'demo',
                'brand': 'Demo'
            }
        
        self.stats['cameras_detected'] = len(self.cameras)
    
    def toggle_camera(self, camera_key, state):
        """Toggle individual camera on/off."""
        if camera_key not in self.cameras:
            return False
        
        self.camera_states[camera_key] = state
        camera = self.cameras[camera_key]
        
        if state:
            # Turn camera ON
            print(f"🔛 Turning ON: {camera['name']}")
            camera['active'] = True
            
            # Initialize capture for IP cameras
            if camera['type'] == 'ip' and camera['capture'] is None:
                try:
                    cap = cv2.VideoCapture(camera['rtsp_url'])
                    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                    cap.set(cv2.CAP_PROP_TIMEOUT, 5000)
                    
                    if cap.isOpened():
                        camera['capture'] = cap
                        print(f"✅ Connected to {camera['name']}")
                    else:
                        print(f"❌ Failed to connect to {camera['name']}")
                        camera['active'] = False
                        return False
                except Exception as e:
                    print(f"❌ Error connecting to {camera['name']}: {e}")
                    camera['active'] = False
                    return False
        else:
            # Turn camera OFF
            print(f"🔴 Turning OFF: {camera['name']}")
            camera['active'] = False
            
            # Release capture for IP cameras
            if camera['type'] == 'ip' and camera['capture']:
                try:
                    camera['capture'].release()
                    camera['capture'] = None
                except:
                    pass
        
        return True
    
    def start_monitoring(self):
        """Start camera monitoring in background."""
        self.running = True
        print("🚀 Starting enhanced camera monitoring...")
        
        def monitor_loop():
            while self.running:
                for camera_key, camera_info in self.cameras.items():
                    # Only process cameras that are turned ON
                    if not self.camera_states.get(camera_key, False) or not camera_info['active']:
                        continue
                    
                    try:
                        if camera_info['type'] == 'demo':
                            # Create demo frame
                            frame = np.zeros((480, 640, 3), dtype=np.uint8)
                            cv2.rectangle(frame, (50, 50), (590, 430), (0, 255, 0), 2)
                            cv2.putText(frame, "DEMO CAMERA", (200, 200), 
                                      cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                            cv2.putText(frame, "No real cameras found", (150, 250), 
                                      cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                            cv2.putText(frame, timestamp, (50, 400), 
                                      cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                            self.frame_data[camera_key] = frame
                            self.stats['frames_processed'] += 1
                            
                        else:
                            # Real camera (USB or IP)
                            cap = camera_info['capture']
                            if cap and cap.isOpened():
                                ret, frame = cap.read()
                                if ret:
                                    # Add overlay information
                                    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                                    camera_label = f"{camera_info['name']} - {timestamp}"
                                    
                                    if camera_info['type'] == 'ip':
                                        camera_label = f"{camera_info['brand']} ({camera_info['ip']}) - {timestamp}"
                                    
                                    cv2.putText(frame, camera_label, (10, 30), 
                                              cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                                    
                                    # Add resolution and status info
                                    res_text = f"Resolution: {camera_info['resolution'][0]}x{camera_info['resolution'][1]}"
                                    cv2.putText(frame, res_text, (10, 60), 
                                              cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                                    
                                    status_text = f"Status: LIVE | Type: {camera_info['type'].upper()}"
                                    cv2.putText(frame, status_text, (10, 90), 
                                              cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
                                    
                                    self.frame_data[camera_key] = frame
                                    self.stats['frames_processed'] += 1
                                else:
                                    print(f"⚠️ Lost connection to {camera_info['name']}")
                                    # Create offline frame
                                    frame = np.zeros((480, 640, 3), dtype=np.uint8)
                                    cv2.putText(frame, f"{camera_info['name']}", (50, 200), 
                                              cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                                    cv2.putText(frame, "CONNECTION LOST", (50, 250), 
                                              cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                                    self.frame_data[camera_key] = frame
                            else:
                                # Camera not available
                                frame = np.zeros((480, 640, 3), dtype=np.uint8)
                                cv2.putText(frame, f"{camera_info['name']}", (50, 200), 
                                          cv2.FONT_HERSHEY_SIMPLEX, 1, (128, 128, 128), 2)
                                cv2.putText(frame, "CAMERA OFFLINE", (50, 250), 
                                          cv2.FONT_HERSHEY_SIMPLEX, 1, (128, 128, 128), 2)
                                self.frame_data[camera_key] = frame
                                
                    except Exception as e:
                        print(f"❌ Error processing {camera_info['name']}: {e}")
                        # Create error frame
                        frame = np.zeros((480, 640, 3), dtype=np.uint8)
                        cv2.putText(frame, f"{camera_info['name']}", (50, 200), 
                                  cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                        cv2.putText(frame, "ERROR", (50, 250), 
                                  cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                        self.frame_data[camera_key] = frame
                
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
                try:
                    camera_info['capture'].release()
                except:
                    pass
        
        cv2.destroyAllWindows()
        print("✅ Camera monitoring stopped")

# Flask Web Application
app = Flask(__name__)
camera_system = EnhancedWebCameraSystem()

@app.route('/')
def index():
    """Main page with camera toggles."""
    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Enhanced Camera System</title>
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
            .container { max-width: 1400px; margin: 0 auto; }
            .header { 
                text-align: center; 
                background: rgba(255,255,255,0.1); 
                padding: 30px; 
                border-radius: 15px; 
                margin-bottom: 30px;
                backdrop-filter: blur(10px);
            }
            .controls-panel {
                background: rgba(255,255,255,0.1);
                padding: 20px;
                border-radius: 15px;
                margin-bottom: 30px;
                backdrop-filter: blur(10px);
            }
            .camera-controls {
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
                gap: 15px;
                margin-bottom: 20px;
            }
            .camera-control {
                background: rgba(255,255,255,0.2);
                padding: 15px;
                border-radius: 10px;
                display: flex;
                justify-content: space-between;
                align-items: center;
            }
            .camera-info {
                flex-grow: 1;
            }
            .camera-name {
                font-weight: bold;
                font-size: 16px;
            }
            .camera-details {
                font-size: 12px;
                color: rgba(255,255,255,0.7);
                margin-top: 5px;
            }
            .toggle-switch {
                position: relative;
                width: 60px;
                height: 30px;
                background: #ccc;
                border-radius: 15px;
                cursor: pointer;
                transition: background 0.3s;
            }
            .toggle-switch.active {
                background: #4CAF50;
            }
            .toggle-slider {
                position: absolute;
                top: 3px;
                left: 3px;
                width: 24px;
                height: 24px;
                background: white;
                border-radius: 50%;
                transition: transform 0.3s;
            }
            .toggle-switch.active .toggle-slider {
                transform: translateX(30px);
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
                position: relative;
            }
            .camera.inactive {
                opacity: 0.5;
            }
            .camera img { 
                max-width: 100%; 
                height: auto; 
                border-radius: 10px; 
                border: 2px solid rgba(255,255,255,0.3);
            }
            .camera-status {
                position: absolute;
                top: 10px;
                right: 10px;
                padding: 5px 10px;
                border-radius: 15px;
                font-size: 12px;
                font-weight: bold;
            }
            .status-live {
                background: #4CAF50;
                color: white;
            }
            .status-off {
                background: #f44336;
                color: white;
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
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🎥 Enhanced Camera System</h1>
                <p>Individual camera control with toggle switches</p>
            </div>
            
            <div class="controls-panel">
                <h3>📹 Camera Controls</h3>
                <div class="camera-controls" id="camera-controls">
                    <!-- Camera controls will be loaded here -->
                </div>
                
                <div style="text-align: center; margin-top: 20px;">
                    <button class="btn" onclick="toggleAllCameras(true)">🔛 Turn All ON</button>
                    <button class="btn" onclick="toggleAllCameras(false)">🔴 Turn All OFF</button>
                    <button class="btn" onclick="saveSnapshots()">📸 Save Snapshots</button>
                    <button class="btn" onclick="location.reload()">🔄 Refresh</button>
                </div>
            </div>
            
            <div class="cameras" id="cameras-grid">
                <!-- Camera feeds will be loaded here -->
            </div>
        </div>
        
        <script>
            let cameraStates = {};
            
            function updateCameraControls() {
                fetch('/status')
                    .then(response => response.json())
                    .then(data => {
                        const controlsDiv = document.getElementById('camera-controls');
                        controlsDiv.innerHTML = '';
                        
                        data.camera_list.forEach(camera => {
                            const isActive = cameraStates[camera.id] || false;
                            
                            const controlDiv = document.createElement('div');
                            controlDiv.className = 'camera-control';
                            controlDiv.innerHTML = `
                                <div class="camera-info">
                                    <div class="camera-name">${camera.name}</div>
                                    <div class="camera-details">
                                        ${camera.type.toUpperCase()} | ${camera.resolution[0]}x${camera.resolution[1]}
                                        ${camera.ip ? ' | ' + camera.ip : ''}
                                    </div>
                                </div>
                                <div class="toggle-switch ${isActive ? 'active' : ''}" onclick="toggleCamera('${camera.id}')">
                                    <div class="toggle-slider"></div>
                                </div>
                            `;
                            controlsDiv.appendChild(controlDiv);
                        });
                        
                        updateCameraGrid(data.camera_list);
                    })
                    .catch(error => console.error('Error:', error));
            }
            
            function updateCameraGrid(cameraList) {
                const grid = document.getElementById('cameras-grid');
                grid.innerHTML = '';
                
                cameraList.forEach(camera => {
                    const isActive = cameraStates[camera.id] || false;
                    const cameraDiv = document.createElement('div');
                    cameraDiv.className = `camera ${isActive ? '' : 'inactive'}`;
                    
                    let cameraIcon = camera.type === 'ip' ? '📡' : camera.type === 'usb' ? '📷' : '🎬';
                    let typeInfo = camera.type === 'ip' ? `IP Camera (${camera.brand})` : 
                                  camera.type === 'usb' ? 'USB Camera' : 'Demo Camera';
                    let ipInfo = camera.type === 'ip' ? `<p style="font-size: 12px; color: rgba(255,255,255,0.6);">IP: ${camera.ip}</p>` : '';
                    
                    cameraDiv.innerHTML = `
                        <div class="camera-status ${isActive ? 'status-live' : 'status-off'}">
                            ${isActive ? 'LIVE' : 'OFF'}
                        </div>
                        <h4>${cameraIcon} ${camera.name}</h4>
                        <p style="font-size: 14px; color: rgba(255,255,255,0.8);">${typeInfo}</p>
                        <p>Resolution: ${camera.resolution[0]}x${camera.resolution[1]}</p>
                        ${ipInfo}
                        ${isActive ? 
                            `<img src="/video_feed/${camera.id}" alt="${camera.name} Feed" 
                                 onerror="this.src='data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iNDAwIiBoZWlnaHQ9IjMwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMTAwJSIgaGVpZ2h0PSIxMDAlIiBmaWxsPSIjNDQ0Ii8+PHRleHQgeD0iNTAlIiB5PSI1MCUiIGZvbnQtZmFtaWx5PSJBcmlhbCIgZm9udC1zaXplPSIxOCIgZmlsbD0iI2FhYSIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZHk9Ii4zZW0iPkNhbWVyYSBPZmZsaW5lPC90ZXh0Pjwvc3ZnPg==';">` :
                            `<div style="height: 200px; background: rgba(0,0,0,0.3); border-radius: 10px; display: flex; align-items: center; justify-content: center; border: 2px solid rgba(255,255,255,0.3);">
                                <span style="font-size: 18px; color: rgba(255,255,255,0.7);">Camera OFF</span>
                            </div>`
                        }
                    `;
                    grid.appendChild(cameraDiv);
                });
            }
            
            function toggleCamera(cameraId) {
                const newState = !cameraStates[cameraId];
                cameraStates[cameraId] = newState;
                
                fetch('/toggle_camera', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({camera_id: cameraId, state: newState})
                })
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        updateCameraControls();
                    } else {
                        alert('Failed to toggle camera: ' + data.message);
                        cameraStates[cameraId] = !newState; // Revert state
                    }
                })
                .catch(error => {
                    console.error('Error:', error);
                    cameraStates[cameraId] = !newState; // Revert state
                });
            }
            
            function toggleAllCameras(state) {
                fetch('/toggle_all_cameras', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({state: state})
                })
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        // Update all camera states
                        Object.keys(cameraStates).forEach(id => {
                            cameraStates[id] = state;
                        });
                        updateCameraControls();
                    }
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
            
            // Update every 3 seconds
            setInterval(updateCameraControls, 3000);
            updateCameraControls(); // Initial load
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
            'active': camera_system.camera_states.get(camera_key, False),
            'resolution': camera_info['resolution'],
            'brand': camera_info.get('brand', 'Unknown')
        }
        
        if camera_info['type'] == 'ip':
            cam_data['ip'] = camera_info.get('ip', 'Unknown')
        
        camera_list.append(cam_data)
    
    return jsonify({
        'running': camera_system.running,
        'uptime': uptime,
        'cameras': len(camera_system.cameras),
        'active_cameras': sum(1 for state in camera_system.camera_states.values() if state),
        'frames_processed': camera_system.stats['frames_processed'],
        'fps': camera_system.stats['frames_processed']/uptime if uptime > 0 else 0,
        'camera_list': camera_list
    })

@app.route('/toggle_camera', methods=['POST'])
def toggle_camera():
    """Toggle individual camera on/off."""
    data = request.get_json()
    camera_id = data.get('camera_id')
    state = data.get('state', False)
    
    success = camera_system.toggle_camera(camera_id, state)
    
    return jsonify({
        'success': success,
        'camera_id': camera_id,
        'state': state,
        'message': f"Camera {'enabled' if state else 'disabled'}" if success else "Failed to toggle camera"
    })

@app.route('/toggle_all_cameras', methods=['POST'])
def toggle_all_cameras():
    """Toggle all cameras on/off."""
    data = request.get_json()
    state = data.get('state', False)
    
    success_count = 0
    for camera_key in camera_system.cameras.keys():
        if camera_system.toggle_camera(camera_key, state):
            success_count += 1
    
    return jsonify({
        'success': success_count > 0,
        'cameras_toggled': success_count,
        'total_cameras': len(camera_system.cameras),
        'state': state
    })

@app.route('/video_feed/<camera_id>')
def video_feed(camera_id):
    """Video feed for specific camera."""
    def generate_frames():
        while True:
            if camera_id in camera_system.frame_data and camera_system.camera_states.get(camera_id, False):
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
    """Save snapshots from active cameras."""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    saved_count = 0
    
    for camera_key, camera_info in camera_system.cameras.items():
        if camera_system.camera_states.get(camera_key, False) and camera_key in camera_system.frame_data:
            filename = f"snapshots/{camera_info['name'].replace(' ', '_')}_{timestamp}.jpg"
            cv2.imwrite(filename, camera_system.frame_data[camera_key])
            saved_count += 1
    
    return jsonify({
        'message': f'Saved {saved_count} snapshots from active cameras',
        'timestamp': timestamp
    })

def main():
    """Main function."""
    print("🎥 Enhanced Web Camera System with Device Toggles")
    print("=" * 60)
    print("Starting enhanced camera monitoring with individual device controls...")
    
    # Start camera monitoring
    camera_system.start_monitoring()
    
    print("🌐 Starting web server...")
    print("📱 Access the enhanced camera system at:")
    print("   Local:  http://localhost:5000")
    print("   Network: http://your-ip:5000")
    print("\n✨ Features:")
    print("   • Individual camera on/off toggles")
    print("   • Real-time camera status indicators")
    print("   • Turn all cameras on/off with one click")
    print("   • Save snapshots from active cameras only")
    print("\nPress Ctrl+C to stop")
    
    try:
        app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
    except KeyboardInterrupt:
        print("\n🛑 Shutting down...")
    finally:
        camera_system.stop_monitoring()
        print("👋 Enhanced Camera System stopped")

if __name__ == "__main__":
    main()
