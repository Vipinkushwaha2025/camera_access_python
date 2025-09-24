#!/usr/bin/env python3
"""
Simple test script to verify OpenCV installation and camera access.
"""

try:
    import cv2
    print(f"✓ OpenCV imported successfully - Version: {cv2.__version__}")
    
    # Test camera access
    print("Testing camera access...")
    cap = cv2.VideoCapture(0)
    
    if cap.isOpened():
        print("✓ Camera 0 is accessible")
        
        # Try to read a frame
        ret, frame = cap.read()
        if ret:
            print("✓ Successfully read frame from camera")
            height, width = frame.shape[:2]
            print(f"  Frame size: {width}x{height}")
        else:
            print("✗ Could not read frame from camera")
    else:
        print("✗ Camera 0 is not accessible")
    
    cap.release()
    
except ImportError as e:
    print(f"✗ Failed to import OpenCV: {e}")
    print("Please install OpenCV with: pip install opencv-python")
    
except Exception as e:
    print(f"✗ Error during camera test: {e}")

print("\nTest completed.")
