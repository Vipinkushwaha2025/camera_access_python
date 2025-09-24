#!/usr/bin/env python3
"""
Deployment and Monitoring System
Comprehensive deployment, monitoring, and maintenance system for the camera infrastructure.

Features:
- Automated deployment scripts
- System health monitoring
- Performance metrics collection
- Automated backups
- Log analysis and alerting
- Remote management capabilities
- Update management
"""

import subprocess
import psutil
import time
import logging
import json
import os
import shutil
import smtplib
from datetime import datetime, timedelta
from email.mime.text import MimeText
from email.mime.multipart import MimeMultipart
from typing import Dict, List, Any
import threading
import requests

logger = logging.getLogger(__name__)

class SystemMonitor:
    """System monitoring and health checks."""
    
    def __init__(self):
        self.monitoring_active = False
        self.metrics_history = []
        self.alert_thresholds = {
            'cpu_percent': 80,
            'memory_percent': 85,
            'disk_percent': 90,
            'temperature': 70,  # Celsius
            'camera_failures': 3
        }
        self.alert_cooldown = 300  # 5 minutes
        self.last_alerts = {}
        
    def get_system_metrics(self) -> Dict[str, Any]:
        """Collect comprehensive system metrics."""
        try:
            # CPU metrics
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_count = psutil.cpu_count()
            cpu_freq = psutil.cpu_freq()
            
            # Memory metrics
            memory = psutil.virtual_memory()
            swap = psutil.swap_memory()
            
            # Disk metrics
            disk_usage = psutil.disk_usage('/')
            disk_io = psutil.disk_io_counters()
            
            # Network metrics
            network_io = psutil.net_io_counters()
            
            # Process metrics
            camera_processes = []
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
                try:
                    if 'camera' in proc.info['name'].lower() or 'python' in proc.info['name'].lower():
                        camera_processes.append(proc.info)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            # Temperature (if available)
            temperature = None
            try:
                temps = psutil.sensors_temperatures()
                if temps:
                    # Get CPU temperature
                    for name, entries in temps.items():
                        if 'cpu' in name.lower() or 'core' in name.lower():
                            temperature = entries[0].current
                            break
            except:
                pass
            
            metrics = {
                'timestamp': datetime.now().isoformat(),
                'cpu': {
                    'percent': cpu_percent,
                    'count': cpu_count,
                    'frequency': cpu_freq.current if cpu_freq else None
                },
                'memory': {
                    'total': memory.total,
                    'available': memory.available,
                    'percent': memory.percent,
                    'used': memory.used
                },
                'swap': {
                    'total': swap.total,
                    'used': swap.used,
                    'percent': swap.percent
                },
                'disk': {
                    'total': disk_usage.total,
                    'used': disk_usage.used,
                    'free': disk_usage.free,
                    'percent': (disk_usage.used / disk_usage.total) * 100,
                    'read_bytes': disk_io.read_bytes if disk_io else 0,
                    'write_bytes': disk_io.write_bytes if disk_io else 0
                },
                'network': {
                    'bytes_sent': network_io.bytes_sent,
                    'bytes_recv': network_io.bytes_recv,
                    'packets_sent': network_io.packets_sent,
                    'packets_recv': network_io.packets_recv
                },
                'temperature': temperature,
                'processes': camera_processes,
                'uptime': time.time() - psutil.boot_time()
            }
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error collecting system metrics: {e}")
            return {}
    
    def check_camera_health(self) -> Dict[str, Any]:
        """Check health of camera services."""
        health_status = {
            'camera_system': False,
            'web_server': False,
            'mobile_app': False,
            'motion_detection': False,
            'recording': False
        }
        
        try:
            # Check if camera system process is running
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    cmdline = ' '.join(proc.info['cmdline']) if proc.info['cmdline'] else ''
                    
                    if 'camera_system.py' in cmdline:
                        health_status['camera_system'] = True
                    elif 'camera_web_server.py' in cmdline or 'secure_web_server.py' in cmdline:
                        health_status['web_server'] = True
                    elif 'mobile_app.py' in cmdline:
                        health_status['mobile_app'] = True
                        
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            # Check web server connectivity
            try:
                response = requests.get('http://localhost:5000/api/status', timeout=5)
                if response.status_code == 200:
                    health_status['web_server'] = True
            except:
                pass
            
            # Check mobile app connectivity
            try:
                response = requests.get('http://localhost:5001/api/mobile/cameras', timeout=5)
                if response.status_code == 200:
                    health_status['mobile_app'] = True
            except:
                pass
            
        except Exception as e:
            logger.error(f"Error checking camera health: {e}")
        
        return health_status
    
    def check_alerts(self, metrics: Dict[str, Any]):
        """Check metrics against thresholds and send alerts."""
        current_time = time.time()
        alerts = []
        
        # CPU alert
        if metrics.get('cpu', {}).get('percent', 0) > self.alert_thresholds['cpu_percent']:
            if self._should_send_alert('cpu', current_time):
                alerts.append(f"High CPU usage: {metrics['cpu']['percent']:.1f}%")
        
        # Memory alert
        if metrics.get('memory', {}).get('percent', 0) > self.alert_thresholds['memory_percent']:
            if self._should_send_alert('memory', current_time):
                alerts.append(f"High memory usage: {metrics['memory']['percent']:.1f}%")
        
        # Disk alert
        if metrics.get('disk', {}).get('percent', 0) > self.alert_thresholds['disk_percent']:
            if self._should_send_alert('disk', current_time):
                alerts.append(f"High disk usage: {metrics['disk']['percent']:.1f}%")
        
        # Temperature alert
        if metrics.get('temperature') and metrics['temperature'] > self.alert_thresholds['temperature']:
            if self._should_send_alert('temperature', current_time):
                alerts.append(f"High temperature: {metrics['temperature']:.1f}°C")
        
        # Send alerts if any
        if alerts:
            self.send_alerts(alerts)
    
    def _should_send_alert(self, alert_type: str, current_time: float) -> bool:
        """Check if enough time has passed since last alert."""
        if alert_type not in self.last_alerts:
            self.last_alerts[alert_type] = current_time
            return True
        
        if current_time - self.last_alerts[alert_type] > self.alert_cooldown:
            self.last_alerts[alert_type] = current_time
            return True
        
        return False
    
    def send_alerts(self, alerts: List[str]):
        """Send alert notifications."""
        alert_message = f"Camera System Alert - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        alert_message += "\n".join(f"• {alert}" for alert in alerts)
        
        logger.warning(f"SYSTEM ALERT: {alert_message}")
        
        # Here you would integrate with email, SMS, or other notification services
        # Example: send_email_alert(alert_message)
        # Example: send_sms_alert(alert_message)
    
    def start_monitoring(self, interval: int = 60):
        """Start continuous system monitoring."""
        self.monitoring_active = True
        
        def monitor_loop():
            while self.monitoring_active:
                try:
                    # Collect metrics
                    metrics = self.get_system_metrics()
                    camera_health = self.check_camera_health()
                    
                    # Combine metrics
                    full_metrics = {**metrics, 'camera_health': camera_health}
                    
                    # Store metrics
                    self.metrics_history.append(full_metrics)
                    
                    # Limit history size
                    if len(self.metrics_history) > 1440:  # 24 hours at 1-minute intervals
                        self.metrics_history.pop(0)
                    
                    # Check for alerts
                    self.check_alerts(metrics)
                    
                    # Log summary
                    logger.info(f"System Status - CPU: {metrics.get('cpu', {}).get('percent', 0):.1f}%, "
                              f"Memory: {metrics.get('memory', {}).get('percent', 0):.1f}%, "
                              f"Cameras: {sum(camera_health.values())}/{len(camera_health)}")
                    
                except Exception as e:
                    logger.error(f"Error in monitoring loop: {e}")
                
                time.sleep(interval)
        
        monitor_thread = threading.Thread(target=monitor_loop, daemon=True)
        monitor_thread.start()
        logger.info("System monitoring started")
    
    def stop_monitoring(self):
        """Stop system monitoring."""
        self.monitoring_active = False
        logger.info("System monitoring stopped")
    
    def get_monitoring_report(self) -> Dict[str, Any]:
        """Generate comprehensive monitoring report."""
        if not self.metrics_history:
            return {"error": "No monitoring data available"}
        
        recent_metrics = self.metrics_history[-60:]  # Last hour
        
        # Calculate averages
        avg_cpu = sum(m.get('cpu', {}).get('percent', 0) for m in recent_metrics) / len(recent_metrics)
        avg_memory = sum(m.get('memory', {}).get('percent', 0) for m in recent_metrics) / len(recent_metrics)
        avg_disk = sum(m.get('disk', {}).get('percent', 0) for m in recent_metrics) / len(recent_metrics)
        
        # Camera uptime
        camera_uptime = sum(
            sum(m.get('camera_health', {}).values()) 
            for m in recent_metrics
        ) / (len(recent_metrics) * 5)  # 5 services
        
        return {
            'report_time': datetime.now().isoformat(),
            'monitoring_period': f"{len(recent_metrics)} minutes",
            'averages': {
                'cpu_percent': avg_cpu,
                'memory_percent': avg_memory,
                'disk_percent': avg_disk
            },
            'camera_uptime_percent': camera_uptime * 100,
            'latest_metrics': self.metrics_history[-1] if self.metrics_history else None,
            'alert_history': len([
                m for m in recent_metrics 
                if m.get('cpu', {}).get('percent', 0) > self.alert_thresholds['cpu_percent']
            ])
        }

