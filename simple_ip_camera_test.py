#!/usr/bin/env python3
"""
Simple IP Camera Test
Test IP camera connections without complex dependencies.
"""

import cv2
import socket
import time
import requests
from datetime import datetime

class SimpleIPCameraTest:
    """Simple IP camera testing."""
    
    def __init__(self):
        self.rtsp_templates = [
            'rtsp://{user}:{password}@{ip}:554/live/ch1',
            'rtsp://{user}:{password}@{ip}:554/cam/realmonitor?channel=1&subtype=0',
            'rtsp://{user}:{password}@{ip}:554/streaming/channels/101',
            'rtsp://{user}:{password}@{ip}:554/h264/ch1/main/av_stream'
        ]
        
        self.common_credentials = [
            ('admin', 'admin'),
            ('admin', 'password'),
            ('admin', '123456'),
            ('admin', ''),
            ('root', 'root')
        ]
    
    def test_ip_reachable(self, ip, port=80, timeout=3):
        """Test if IP is reachable."""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((ip, port))
            sock.close()
            return result == 0
        except:
            return False
    
    def test_rtsp_connection(self, rtsp_url, timeout=10):
        """Test RTSP connection."""
        try:
            print(f"   Testing: {rtsp_url}")
            cap = cv2.VideoCapture(rtsp_url)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            
            start_time = time.time()
            
            if cap.isOpened():
                ret, frame = cap.read()
                if ret and time.time() - start_time < timeout:
                    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                    fps = cap.get(cv2.CAP_PROP_FPS)
                    
                    cap.release()
                    
                    return True, {
                        'resolution': (width, height),
                        'fps': fps,
                        'rtsp_url': rtsp_url
                    }
            
            cap.release()
            return False, None
            
        except Exception as e:
            print(f"   Error: {e}")
            return False, None
    
    def test_camera_ip(self, ip):
        """Test camera at specific IP."""
        print(f"\n🧪 Testing IP Camera at {ip}")
        print("-" * 40)
        
        # Test if IP is reachable
        if not self.test_ip_reachable(ip):
            print(f"❌ IP {ip} is not reachable")
            return None
        
        print(f"✅ IP {ip} is reachable")
        
        # Test RTSP connections
        for username, password in self.common_credentials:
            print(f"\n🔑 Trying credentials: {username}/{password}")
            
            for template in self.rtsp_templates:
                rtsp_url = template.format(
                    user=username,
                    password=password,
                    ip=ip
                )
                
                success, stream_info = self.test_rtsp_connection(rtsp_url, timeout=5)
                
                if success:
                    print(f"✅ SUCCESS! Working RTSP connection found")
                    print(f"   URL: {rtsp_url}")
                    print(f"   Resolution: {stream_info['resolution'][0]}x{stream_info['resolution'][1]}")
                    print(f"   FPS: {stream_info['fps']}")
                    return {
                        'ip': ip,
                        'username': username,
                        'password': password,
                        'rtsp_url': rtsp_url,
                        **stream_info
                    }
        
        print(f"❌ No working RTSP connection found for {ip}")
        return None
    
    def scan_common_ips(self):
        """Scan common IP camera addresses."""
        print("🔍 Scanning Common IP Camera Addresses")
        print("=" * 50)
        
        # Get local network base
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
            
            network_base = '.'.join(local_ip.split('.')[:-1])
            print(f"Local network: {network_base}.x")
        except:
            network_base = "192.168.1"
            print(f"Using default network: {network_base}.x")
        
        # Common camera IP addresses
        common_ips = [
            f"{network_base}.100",
            f"{network_base}.101", 
            f"{network_base}.102",
            f"{network_base}.200",
            f"{network_base}.201",
            "192.168.1.100",
            "192.168.1.101",
            "192.168.0.100",
            "192.168.0.101"
        ]
        
        working_cameras = []
        
        for ip in common_ips:
            camera_info = self.test_camera_ip(ip)
            if camera_info:
                working_cameras.append(camera_info)
        
        return working_cameras

def manual_ip_test():
    """Manual IP camera testing."""
    tester = SimpleIPCameraTest()
    
    print("🎥 Manual IP Camera Test")
    print("=" * 30)
    
    while True:
        ip = input("\nEnter camera IP address (or 'quit' to exit): ").strip()
        
        if ip.lower() in ['quit', 'exit', 'q']:
            break
        
        if not ip:
            continue
        
        camera_info = tester.test_camera_ip(ip)
        
        if camera_info:
            print(f"\n🎉 Camera configuration for {ip}:")
            print(f"   Username: {camera_info['username']}")
            print(f"   Password: {camera_info['password']}")
            print(f"   RTSP URL: {camera_info['rtsp_url']}")
            print(f"   Resolution: {camera_info['resolution'][0]}x{camera_info['resolution'][1]}")

def auto_scan():
    """Auto scan for cameras."""
    tester = SimpleIPCameraTest()
    
    working_cameras = tester.scan_common_ips()
    
    if working_cameras:
        print(f"\n🎉 Found {len(working_cameras)} working cameras:")
        for i, camera in enumerate(working_cameras, 1):
            print(f"\n{i}. Camera at {camera['ip']}")
            print(f"   Username: {camera['username']}")
            print(f"   Password: {camera['password']}")
            print(f"   RTSP URL: {camera['rtsp_url']}")
            print(f"   Resolution: {camera['resolution'][0]}x{camera['resolution'][1]}")
    else:
        print("\n❌ No working cameras found")

def main():
    """Main function."""
    print("🎥 Simple IP Camera Test Tool")
    print("=" * 40)
    
    while True:
        print("\n📋 Options:")
        print("1. 🔍 Auto-scan for cameras")
        print("2. 🧪 Manual IP test")
        print("3. 🚪 Exit")
        
        choice = input("\nSelect option (1-3): ").strip()
        
        if choice == '1':
            auto_scan()
        elif choice == '2':
            manual_ip_test()
        elif choice == '3':
            print("👋 Goodbye!")
            break
        else:
            print("❌ Invalid choice")

if __name__ == "__main__":
    main()
