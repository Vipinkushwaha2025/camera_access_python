#!/usr/bin/env python3
"""
IP Camera Integration Module
Complete integration for IP cameras with RTSP support, network discovery,
and automatic configuration for CP Plus, Dahua, and other camera brands.
"""

import cv2
import socket
import subprocess
import threading
import time
import json
import os
import requests
from datetime import datetime
from typing import Dict, List, Tuple, Optional, Any
import logging

logger = logging.getLogger(__name__)

class NetworkScanner:
    """Network scanner to discover IP cameras on local network."""
    
    def __init__(self):
        self.discovered_devices = []
        self.camera_ports = [554, 80, 8080, 8000, 8554, 1935]  # Common camera ports
        
    def get_local_network(self) -> str:
        """Get local network subnet."""
        try:
            # Get local IP address
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
            
            # Extract network (assuming /24 subnet)
            network_parts = local_ip.split('.')
            network = f"{network_parts[0]}.{network_parts[1]}.{network_parts[2]}.0/24"
            
            logger.info(f"Local network detected: {network}")
            return network
            
        except Exception as e:
            logger.error(f"Error detecting local network: {e}")
            return "192.168.1.0/24"  # Default fallback
    
    def scan_network(self, network: str = None) -> List[Dict[str, Any]]:
        """Scan network for potential camera devices."""
        if network is None:
            network = self.get_local_network()
        
        logger.info(f"Scanning network {network} for cameras...")
        discovered = []
        
        try:
            # Use nmap if available
            result = subprocess.run(['nmap', '-sn', network], 
                                  capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                discovered = self._parse_nmap_output(result.stdout)
            else:
                logger.warning("nmap not available, using ping scan")
                discovered = self._ping_scan(network)
                
        except (subprocess.TimeoutExpired, FileNotFoundError):
            logger.warning("nmap not available, using ping scan")
            discovered = self._ping_scan(network)
        
        # Test for camera services on discovered IPs
        cameras = []
        for device in discovered:
            camera_info = self._test_camera_services(device['ip'])
            if camera_info:
                cameras.append(camera_info)
        
        logger.info(f"Found {len(cameras)} potential cameras")
        return cameras
    
    def _parse_nmap_output(self, output: str) -> List[Dict[str, str]]:
        """Parse nmap output to extract IP addresses."""
        devices = []
        lines = output.split('\n')
        
        for line in lines:
            if 'Nmap scan report for' in line:
                parts = line.split()
                if len(parts) >= 5:
                    ip = parts[-1].strip('()')
                    devices.append({'ip': ip, 'hostname': parts[4] if len(parts) > 5 else ''})
        
        return devices
    
    def _ping_scan(self, network: str) -> List[Dict[str, str]]:
        """Simple ping scan for network discovery."""
        devices = []
        base_ip = network.split('/')[0].rsplit('.', 1)[0]
        
        def ping_ip(ip):
            try:
                result = subprocess.run(['ping', '-n', '1', '-w', '1000', ip], 
                                      capture_output=True, timeout=2)
                if result.returncode == 0:
                    devices.append({'ip': ip, 'hostname': ''})
            except:
                pass
        
        # Ping common IP ranges
        threads = []
        for i in range(1, 255):
            ip = f"{base_ip}.{i}"
            thread = threading.Thread(target=ping_ip, args=(ip,))
            threads.append(thread)
            thread.start()
        
        # Wait for all pings to complete
        for thread in threads:
            thread.join()
        
        return devices
    
    def _test_camera_services(self, ip: str) -> Optional[Dict[str, Any]]:
        """Test if IP has camera services running."""
        camera_info = {
            'ip': ip,
            'ports': [],
            'services': [],
            'brand': 'Unknown',
            'model': 'Unknown'
        }
        
        # Test common camera ports
        for port in self.camera_ports:
            if self._test_port(ip, port):
                camera_info['ports'].append(port)
                
                # Test specific services
                if port == 554:
                    camera_info['services'].append('RTSP')
                elif port in [80, 8080, 8000]:
                    web_info = self._test_web_interface(ip, port)
                    if web_info:
                        camera_info['services'].append('HTTP')
                        camera_info.update(web_info)
        
        # Return camera info if any camera services found
        if camera_info['ports']:
            return camera_info
        
        return None
    
    def _test_port(self, ip: str, port: int, timeout: float = 1.0) -> bool:
        """Test if port is open on IP address."""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((ip, port))
            sock.close()
            return result == 0
        except:
            return False
    
    def _test_web_interface(self, ip: str, port: int) -> Optional[Dict[str, str]]:
        """Test web interface and try to identify camera brand."""
        try:
            url = f"http://{ip}:{port}"
            response = requests.get(url, timeout=3)
            
            content = response.text.lower()
            headers = str(response.headers).lower()
            
            # Identify camera brands
            brand = 'Unknown'
            model = 'Unknown'
            
            if 'dahua' in content or 'dahua' in headers:
                brand = 'Dahua'
            elif 'hikvision' in content or 'hikvision' in headers:
                brand = 'Hikvision'
            elif 'cp plus' in content or 'cpplus' in content:
                brand = 'CP Plus'
            elif 'axis' in content:
                brand = 'Axis'
            elif 'foscam' in content:
                brand = 'Foscam'
            elif 'vivotek' in content:
                brand = 'Vivotek'
            
            return {'brand': brand, 'model': model, 'web_port': port}
            
        except:
            return None

class RTSPCameraManager:
    """Manage RTSP camera connections and streams."""
    
    def __init__(self):
        self.rtsp_templates = {
            'dahua': [
                'rtsp://{user}:{password}@{ip}:{port}/cam/realmonitor?channel=1&subtype=0',
                'rtsp://{user}:{password}@{ip}:{port}/live/ch1',
                'rtsp://{user}:{password}@{ip}:{port}/streaming/channels/101'
            ],
            'hikvision': [
                'rtsp://{user}:{password}@{ip}:{port}/Streaming/Channels/101',
                'rtsp://{user}:{password}@{ip}:{port}/h264/ch1/main/av_stream',
                'rtsp://{user}:{password}@{ip}:{port}/ISAPI/Streaming/channels/101'
            ],
            'cp plus': [
                'rtsp://{user}:{password}@{ip}:{port}/cam/realmonitor?channel=1&subtype=0',
                'rtsp://{user}:{password}@{ip}:{port}/live/ch1',
                'rtsp://{user}:{password}@{ip}:{port}/streaming/channels/1'
            ],
            'axis': [
                'rtsp://{user}:{password}@{ip}:{port}/axis-media/media.amp',
                'rtsp://{user}:{password}@{ip}:{port}/live/ch1'
            ],
            'foscam': [
                'rtsp://{user}:{password}@{ip}:{port}/videoMain',
                'rtsp://{user}:{password}@{ip}:{port}/live/ch1'
            ],
            'generic': [
                'rtsp://{user}:{password}@{ip}:{port}/live/ch1',
                'rtsp://{user}:{password}@{ip}:{port}/stream1',
                'rtsp://{user}:{password}@{ip}:{port}/cam/realmonitor?channel=1&subtype=0',
                'rtsp://{user}:{password}@{ip}:{port}/streaming/channels/101'
            ]
        }
        
        self.common_credentials = [
            ('admin', 'admin'),
            ('admin', 'password'),
            ('admin', '123456'),
            ('admin', ''),
            ('root', 'root'),
            ('user', 'user'),
            ('admin', 'admin123'),
            ('admin', '888888')
        ]
    
    def test_rtsp_connection(self, rtsp_url: str, timeout: int = 10) -> Tuple[bool, Optional[Dict]]:
        """Test RTSP connection and get stream info."""
        try:
            cap = cv2.VideoCapture(rtsp_url)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Reduce buffer for real-time
            
            # Set timeout
            start_time = time.time()
            
            if cap.isOpened():
                ret, frame = cap.read()
                if ret and time.time() - start_time < timeout:
                    # Get stream properties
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
            logger.error(f"RTSP test failed for {rtsp_url}: {e}")
            return False, None
    
    def discover_rtsp_url(self, ip: str, brand: str = 'generic', 
                         port: int = 554) -> Optional[Dict[str, Any]]:
        """Discover working RTSP URL for camera."""
        logger.info(f"Discovering RTSP URL for {ip} (brand: {brand})")
        
        # Get templates for brand
        templates = self.rtsp_templates.get(brand.lower(), self.rtsp_templates['generic'])
        
        # Try each credential combination
        for username, password in self.common_credentials:
            for template in templates:
                rtsp_url = template.format(
                    user=username,
                    password=password,
                    ip=ip,
                    port=port
                )
                
                logger.debug(f"Testing RTSP URL: {rtsp_url}")
                success, stream_info = self.test_rtsp_connection(rtsp_url, timeout=5)
                
                if success:
                    logger.info(f"✅ Working RTSP URL found: {rtsp_url}")
                    return {
                        'rtsp_url': rtsp_url,
                        'username': username,
                        'password': password,
                        'ip': ip,
                        'port': port,
                        'brand': brand,
                        **stream_info
                    }
        
        logger.warning(f"❌ No working RTSP URL found for {ip}")
        return None

class IPCameraSystem:
    """Enhanced camera system with IP camera support."""
    
    def __init__(self, max_cameras: int = 10, auto_discovery: bool = True, 
                 ip_cameras: List[Dict] = None):
        self.cameras = {}
        self.max_cameras = max_cameras
        self.auto_discovery = auto_discovery
        self.ip_cameras = ip_cameras or []
        
        self.network_scanner = NetworkScanner()
        self.rtsp_manager = RTSPCameraManager()
        
        self.stats = {
            'usb_cameras': 0,
            'ip_cameras': 0,
            'total_cameras': 0,
            'discovery_time': 0
        }
        
        if auto_discovery:
            self.discover_all_cameras()
    
    def discover_all_cameras(self):
        """Discover both USB and IP cameras."""
        start_time = time.time()
        logger.info("🔍 Starting comprehensive camera discovery...")
        
        # Discover USB cameras
        self.discover_usb_cameras()
        
        # Discover IP cameras
        self.discover_ip_cameras()
        
        # Add manually configured IP cameras
        self.add_configured_ip_cameras()
        
        self.stats['discovery_time'] = time.time() - start_time
        self.stats['total_cameras'] = len(self.cameras)
        
        logger.info(f"📊 Discovery complete: {self.stats['total_cameras']} cameras found in {self.stats['discovery_time']:.1f}s")
    
    def discover_usb_cameras(self):
        """Discover USB cameras."""
        logger.info("🔍 Discovering USB cameras...")
        
        for camera_id in range(5):  # Test first 5 USB camera indices
            try:
                cap = cv2.VideoCapture(camera_id)
                if cap.isOpened():
                    ret, frame = cap.read()
                    if ret:
                        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                        
                        self.cameras[f"usb_{camera_id}"] = {
                            'type': 'usb',
                            'id': camera_id,
                            'name': f'USB Camera {camera_id}',
                            'capture': cap,
                            'active': True,
                            'resolution': (width, height),
                            'source': camera_id
                        }
                        
                        self.stats['usb_cameras'] += 1
                        logger.info(f"✅ Found USB Camera {camera_id} - {width}x{height}")
                    else:
                        cap.release()
                else:
                    cap.release()
            except Exception as e:
                logger.error(f"Error testing USB camera {camera_id}: {e}")
    
    def discover_ip_cameras(self):
        """Discover IP cameras on network."""
        logger.info("🔍 Discovering IP cameras on network...")
        
        # Scan network for cameras
        discovered_cameras = self.network_scanner.scan_network()
        
        for camera_info in discovered_cameras:
            rtsp_info = self.rtsp_manager.discover_rtsp_url(
                camera_info['ip'], 
                camera_info.get('brand', 'generic')
            )
            
            if rtsp_info:
                camera_key = f"ip_{camera_info['ip'].replace('.', '_')}"
                
                self.cameras[camera_key] = {
                    'type': 'ip',
                    'name': f"{camera_info['brand']} Camera ({camera_info['ip']})",
                    'ip': camera_info['ip'],
                    'brand': camera_info['brand'],
                    'rtsp_url': rtsp_info['rtsp_url'],
                    'username': rtsp_info['username'],
                    'password': rtsp_info['password'],
                    'resolution': rtsp_info['resolution'],
                    'capture': None,  # Will be created when needed
                    'active': True,
                    'source': rtsp_info['rtsp_url']
                }
                
                self.stats['ip_cameras'] += 1
                logger.info(f"✅ Found IP Camera: {camera_info['brand']} at {camera_info['ip']}")
    
    def add_configured_ip_cameras(self):
        """Add manually configured IP cameras."""
        for ip_cam_config in self.ip_cameras:
            try:
                rtsp_url = ip_cam_config.get('rtsp_url')
                if not rtsp_url:
                    # Build RTSP URL from config
                    rtsp_url = f"rtsp://{ip_cam_config['username']}:{ip_cam_config['password']}@{ip_cam_config['ip']}:{ip_cam_config.get('port', 554)}/{ip_cam_config.get('path', 'live/ch1')}"
                
                # Test connection
                success, stream_info = self.rtsp_manager.test_rtsp_connection(rtsp_url)
                
                if success:
                    camera_key = f"config_{ip_cam_config['ip'].replace('.', '_')}"
                    
                    self.cameras[camera_key] = {
                        'type': 'ip',
                        'name': ip_cam_config.get('name', f"IP Camera ({ip_cam_config['ip']})"),
                        'ip': ip_cam_config['ip'],
                        'brand': ip_cam_config.get('brand', 'Configured'),
                        'rtsp_url': rtsp_url,
                        'username': ip_cam_config['username'],
                        'password': ip_cam_config['password'],
                        'resolution': stream_info['resolution'],
                        'capture': None,
                        'active': True,
                        'source': rtsp_url
                    }
                    
                    self.stats['ip_cameras'] += 1
                    logger.info(f"✅ Added configured IP camera: {ip_cam_config['ip']}")
                else:
                    logger.warning(f"❌ Failed to connect to configured camera: {ip_cam_config['ip']}")
                    
            except Exception as e:
                logger.error(f"Error adding configured IP camera: {e}")
    
    def get_camera_capture(self, camera_key: str) -> Optional[cv2.VideoCapture]:
        """Get or create camera capture object."""
        if camera_key not in self.cameras:
            return None
        
        camera = self.cameras[camera_key]
        
        if camera['type'] == 'usb':
            return camera['capture']
        
        elif camera['type'] == 'ip':
            # Create new capture for IP camera if needed
            if camera['capture'] is None or not camera['capture'].isOpened():
                try:
                    cap = cv2.VideoCapture(camera['rtsp_url'])
                    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Reduce latency
                    cap.set(cv2.CAP_PROP_TIMEOUT, 5000)  # 5 second timeout
                    
                    if cap.isOpened():
                        camera['capture'] = cap
                        return cap
                    else:
                        logger.error(f"Failed to open IP camera: {camera['rtsp_url']}")
                        return None
                except Exception as e:
                    logger.error(f"Error creating IP camera capture: {e}")
                    return None
            else:
                return camera['capture']
        
        return None
    
    def get_camera_status(self) -> Dict[str, Any]:
        """Get comprehensive camera status."""
        status = {
            'total_cameras': len(self.cameras),
            'usb_cameras': self.stats['usb_cameras'],
            'ip_cameras': self.stats['ip_cameras'],
            'active_cameras': sum(1 for cam in self.cameras.values() if cam['active']),
            'discovery_time': self.stats['discovery_time'],
            'cameras': {}
        }
        
        for key, camera in self.cameras.items():
            status['cameras'][key] = {
                'name': camera['name'],
                'type': camera['type'],
                'active': camera['active'],
                'resolution': camera['resolution'],
                'brand': camera.get('brand', 'Unknown'),
                'ip': camera.get('ip', 'N/A')
            }
        
        return status
    
    def cleanup(self):
        """Clean up all camera resources."""
        logger.info("🧹 Cleaning up camera resources...")
        
        for camera in self.cameras.values():
            if camera.get('capture'):
                try:
                    camera['capture'].release()
                except:
                    pass
        
        cv2.destroyAllWindows()
        logger.info("✅ Camera cleanup complete")

def test_ip_camera_integration():
    """Test IP camera integration functionality."""
    print("🎥 Testing IP Camera Integration")
    print("=" * 50)
    
    # Initialize IP camera system
    ip_camera_system = IPCameraSystem(auto_discovery=True)
    
    # Display results
    status = ip_camera_system.get_camera_status()
    print(f"\n📊 Discovery Results:")
    print(f"   Total Cameras: {status['total_cameras']}")
    print(f"   USB Cameras: {status['usb_cameras']}")
    print(f"   IP Cameras: {status['ip_cameras']}")
    print(f"   Discovery Time: {status['discovery_time']:.1f}s")
    
    print(f"\n📹 Camera Details:")
    for key, camera in status['cameras'].items():
        print(f"   {camera['name']} ({camera['type'].upper()})")
        print(f"      Resolution: {camera['resolution'][0]}x{camera['resolution'][1]}")
        print(f"      Brand: {camera['brand']}")
        print(f"      Status: {'🟢 Active' if camera['active'] else '🔴 Inactive'}")
        if camera['ip'] != 'N/A':
            print(f"      IP: {camera['ip']}")
        print()
    
    # Cleanup
    ip_camera_system.cleanup()

if __name__ == "__main__":
    test_ip_camera_integration()