class DeploymentManager:
    """Automated deployment and update management."""
    
    def __init__(self):
        self.deployment_dir = "/opt/camera_system"
        self.backup_dir = "/opt/camera_system/backups"
        self.service_name = "camera_system"
        
    def deploy_system(self, source_dir: str = "."):
        """Deploy the camera system to production."""
        try:
            logger.info("Starting system deployment...")
            
            # Create deployment directory
            os.makedirs(self.deployment_dir, exist_ok=True)
            os.makedirs(self.backup_dir, exist_ok=True)
            
            # Backup existing installation
            if os.path.exists(os.path.join(self.deployment_dir, "camera_system.py")):
                self.backup_current_installation()
            
            # Copy files
            files_to_deploy = [
                "camera_system.py",
                "camera_web_server.py",
                "secure_web_server.py",
                "mobile_app.py",
                "motion_detection.py",
                "ip_camera_support.py",
                "config_manager.py",
                "requirements.txt",
                "setup_guide.md",
                "README.md"
            ]
            
            for file in files_to_deploy:
                if os.path.exists(os.path.join(source_dir, file)):
                    shutil.copy2(
                        os.path.join(source_dir, file),
                        os.path.join(self.deployment_dir, file)
                    )
                    logger.info(f"Deployed: {file}")
            
            # Copy directories
            dirs_to_deploy = ["templates", "static", "config"]
            for dir_name in dirs_to_deploy:
                src_dir = os.path.join(source_dir, dir_name)
                dst_dir = os.path.join(self.deployment_dir, dir_name)
                if os.path.exists(src_dir):
                    if os.path.exists(dst_dir):
                        shutil.rmtree(dst_dir)
                    shutil.copytree(src_dir, dst_dir)
                    logger.info(f"Deployed directory: {dir_name}")
            
            # Install dependencies
            self.install_dependencies()
            
            # Create systemd service
            self.create_systemd_service()
            
            logger.info("Deployment completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Deployment failed: {e}")
            return False
    
    def backup_current_installation(self):
        """Backup current installation."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = os.path.join(self.backup_dir, f"backup_{timestamp}")
        
        shutil.copytree(self.deployment_dir, backup_path, ignore=shutil.ignore_patterns('backups'))
        logger.info(f"Current installation backed up to: {backup_path}")
    
    def install_dependencies(self):
        """Install Python dependencies."""
        requirements_file = os.path.join(self.deployment_dir, "requirements.txt")
        if os.path.exists(requirements_file):
            subprocess.run([
                "pip", "install", "-r", requirements_file
            ], check=True)
            logger.info("Dependencies installed")
    
    def create_systemd_service(self):
        """Create systemd service for automatic startup."""
        service_content = f"""[Unit]
