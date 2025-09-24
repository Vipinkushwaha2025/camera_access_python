# Comprehensive Camera Access System

A robust Python application for managing multiple cameras with real-time streaming, web interface, and extensible architecture for universal remote access to shop cameras.

## 🎯 Features

### Core Functionality
- **Multi-Camera Support**: Automatically detect and display multiple USB and IP cameras
- **Real-time Streaming**: Live video feeds with minimal latency
- **Web Interface**: Browser-based access for remote viewing
- **Error Handling**: Robust error recovery and reconnection
- **Snapshot Capture**: Save images from all cameras simultaneously
- **Timestamp Overlay**: Real-time timestamp and camera information

### Advanced Features
- **IP Camera Discovery**: Automatic network scanning for IP cameras
- **RTSP Support**: Connect to IP cameras using RTSP protocol
- **ONVIF Discovery**: Find ONVIF-compliant cameras on the network
- **Motion Detection**: Basic motion detection capabilities
- **Recording**: Video recording functionality
- **Configuration Management**: Easy customization through config files

## 🚀 Quick Start

### Prerequisites
- Python 3.7 or higher
- Webcam or IP camera
- Windows/Linux/macOS

### Installation

1. **Clone or download the project files**
2. **Install dependencies**:
   ```bash
   pip install opencv-python numpy
   ```

3. **For web interface (optional)**:
   ```bash
   pip install flask requests
   ```

4. **Run the camera system**:
   ```bash
   python camera_system.py
   ```

5. **For web interface**:
   ```bash
   python camera_web_server.py
   ```
   Then open http://localhost:5000 in your browser.

### Alternative Installation
Run the automated installer:
```bash
python install.py
```

## 📋 System Requirements

### Hardware
- **Minimum**: 2GB RAM, dual-core processor
- **Recommended**: 4GB+ RAM, quad-core processor
- **Storage**: 1GB free space (more for recordings)
- **Network**: Ethernet connection for IP cameras

### Software
- **Python**: 3.7+ (3.9+ recommended)
- **Operating System**: Windows 10+, Ubuntu 18.04+, macOS 10.14+
- **Browser**: Chrome, Firefox, Safari, Edge (for web interface)

## 🎮 Controls

### Desktop Application (camera_system.py)
- **'q'**: Quit application
- **'s'**: Save snapshots from all cameras
- **'r'**: Restart camera detection
- **'i'**: Show system information

### Web Interface
- **Auto-refresh**: Page refreshes every 30 seconds
- **Responsive**: Works on desktop and mobile devices
- **Error handling**: Displays placeholder for unavailable cameras

## 🌐 Remote Access Setup

### Option 1: VPN (Recommended)
1. Set up VPN server (OpenVPN, WireGuard)
2. Connect remotely via VPN
3. Access cameras using local IP addresses
4. Most secure option

### Option 2: Port Forwarding
1. Configure router to forward port 5000
2. Set up Dynamic DNS (DuckDNS, No-IP)
3. Access via public IP: http://YOUR_PUBLIC_IP:5000
4. **Security Warning**: Add authentication before using

### Option 3: Cloud Tunnel
1. Use services like Ngrok or Cloudflare Tunnel
2. No router configuration needed
3. Temporary URLs for testing

## 🔧 Configuration

### Basic Configuration
Edit `config/camera_config.ini`:
```ini
[camera_settings]
max_cameras = 10
frame_rate = 30
window_width = 640
window_height = 480

[web_server]
host = 0.0.0.0
port = 5000

[security]
enable_auth = false
username = admin
password = changeme123
```

### IP Camera Configuration
For IP cameras, you can manually add them in the code:
```python
# Example RTSP URLs
rtsp_cameras = [
    "rtsp://admin:password@192.168.1.100:554/stream1",
    "rtsp://192.168.1.101:554/live",
    "http://192.168.1.102:8080/video.mjpg"
]
```

## 📁 Project Structure

```
cam_python/
├── camera_system.py          # Main desktop application
├── camera_web_server.py      # Web interface server
├── ip_camera_support.py      # IP camera discovery and support
├── install.py               # Automated installation script
├── test_opencv.py           # OpenCV test script
├── requirements.txt         # Python dependencies
├── setup_guide.md          # Detailed setup instructions
├── README.md               # This file
├── config/                 # Configuration files
├── camera_snapshots/       # Saved snapshots
├── recordings/             # Video recordings
└── logs/                   # System logs
```

## 🔍 Troubleshooting

### Common Issues

#### "No module named 'cv2'"
```bash
pip install opencv-python
# or
python -m pip install opencv-python
```

#### "No cameras detected"
1. Check camera connections
2. Close other applications using cameras
3. Try different USB ports
4. Check camera permissions

#### "Permission denied" (Linux/macOS)
```bash
sudo usermod -a -G video $USER
# Then logout and login again
```

#### Web interface not accessible
1. Check firewall settings
2. Verify port 5000 is not in use
3. Try different port in configuration

### Performance Issues
- Reduce frame rate in configuration
- Lower camera resolution
- Close unnecessary applications
- Check CPU and memory usage

## 🔒 Security Best Practices

### For Production Use
1. **Enable Authentication**: Set `enable_auth = true` in config
2. **Use HTTPS**: Configure SSL certificates
3. **Firewall Rules**: Restrict access to specific IPs
4. **Regular Updates**: Keep software updated
5. **Strong Passwords**: Use complex passwords
6. **Network Segmentation**: Isolate camera network

### Example Security Setup
```python
# Add to camera_web_server.py
from flask_login import LoginManager, login_required

@app.route('/video_feed/<int:camera_id>')
@login_required
def video_feed(camera_id):
    # Protected camera access
    pass
```

## 📱 Mobile Access

### Progressive Web App
The web interface is mobile-friendly and can be added to home screen:
1. Open in mobile browser
2. Add to home screen
3. Use like native app

### Native App Development
For native mobile apps, consider:
- **React Native**: Cross-platform development
- **Flutter**: Google's mobile framework
- **WebRTC**: For real-time streaming

## 🚀 Extending the System

### Adding Features
1. **Motion Detection**: Implement using OpenCV
2. **Face Recognition**: Add facial recognition
3. **Cloud Storage**: Upload recordings to cloud
4. **Email Alerts**: Send notifications on events
5. **Database Integration**: Store metadata and logs

### API Development
```python
# Example API endpoint
@app.route('/api/cameras/<int:camera_id>/snapshot')
def get_snapshot(camera_id):
    # Return camera snapshot
    pass
```

## 📊 Monitoring and Maintenance

### System Monitoring
- Check logs in `logs/` directory
- Monitor CPU and memory usage
- Verify camera connections regularly
- Test remote access periodically

### Backup Strategy
- Regular config backups
- Recording storage management
- System image backups
- Documentation updates

## 🆘 Support

### Getting Help
1. Check this README and setup_guide.md
2. Review log files for errors
3. Test with minimal configuration
4. Check camera compatibility

### Reporting Issues
When reporting issues, include:
- Operating system and version
- Python version
- Camera model and type
- Error messages from logs
- Steps to reproduce

## 📄 License

This project is provided as-is for educational and commercial use. Modify and distribute as needed.

## 🙏 Acknowledgments

- OpenCV community for computer vision tools
- Flask team for web framework
- Python community for excellent libraries

---

**Note**: This system provides a foundation for camera access. For production deployment, implement proper security measures, authentication, and monitoring based on your specific requirements.
