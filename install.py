#!/usr/bin/env python3
"""
Camera System Installation Script
Automated setup for the comprehensive camera access system.
"""

import subprocess
import sys
import os
import platform

def run_command(command, description):
    """Run a command and handle errors."""
    print(f"\n{description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, 
                              capture_output=True, text=True)
        print(f"✓ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ {description} failed: {e}")
        print(f"Error output: {e.stderr}")
        return False

def check_python_version():
    """Check if Python version is compatible."""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 7):
        print("✗ Python 3.7 or higher is required")
        return False
    print(f"✓ Python {version.major}.{version.minor}.{version.micro} detected")
    return True

def install_dependencies():
    """Install required Python packages."""
    print("\nInstalling Python dependencies...")
    
    # Core dependencies
    core_packages = [
        "opencv-python>=4.8.0",
        "numpy>=1.24.0"
    ]
    
    for package in core_packages:
        if not run_command(f"pip install {package}", f"Installing {package}"):
            return False
    
    # Optional dependencies
    print("\nWould you like to install optional dependencies for web streaming? (y/n): ", end="")
    if input().lower().startswith('y'):
        optional_packages = [
            "flask>=2.3.0",
            "requests>=2.31.0"
        ]
        
        for package in optional_packages:
            run_command(f"pip install {package}", f"Installing {package}")
    
    return True

def setup_directories():
    """Create necessary directories."""
    directories = [
        "camera_snapshots",
        "recordings",
        "logs",
        "config"
    ]
    
    for directory in directories:
        try:
            os.makedirs(directory, exist_ok=True)
            print(f"✓ Created directory: {directory}")
        except Exception as e:
            print(f"✗ Failed to create directory {directory}: {e}")
            return False
    
    return True

def test_camera_access():
    """Test if cameras can be accessed."""
    print("\nTesting camera access...")
    
    try:
        import cv2
        
        # Test camera 0
        cap = cv2.VideoCapture(0)
        if cap.isOpened():
            ret, frame = cap.read()
            if ret:
                print("✓ Camera 0 is accessible")
                cap.release()
                return True
            else:
                print("✗ Camera 0 opened but cannot read frames")
        else:
            print("✗ No cameras detected")
        
        cap.release()
        
    except ImportError:
        print("✗ OpenCV not properly installed")
        return False
    except Exception as e:
        print(f"✗ Camera test failed: {e}")
        return False
    
    return False

def create_config_file():
    """Create a default configuration file."""
    config_content = """# Camera System Configuration
# Edit these settings as needed

[camera_settings]
max_cameras = 10
frame_rate = 30
window_width = 640
window_height = 480
show_timestamp = true
auto_resize = true

[recording]
save_directory = recordings
format = mp4
quality = high

[web_server]
host = 0.0.0.0
port = 5000
debug = false

[security]
enable_auth = false
username = admin
password = changeme123

[network]
scan_range = 192.168.1.0/24
rtsp_timeout = 10
"""
    
    try:
        with open("config/camera_config.ini", "w") as f:
            f.write(config_content)
        print("✓ Configuration file created")
        return True
    except Exception as e:
        print(f"✗ Failed to create config file: {e}")
        return False

def main():
    """Main installation function."""
    print("="*60)
    print("CAMERA ACCESS SYSTEM INSTALLER")
    print("="*60)
    
    print(f"Operating System: {platform.system()} {platform.release()}")
    print(f"Architecture: {platform.machine()}")
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Install dependencies
    if not install_dependencies():
        print("\n✗ Dependency installation failed")
        sys.exit(1)
    
    # Setup directories
    if not setup_directories():
        print("\n✗ Directory setup failed")
        sys.exit(1)
    
    # Create config file
    if not create_config_file():
        print("\n✗ Configuration setup failed")
        sys.exit(1)
    
    # Test camera access
    camera_test_passed = test_camera_access()
    
    print("\n" + "="*60)
    print("INSTALLATION SUMMARY")
    print("="*60)
    
    if camera_test_passed:
        print("✓ Installation completed successfully!")
        print("\nNext steps:")
        print("1. Run 'python camera_system.py' to test local cameras")
        print("2. Run 'python camera_web_server.py' for web interface")
        print("3. Check 'setup_guide.md' for remote access configuration")
        print("4. Edit 'config/camera_config.ini' to customize settings")
    else:
        print("⚠ Installation completed with warnings")
        print("\nCamera test failed. This could be due to:")
        print("- No cameras connected")
        print("- Cameras in use by other applications")
        print("- Permission issues")
        print("- Driver problems")
        print("\nYou can still run the system, but connect cameras first.")
    
    print("\nFor support and documentation, see:")
    print("- setup_guide.md")
    print("- Camera system logs in 'logs/' directory")
    print("- Configuration in 'config/camera_config.ini'")

if __name__ == "__main__":
    main()
