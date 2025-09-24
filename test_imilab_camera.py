#!/usr/bin/env python3
"""
Test Shanghai Imilab Camera (192.168.29.36)
Direct testing of the most likely camera device.
"""

import cv2
import socket
import time
import requests

def test_connectivity(ip):
    """Test basic connectivity to device."""
    print(f"🔍 Testing connectivity to {ip}...")
    
    try:
        # Test ping-like connectivity
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(3)
        result = sock.connect_ex((ip, 80))
        sock.close()
        
        if result == 0:
            print(f"✅ {ip} is reachable on port 80")
            return True
        else:
            print(f"⚠️ {ip} port 80 not accessible, trying other ports...")
            
            # Try other common ports
            for port in [554, 8554, 8080, 8000]:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(2)
                result = sock.connect_ex((ip, port))
                sock.close()
                
                if result == 0:
                    print(f"✅ {ip} is reachable on port {port}")
                    return True
            
            print(f"❌ {ip} is not reachable on any tested ports")
            return False
            
    except Exception as e:
        print(f"❌ Error testing connectivity: {e}")
        return False

def test_web_interface(ip):
    """Test web interface."""
    print(f"🌐 Testing web interface on {ip}...")
    
    ports_to_test = [80, 8080, 8000, 8888]
    
    for port in ports_to_test:
        try:
            url = f"http://{ip}:{port}"
            print(f"   Trying {url}...")
            
            response = requests.get(url, timeout=5)
            
            if response.status_code == 200:
                print(f"✅ Web interface found at {url}")
                print(f"   Status: {response.status_code}")
                
                # Check for camera-related content
                content = response.text.lower()
                camera_keywords = ['camera', 'video', 'stream', 'rtsp', 'mjpeg', 'imilab']
                
                found_keywords = [kw for kw in camera_keywords if kw in content]
                if found_keywords:
                    print(f"   📹 Camera keywords found: {found_keywords}")
                else:
                    print(f"   ℹ️ No obvious camera keywords in content")
                
                return True, port
            else:
                print(f"   Status: {response.status_code}")
                
        except requests.exceptions.ConnectionError:
            print(f"   ❌ No response on port {port}")
        except requests.exceptions.Timeout:
            print(f"   ⏱️ Timeout on port {port}")
        except Exception as e:
            print(f"   ❌ Error on port {port}: {e}")
    
    print(f"❌ No accessible web interface found")
    return False, None

def test_rtsp_urls(ip):
    """Test common RTSP URLs for Imilab cameras."""
    print(f"📡 Testing RTSP connections to {ip}...")
    
    # Common Imilab RTSP URL patterns
    rtsp_templates = [
        'rtsp://admin:admin@{ip}:554/live/ch1',
        'rtsp://admin:password@{ip}:554/live/ch1', 
        'rtsp://admin:123456@{ip}:554/live/ch1',
        'rtsp://admin:@{ip}:554/live/ch1',
        'rtsp://root:root@{ip}:554/live/ch1',
        'rtsp://user:user@{ip}:554/live/ch1',
        'rtsp://admin:admin@{ip}:8554/live',
        'rtsp://admin:admin@{ip}:554/stream1',
        'rtsp://admin:admin@{ip}:554/cam/realmonitor?channel=1&subtype=0',
        'rtsp://admin:admin@{ip}:554/h264',
        'rtsp://@{ip}:554/live/ch1',  # No authentication
    ]
    
    working_urls = []
    
    for template in rtsp_templates:
        rtsp_url = template.format(ip=ip)
        print(f"   Testing: {rtsp_url}")
        
        try:
            cap = cv2.VideoCapture(rtsp_url)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            cap.set(cv2.CAP_PROP_TIMEOUT, 8000)  # 8 second timeout
            
            start_time = time.time()
            
            if cap.isOpened():
                print(f"      📹 Connection opened...")
                ret, frame = cap.read()
                elapsed = time.time() - start_time
                
                if ret and elapsed < 10:
                    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                    fps = cap.get(cv2.CAP_PROP_FPS)
                    
                    print(f"      ✅ SUCCESS! Frame received")
                    print(f"         Resolution: {width}x{height}")
                    print(f"         FPS: {fps}")
                    print(f"         Response time: {elapsed:.2f}s")
                    
                    working_urls.append({
                        'url': rtsp_url,
                        'resolution': (width, height),
                        'fps': fps,
                        'response_time': elapsed
                    })
                    
                    cap.release()
                    break  # Found working URL, stop testing
                else:
                    print(f"      ❌ No frame received (timeout: {elapsed:.2f}s)")
            else:
                print(f"      ❌ Failed to open connection")
            
            cap.release()
            
        except Exception as e:
            print(f"      ❌ Error: {e}")
    
    return working_urls

