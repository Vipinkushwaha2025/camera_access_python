#!/usr/bin/env python3
"""
IP Camera Configuration Tool
Interactive tool to discover, test, and configure IP cameras for the enterprise system.
"""

import json
import os
from ip_camera_integration import NetworkScanner, RTSPCameraManager

def create_sample_config():
    """Create sample IP camera configuration."""
    sample_config = {
        "system": {
            "name": "Enterprise Camera System",
            "version": "1.0.0",
            "debug": False,
            "max_cameras": 10,
            "frame_rate": 30,
            "recording_enabled": True,
            "recording_path": "recordings",
            "snapshot_path": "snapshots"
        },
        "cameras": {
            "auto_discovery": True,
            "ip_camera_scan": True,
            "rtsp_timeout": 10,
            "reconnect_attempts": 3,
            "quality": "high",
            "ip_cameras": [
                {
                    "name": "Front Door Camera",
                    "ip": "192.168.1.100",
                    "username": "admin",
                    "password": "admin123",
                    "brand": "CP Plus",
                    "port": 554,
                    "path": "live/ch1",
                    "enabled": True
                },
                {
                    "name": "Back Yard Camera", 
                    "ip": "192.168.1.101",
                    "username": "admin",
                    "password": "password",
                    "brand": "Dahua",
                    "port": 554,
                    "path": "cam/realmonitor?channel=1&subtype=0",
                    "enabled": True
                }
            ]
        }
    }
    
    os.makedirs("config", exist_ok=True)
    with open("config/enterprise_config.json", 'w') as f:
        json.dump(sample_config, f, indent=4)
    
    print("✅ Sample configuration created at config/enterprise_config.json")
    return sample_config

def discover_ip_cameras():
    """Discover IP cameras on the network."""
    print("🔍 Discovering IP Cameras on Network")
    print("=" * 50)
    
    scanner = NetworkScanner()
    rtsp_manager = RTSPCameraManager()
    
    # Scan network
    print("📡 Scanning network for devices...")
    discovered_cameras = scanner.scan_network()
    
    if not discovered_cameras:
        print("❌ No cameras found on network")
        return []
    
    print(f"✅ Found {len(discovered_cameras)} potential cameras")
    
    # Test RTSP connections
    working_cameras = []
    for camera in discovered_cameras:
        print(f"\n🧪 Testing {camera['brand']} camera at {camera['ip']}...")
        
        rtsp_info = rtsp_manager.discover_rtsp_url(camera['ip'], camera['brand'])
        if rtsp_info:
            working_cameras.append({
                'name': f"{camera['brand']} Camera ({camera['ip']})",
                'ip': camera['ip'],
                'brand': camera['brand'],
                'username': rtsp_info['username'],
                'password': rtsp_info['password'],
                'rtsp_url': rtsp_info['rtsp_url'],
                'resolution': rtsp_info['resolution'],
                'port': rtsp_info['port']
            })
            print(f"✅ Working RTSP connection found!")
            print(f"   URL: {rtsp_info['rtsp_url']}")
            print(f"   Resolution: {rtsp_info['resolution'][0]}x{rtsp_info['resolution'][1]}")
        else:
            print(f"❌ No working RTSP connection found")
    
    return working_cameras

