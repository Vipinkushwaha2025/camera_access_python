#!/usr/bin/env python3
"""
System Status Checker
Check if the camera system is running and accessible.
"""

import requests
import time

def check_web_server():
    """Check if web server is running."""
    try:
        response = requests.get('http://localhost:5000/status', timeout=5)
        if response.status_code == 200:
            data = response.json()
            print("✅ Web server is running!")
            print(f"📊 Status: {data}")
            return True
        else:
            print(f"❌ Web server returned status code: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to web server (not running)")
        return False
    except Exception as e:
        print(f"❌ Error checking web server: {e}")
        return False

def main():
    """Main check function."""
    print("🔍 Checking Camera System Status")
    print("=" * 40)
    
    # Check web server
    if check_web_server():
        print("\n🎉 Camera system is running successfully!")
        print("🌐 Access it at: http://localhost:5000")
    else:
        print("\n⚠️  Camera system may not be running properly")
        print("💡 Try running: python web_camera_system.py")

if __name__ == "__main__":
    main()