def create_camera_config(working_urls, ip):
    """Create camera configuration file."""
    if not working_urls:
        print("❌ No working cameras to configure")
        return
    
    import json
    import os
    
    config = {
        "system": {
            "name": "Enterprise Camera System",
            "version": "1.0.0",
            "network": "192.168.29.x"
        },
        "cameras": {
            "auto_discovery": True,
            "ip_cameras": []
        }
    }
    
    for i, camera in enumerate(working_urls):
        # Extract credentials from URL
        url_parts = camera['url'].split('@')
        if len(url_parts) > 1:
            auth_part = url_parts[0].split('://')[-1]
            if ':' in auth_part:
                username, password = auth_part.split(':', 1)
            else:
                username, password = auth_part, ''
        else:
            username, password = '', ''
        
        camera_config = {
            "name": f"Shanghai Imilab Camera {i+1} ({ip})",
            "ip": ip,
            "username": username,
            "password": password,
            "rtsp_url": camera['url'],
            "brand": "Shanghai Imilab",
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
    
    print(f"✅ Camera configuration saved to {config_path}")

def main():
    """Main testing function."""
    ip = "192.168.29.36"  # Shanghai Imilab device
    
    print("🎥 Shanghai Imilab Camera Test")
    print("=" * 50)
    print(f"Testing device at {ip}")
    print("This is your most likely camera device based on the network scan.")
    
    # Test connectivity
    if not test_connectivity(ip):
        print(f"\n❌ Cannot reach {ip}. Please check:")
        print("   1. Device is powered on")
        print("   2. Device is connected to network")
        print("   3. IP address is correct")
        return
    
    # Test web interface
    has_web, web_port = test_web_interface(ip)
    
    # Test RTSP
    working_cameras = test_rtsp_urls(ip)
    
    # Results summary
    print(f"\n📊 TEST RESULTS FOR {ip}")
    print("=" * 50)
    print(f"Device reachable: ✅")
    print(f"Web interface: {'✅ Port ' + str(web_port) if has_web else '❌'}")
    print(f"RTSP cameras found: {len(working_cameras)}")
    
    if working_cameras:
        print(f"\n🎉 SUCCESS! Found {len(working_cameras)} working camera stream(s)")
        
        for i, camera in enumerate(working_cameras, 1):
            print(f"\nCamera {i}:")
            print(f"   URL: {camera['url']}")
            print(f"   Resolution: {camera['resolution'][0]}x{camera['resolution'][1]}")
            print(f"   FPS: {camera['fps']}")
        
        # Create configuration
        create_camera_config(working_cameras, ip)
        
        print(f"\n🚀 NEXT STEPS:")
        print("1. Run the enhanced web camera system:")
        print("   python enhanced_web_camera_system.py")
        print("2. Open http://localhost:5000 in your browser")
        print("3. Toggle the camera ON to see live video")
        
    else:
        print(f"\n❌ No working RTSP streams found")
        print(f"\n🔧 TROUBLESHOOTING:")
        print("1. Check camera settings in mobile app")
        print("2. Look for RTSP enable option")
        print("3. Try different username/password combinations")
        print("4. Check if camera requires specific app for streaming")

if __name__ == "__main__":
    main()
