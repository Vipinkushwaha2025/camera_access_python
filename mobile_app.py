#!/usr/bin/env python3
"""
Mobile Progressive Web App (PWA) Server
Optimized mobile interface for camera monitoring with offline capabilities,
push notifications, and native app-like experience.

Features:
- Mobile-first responsive design
- Progressive Web App capabilities
- Offline functionality with service worker
- Push notifications for alerts
- Touch-friendly interface
- Fullscreen camera viewing
- Gesture controls
"""

from flask import Flask, render_template, Response, jsonify, request, send_from_directory
import json
import os
from datetime import datetime

app = Flask(__name__)

class MobileCameraApp:
    """Mobile-optimized camera application."""
    
    def __init__(self):
        self.cameras = {}
        self.camera_info = {}
        
    def get_camera_data(self):
        """Get camera data for mobile interface."""
        # This would integrate with the main camera system
        return {
            'cameras': [0, 1],  # Example camera IDs
            'camera_info': {
                0: {'name': 'Front Door', 'status': 'online', 'motion': False},
                1: {'name': 'Back Yard', 'status': 'online', 'motion': True}
            }
        }

mobile_app = MobileCameraApp()

@app.route('/')
def mobile_index():
    """Mobile-optimized main page."""
    return render_template('mobile_index.html')

@app.route('/camera/<int:camera_id>')
def mobile_camera_view(camera_id):
    """Full-screen camera view for mobile."""
    return render_template('mobile_camera.html', camera_id=camera_id)

@app.route('/api/mobile/cameras')
def mobile_api_cameras():
    """Mobile API for camera data."""
    return jsonify(mobile_app.get_camera_data())

@app.route('/manifest.json')
def manifest():
    """PWA manifest file."""
    manifest_data = {
        "name": "Camera Monitor",
        "short_name": "CamMonitor",
        "description": "Mobile camera monitoring system",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#ffffff",
        "theme_color": "#007bff",
        "orientation": "portrait-primary",
        "icons": [
            {
                "src": "/static/icon-192.png",
                "sizes": "192x192",
                "type": "image/png",
                "purpose": "any maskable"
            },
            {
                "src": "/static/icon-512.png",
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "any maskable"
            }
        ],
        "categories": ["security", "utilities"],
        "screenshots": [
            {
                "src": "/static/screenshot-mobile.png",
                "sizes": "390x844",
                "type": "image/png",
                "form_factor": "narrow"
            }
        ]
    }
    return jsonify(manifest_data)

@app.route('/sw.js')
def service_worker():
    """Service worker for offline functionality."""
    return send_from_directory('static', 'sw.js', mimetype='application/javascript')

# Create templates and static directories
os.makedirs('templates', exist_ok=True)
os.makedirs('static', exist_ok=True)

