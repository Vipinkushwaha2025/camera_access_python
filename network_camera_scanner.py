#!/usr/bin/env python3
"""
Network Camera Scanner
Systematically test network devices for camera access and RTSP streams.
Specifically designed for your 192.168.29.x network.
"""

import cv2
import socket
import time
import requests
import json
import os
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

class NetworkCameraScanner:
    """Scanner for network cameras with device-specific testing."""
    
    def __init__(self):
        self.network_devices = {
            '192.168.29.1': {'name': 'Reliance Router/Gateway', 'type': 'router', 'camera_likely': False},
            '192.168.29.5': {'name': 'Xiaomi Mobile (Android)', 'type': 'mobile', 'camera_likely': True},
            '192.168.29.7': {'name': 'Clock Device (Private)', 'type': 'iot', 'camera_likely': False},
            '192.168.29.15': {'name': 'Generic Device', 'type': 'unknown', 'camera_likely': True},
            '192.168.29.18': {'name': 'Brother Printer', 'type': 'printer', 'camera_likely': False},
            '192.168.29.33': {'name': 'Tenda Computer (Windows)', 'type': 'computer', 'camera_likely': True},
            '192.168.29.36': {'name': 'Shanghai Imilab Technology', 'type': 'camera', 'camera_likely': True},
            '192.168.29.46': {'name': 'HP EliteDesk (Windows 10)', 'type': 'computer', 'camera_likely': True},
            '192.168.29.48': {'name': 'Dell Computer', 'type': 'computer', 'camera_likely': True},
            '192.168.29.83': {'name': 'ASRock Computer (Windows 11)', 'type': 'computer', 'camera_likely': True},
            '192.168.29.128': {'name': 'HP EliteBook Laptop', 'type': 'laptop', 'camera_likely': True},
            '192.168.29.155': {'name': 'Generic Device', 'type': 'unknown', 'camera_likely': True},
            '192.168.29.165': {'name': 'Lenovo ThinkCentre (Windows)', 'type': 'computer', 'camera_likely': True},
            '192.168.29.183': {'name': 'Amazon Kindle', 'type': 'ereader', 'camera_likely': False},
            '192.168.29.239': {'name': 'Asus VivoBook (Windows 11)', 'type': 'laptop', 'camera_likely': True},
            '192.168.29.251': {'name': 'HP Compaq Elite (Windows 10)', 'type': 'computer', 'camera_likely': True}
        }
        
        # RTSP URL templates for different camera brands
        self.rtsp_templates = {
            'imilab': [
                'rtsp://{user}:{password}@{ip}:554/live/ch1',
                'rtsp://{user}:{password}@{ip}:554/stream1',
                'rtsp://{user}:{password}@{ip}:554/cam/realmonitor?channel=1&subtype=0',
                'rtsp://{user}:{password}@{ip}:8554/live',
                'rtsp://{user}:{password}@{ip}:554/h264'
            ],
            'xiaomi': [
                'rtsp://{user}:{password}@{ip}:554/live/ch1',
                'rtsp://{user}:{password}@{ip}:8554/live'
            ],
            'generic': [
                'rtsp://{user}:{password}@{ip}:554/live/ch1',
                'rtsp://{user}:{password}@{ip}:554/stream1',
                'rtsp://{user}:{password}@{ip}:554/cam/realmonitor?channel=1&subtype=0',
                'rtsp://{user}:{password}@{ip}:554/streaming/channels/101',
                'rtsp://{user}:{password}@{ip}:8554/live',
                'rtsp://{user}:{password}@{ip}:554/h264/ch1/main/av_stream'
            ]
        }
        
        # Common credentials for IP cameras
        self.camera_credentials = [
            ('admin', 'admin'),
            ('admin', 'password'),
            ('admin', '123456'),
            ('admin', ''),
            ('root', 'root'),
            ('user', 'user'),
            ('admin', 'admin123'),
            ('admin', '888888'),
            ('admin', '12345'),
            ('', ''),  # No authentication
            ('guest', 'guest')
        ]
        
        # Common ports to test
        self.camera_ports = [554, 8554, 80, 8080, 8000, 1935, 8888]
        
        self.discovered_cameras = []
        self.test_results = {}
    
    def is_device_reachable(self, ip, port=80, timeout=2):
        """Test if device is reachable on specific port."""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((ip, port))
            sock.close()
            return result == 0
        except:
            return False
    
    def test_web_interface(self, ip, port=80):
        """Test web interface and try to identify camera type."""
        try:
            url = f"http://{ip}:{port}"
            response = requests.get(url, timeout=3)
            content = response.text.lower()
            
            # Look for camera-specific keywords
            camera_keywords = ['camera', 'video', 'stream', 'rtsp', 'mjpeg', 'imilab', 'xiaomi']
            
            for keyword in camera_keywords:
                if keyword in content:
                    return True, f"Found '{keyword}' in web interface"
            
            return False, "No camera keywords found"
            
        except requests.exceptions.ConnectionError:
            return False, "No web interface"
        except Exception as e:
            return False, f"Error: {e}"
    
    def test_rtsp_connection(self, rtsp_url, timeout=8):
        """Test RTSP connection with timeout."""
        try:
            print(f"      Testing: {rtsp_url}")
            cap = cv2.VideoCapture(rtsp_url)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            cap.set(cv2.CAP_PROP_TIMEOUT, timeout * 1000)  # Convert to milliseconds
            
            start_time = time.time()
            
            if cap.isOpened():
                ret, frame = cap.read()
                elapsed = time.time() - start_time
                
                if ret and elapsed < timeout:
                    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                    fps = cap.get(cv2.CAP_PROP_FPS)
                    
                    cap.release()
                    
                    return True, {
                        'resolution': (width, height),
                        'fps': fps,
                        'rtsp_url': rtsp_url,
                        'response_time': elapsed
                    }
            
            cap.release()
            return False, None
            
        except Exception as e:
            return False, f"Error: {e}"
    
    def test_device_for_cameras(self, ip):
        """Comprehensive camera testing for a specific device."""
        device_info = self.network_devices.get(ip, {'name': 'Unknown Device', 'type': 'unknown'})
        
        print(f"\n🧪 Testing {device_info['name']} ({ip})")
        print("-" * 60)
        
        results = {
            'ip': ip,
            'name': device_info['name'],
            'type': device_info['type'],
            'reachable': False,
            'web_interface': False,
            'camera_found': False,
            'rtsp_streams': [],
            'test_details': []
        }
        
        # Test basic connectivity
        if not self.is_device_reachable(ip):
            print(f"❌ Device {ip} is not reachable")
            results['test_details'].append("Device not reachable")
            return results
        
        results['reachable'] = True
        print(f"✅ Device {ip} is reachable")
        
        # Test web interface
        has_web, web_details = self.test_web_interface(ip)
        results['web_interface'] = has_web
        results['test_details'].append(f"Web interface: {web_details}")
        
        if has_web:
            print(f"🌐 Web interface found: {web_details}")
        
        # Test camera ports
        open_ports = []
        for port in self.camera_ports:
            if self.is_device_reachable(ip, port, timeout=1):
                open_ports.append(port)
                print(f"🔓 Port {port} is open")
        
        if open_ports:
            results['test_details'].append(f"Open camera ports: {open_ports}")
        
        # Test RTSP connections
        templates = self.rtsp_templates.get('generic', [])
        
        # Use specific templates for known devices
        if 'imilab' in device_info['name'].lower():
            templates = self.rtsp_templates.get('imilab', []) + templates
        elif 'xiaomi' in device_info['name'].lower():
            templates = self.rtsp_templates.get('xiaomi', []) + templates
        
        print(f"🔑 Testing {len(self.camera_credentials)} credential combinations...")
        
        for username, password in self.camera_credentials:
            print(f"   Credentials: {username}/{password if password else '(empty)'}")
            
            for template in templates:
                rtsp_url = template.format(user=username, password=password, ip=ip)
                
                success, stream_info = self.test_rtsp_connection(rtsp_url, timeout=6)
                
                if success:
                    print(f"✅ SUCCESS! Working RTSP stream found")
                    print(f"   URL: {rtsp_url}")
                    print(f"   Resolution: {stream_info['resolution'][0]}x{stream_info['resolution'][1]}")
                    print(f"   FPS: {stream_info['fps']}")
                    print(f"   Response time: {stream_info['response_time']:.2f}s")
                    
                    results['camera_found'] = True
                    results['rtsp_streams'].append({
                        'username': username,
                        'password': password,
                        'rtsp_url': rtsp_url,
                        **stream_info
                    })
                    
                    # Found working stream, can break early if desired
                    # break
            
            if results['camera_found']:
                break  # Found working credentials, no need to test more
        
        if not results['camera_found']:
            print(f"❌ No working RTSP streams found for {ip}")
        
        return results
    
    def scan_priority_devices(self):
        """Scan devices in priority order."""
        print("🎥 Network Camera Scanner")
        print("=" * 60)
        print("Scanning your 192.168.29.x network for cameras...")
        
        # Priority order: likely cameras first
        priority_ips = [
            '192.168.29.36',  # Shanghai Imilab - highest priority
            '192.168.29.15',  # Generic device
            '192.168.29.155', # Generic device
            '192.168.29.5',   # Xiaomi mobile
            '192.168.29.33',  # Tenda computer
            '192.168.29.46',  # HP EliteDesk
            '192.168.29.48',  # Dell computer
            '192.168.29.83',  # ASRock computer
            '192.168.29.128', # HP EliteBook
            '192.168.29.165', # Lenovo ThinkCentre
            '192.168.29.239', # Asus VivoBook
            '192.168.29.251'  # HP Compaq Elite
        ]
        
        for ip in priority_ips:
            if ip in self.network_devices:
                result = self.test_device_for_cameras(ip)
                self.test_results[ip] = result
                
                if result['camera_found']:
                    self.discovered_cameras.extend(result['rtsp_streams'])
        
        return self.discovered_cameras
    
    def generate_camera_config(self):
        """Generate camera configuration for the monitoring system."""
        if not self.discovered_cameras:
            print("\n❌ No cameras found to configure")
            return None
        
        config = {
            "system": {
                "name": "Enterprise Camera System",
                "version": "1.0.0",
                "max_cameras": 10,
                "network": "192.168.29.x"
            },
            "cameras": {
                "auto_discovery": True,
                "ip_cameras": []
            }
        }
        
        for i, camera in enumerate(self.discovered_cameras):
            # Find device info
            device_info = None
            for ip, result in self.test_results.items():
                if camera['rtsp_url'].find(ip) != -1:
                    device_info = result
                    break
            
            camera_config = {
                "name": f"{device_info['name'] if device_info else 'IP Camera'} ({camera['rtsp_url'].split('@')[1].split(':')[0]})",
                "ip": camera['rtsp_url'].split('@')[1].split(':')[0],
                "username": camera['username'],
                "password": camera['password'],
                "rtsp_url": camera['rtsp_url'],
                "brand": "Detected",
                "port": 554,
                "enabled": True,
                "resolution": camera['resolution'],
                "fps": camera['fps']
            }
            
            config['cameras']['ip_cameras'].append(camera_config)
        
        # Save configuration
        os.makedirs('config', exist_ok=True)
        config_path = 'config/discovered_cameras.json'
        
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=4)
        
        print(f"\n✅ Camera configuration saved to {config_path}")
        return config
    
    def print_summary(self):
        """Print scan summary."""
        print(f"\n📊 SCAN SUMMARY")
        print("=" * 60)
        
        total_tested = len(self.test_results)
        reachable_devices = sum(1 for r in self.test_results.values() if r['reachable'])
        cameras_found = len(self.discovered_cameras)
        
        print(f"Devices tested: {total_tested}")
        print(f"Reachable devices: {reachable_devices}")
        print(f"Cameras found: {cameras_found}")
        
        if self.discovered_cameras:
            print(f"\n🎥 DISCOVERED CAMERAS:")
            for i, camera in enumerate(self.discovered_cameras, 1):
                ip = camera['rtsp_url'].split('@')[1].split(':')[0]
                device_name = self.network_devices.get(ip, {}).get('name', 'Unknown')
                
                print(f"\n{i}. {device_name} ({ip})")
                print(f"   Username: {camera['username']}")
                print(f"   Password: {camera['password']}")
                print(f"   RTSP URL: {camera['rtsp_url']}")
                print(f"   Resolution: {camera['resolution'][0]}x{camera['resolution'][1]}")
                print(f"   FPS: {camera['fps']}")
                print(f"   Response Time: {camera['response_time']:.2f}s")
        
        print(f"\n🔧 NEXT STEPS:")
        if cameras_found > 0:
            print("1. Camera configuration has been saved to config/discovered_cameras.json")
            print("2. Run the updated web camera system to view your cameras")
            print("3. Access the web interface at http://localhost:5000")
        else:
            print("1. Check if cameras are powered on and connected to network")
            print("2. Verify camera credentials (try accessing via mobile app first)")
            print("3. Check if cameras support RTSP (some may only support proprietary protocols)")

def main():
    """Main scanning function."""
    scanner = NetworkCameraScanner()
    
    print("🚀 Starting comprehensive camera scan...")
    print("This may take several minutes as we test multiple devices and credentials.")
    
    # Scan for cameras
    discovered = scanner.scan_priority_devices()
    
    # Generate configuration
    if discovered:
        scanner.generate_camera_config()
    
    # Print summary
    scanner.print_summary()

if __name__ == "__main__":
    main()
