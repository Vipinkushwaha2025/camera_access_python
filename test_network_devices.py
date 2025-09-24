#!/usr/bin/env python3
"""
Test Multiple Network Devices
Test several devices from your network for camera capabilities.
"""

import cv2
import socket
import time
import requests

def test_device_connectivity(ip, device_name):
    """Test basic connectivity to device."""
    print(f"\n🔍 Testing {device_name} ({ip})...")
    
    # Test common ports
    ports_to_test = [80, 554, 8080, 8554, 8000, 1935]
    reachable_ports = []
    
    for port in ports_to_test:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(2)
            result = sock.connect_ex((ip, port))
            sock.close()
            
            if result == 0:
                reachable_ports.append(port)
                print(f"   ✅ Port {port} is open")
        except:
            pass
    
    if reachable_ports:
        print(f"   📊 Reachable ports: {reachable_ports}")
        return True, reachable_ports
    else:
        print(f"   ❌ No ports accessible")
        return False, []

def test_web_interface(ip, ports):
    """Test web interface on open ports."""
    for port in [80, 8080, 8000] if not ports else [p for p in ports if p in [80, 8080, 8000]]:
        try:
            url = f"http://{ip}:{port}"
            print(f"   🌐 Testing web interface: {url}")
            
            response = requests.get(url, timeout=3)
            if response.status_code == 200:
                print(f"      ✅ Web interface accessible")
                
                # Check for camera keywords
                content = response.text.lower()
                camera_keywords = ['camera', 'video', 'stream', 'rtsp', 'mjpeg']
                found = [kw for kw in camera_keywords if kw in content]
                
                if found:
                    print(f"      📹 Camera keywords found: {found}")
                    return True
                else:
                    print(f"      ℹ️ No camera keywords detected")
            
        except Exception as e:
            print(f"      ❌ Web interface error: {e}")
    
    return False

def test_rtsp_basic(ip, device_name):
    """Test basic RTSP connections."""
    print(f"   📡 Testing RTSP for {device_name}...")
    
    # Basic RTSP URLs to test
    rtsp_urls = [
        f'rtsp://admin:admin@{ip}:554/live/ch1',
        f'rtsp://admin:password@{ip}:554/live/ch1',
        f'rtsp://admin:@{ip}:554/live/ch1',
        f'rtsp://@{ip}:554/live/ch1',
        f'rtsp://admin:admin@{ip}:8554/live'
    ]
    
    for rtsp_url in rtsp_urls:
        try:
            print(f"      Testing: {rtsp_url}")
            cap = cv2.VideoCapture(rtsp_url)
            cap.set(cv2.CAP_PROP_TIMEOUT, 5000)  # 5 second timeout
            
            if cap.isOpened():
                ret, frame = cap.read()
                if ret:
                    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                    
                    print(f"      ✅ SUCCESS! RTSP stream working")
                    print(f"         Resolution: {width}x{height}")
                    
                    cap.release()
                    return rtsp_url
            
            cap.release()
            
        except Exception as e:
            print(f"      ❌ RTSP error: {e}")
    
    return None

def main():
    """Test multiple devices from your network."""
    
    # Your network devices (focusing on most likely candidates)
    devices_to_test = [
        ('192.168.29.36', 'Shanghai Imilab Technology (IP Camera)'),
        ('192.168.29.15', 'Generic Device #1'),
        ('192.168.29.155', 'Generic Device #2'),
        ('192.168.29.5', 'Xiaomi Mobile Device'),
        ('192.168.29.33', 'Tenda Computer (Windows)'),
        ('192.168.29.46', 'HP EliteDesk (Windows 10)'),
        ('192.168.29.1', 'Reliance Router/Gateway')  # Sometimes routers have cameras
    ]
    
    print("🎥 Network Device Camera Testing")
    print("=" * 60)
    print("Testing devices from your 192.168.29.x network for camera capabilities...")
    
    working_cameras = []
    reachable_devices = []
    
    for ip, device_name in devices_to_test:
        reachable, ports = test_device_connectivity(ip, device_name)
        
        if reachable:
            reachable_devices.append((ip, device_name, ports))
            
            # Test web interface
            has_web = test_web_interface(ip, ports)
            
            # Test RTSP if camera ports are open
            if 554 in ports or 8554 in ports:
                rtsp_url = test_rtsp_basic(ip, device_name)
                if rtsp_url:
                    working_cameras.append({
                        'ip': ip,
                        'name': device_name,
                        'rtsp_url': rtsp_url,
                        'ports': ports
                    })
    
    # Summary
    print(f"\n📊 TESTING SUMMARY")
    print("=" * 60)
    print(f"Devices tested: {len(devices_to_test)}")
    print(f"Reachable devices: {len(reachable_devices)}")
    print(f"Working cameras found: {len(working_cameras)}")
    
    if reachable_devices:
        print(f"\n🌐 REACHABLE DEVICES:")
        for ip, name, ports in reachable_devices:
            print(f"   {name} ({ip}) - Ports: {ports}")
    
    if working_cameras:
        print(f"\n🎉 WORKING CAMERAS FOUND:")
        for camera in working_cameras:
            print(f"   📹 {camera['name']} ({camera['ip']})")
            print(f"      RTSP URL: {camera['rtsp_url']}")
        
        # Create basic config
        import json
        import os
        
        config = {
            "cameras": {
                "ip_cameras": []
            }
        }
        
        for camera in working_cameras:
            # Extract credentials from RTSP URL
            url_parts = camera['rtsp_url'].split('@')
            if len(url_parts) > 1:
                auth = url_parts[0].split('://')[-1]
                username, password = auth.split(':', 1) if ':' in auth else (auth, '')
            else:
                username, password = '', ''
            
            config['cameras']['ip_cameras'].append({
                'name': camera['name'],
                'ip': camera['ip'],
                'username': username,
                'password': password,
                'rtsp_url': camera['rtsp_url'],
                'brand': 'Detected',
                'enabled': True
            })
        
        os.makedirs('config', exist_ok=True)
        with open('config/discovered_cameras.json', 'w') as f:
            json.dump(config, f, indent=4)
        
        print(f"\n✅ Camera configuration saved to config/discovered_cameras.json")
        print(f"\n🚀 NEXT STEPS:")
        print("1. Run: python enhanced_web_camera_system.py")
        print("2. Open: http://localhost:5000")
        print("3. Toggle cameras ON to view live streams")
        
    else:
        print(f"\n❌ No working cameras found")
        
        if reachable_devices:
            print(f"\n💡 SUGGESTIONS:")
            print("1. Check if reachable devices have camera software installed")
            print("2. Look for camera settings in device web interfaces")
            print("3. Try accessing devices via their mobile apps first")
        else:
            print(f"\n🔧 TROUBLESHOOTING:")
            print("1. Verify devices are powered on and connected")
            print("2. Check if you're on the same network (192.168.29.x)")
            print("3. Some devices may have changed IP addresses")
            print("4. Try running network scan again to get current IPs")

if __name__ == "__main__":
    main()
