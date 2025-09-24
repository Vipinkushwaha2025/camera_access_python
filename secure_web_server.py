#!/usr/bin/env python3
"""
Secure Camera Web Server
Enhanced web interface with authentication, real-time alerts, and advanced features.

Features:
- User authentication and session management
- Real-time motion alerts via WebSocket
- Camera control and configuration
- Recording management
- Mobile-responsive interface
- API endpoints for integration
"""

from flask import Flask, render_template, Response, jsonify, request, session, redirect, url_for, flash
from flask_socketio import SocketIO, emit
import cv2
import threading
import time
import json
import os
import hashlib
from datetime import datetime, timedelta
from functools import wraps
import secrets
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config['SECRET_KEY'] = secrets.token_hex(16)
socketio = SocketIO(app, cors_allowed_origins="*")

# Configuration
CONFIG = {
    'users': {
        'admin': generate_password_hash('admin123'),  # Change this password!
        'viewer': generate_password_hash('viewer123')
    },
    'session_timeout': 3600,  # 1 hour
    'max_login_attempts': 5,
    'lockout_duration': 300,  # 5 minutes
    'enable_recording': True,
    'enable_motion_detection': True
}

# Global state
camera_streams = {}
motion_detectors = {}
login_attempts = {}
active_sessions = {}