# Mobile index template
MOBILE_INDEX_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no">
    <meta name="theme-color" content="#007bff">
    <meta name="apple-mobile-web-app-capable" content="yes">
    <meta name="apple-mobile-web-app-status-bar-style" content="default">
    <meta name="apple-mobile-web-app-title" content="Camera Monitor">
    
    <title>Camera Monitor</title>
    <link rel="manifest" href="/manifest.json">
    <link rel="apple-touch-icon" href="/static/icon-192.png">
    
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { 
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #f8f9fa;
            overflow-x: hidden;
            -webkit-user-select: none;
            user-select: none;
        }
        
        .header {
            background: linear-gradient(135deg, #007bff, #0056b3);
            color: white;
            padding: 20px 15px 15px;
            position: sticky;
            top: 0;
            z-index: 100;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        
        .header h1 {
            font-size: 24px;
            font-weight: 600;
            margin-bottom: 5px;
        }
        
        .status-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-size: 14px;
            opacity: 0.9;
        }
        
        .camera-grid {
            padding: 15px;
            display: grid;
            grid-template-columns: 1fr;
            gap: 15px;
        }
        
        @media (min-width: 768px) {
            .camera-grid {
                grid-template-columns: repeat(2, 1fr);
            }
        }
        
        .camera-card {
            background: white;
            border-radius: 12px;
            overflow: hidden;
            box-shadow: 0 4px 12px rgba(0,0,0,0.1);
            transition: transform 0.2s, box-shadow 0.2s;
            position: relative;
        }
        
        .camera-card:active {
            transform: scale(0.98);
        }
        
        .camera-preview {
            width: 100%;
            height: 200px;
            background: #000;
            position: relative;
            overflow: hidden;
        }
        
        .camera-preview img {
            width: 100%;
            height: 100%;
            object-fit: cover;
        }
        
        .camera-overlay {
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: linear-gradient(transparent, rgba(0,0,0,0.7));
            display: flex;
            align-items: flex-end;
            padding: 15px;
        }
        
        .camera-info {
            color: white;
            flex: 1;
        }
        
        .camera-name {
            font-size: 18px;
            font-weight: 600;
            margin-bottom: 5px;
        }
        
        .camera-status {
            font-size: 14px;
            opacity: 0.9;
        }
        
        .motion-indicator {
            width: 12px;
            height: 12px;
            border-radius: 50%;
            background: #28a745;
            margin-left: 10px;
            animation: pulse 2s infinite;
        }
        
        .motion-indicator.active {
            background: #dc3545;
            animation: pulse 1s infinite;
        }
        
        @keyframes pulse {
            0% { opacity: 1; transform: scale(1); }
            50% { opacity: 0.5; transform: scale(1.1); }
            100% { opacity: 1; transform: scale(1); }
        }
        
        .controls {
            padding: 15px;
            background: white;
            margin: 15px;
            border-radius: 12px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
        
        .control-buttons {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 10px;
        }
        
        .btn {
            padding: 12px 20px;
            border: none;
            border-radius: 8px;
            font-size: 16px;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.2s;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
        }
        
        .btn-primary {
            background: #007bff;
            color: white;
        }
        
        .btn-primary:active {
            background: #0056b3;
            transform: scale(0.98);
        }
        
        .btn-success {
            background: #28a745;
            color: white;
        }
        
        .btn-warning {
            background: #ffc107;
            color: #212529;
        }
        
        .btn-danger {
            background: #dc3545;
            color: white;
        }
        
        .alert {
            margin: 15px;
            padding: 15px;
            border-radius: 8px;
            font-weight: 500;
            display: none;
        }
        
        .alert-danger {
            background: #f8d7da;
            color: #721c24;
            border: 1px solid #f5c6cb;
        }
        
        .offline-indicator {
            position: fixed;
            bottom: 20px;
            left: 50%;
            transform: translateX(-50%);
            background: #6c757d;
            color: white;
            padding: 10px 20px;
            border-radius: 20px;
            font-size: 14px;
            display: none;
            z-index: 1000;
        }
        
        .install-prompt {
            position: fixed;
            bottom: 0;
            left: 0;
            right: 0;
            background: white;
            padding: 20px;
            box-shadow: 0 -4px 12px rgba(0,0,0,0.1);
            transform: translateY(100%);
            transition: transform 0.3s;
            z-index: 1000;
        }
        
        .install-prompt.show {
            transform: translateY(0);
        }
        
        .fullscreen-overlay {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: #000;
            z-index: 2000;
            display: none;
            flex-direction: column;
        }
        
        .fullscreen-header {
            background: rgba(0,0,0,0.8);
            color: white;
            padding: 15px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .fullscreen-camera {
            flex: 1;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        
        .fullscreen-camera img {
            max-width: 100%;
            max-height: 100%;
            object-fit: contain;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>📱 Camera Monitor</h1>
        <div class="status-bar">
            <span id="connection-status">🟢 Online</span>
            <span id="last-update">Just now</span>
        </div>
    </div>
    
    <div class="controls">
        <div class="control-buttons">
            <button class="btn btn-primary" onclick="refreshCameras()">
                🔄 Refresh
            </button>
            <button class="btn btn-success" onclick="takeSnapshots()">
                📸 Snapshot
            </button>
            <button class="btn btn-warning" onclick="toggleMotion()">
                🔍 Motion
            </button>
            <button class="btn btn-danger" onclick="emergencyAlert()">
                🚨 Alert
            </button>
        </div>
    </div>
    
    <div class="camera-grid" id="camera-grid">
        <!-- Cameras will be loaded here -->
    </div>
    
    <div class="alert alert-danger" id="motion-alert">
        🚨 Motion detected! Tap to view camera.
    </div>
    
    <div class="offline-indicator" id="offline-indicator">
        📡 Offline - Using cached data
    </div>
    
    <div class="install-prompt" id="install-prompt">
        <h3>Install Camera Monitor</h3>
        <p>Add this app to your home screen for quick access</p>
        <div style="margin-top: 15px;">
            <button class="btn btn-primary" onclick="installApp()">Install</button>
            <button class="btn" onclick="dismissInstall()" style="background: #6c757d; color: white; margin-left: 10px;">Later</button>
        </div>
    </div>
    
    <div class="fullscreen-overlay" id="fullscreen-overlay">
        <div class="fullscreen-header">
            <span id="fullscreen-camera-name">Camera</span>
            <button onclick="exitFullscreen()" style="background: none; border: none; color: white; font-size: 24px;">✕</button>
        </div>
        <div class="fullscreen-camera">
            <img id="fullscreen-image" src="" alt="Camera feed">
        </div>
    </div>
    
    <script>
        let deferredPrompt;
        let cameras = [];
        let isOnline = navigator.onLine;
        
        // Service Worker Registration
        if ('serviceWorker' in navigator) {
            navigator.serviceWorker.register('/sw.js')
                .then(registration => console.log('SW registered'))
                .catch(error => console.log('SW registration failed'));
        }
        
        // PWA Install Prompt
        window.addEventListener('beforeinstallprompt', (e) => {
            e.preventDefault();
            deferredPrompt = e;
            document.getElementById('install-prompt').classList.add('show');
        });
        
        function installApp() {
            if (deferredPrompt) {
                deferredPrompt.prompt();
                deferredPrompt.userChoice.then((choiceResult) => {
                    deferredPrompt = null;
                    dismissInstall();
                });
            }
        }
        
        function dismissInstall() {
            document.getElementById('install-prompt').classList.remove('show');
        }
        
        // Network Status
        window.addEventListener('online', () => {
            isOnline = true;
            updateConnectionStatus();
            loadCameras();
        });
        
        window.addEventListener('offline', () => {
            isOnline = false;
            updateConnectionStatus();
        });
        
        function updateConnectionStatus() {
            const statusEl = document.getElementById('connection-status');
            const offlineEl = document.getElementById('offline-indicator');
            
            if (isOnline) {
                statusEl.textContent = '🟢 Online';
                offlineEl.style.display = 'none';
            } else {
                statusEl.textContent = '🔴 Offline';
                offlineEl.style.display = 'block';
            }
        }
        
        // Camera Functions
        function loadCameras() {
            if (!isOnline) return;
            
            fetch('/api/mobile/cameras')
                .then(response => response.json())
                .then(data => {
                    cameras = data.cameras;
                    renderCameras(data);
                    updateLastUpdate();
                })
                .catch(error => {
                    console.error('Error loading cameras:', error);
                });
        }
        
        function renderCameras(data) {
            const grid = document.getElementById('camera-grid');
            grid.innerHTML = '';
            
            data.cameras.forEach(cameraId => {
                const info = data.camera_info[cameraId];
                const card = createCameraCard(cameraId, info);
                grid.appendChild(card);
            });
        }
        
        function createCameraCard(cameraId, info) {
            const card = document.createElement('div');
            card.className = 'camera-card';
            card.onclick = () => openFullscreen(cameraId, info.name);
            
            card.innerHTML = `
                <div class="camera-preview">
                    <img src="/video_feed/${cameraId}" alt="${info.name}" onerror="this.src='data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iNDAwIiBoZWlnaHQ9IjIwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMTAwJSIgaGVpZ2h0PSIxMDAlIiBmaWxsPSIjZGRkIi8+PHRleHQgeD0iNTAlIiB5PSI1MCUiIGZvbnQtZmFtaWx5PSJBcmlhbCIgZm9udC1zaXplPSIxOCIgZmlsbD0iIzk5OSIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZHk9Ii4zZW0iPkNhbWVyYSBPZmZsaW5lPC90ZXh0Pjwvc3ZnPg=='">
                    <div class="camera-overlay">
                        <div class="camera-info">
                            <div class="camera-name">${info.name}</div>
                            <div class="camera-status">${info.status}</div>
                        </div>
                        <div class="motion-indicator ${info.motion ? 'active' : ''}"></div>
                    </div>
                </div>
            `;
            
            return card;
        }
        
        function openFullscreen(cameraId, cameraName) {
            const overlay = document.getElementById('fullscreen-overlay');
            const nameEl = document.getElementById('fullscreen-camera-name');
            const imageEl = document.getElementById('fullscreen-image');
            
            nameEl.textContent = cameraName;
            imageEl.src = `/video_feed/${cameraId}`;
            overlay.style.display = 'flex';
            
            // Lock orientation to landscape if possible
            if (screen.orientation && screen.orientation.lock) {
                screen.orientation.lock('landscape').catch(() => {});
            }
        }
        
        function exitFullscreen() {
            document.getElementById('fullscreen-overlay').style.display = 'none';
            
            // Unlock orientation
            if (screen.orientation && screen.orientation.unlock) {
                screen.orientation.unlock();
            }
        }
        
        function updateLastUpdate() {
            document.getElementById('last-update').textContent = new Date().toLocaleTimeString();
        }
        
        // Control Functions
        function refreshCameras() {
            loadCameras();
            // Add haptic feedback if available
            if (navigator.vibrate) {
                navigator.vibrate(50);
            }
        }
        
        function takeSnapshots() {
            if (navigator.vibrate) navigator.vibrate(100);
            // Implementation would call API
            alert('📸 Snapshots taken!');
        }
        
        function toggleMotion() {
            if (navigator.vibrate) navigator.vibrate(50);
            // Implementation would toggle motion detection
            alert('🔍 Motion detection toggled!');
        }
        
        function emergencyAlert() {
            if (navigator.vibrate) navigator.vibrate([200, 100, 200]);
            if (confirm('🚨 Send emergency alert?')) {
                // Implementation would send alert
                alert('Emergency alert sent!');
            }
        }
        
        // Touch Gestures
        let touchStartY = 0;
        
        document.addEventListener('touchstart', (e) => {
            touchStartY = e.touches[0].clientY;
        });
        
        document.addEventListener('touchmove', (e) => {
            const touchY = e.touches[0].clientY;
            const diff = touchStartY - touchY;
            
            // Pull to refresh
            if (diff < -100 && window.scrollY === 0) {
                refreshCameras();
            }
        });
        
        // Initialize
        updateConnectionStatus();
        loadCameras();
        
        // Auto-refresh every 30 seconds
        setInterval(() => {
            if (isOnline) {
                loadCameras();
            }
        }, 30000);
    </script>
</body>
</html>
'''

# Service Worker
SERVICE_WORKER_JS = '''
const CACHE_NAME = 'camera-monitor-v1';
const urlsToCache = [
    '/',
    '/manifest.json',
    '/static/icon-192.png',
    '/static/icon-512.png'
];

self.addEventListener('install', (event) => {
    event.waitUntil(
        caches.open(CACHE_NAME)
            .then((cache) => cache.addAll(urlsToCache))
    );
});

self.addEventListener('fetch', (event) => {
    event.respondWith(
        caches.match(event.request)
            .then((response) => {
                // Return cached version or fetch from network
                return response || fetch(event.request);
            })
    );
});

// Push notification handling
self.addEventListener('push', (event) => {
    const options = {
        body: event.data ? event.data.text() : 'Motion detected!',
        icon: '/static/icon-192.png',
        badge: '/static/icon-192.png',
        vibrate: [200, 100, 200],
        data: {
            dateOfArrival: Date.now(),
            primaryKey: 1
        },
        actions: [
            {
                action: 'view',
                title: 'View Camera',
                icon: '/static/icon-192.png'
            },
            {
                action: 'dismiss',
                title: 'Dismiss'
            }
        ]
    };

    event.waitUntil(
        self.registration.showNotification('Camera Alert', options)
    );
});

self.addEventListener('notificationclick', (event) => {
    event.notification.close();

    if (event.action === 'view') {
        event.waitUntil(
            clients.openWindow('/')
        );
    }
});
'''

# Save templates and static files
with open('templates/mobile_index.html', 'w') as f:
    f.write(MOBILE_INDEX_TEMPLATE)

with open('static/sw.js', 'w') as f:
    f.write(SERVICE_WORKER_JS)

if __name__ == '__main__':
    print("Starting Mobile Camera App...")
    print("Access at: http://localhost:5001")
    print("For PWA features, use HTTPS in production")
    
    app.run(host='0.0.0.0', port=5001, debug=True)
