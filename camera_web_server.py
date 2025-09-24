#!/usr/bin/env python3
"""
Web-based Camera Streaming Server
Extends the camera system with web interface for remote access.
This is a foundation for universal camera access.

Requirements: pip install flask opencv-python
"""

from flask import Flask, render_template, Response, jsonify
import cv2
import threading
import time
import json
from datetime import datetime
import base64

app = Flask(__name__)

class WebCameraStreamer:
    """Web-based camera streaming using Flask."""
    
    def __init__(self):
        self.cameras = {}
        self.camera_info = {}
        self.running = False
        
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
                            'status': 'active'
                        }
                        
                        self.cameras[i] = cap
                        available_cameras.append(i)
                    else:
                        cap.release()
                else:
                    cap.release()
                    
            except Exception as e:
                print(f"Error testing camera {i}: {e}")
                continue
                
        return available_cameras
    
    def generate_frame(self, camera_id):
        """Generate frames for streaming."""
        cap = self.cameras.get(camera_id)
        if not cap:
            return
            
        while True:
            try:
                ret, frame = cap.read()
                if not ret:
                    break
                    
                # Add timestamp
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                cv2.putText(frame, f"Camera {camera_id + 1} - {timestamp}", 
                           (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                
                # Encode frame
                ret, buffer = cv2.imencode('.jpg', frame)
                if ret:
                    frame_bytes = buffer.tobytes()
                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                           
            except Exception as e:
                print(f"Error generating frame for camera {camera_id}: {e}")
                break

# Global streamer instance
streamer = WebCameraStreamer()

@app.route('/')
def index():
    """Main page showing all cameras."""
    cameras = streamer.discover_cameras()
    return render_template('index.html', cameras=cameras, camera_info=streamer.camera_info)

@app.route('/video_feed/<int:camera_id>')
def video_feed(camera_id):
    """Video streaming route."""
    return Response(streamer.generate_frame(camera_id),
                   mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/cameras')
def api_cameras():
    """API endpoint for camera information."""
    return jsonify({
        'cameras': list(streamer.cameras.keys()),
        'camera_info': streamer.camera_info
    })

@app.route('/api/status')
def api_status():
    """API endpoint for system status."""
    return jsonify({
        'active_cameras': len(streamer.cameras),
        'timestamp': datetime.now().isoformat(),
        'status': 'running'
    })

# HTML template (embedded for simplicity)
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>Camera Monitoring System</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; background-color: #f0f0f0; }
        .header { text-align: center; margin-bottom: 30px; }
        .camera-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(400px, 1fr)); gap: 20px; }
        .camera-container { background: white; border-radius: 8px; padding: 15px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        .camera-title { font-size: 18px; font-weight: bold; margin-bottom: 10px; color: #333; }
        .camera-stream { width: 100%; height: auto; border-radius: 4px; }
        .camera-info { margin-top: 10px; font-size: 12px; color: #666; }
        .status { text-align: center; margin: 20px 0; }
        .no-cameras { text-align: center; color: #999; font-style: italic; }
    </style>
</head>
<body>
    <div class="header">
        <h1>🎥 Camera Monitoring System</h1>
        <p>Real-time surveillance from your shop cameras</p>
    </div>
    
    <div class="status">
        <p>System Status: <strong>Online</strong> | Active Cameras: <strong>{{ cameras|length }}</strong></p>
    </div>
    
    {% if cameras %}
    <div class="camera-grid">
        {% for camera_id in cameras %}
        <div class="camera-container">
            <div class="camera-title">{{ camera_info[camera_id].name }}</div>
            <img src="{{ url_for('video_feed', camera_id=camera_id) }}" class="camera-stream" alt="Camera {{ camera_id + 1 }}">
            <div class="camera-info">
                Resolution: {{ camera_info[camera_id].width }}x{{ camera_info[camera_id].height }} | 
                FPS: {{ "%.1f"|format(camera_info[camera_id].fps) }}
            </div>
        </div>
        {% endfor %}
    </div>
    {% else %}
    <div class="no-cameras">
        <h3>No cameras detected</h3>
        <p>Please check camera connections and refresh the page.</p>
    </div>
    {% endif %}
    
    <script>
        // Auto-refresh page every 30 seconds to check for new cameras
        setTimeout(function() {
            location.reload();
        }, 30000);
        
        // Add error handling for images
        document.querySelectorAll('.camera-stream').forEach(function(img) {
            img.onerror = function() {
                this.src = 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iNDAwIiBoZWlnaHQ9IjMwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMTAwJSIgaGVpZ2h0PSIxMDAlIiBmaWxsPSIjZGRkIi8+PHRleHQgeD0iNTAlIiB5PSI1MCUiIGZvbnQtZmFtaWx5PSJBcmlhbCIgZm9udC1zaXplPSIxOCIgZmlsbD0iIzk5OSIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZHk9Ii4zZW0iPkNhbWVyYSBVbmF2YWlsYWJsZTwvdGV4dD48L3N2Zz4=';
            };
        });
    </script>
</body>
</html>
'''

# Create templates directory and save template
import os
os.makedirs('templates', exist_ok=True)
with open('templates/index.html', 'w') as f:
    f.write(HTML_TEMPLATE)

if __name__ == '__main__':
    print("Starting Camera Web Server...")
    print("Access your cameras at: http://localhost:5000")
    print("For remote access, use your public IP: http://YOUR_PUBLIC_IP:5000")
    print("\nSecurity Warning: This is a basic implementation.")
    print("For production use, add authentication and HTTPS!")
    
    # Run the Flask app
    app.run(host='0.0.0.0', port=5000, debug=True, threaded=True)