Description=Camera Access System
After=network.target

[Service]
Type=simple
User=camera
WorkingDirectory={self.deployment_dir}
ExecStart=/usr/bin/python3 {self.deployment_dir}/camera_system.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
"""
        
        service_file = f"/etc/systemd/system/{self.service_name}.service"
        try:
            with open(service_file, 'w') as f:
                f.write(service_content)
            
            # Reload systemd and enable service
            subprocess.run(["systemctl", "daemon-reload"], check=True)
            subprocess.run(["systemctl", "enable", self.service_name], check=True)
            
            logger.info(f"Systemd service created: {self.service_name}")
            
        except Exception as e:
            logger.error(f"Failed to create systemd service: {e}")
    
    def start_services(self):
        """Start camera system services."""
        try:
            subprocess.run(["systemctl", "start", self.service_name], check=True)
            logger.info("Camera system service started")
        except Exception as e:
            logger.error(f"Failed to start service: {e}")
    
    def stop_services(self):
        """Stop camera system services."""
        try:
            subprocess.run(["systemctl", "stop", self.service_name], check=True)
            logger.info("Camera system service stopped")
        except Exception as e:
            logger.error(f"Failed to stop service: {e}")
    
    def restart_services(self):
        """Restart camera system services."""
        try:
            subprocess.run(["systemctl", "restart", self.service_name], check=True)
            logger.info("Camera system service restarted")
        except Exception as e:
            logger.error(f"Failed to restart service: {e}")

def main():
    """Main deployment and monitoring interface."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Camera System Deployment and Monitoring")
    parser.add_argument("--deploy", action="store_true", help="Deploy the system")
    parser.add_argument("--monitor", action="store_true", help="Start monitoring")
    parser.add_argument("--report", action="store_true", help="Generate monitoring report")
    parser.add_argument("--start", action="store_true", help="Start services")
    parser.add_argument("--stop", action="store_true", help="Stop services")
    parser.add_argument("--restart", action="store_true", help="Restart services")
    
    args = parser.parse_args()
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('deployment.log'),
            logging.StreamHandler()
        ]
    )
    
    if args.deploy:
        deployer = DeploymentManager()
        if deployer.deploy_system():
            print("✅ Deployment successful")
        else:
            print("❌ Deployment failed")
    
    elif args.monitor:
        monitor = SystemMonitor()
        monitor.start_monitoring()
        print("🔍 Monitoring started. Press Ctrl+C to stop.")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            monitor.stop_monitoring()
            print("\n🛑 Monitoring stopped")
    
    elif args.report:
        monitor = SystemMonitor()
        monitor.start_monitoring()
        time.sleep(5)  # Collect some data
        report = monitor.get_monitoring_report()
        print("📊 Monitoring Report:")
        print(json.dumps(report, indent=2))
        monitor.stop_monitoring()
    
    elif args.start:
        deployer = DeploymentManager()
        deployer.start_services()
    
    elif args.stop:
        deployer = DeploymentManager()
        deployer.stop_services()
    
    elif args.restart:
        deployer = DeploymentManager()
        deployer.restart_services()
    
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
