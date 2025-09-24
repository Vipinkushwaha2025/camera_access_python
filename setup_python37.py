#!/usr/bin/env python3
"""
Python 3.7 Setup Script
Helps install pip and required packages for Python 3.7.7 environment.
"""

import sys
import os
import urllib.request
import subprocess
import tempfile

def check_python_version():
    """Check if we're running Python 3.7."""
    version = sys.version_info
    print(f"🐍 Python Version: {version.major}.{version.minor}.{version.micro}")
    
    if version.major == 3 and version.minor == 7:
        print("✅ Python 3.7 detected - compatible")
        return True
    else:
        print("⚠️  This script is designed for Python 3.7")
        return True  # Continue anyway

def check_pip():
    """Check if pip is available."""
    try:
        import pip
        print("✅ pip is available")
        return True
    except ImportError:
        print("❌ pip is not available")
        return False

def install_pip():
    """Install pip for Python 3.7."""
    print("\n🔧 Installing pip for Python 3.7...")
    
    try:
        # Download get-pip.py
        get_pip_url = "https://bootstrap.pypa.io/get-pip.py"
        
        with tempfile.NamedTemporaryFile(mode='wb', suffix='.py', delete=False) as temp_file:
            print(f"📥 Downloading get-pip.py...")
            
            try:
                with urllib.request.urlopen(get_pip_url) as response:
                    temp_file.write(response.read())
                
                temp_file_path = temp_file.name
                
                print(f"🚀 Running pip installer...")
                
                # Run get-pip.py
                result = subprocess.run([sys.executable, temp_file_path], 
                                      capture_output=True, text=True)
                
                if result.returncode == 0:
                    print("✅ pip installed successfully!")
                    return True
                else:
                    print(f"❌ pip installation failed: {result.stderr}")
                    return False
                    
            except Exception as e:
                print(f"❌ Error downloading get-pip.py: {e}")
                return False
            finally:
                # Clean up temp file
                try:
                    os.unlink(temp_file_path)
                except:
                    pass
                    
    except Exception as e:
        print(f"❌ Error installing pip: {e}")
        return False

def install_packages():
    """Install required packages."""
    packages = [
        'opencv-python',
        'numpy',
        'flask',
        'requests',
        'psutil'
    ]
    
    print(f"\n📦 Installing required packages...")
    
    for package in packages:
        print(f"Installing {package}...")
        try:
            result = subprocess.run([sys.executable, '-m', 'pip', 'install', package], 
                                  capture_output=True, text=True)
            
            if result.returncode == 0:
                print(f"✅ {package} installed successfully")
            else:
                print(f"❌ Failed to install {package}: {result.stderr}")
                
        except Exception as e:
            print(f"❌ Error installing {package}: {e}")

def test_installations():
    """Test if packages are properly installed."""
    print(f"\n🧪 Testing package installations...")
    
    test_packages = [
        ('cv2', 'OpenCV'),
        ('numpy', 'NumPy'),
        ('flask', 'Flask'),
        ('requests', 'Requests'),
        ('psutil', 'PSUtil')
    ]
    
    success_count = 0
    
    for module_name, display_name in test_packages:
        try:
            __import__(module_name)
            print(f"✅ {display_name} - Working")
            success_count += 1
        except ImportError:
            print(f"❌ {display_name} - Not available")
    
    print(f"\n📊 Results: {success_count}/{len(test_packages)} packages working")
    
    if success_count == len(test_packages):
        print("🎉 All packages installed successfully!")
        print("You can now run: python enterprise_camera_system.py")
        return True
    else:
        print("⚠️  Some packages failed to install. Check the errors above.")
        return False

def create_batch_installer():
    """Create a Windows batch file for easy installation."""
    batch_content = f"""@echo off
echo Installing Camera System Dependencies for Python 3.7
echo ================================================

echo Checking Python version...
python --version

echo.
echo Installing pip...
python setup_python37.py

echo.
echo Installing packages manually...
python -m pip install --upgrade pip
python -m pip install opencv-python
python -m pip install numpy
python -m pip install flask
python -m pip install requests
python -m pip install psutil

echo.
echo Testing installations...
python -c "import cv2; print('OpenCV version:', cv2.__version__)"
python -c "import numpy; print('NumPy version:', numpy.__version__)"
python -c "import flask; print('Flask version:', flask.__version__)"

echo.
echo Installation complete!
echo You can now run: python enterprise_camera_system.py
pause
"""
    
    try:
        with open('install_dependencies.bat', 'w') as f:
            f.write(batch_content)
        print("📝 Created install_dependencies.bat for easy installation")
    except Exception as e:
        print(f"❌ Could not create batch file: {e}")

def main():
    """Main setup function."""
    print("🎥 Camera System Setup for Python 3.7")
    print("=" * 50)
    
    # Check Python version
    if not check_python_version():
        return
    
    # Check if pip is available
    pip_available = check_pip()
    
    if not pip_available:
        print("\n🔧 pip is not available. Attempting to install...")
        if install_pip():
            print("✅ pip installation completed")
        else:
            print("❌ pip installation failed")
            print("\n📝 Manual Installation Instructions:")
            print("1. Download get-pip.py from: https://bootstrap.pypa.io/get-pip.py")
            print("2. Run: python get-pip.py")
            print("3. Then run this script again")
            return
    
    # Install required packages
    install_packages()
    
    # Test installations
    if test_installations():
        print("\n🎉 Setup completed successfully!")
        print("🚀 You can now run the full camera system:")
        print("   python enterprise_camera_system.py")
    else:
        print("\n⚠️  Setup completed with some issues.")
        print("🔧 Try running the batch installer:")
        print("   install_dependencies.bat")
    
    # Create batch installer for convenience
    create_batch_installer()

if __name__ == "__main__":
    main()
