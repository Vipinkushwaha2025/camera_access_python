#!/usr/bin/env python3
"""
Simple Camera Test
Test camera availability and basic functionality.
"""

import cv2
import sys

def test_camera_access():
    """Test camera access."""
    print("🎥 Testing Camera Access")
    print("=" * 30)
    
    cameras_found = 0
    
    # Test cameras 0-4
    for camera_id in range(5):
        print(f"Testing Camera {camera_id}...", end=" ")
        
        try:
            cap = cv2.VideoCapture(camera_id)
            
            if cap.isOpened():
                # Try to read a frame
                ret, frame = cap.read()
                if ret:
                    height, width = frame.shape[:2]
                    print(f"✅ Available - Resolution: {width}x{height}")
                    cameras_found += 1
                else:
                    print("❌ Cannot read frame")
                
                cap.release()
            else:
                print("❌ Cannot open")
                
        except Exception as e:
            print(f"❌ Error: {e}")
    
    print(f"\n📊 Total cameras found: {cameras_found}")
    
    if cameras_found == 0:
        print("\n⚠️  No cameras detected. This could mean:")
        print("   - No cameras are connected")
        print("   - Camera drivers are not installed")
        print("   - Cameras are being used by another application")
        print("   - Permission issues")
        return False
    
    return True

def test_camera_display():
    """Test camera display with the first available camera."""
    print("\n🖥️  Testing Camera Display")
    print("=" * 30)
    
    # Find first available camera
    cap = None
    camera_id = -1
    
    for i in range(5):
        test_cap = cv2.VideoCapture(i)
        if test_cap.isOpened():
            ret, frame = test_cap.read()
            if ret:
                cap = test_cap
                camera_id = i
                break
            else:
                test_cap.release()
        else:
            test_cap.release()
    
    if cap is None:
        print("❌ No cameras available for display test")
        return False
    
    print(f"✅ Using Camera {camera_id}")
    print("📺 Opening camera window...")
    print("Press 'q' to quit, 's' to save snapshot")
    
    try:
        frame_count = 0
        while True:
            ret, frame = cap.read()
            if not ret:
                print("❌ Failed to read frame")
                break
            
            frame_count += 1
            
            # Add frame counter
            cv2.putText(frame, f"Frame: {frame_count}", (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            
            # Display frame
            cv2.imshow(f'Camera {camera_id} Test', frame)
            
            # Handle key presses
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                print("🛑 Quit requested")
                break
            elif key == ord('s'):
                filename = f"test_snapshot_camera_{camera_id}.jpg"
                cv2.imwrite(filename, frame)
                print(f"📸 Snapshot saved: {filename}")
        
        print(f"📊 Total frames displayed: {frame_count}")
        
    except KeyboardInterrupt:
        print("\n🛑 Interrupted by user")
    except Exception as e:
        print(f"❌ Error during display: {e}")
    finally:
        cap.release()
        cv2.destroyAllWindows()
        print("✅ Camera test completed")
    
    return True

def main():
    """Main test function."""
    print("🎥 Simple Camera Test")
    print("=" * 50)
    
    # Test camera access
    if not test_camera_access():
        print("\n❌ No cameras available. Exiting.")
        return
    
    # Ask user if they want to test display
    print("\n🎯 Do you want to test camera display? (y/n): ", end="")
    try:
        choice = input().strip().lower()
        if choice in ['y', 'yes']:
            test_camera_display()
        else:
            print("✅ Camera access test completed")
    except KeyboardInterrupt:
        print("\n🛑 Test interrupted")
    except Exception as e:
        print(f"❌ Input error: {e}")

if __name__ == "__main__":
    main()
