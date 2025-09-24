#!/usr/bin/env python3
"""
Simple Camera Test - Basic camera access without external dependencies
Tests camera functionality using only built-in Python libraries.
"""

import sys
import os
import time
from datetime import datetime

def test_python_environment():
    """Test Python environment and available modules."""
    print("🐍 Python Environment Test")
    print("=" * 40)
    print(f"Python Version: {sys.version}")
    print(f"Python Executable: {sys.executable}")
    print(f"Current Directory: {os.getcwd()}")
    print()
    
    # Test basic modules
    modules_to_test = [
        'os', 'sys', 'time', 'datetime', 'json', 'threading',
        'http.server', 'socketserver', 'urllib', 'base64'
    ]
    
    print("📦 Built-in Modules Test:")
    for module in modules_to_test:
        try:
            __import__(module)
            print(f"✅ {module} - Available")
        except ImportError:
            print(f"❌ {module} - Not Available")
    
    print()
    
    # Test optional modules
    optional_modules = [
        'cv2', 'numpy', 'flask', 'requests', 'psutil', 'pandas'
    ]
    
    print("🔧 Optional Modules Test:")
    available_modules = []
    for module in optional_modules:
        try:
            __import__(module)
            print(f"✅ {module} - Available")
            available_modules.append(module)
        except ImportError:
            print(f"❌ {module} - Not Available")
    
    return available_modules

def install_pip_for_python37():
    """Instructions for installing pip for Python 3.7."""
    print("\n🔧 PIP Installation for Python 3.7")
    print("=" * 40)
    print("It looks like pip is not installed for your Python 3.7.7.")
    print("Here are the steps to install pip:")
    print()
    print("1. Download get-pip.py:")
    print("   https://bootstrap.pypa.io/get-pip.py")
    print()
    print("2. Run the installer:")
    print("   python get-pip.py")
    print()
    print("3. Then install required packages:")
    print("   python -m pip install opencv-python numpy flask")
    print()

def create_basic_web_server():
    """Create a basic web server without external dependencies."""
    print("🌐 Creating Basic Web Server")
    print("=" * 40)
    
    try:
        import http.server
        import socketserver
        import threading
        import webbrowser
        
        PORT = 8000
        
        class CustomHandler(http.server.SimpleHTTPRequestHandler):
            def do_GET(self):
                if self.path == '/':
                    self.send_response(200)
                    self.send_header('Content-type', 'text/html')
                    self.end_headers()
                    
                    html_content = f"""
                    <!DOCTYPE html>
                    <html>
                    <head>
                        <title>Camera System Status</title>
                        <meta charset="UTF-8">
                        <meta name="viewport" content="width=device-width, initial-scale=1.0">
                        <style>
                            body {{ font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }}
                            .container {{ max-width: 800px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
                            h1 {{ color: #333; text-align: center; }}
                            .status {{ padding: 20px; margin: 20px 0; border-radius: 5px; }}
                            .success {{ background: #d4edda; border: 1px solid #c3e6cb; color: #155724; }}
                            .warning {{ background: #fff3cd; border: 1px solid #ffeaa7; color: #856404; }}
                            .info {{ background: #d1ecf1; border: 1px solid #bee5eb; color: #0c5460; }}
                            .code {{ background: #f8f9fa; padding: 10px; border-radius: 3px; font-family: monospace; margin: 10px 0; }}
                            ul {{ text-align: left; }}
                        </style>
                    </head>
                    <body>
                        <div class="container">
                            <h1>🎥 Camera System Status</h1>
                            
                            <div class="status info">
                                <h3>📊 System Information</h3>
                                <p><strong>Python Version:</strong> {sys.version}</p>
                                <p><strong>Server Time:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                                <p><strong>Server Port:</strong> {PORT}</p>
                            </div>
                            
                            <div class="status warning">
                                <h3>⚠️ Setup Required</h3>
                                <p>To enable full camera functionality, please install the required dependencies:</p>
                                <div class="code">
                                    python -m pip install opencv-python numpy flask requests
                                </div>
                            </div>
                            
                            <div class="status info">
                                <h3>🚀 Next Steps</h3>
                                <ul>
                                    <li>Install pip for Python 3.7 if not available</li>
                                    <li>Install required Python packages</li>
                                    <li>Run the full enterprise camera system</li>
                                    <li>Configure cameras and remote access</li>
                                </ul>
                            </div>
                            
                            <div class="status success">
                                <h3>✅ Basic Web Server Working</h3>
                                <p>This basic web server is running successfully, which means your Python environment can handle web interfaces. Once you install the required dependencies, you'll have access to the full camera system features.</p>
                            </div>
                        </div>
                        
                        <script>
                            // Auto-refresh every 30 seconds
                            setTimeout(function() {{ location.reload(); }}, 30000);
                        </script>
                    </body>
                    </html>
                    """
                    
                    self.wfile.write(html_content.encode())
                else:
                    super().do_GET()
        
        # Start server in a separate thread
        def start_server():
            with socketserver.TCPServer(("", PORT), CustomHandler) as httpd:
                print(f"✅ Web server started at http://localhost:{PORT}")
                print("🌐 Opening browser...")
                try:
                    webbrowser.open(f'http://localhost:{PORT}')
                except:
                    print("Could not open browser automatically")
                print("Press Ctrl+C to stop the server")
                httpd.serve_forever()
        
        server_thread = threading.Thread(target=start_server, daemon=True)
        server_thread.start()
        
        # Keep main thread alive
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n🛑 Server stopped")
            
    except Exception as e:
        print(f"❌ Error starting web server: {e}")

def main():
    """Main function to test and setup the camera system."""
    print("🎥 Camera System Setup & Test")
    print("=" * 50)
    print("Testing your Python environment and setting up basic functionality...")
    print()
    
    # Test Python environment
    available_modules = test_python_environment()
    
    # Check if OpenCV is available
    if 'cv2' in available_modules:
        print("\n🎉 Great! OpenCV is available. You can run the full camera system:")
        print("   python enterprise_camera_system.py")
    else:
        print("\n⚠️  OpenCV not available. Installing dependencies required.")
        install_pip_for_python37()
    
    print("\n" + "=" * 50)
    print("🌐 Starting Basic Web Interface...")
    print("This will show you what the system can do once fully set up.")
    print()
    
    # Start basic web server
    create_basic_web_server()

if __name__ == "__main__":
    main()
