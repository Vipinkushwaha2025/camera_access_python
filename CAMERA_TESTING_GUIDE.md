# 🎥 Network Camera Testing Guide

## Step-by-Step Instructions for Testing Your 192.168.29.x Network

### 📋 **Phase 1: Automated Network Camera Discovery**

1. **Run the Network Camera Scanner**
   ```bash
   python network_camera_scanner.py
   ```
   
   This will:
   - Test all devices in your network for camera capabilities
   - Focus on high-priority devices (Shanghai Imilab, Generic devices, etc.)
   - Try multiple RTSP URL formats and credentials
   - Generate a configuration file for any found cameras

2. **Expected Results**
   - **192.168.29.36 (Shanghai Imilab)**: Highest chance of success - this is likely an IP camera
   - **192.168.29.15 & 192.168.29.155 (Generic devices)**: May be IP cameras or IoT devices
   - **Windows computers**: May have USB webcams accessible via network sharing
   - **192.168.29.5 (Xiaomi mobile)**: Unlikely to work via RTSP but will be tested

### 📋 **Phase 2: Manual Testing for Priority Devices**

#### **🎯 Priority Device: Shanghai Imilab (192.168.29.36)**

1. **Test Basic Connectivity**
   ```bash
   ping 192.168.29.36
   ```

2. **Check Web Interface**
   - Open browser: `http://192.168.29.36`
   - Try common ports: `http://192.168.29.36:8080`, `http://192.168.29.36:80`

3. **Test RTSP Manually** (if automated scan fails)
   - Try these URLs in VLC Media Player:
     ```
     rtsp://admin:admin@192.168.29.36:554/live/ch1
     rtsp://admin:password@192.168.29.36:554/live/ch1
     rtsp://admin:123456@192.168.29.36:554/live/ch1
     rtsp://admin:@192.168.29.36:554/live/ch1
     ```

#### **🔍 Generic Devices Testing**

**For 192.168.29.15 and 192.168.29.155:**

1. **Web Interface Check**
   ```bash
   curl -I http://192.168.29.15
   curl -I http://192.168.29.155
   ```

2. **Port Scanning**
   ```bash
   # If you have nmap installed
   nmap -p 554,8554,80,8080 192.168.29.15
   nmap -p 554,8554,80,8080 192.168.29.155
   ```

#### **💻 Windows Computer Camera Testing**

**For computers (192.168.29.33, 192.168.29.46, 192.168.29.48, etc.):**

1. **Check if they're running camera sharing software**
   - Test web interfaces on common ports
   - Look for camera software like OBS, ManyCam, or IP Camera software

2. **Remote Desktop Access** (if enabled)
   - Connect via RDP to check for USB cameras
   - Look for camera applications

### 📋 **Phase 3: Enhanced Web Camera System**

1. **Run the Enhanced System**
   ```bash
   python enhanced_web_camera_system.py
   ```

2. **Access Web Interface**
   - Open: `http://localhost:5000`
   - You'll see individual toggle switches for each discovered camera

3. **Camera Control Features**
   - **Individual Toggles**: Turn each camera on/off independently
   - **Bulk Controls**: Turn all cameras on/off at once
   - **Live Status**: See which cameras are active/inactive
   - **Snapshot Capture**: Save images from active cameras only

### 🔧 **Troubleshooting Common Issues**

#### **Shanghai Imilab Camera (192.168.29.36)**

**If connection fails:**
1. **Check Camera App Settings**
   - Open the Imilab mobile app
   - Look for "RTSP" or "Stream" settings
   - Enable RTSP if available
   - Note the username/password

2. **Try Alternative Ports**
   ```
   rtsp://admin:admin@192.168.29.36:8554/live
   rtsp://admin:admin@192.168.29.36:1935/live
   ```

3. **Reset Camera** (if accessible)
   - Hold reset button for 10 seconds
   - Reconfigure via mobile app

#### **Generic Devices**

**If devices don't respond:**
1. **Check Device Type**
   - May be smart switches, sensors, or other IoT devices
   - Not all "generic" devices have cameras

2. **Try Different Protocols**
   - Some devices use HTTP streaming instead of RTSP
   - Test: `http://192.168.29.15/video.mjpg`

#### **Windows Computers**

**For USB camera access:**
1. **Install Camera Software**
   - Install IP Camera software on the computer
   - Configure it to stream USB camera over network

2. **Use Remote Desktop**
   - Connect via RDP
   - Run our camera system directly on that computer

### 📊 **Expected Results Summary**

| Device | IP | Likelihood | Expected Result |
|--------|----|-----------|--------------| 
| Shanghai Imilab | 192.168.29.36 | **High** | RTSP stream likely to work |
| Generic Device 1 | 192.168.29.15 | Medium | May be IP camera or IoT device |
| Generic Device 2 | 192.168.29.155 | Medium | May be IP camera or IoT device |
| Xiaomi Mobile | 192.168.29.5 | Low | Unlikely via RTSP |
| Windows PCs | Various | Medium | USB cameras if software installed |

### 🎯 **Success Criteria**

**Minimum Success:**
- At least 1 working camera (likely the Shanghai Imilab device)
- Camera appears in enhanced web interface
- Can toggle camera on/off
- Live video feed visible

**Optimal Success:**
- Multiple cameras discovered and working
- All cameras controllable via web interface
- Snapshot capture working
- Stable video streams

### 🚀 **Next Steps After Success**

1. **Configure Remote Access**
   - Set up port forwarding for external access
   - Configure dynamic DNS for consistent access

2. **Add Advanced Features**
   - Motion detection
   - Recording capabilities
   - Mobile app integration

3. **Security Hardening**
   - Change default camera passwords
   - Set up VPN access
   - Enable HTTPS

### 📞 **If You Need Help**

**Common Commands to Share Results:**
```bash
# Test connectivity
ping 192.168.29.36

# Check open ports (if nmap available)
nmap -p 554,8554,80,8080 192.168.29.36

# Test web interface
curl -I http://192.168.29.36
```

**Log Files to Check:**
- Camera scanner output
- Enhanced web system console output
- Any error messages during RTSP connection attempts

The Shanghai Imilab device (192.168.29.36) has the highest probability of success as it's specifically a camera/IoT device. Focus testing efforts there first!
