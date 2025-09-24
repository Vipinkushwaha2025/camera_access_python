#!/usr/bin/env python3
"""
IP Camera Support Module
Extends the camera system to support IP cameras and RTSP streams.

This module provides functionality to discover and connect to IP cameras
on the network, supporting various protocols and authentication methods.
"""

import cv2
import requests
import socket
import threading
import time
import logging
from typing import List, Dict, Optional, Tuple
import xml.etree.ElementTree as ET
from urllib.parse import urlparse
import json

logger = logging.getLogger(__name__)

class IPCameraManager:
    """Manages IP camera discovery and streaming."""
    
    def __init__(self):
        self.ip_cameras: Dict[str, Dict] = {}
        self.rtsp_streams: Dict[str, cv2.VideoCapture] = {}
        
    def scan_network_for_cameras(self, network_range: str = "192.168.1.0/24") -> List[Dict]:
        """
        Scan network for IP cameras using common ports and protocols.
        
        Args:
            network_range: Network range to scan (CIDR notation)
            
        Returns:
            List of discovered camera information
        """
        logger.info(f"Scanning network {network_range} for IP cameras...")
        
        discovered_cameras = []
        
        # Common IP camera ports
        common_ports = [80, 8080, 554, 8554, 1935, 8000, 8001]
        
        # Extract network base from CIDR
        network_base = network_range.split('/')[0].rsplit('.', 1)[0]
        
        def scan_ip(ip_address: str):
            """Scan a single IP address for camera services."""
            for port in common_ports:
                try:
                    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    sock.settimeout(1)
                    result = sock.connect_ex((ip_address, port))
                    sock.close()
                    
                    if result == 0:
                        camera_info = self.identify_camera(ip_address, port)
                        if camera_info:
                            discovered_cameras.append(camera_info)
                            logger.info(f"Camera found at {ip_address}:{port}")
                            
                except Exception as e:
                    continue
        
        # Scan IP range (simplified - scan first 50 IPs)
        threads = []
        for i in range(1, 51):
            ip = f"{network_base}.{i}"
            thread = threading.Thread(target=scan_ip, args=(ip,))
            thread.start()
            threads.append(thread)
        
        # Wait for all scans to complete
        for thread in threads:
            thread.join()
            
        logger.info(f"Network scan complete. Found {len(discovered_cameras)} cameras.")
        return discovered_cameras
    
    def identify_camera(self, ip_address: str, port: int) -> Optional[Dict]:
        """
        Attempt to identify camera type and capabilities.
        
        Args:
            ip_address: Camera IP address
            port: Camera port
            
        Returns:
            Camera information dictionary or None
        """
        try:
            # Try HTTP first
            if port in [80, 8080, 8000, 8001]:
                return self.check_http_camera(ip_address, port)
            
            # Try RTSP
            elif port in [554, 8554]:
                return self.check_rtsp_camera(ip_address, port)
                
        except Exception as e:
            logger.debug(f"Error identifying camera at {ip_address}:{port}: {e}")
            
        return None
    
    def check_http_camera(self, ip_address: str, port: int) -> Optional[Dict]:
        """Check if HTTP endpoint is a camera."""
        try:
            # Common camera HTTP endpoints
            endpoints = [
                '/',
                '/video.cgi',
                '/videostream.cgi',
                '/mjpg/video.mjpg',
                '/axis-cgi/mjpg/video.cgi',
                '/cgi-bin/mjpg/video.cgi'
            ]
            
            for endpoint in endpoints:
                try:
                    url = f"http://{ip_address}:{port}{endpoint}"
                    response = requests.get(url, timeout=3, stream=True)
                    
                    content_type = response.headers.get('content-type', '').lower()
                    
                    if 'multipart/x-mixed-replace' in content_type or 'image/jpeg' in content_type:
                        return {
                            'ip': ip_address,
                            'port': port,
                            'type': 'http_mjpeg',
                            'url': url,
                            'name': f"HTTP Camera {ip_address}",
                            'protocol': 'HTTP'
                        }
                        
                except requests.RequestException:
                    continue
                    
        except Exception as e:
            logger.debug(f"HTTP camera check failed for {ip_address}:{port}: {e}")
            
        return None
    
    def check_rtsp_camera(self, ip_address: str, port: int) -> Optional[Dict]:
        """Check if RTSP endpoint is a camera."""
        try:
            # Common RTSP paths
            rtsp_paths = [
                '/live',
                '/stream1',
                '/stream2',
                '/video1',
                '/video2',
                '/cam/realmonitor?channel=1&subtype=0',
                '/axis-media/media.amp',
                '/onvif1',
                '/h264'
            ]
            
            for path in rtsp_paths:
                try:
                    rtsp_url = f"rtsp://{ip_address}:{port}{path}"
                    
                    # Try to open RTSP stream
                    cap = cv2.VideoCapture(rtsp_url)
                    if cap.isOpened():
                        ret, frame = cap.read()
                        cap.release()
                        
                        if ret and frame is not None:
                            return {
                                'ip': ip_address,
                                'port': port,
                                'type': 'rtsp',
                                'url': rtsp_url,
                                'name': f"RTSP Camera {ip_address}",
                                'protocol': 'RTSP'
                            }
                            
                except Exception:
                    continue
                    
        except Exception as e:
            logger.debug(f"RTSP camera check failed for {ip_address}:{port}: {e}")
            
        return None
    
    def connect_to_ip_camera(self, camera_info: Dict, username: str = None, password: str = None) -> Optional[cv2.VideoCapture]:
        """
        Connect to an IP camera with optional authentication.
        
        Args:
            camera_info: Camera information from discovery
            username: Optional username for authentication
            password: Optional password for authentication
            
        Returns:
            OpenCV VideoCapture object or None
        """
        try:
            url = camera_info['url']
            
            # Add authentication if provided
            if username and password and camera_info['type'] == 'rtsp':
                parsed = urlparse(url)
                url = f"{parsed.scheme}://{username}:{password}@{parsed.netloc}{parsed.path}"
                if parsed.query:
                    url += f"?{parsed.query}"
            
            logger.info(f"Connecting to camera: {url}")
            
            cap = cv2.VideoCapture(url)
            
            if cap.isOpened():
                # Test if we can read frames
                ret, frame = cap.read()
                if ret and frame is not None:
                    logger.info(f"Successfully connected to {camera_info['name']}")
                    return cap
                else:
                    logger.warning(f"Connected but cannot read frames from {camera_info['name']}")
                    cap.release()
            else:
                logger.warning(f"Failed to open connection to {camera_info['name']}")
                
        except Exception as e:
            logger.error(f"Error connecting to camera {camera_info['name']}: {e}")
            
        return None
    
    def discover_onvif_cameras(self) -> List[Dict]:
        """
        Discover ONVIF-compliant cameras using WS-Discovery.
        
        Returns:
            List of ONVIF camera information
        """
        logger.info("Discovering ONVIF cameras...")
        
        # This is a simplified ONVIF discovery
        # For full ONVIF support, consider using python-onvif-zeep library
        
        discovered = []
        
        try:
            # Multicast discovery message
            discovery_msg = '''<?xml version="1.0" encoding="UTF-8"?>
            <soap:Envelope xmlns:soap="http://www.w3.org/2003/05/soap-envelope"
                          xmlns:wsa="http://schemas.xmlsoap.org/ws/2004/08/addressing"
                          xmlns:tns="http://schemas.xmlsoap.org/ws/2005/04/discovery">
                <soap:Header>
                    <wsa:Action>http://schemas.xmlsoap.org/ws/2005/04/discovery/Probe</wsa:Action>
                    <wsa:MessageID>urn:uuid:1234567890</wsa:MessageID>
                    <wsa:To>urn:schemas-xmlsoap-org:ws:2005:04:discovery</wsa:To>
                </soap:Header>
                <soap:Body>
                    <tns:Probe>
                        <tns:Types>tns:NetworkVideoTransmitter</tns:Types>
                    </tns:Probe>
                </soap:Body>
            </soap:Envelope>'''
            
            # Send multicast discovery
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            sock.settimeout(5)
            
            sock.sendto(discovery_msg.encode(), ('239.255.255.250', 3702))
            
            # Listen for responses
            start_time = time.time()
            while time.time() - start_time < 5:
                try:
                    data, addr = sock.recvfrom(4096)
                    response = data.decode('utf-8')
                    
                    # Parse response for camera information
                    if 'NetworkVideoTransmitter' in response:
                        camera_info = {
                            'ip': addr[0],
                            'type': 'onvif',
                            'name': f"ONVIF Camera {addr[0]}",
                            'protocol': 'ONVIF',
                            'discovery_response': response
                        }
                        discovered.append(camera_info)
                        
                except socket.timeout:
                    break
                except Exception as e:
                    logger.debug(f"Error in ONVIF discovery: {e}")
                    break
            
            sock.close()
            
        except Exception as e:
            logger.error(f"ONVIF discovery failed: {e}")
        
        logger.info(f"ONVIF discovery complete. Found {len(discovered)} cameras.")
        return discovered
    
    def get_camera_capabilities(self, camera_info: Dict) -> Dict:
        """
        Get camera capabilities and supported features.
        
        Args:
            camera_info: Camera information
            
        Returns:
            Dictionary of camera capabilities
        """
        capabilities = {
            'resolutions': [],
            'frame_rates': [],
            'codecs': [],
            'features': []
        }
        
        try:
            if camera_info['type'] == 'rtsp':
                # Try to connect and get stream info
                cap = cv2.VideoCapture(camera_info['url'])
                if cap.isOpened():
                    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                    fps = cap.get(cv2.CAP_PROP_FPS)
                    
                    capabilities['resolutions'].append(f"{width}x{height}")
                    capabilities['frame_rates'].append(fps)
                    capabilities['features'].append('live_streaming')
                    
                    cap.release()
                    
        except Exception as e:
            logger.error(f"Error getting capabilities for {camera_info['name']}: {e}")
        
        return capabilities

def test_ip_camera_discovery():
    """Test function for IP camera discovery."""
    print("Testing IP Camera Discovery...")
    
    manager = IPCameraManager()
    
    # Discover cameras
    cameras = manager.scan_network_for_cameras("192.168.1.0/24")
    
    print(f"\nFound {len(cameras)} IP cameras:")
    for camera in cameras:
        print(f"  - {camera['name']} at {camera['ip']}:{camera['port']} ({camera['protocol']})")
        
        # Get capabilities
        capabilities = manager.get_camera_capabilities(camera)
        print(f"    Capabilities: {capabilities}")
        
        # Try to connect
        cap = manager.connect_to_ip_camera(camera)
        if cap:
            print(f"    ✓ Connection successful")
            cap.release()
        else:
            print(f"    ✗ Connection failed")
    
    # Test ONVIF discovery
    onvif_cameras = manager.discover_onvif_cameras()
    print(f"\nFound {len(onvif_cameras)} ONVIF cameras:")
    for camera in onvif_cameras:
        print(f"  - {camera['name']} at {camera['ip']}")

if __name__ == "__main__":
    test_ip_camera_discovery()