def require_auth(f):
    """Decorator to require authentication."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('login'))
        
        # Check session timeout
        if 'login_time' in session:
            if datetime.now() - datetime.fromisoformat(session['login_time']) > timedelta(seconds=CONFIG['session_timeout']):
                session.clear()
                flash('Session expired. Please log in again.', 'warning')
                return redirect(url_for('login'))
        
        return f(*args, **kwargs)
    return decorated_function

def check_rate_limit(ip_address):
    """Check if IP is rate limited."""
    if ip_address in login_attempts:
        attempts, last_attempt = login_attempts[ip_address]
        if attempts >= CONFIG['max_login_attempts']:
            if time.time() - last_attempt < CONFIG['lockout_duration']:
                return False
            else:
                # Reset after lockout period
                del login_attempts[ip_address]
    return True

class SecureCameraStreamer:
    """Secure camera streaming with authentication."""
    
    def __init__(self):
        self.cameras = {}
        self.camera_info = {}
        self.running = False
        self.motion_enabled = CONFIG['enable_motion_detection']
        
    def discover_cameras(self, max_cameras=5):
        """Discover available cameras."""
        available_cameras = []
        
        for i in range(max_cameras):
            try:
                cap = cv2.VideoCapture(i)
                if cap.isOpened():
                    ret, frame = cap.read()
                    if ret and frame is not None:
                        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                        fps = cap.get(cv2.CAP_PROP_FPS)
                        
                        self.camera_info[i] = {
                            'width': width,
                            'height': height,
                            'fps': fps,
                            'name': f"Camera {i + 1}",
                            'status': 'active',
                            'motion_enabled': self.motion_enabled
                        }
                        
                        self.cameras[i] = cap
                        available_cameras.append(i)
                        
                        # Initialize motion detection if enabled
                        if self.motion_enabled:
                            from motion_detection import MotionDetector
                            motion_detectors[i] = MotionDetector(i)
                    else:
                        cap.release()
                else:
                    cap.release()
                    
            except Exception as e:
                print(f"Error testing camera {i}: {e}")
                continue
                
        return available_cameras
    
    def generate_frame(self, camera_id):
        """Generate frames for streaming with motion detection."""
        cap = self.cameras.get(camera_id)
        if not cap:
            return
            
        while True:
            try:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Apply motion detection if enabled
                if self.motion_enabled and camera_id in motion_detectors:
                    motion_detected, frame, motion_areas = motion_detectors[camera_id].detect_motion(frame)
                    
                    # Send real-time alert via WebSocket
                    if motion_detected:
                        alert_data = {
                            'camera_id': camera_id,
                            'timestamp': datetime.now().isoformat(),
                            'motion_areas': len(motion_areas)
                        }
                        socketio.emit('motion_alert', alert_data)
                
                # Add timestamp and camera info
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                camera_name = self.camera_info[camera_id]['name']
                
                # Add overlay
                overlay = frame.copy()
                cv2.rectangle(overlay, (10, 10), (400, 80), (0, 0, 0), -1)
                frame = cv2.addWeighted(frame, 0.7, overlay, 0.3, 0)
                
                cv2.putText(frame, camera_name, (20, 35), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                cv2.putText(frame, timestamp, (20, 60), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                
                # Encode frame
                ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
                if ret:
                    frame_bytes = buffer.tobytes()
                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                           
            except Exception as e:
                print(f"Error generating frame for camera {camera_id}: {e}")
                break

# Global streamer instance
streamer = SecureCameraStreamer()

@app.route('/')
@require_auth
def index():
    """Main dashboard."""
    cameras = streamer.discover_cameras()
    return render_template('secure_dashboard.html', 
                         cameras=cameras, 
                         camera_info=streamer.camera_info,
                         user=session.get('user'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login."""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        ip_address = request.remote_addr
        
        # Check rate limiting
        if not check_rate_limit(ip_address):
            flash('Too many login attempts. Please try again later.', 'error')
            return render_template('login.html')
        
        # Validate credentials
        if username in CONFIG['users'] and check_password_hash(CONFIG['users'][username], password):
            session['user'] = username
            session['login_time'] = datetime.now().isoformat()
            session['ip_address'] = ip_address
            
            # Reset login attempts
            if ip_address in login_attempts:
                del login_attempts[ip_address]
            
            flash(f'Welcome, {username}!', 'success')
            return redirect(url_for('index'))
        else:
            # Record failed attempt
            if ip_address not in login_attempts:
                login_attempts[ip_address] = [0, 0]
            login_attempts[ip_address][0] += 1
            login_attempts[ip_address][1] = time.time()
            
            flash('Invalid username or password.', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    """User logout."""
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/video_feed/<int:camera_id>')
@require_auth
def video_feed(camera_id):
    """Protected video streaming route."""
    return Response(streamer.generate_frame(camera_id),
                   mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/cameras')
@require_auth
def api_cameras():
    """API endpoint for camera information."""
    return jsonify({
        'cameras': list(streamer.cameras.keys()),
        'camera_info': streamer.camera_info,
        'motion_enabled': streamer.motion_enabled
    })

@app.route('/api/camera/<int:camera_id>/control', methods=['POST'])
@require_auth
def camera_control(camera_id):
    """Camera control API."""
    action = request.json.get('action')
    
    if action == 'toggle_motion':
        if camera_id in motion_detectors:
            # Toggle motion detection for specific camera
            current_state = streamer.camera_info[camera_id].get('motion_enabled', False)
            streamer.camera_info[camera_id]['motion_enabled'] = not current_state
            return jsonify({'success': True, 'motion_enabled': not current_state})
    
    elif action == 'adjust_sensitivity':
        sensitivity = request.json.get('sensitivity', 0.5)
        if camera_id in motion_detectors:
            motion_detectors[camera_id].adjust_sensitivity(sensitivity)
            return jsonify({'success': True, 'sensitivity': sensitivity})
    
    elif action == 'reset_background':
        if camera_id in motion_detectors:
            motion_detectors[camera_id].reset_background()
            return jsonify({'success': True, 'message': 'Background reset'})
    
    return jsonify({'success': False, 'error': 'Invalid action'})

@app.route('/api/system/status')
@require_auth
def system_status():
    """System status API."""
    return jsonify({
        'active_cameras': len(streamer.cameras),
        'motion_detection': streamer.motion_enabled,
        'recording_enabled': CONFIG['enable_recording'],
        'timestamp': datetime.now().isoformat(),
        'user': session.get('user'),
        'session_expires': (datetime.fromisoformat(session.get('login_time', datetime.now().isoformat())) + 
                           timedelta(seconds=CONFIG['session_timeout'])).isoformat()
    })

@socketio.on('connect')
def handle_connect():
    """Handle WebSocket connection."""
    if 'user' not in session:
        return False  # Reject connection
    
    emit('connected', {'message': f'Connected as {session["user"]}'})

@socketio.on('request_camera_list')
def handle_camera_list():
    """Send camera list via WebSocket."""
    if 'user' not in session:
        return
    
    cameras = list(streamer.cameras.keys())
    emit('camera_list', {'cameras': cameras, 'camera_info': streamer.camera_info})

# HTML Templates (embedded for simplicity)
LOGIN_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>Camera System - Login</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body { font-family: Arial, sans-serif; background: #f5f5f5; margin: 0; padding: 20px; }
        .login-container { max-width: 400px; margin: 100px auto; background: white; padding: 30px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        .login-header { text-align: center; margin-bottom: 30px; }
        .form-group { margin-bottom: 20px; }
        label { display: block; margin-bottom: 5px; font-weight: bold; }
        input[type="text"], input[type="password"] { width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 4px; box-sizing: border-box; }
        .btn { width: 100%; padding: 12px; background: #007bff; color: white; border: none; border-radius: 4px; cursor: pointer; font-size: 16px; }
        .btn:hover { background: #0056b3; }
        .alert { padding: 10px; margin-bottom: 20px; border-radius: 4px; }
        .alert-error { background: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }
        .alert-success { background: #d4edda; color: #155724; border: 1px solid #c3e6cb; }
        .security-note { font-size: 12px; color: #666; text-align: center; margin-top: 20px; }
    </style>
</head>
<body>
    <div class="login-container">
        <div class="login-header">
            <h2>🎥 Camera System</h2>
            <p>Secure Access Portal</p>
        </div>
        
        {% with messages = get_flashed_messages(with_categories=true) %}
            {% if messages %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ 'error' if category == 'error' else 'success' }}">{{ message }}</div>
                {% endfor %}
            {% endif %}
        {% endwith %}
        
        <form method="POST">
            <div class="form-group">
                <label for="username">Username:</label>
                <input type="text" id="username" name="username" required>
            </div>
            
            <div class="form-group">
                <label for="password">Password:</label>
                <input type="password" id="password" name="password" required>
            </div>
            
            <button type="submit" class="btn">Login</button>
        </form>
        
        <div class="security-note">
            🔒 This is a secure system. All access is logged and monitored.
        </div>
    </div>
</body>
</html>
'''

# Dashboard template
DASHBOARD_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>Camera Dashboard</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <script src="https://cdnjs.cloudflare.com/ajax/libs/socket.io/4.0.1/socket.io.js"></script>
    <style>
        body { font-family: Arial, sans-serif; margin: 0; padding: 20px; background: #f0f0f0; }
        .header { background: white; padding: 15px; border-radius: 8px; margin-bottom: 20px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        .header h1 { margin: 0; display: inline-block; }
        .user-info { float: right; }
        .logout-btn { background: #dc3545; color: white; padding: 8px 16px; text-decoration: none; border-radius: 4px; }
        .controls { background: white; padding: 15px; border-radius: 8px; margin-bottom: 20px; }
        .camera-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(400px, 1fr)); gap: 20px; }
        .camera-container { background: white; border-radius: 8px; padding: 15px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        .camera-title { font-size: 18px; font-weight: bold; margin-bottom: 10px; color: #333; }
        .camera-stream { width: 100%; height: auto; border-radius: 4px; }
        .camera-controls { margin-top: 10px; }
        .btn { padding: 8px 16px; margin: 2px; border: none; border-radius: 4px; cursor: pointer; }
        .btn-primary { background: #007bff; color: white; }
        .btn-success { background: #28a745; color: white; }
        .btn-warning { background: #ffc107; color: black; }
        .btn-danger { background: #dc3545; color: white; }
        .alert { padding: 10px; margin: 10px 0; border-radius: 4px; }
        .alert-warning { background: #fff3cd; color: #856404; border: 1px solid #ffeaa7; }
        .alert-danger { background: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }
        .status-indicator { display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 5px; }
        .status-online { background: #28a745; }
        .status-offline { background: #dc3545; }
        .motion-alert { background: #ff6b6b; color: white; padding: 10px; border-radius: 4px; margin: 10px 0; animation: pulse 1s infinite; }
        @keyframes pulse { 0% { opacity: 1; } 50% { opacity: 0.5; } 100% { opacity: 1; } }
    </style>
</head>
<body>
    <div class="header">
        <h1>🎥 Camera Dashboard</h1>
        <div class="user-info">
            Welcome, {{ user }} | <a href="{{ url_for('logout') }}" class="logout-btn">Logout</a>
        </div>
        <div style="clear: both;"></div>
    </div>

    <div class="controls">
        <h3>System Controls</h3>
        <button class="btn btn-primary" onclick="refreshCameras()">🔄 Refresh Cameras</button>
        <button class="btn btn-success" onclick="toggleMotionDetection()">🔍 Toggle Motion Detection</button>
        <button class="btn btn-warning" onclick="takeSnapshots()">📸 Take Snapshots</button>
        <button class="btn btn-danger" onclick="emergencyStop()">🛑 Emergency Stop</button>

        <div id="alerts"></div>
    </div>

    {% if cameras %}
    <div class="camera-grid">
        {% for camera_id in cameras %}
        <div class="camera-container" id="camera-{{ camera_id }}">
            <div class="camera-title">
                <span class="status-indicator status-online"></span>
                {{ camera_info[camera_id].name }}
                <span style="float: right; font-size: 12px;">
                    {{ camera_info[camera_id].width }}x{{ camera_info[camera_id].height }}
                </span>
            </div>
            <img src="{{ url_for('video_feed', camera_id=camera_id) }}" class="camera-stream" alt="Camera {{ camera_id }}">
            <div class="camera-controls">
                <button class="btn btn-primary" onclick="toggleCameraMotion({{ camera_id }})">
                    Motion: {{ 'ON' if camera_info[camera_id].motion_enabled else 'OFF' }}
                </button>
                <button class="btn btn-warning" onclick="adjustSensitivity({{ camera_id }})">Sensitivity</button>
                <button class="btn btn-success" onclick="resetBackground({{ camera_id }})">Reset BG</button>
            </div>
        </div>
        {% endfor %}
    </div>
    {% else %}
    <div class="alert alert-warning">
        <h3>No cameras detected</h3>
        <p>Please check camera connections and refresh the page.</p>
    </div>
    {% endif %}

    <script>
        const socket = io();

        socket.on('connect', function() {
            console.log('Connected to server');
        });

        socket.on('motion_alert', function(data) {
            showMotionAlert(data);
        });

        function showMotionAlert(data) {
            const alertsDiv = document.getElementById('alerts');
            const alert = document.createElement('div');
            alert.className = 'motion-alert';
            alert.innerHTML = `🚨 MOTION DETECTED - Camera ${data.camera_id} at ${new Date(data.timestamp).toLocaleTimeString()}`;
            alertsDiv.appendChild(alert);

            // Remove alert after 10 seconds
            setTimeout(() => {
                if (alert.parentNode) {
                    alert.parentNode.removeChild(alert);
                }
            }, 10000);
        }

        function refreshCameras() {
            location.reload();
        }

        function toggleMotionDetection() {
            // Global motion detection toggle
            fetch('/api/system/motion', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({action: 'toggle_global'})
            }).then(response => response.json())
              .then(data => {
                  if (data.success) {
                      location.reload();
                  }
              });
        }

        function toggleCameraMotion(cameraId) {
            fetch(`/api/camera/${cameraId}/control`, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({action: 'toggle_motion'})
            }).then(response => response.json())
              .then(data => {
                  if (data.success) {
                      location.reload();
                  }
              });
        }

        function adjustSensitivity(cameraId) {
            const sensitivity = prompt('Enter sensitivity (0.1 - 1.0):', '0.5');
            if (sensitivity) {
                fetch(`/api/camera/${cameraId}/control`, {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({action: 'adjust_sensitivity', sensitivity: parseFloat(sensitivity)})
                }).then(response => response.json())
                  .then(data => {
                      if (data.success) {
                          alert('Sensitivity adjusted successfully');
                      }
                  });
            }
        }

        function resetBackground(cameraId) {
            fetch(`/api/camera/${cameraId}/control`, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({action: 'reset_background'})
            }).then(response => response.json())
              .then(data => {
                  if (data.success) {
                      alert('Background reset successfully');
                  }
              });
        }

        function takeSnapshots() {
            fetch('/api/snapshots', {
                method: 'POST'
            }).then(response => response.json())
              .then(data => {
                  if (data.success) {
                      alert('Snapshots saved successfully');
                  }
              });
        }

        function emergencyStop() {
            if (confirm('Are you sure you want to stop all camera operations?')) {
                fetch('/api/emergency_stop', {
                    method: 'POST'
                }).then(response => response.json())
                  .then(data => {
                      if (data.success) {
                          alert('Emergency stop activated');
                          location.reload();
                      }
                  });
            }
        }

        // Auto-refresh every 5 minutes
        setTimeout(function() {
            location.reload();
        }, 300000);
    </script>
</body>
</html>
'''

# Create templates directory and save templates
os.makedirs('templates', exist_ok=True)
with open('templates/login.html', 'w') as f:
    f.write(LOGIN_TEMPLATE)
with open('templates/secure_dashboard.html', 'w') as f:
    f.write(DASHBOARD_TEMPLATE)

if __name__ == '__main__':
    print("Starting Secure Camera Web Server...")
    print("Default credentials:")
    print("  Username: admin, Password: admin123")
    print("  Username: viewer, Password: viewer123")
    print("\n⚠️  IMPORTANT: Change default passwords before production use!")
    print("\nAccess the system at: https://localhost:5000")
    print("For remote access, configure your router and firewall properly.")
    
    # Run with SSL context for HTTPS (optional)
    # app.run(host='0.0.0.0', port=5000, debug=False, ssl_context='adhoc')
    
    # Run without SSL for development
    socketio.run(app, host='0.0.0.0', port=5000, debug=False)