def manual_camera_setup():
    """Manual IP camera setup."""
    print("\n🔧 Manual IP Camera Setup")
    print("=" * 30)
    
    cameras = []
    
    while True:
        print(f"\nCamera #{len(cameras) + 1} Configuration:")
        
        # Get camera details
        name = input("Camera name (e.g., 'Front Door'): ").strip()
        if not name:
            break
        
        ip = input("IP address (e.g., 192.168.1.100): ").strip()
        if not ip:
            break
        
        username = input("Username (default: admin): ").strip() or "admin"
        password = input("Password: ").strip()
        
        print("\nSelect camera brand:")
        print("1. CP Plus")
        print("2. Dahua") 
        print("3. Hikvision")
        print("4. Generic/Other")
        
        brand_choice = input("Choice (1-4): ").strip()
        brand_map = {'1': 'CP Plus', '2': 'Dahua', '3': 'Hikvision', '4': 'Generic'}
        brand = brand_map.get(brand_choice, 'Generic')
        
        port = input("RTSP port (default: 554): ").strip() or "554"
        
        # Test connection
        print(f"\n🧪 Testing connection to {ip}...")
        rtsp_manager = RTSPCameraManager()
        rtsp_info = rtsp_manager.discover_rtsp_url(ip, brand, int(port))
        
        if rtsp_info:
            print("✅ Connection successful!")
            cameras.append({
                'name': name,
                'ip': ip,
                'username': username,
                'password': password,
                'brand': brand,
                'port': int(port),
                'rtsp_url': rtsp_info['rtsp_url'],
                'enabled': True
            })
        else:
            print("❌ Connection failed. Camera not added.")
        
        if input("\nAdd another camera? (y/n): ").strip().lower() != 'y':
            break
    
    return cameras

def save_camera_config(cameras):
    """Save camera configuration to file."""
    if not cameras:
        print("No cameras to save.")
        return
    
    # Load existing config or create new
    config_path = "config/enterprise_config.json"
    
    if os.path.exists(config_path):
        with open(config_path, 'r') as f:
            config = json.load(f)
    else:
        config = create_sample_config()
    
    # Update IP cameras section
    config['cameras']['ip_cameras'] = cameras
    
    # Save updated config
    with open(config_path, 'w') as f:
        json.dump(config, f, indent=4)
    
    print(f"✅ Configuration saved to {config_path}")
    print(f"📊 Total IP cameras configured: {len(cameras)}")

def test_existing_config():
    """Test existing camera configuration."""
    config_path = "config/enterprise_config.json"
    
    if not os.path.exists(config_path):
        print("❌ No configuration file found. Run discovery first.")
        return
    
    with open(config_path, 'r') as f:
        config = json.load(f)
    
    ip_cameras = config.get('cameras', {}).get('ip_cameras', [])
    
    if not ip_cameras:
        print("❌ No IP cameras configured.")
        return
    
    print(f"🧪 Testing {len(ip_cameras)} configured cameras...")
    
    rtsp_manager = RTSPCameraManager()
    
    for i, camera in enumerate(ip_cameras, 1):
        print(f"\n{i}. Testing {camera['name']} ({camera['ip']})...")
        
        rtsp_url = camera.get('rtsp_url')
        if not rtsp_url:
            rtsp_url = f"rtsp://{camera['username']}:{camera['password']}@{camera['ip']}:{camera.get('port', 554)}/live/ch1"
        
        success, stream_info = rtsp_manager.test_rtsp_connection(rtsp_url)
        
        if success:
            print(f"   ✅ Connection successful")
            print(f"   📺 Resolution: {stream_info['resolution'][0]}x{stream_info['resolution'][1]}")
            print(f"   🎞️ FPS: {stream_info['fps']}")
        else:
            print(f"   ❌ Connection failed")

def main():
    """Main configuration tool."""
    print("🎥 IP Camera Configuration Tool")
    print("=" * 50)
    print("Configure IP cameras for the Enterprise Camera System")
    
    while True:
        print("\n📋 Options:")
        print("1. 🔍 Auto-discover IP cameras on network")
        print("2. 🔧 Manual camera setup")
        print("3. 🧪 Test existing configuration")
        print("4. 📄 Create sample configuration")
        print("5. 🚪 Exit")
        
        choice = input("\nSelect option (1-5): ").strip()
        
        if choice == '1':
            cameras = discover_ip_cameras()
            if cameras:
                save_camera_config(cameras)
        
        elif choice == '2':
            cameras = manual_camera_setup()
            if cameras:
                save_camera_config(cameras)
        
        elif choice == '3':
            test_existing_config()
        
        elif choice == '4':
            create_sample_config()
        
        elif choice == '5':
            print("👋 Goodbye!")
            break
        
        else:
            print("❌ Invalid choice. Please try again.")

if __name__ == "__main__":
    main()
