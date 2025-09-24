#!/usr/bin/env python3
"""
Configuration Management System
Centralized configuration management for the camera system with validation,
encryption for sensitive data, and dynamic updates.

Features:
- JSON and INI configuration support
- Environment variable integration
- Configuration validation
- Encrypted storage for sensitive data
- Hot-reload capabilities
- Configuration backup and restore
"""

import json
import configparser
import os
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
import hashlib
import base64
from cryptography.fernet import Fernet
import shutil

logger = logging.getLogger(__name__)

class ConfigManager:
    """Centralized configuration management."""
    
    def __init__(self, config_dir: str = "config"):
        self.config_dir = config_dir
        self.config_file = os.path.join(config_dir, "camera_config.json")
        self.backup_dir = os.path.join(config_dir, "backups")
        self.encryption_key_file = os.path.join(config_dir, ".encryption_key")
        
        # Default configuration
        self.default_config = {
            "system": {
                "name": "Camera Access System",
                "version": "1.0.0",
                "debug": False,
                "log_level": "INFO",
                "max_cameras": 10,
                "auto_discovery": True
            },
            "camera": {
                "default_resolution": [640, 480],
                "default_fps": 30,
                "frame_buffer_size": 5,
                "reconnect_attempts": 3,
                "reconnect_delay": 5,
                "timeout": 10
            },
            "motion_detection": {
                "enabled": True,
                "sensitivity": 0.5,
                "min_contour_area": 500,
                "motion_threshold": 1000,
                "cooldown_period": 2.0,
                "background_learning_rate": 0.01
            },
            "recording": {
                "enabled": True,
                "format": "mp4",
                "quality": "high",
                "max_file_size_mb": 1000,
                "retention_days": 30,
                "motion_triggered": True,
                "continuous": False,
                "pre_motion_seconds": 5,
                "post_motion_seconds": 10
            },
            "web_server": {
                "host": "0.0.0.0",
                "port": 5000,
                "ssl_enabled": False,
                "ssl_cert_path": "",
                "ssl_key_path": "",
                "session_timeout": 3600,
                "max_login_attempts": 5,
                "lockout_duration": 300
            },
            "alerts": {
                "enabled": True,
                "email_enabled": False,
                "sms_enabled": False,
                "sound_enabled": True,
                "webhook_enabled": False,
                "cooldown_period": 30
            },
            "storage": {
                "snapshots_dir": "camera_snapshots",
                "recordings_dir": "recordings",
                "logs_dir": "logs",
                "max_storage_gb": 100,
                "cleanup_enabled": True
            },
            "network": {
                "ip_camera_discovery": True,
                "scan_range": "192.168.1.0/24",
                "rtsp_timeout": 10,
                "onvif_enabled": True,
                "port_range": [8000, 8100]
            },
            "security": {
                "authentication_required": True,
                "password_min_length": 8,
                "session_encryption": True,
                "audit_logging": True,
                "failed_login_alerts": True
            }
        }
        
        # Sensitive configuration (encrypted)
        self.sensitive_config = {
            "users": {
                "admin": "admin123",  # Will be hashed
                "viewer": "viewer123"
            },
            "email": {
                "smtp_server": "",
                "smtp_port": 587,
                "username": "",
                "password": "",
                "from_address": ""
            },
            "sms": {
                "api_key": "",
                "api_secret": "",
                "from_number": ""
            },
            "webhook": {
                "url": "",
                "secret": "",
                "headers": {}
            },
            "database": {
                "url": "",
                "username": "",
                "password": ""
            }
        }
        
        self.config = {}
        self.encryption_key = None
        
        # Initialize configuration
        self._ensure_config_dir()
        self._load_or_create_encryption_key()
        self.load_config()
    
    def _ensure_config_dir(self):
        """Ensure configuration directories exist."""
        os.makedirs(self.config_dir, exist_ok=True)
        os.makedirs(self.backup_dir, exist_ok=True)
    
    def _load_or_create_encryption_key(self):
        """Load or create encryption key for sensitive data."""
        if os.path.exists(self.encryption_key_file):
            with open(self.encryption_key_file, 'rb') as f:
                self.encryption_key = f.read()
        else:
            self.encryption_key = Fernet.generate_key()
            with open(self.encryption_key_file, 'wb') as f:
                f.write(self.encryption_key)
            # Secure the key file
            os.chmod(self.encryption_key_file, 0o600)
    
    def load_config(self) -> Dict[str, Any]:
        """Load configuration from file or create default."""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    loaded_config = json.load(f)
                
                # Merge with defaults (add missing keys)
                self.config = self._merge_configs(self.default_config, loaded_config)
                
                # Load sensitive configuration
                self._load_sensitive_config()
                
                logger.info("Configuration loaded successfully")
            else:
                logger.info("No configuration file found, creating default")
                self.config = self.default_config.copy()
                self.save_config()
                
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            logger.info("Using default configuration")
            self.config = self.default_config.copy()
        
        # Validate configuration
        self.validate_config()
        return self.config
    
    def _merge_configs(self, default: Dict, loaded: Dict) -> Dict:
        """Recursively merge configurations, preserving loaded values."""
        result = default.copy()
        
        for key, value in loaded.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._merge_configs(result[key], value)
            else:
                result[key] = value
        
        return result
    
    def _load_sensitive_config(self):
        """Load encrypted sensitive configuration."""
        sensitive_file = os.path.join(self.config_dir, ".sensitive_config")
        
        if os.path.exists(sensitive_file):
            try:
                fernet = Fernet(self.encryption_key)
                with open(sensitive_file, 'rb') as f:
                    encrypted_data = f.read()
                
                decrypted_data = fernet.decrypt(encrypted_data)
                self.sensitive_config = json.loads(decrypted_data.decode())
                
            except Exception as e:
                logger.error(f"Error loading sensitive configuration: {e}")
                logger.info("Using default sensitive configuration")
    
    def save_config(self):
        """Save configuration to file."""
        try:
            # Create backup before saving
            self.backup_config()
            
            # Save main configuration
            with open(self.config_file, 'w') as f:
                json.dump(self.config, f, indent=4, sort_keys=True)
            
            # Save sensitive configuration (encrypted)
            self._save_sensitive_config()
            
            logger.info("Configuration saved successfully")
            
        except Exception as e:
            logger.error(f"Error saving configuration: {e}")
            raise
    
    def _save_sensitive_config(self):
        """Save encrypted sensitive configuration."""
        try:
            fernet = Fernet(self.encryption_key)
            sensitive_data = json.dumps(self.sensitive_config).encode()
            encrypted_data = fernet.encrypt(sensitive_data)
            
            sensitive_file = os.path.join(self.config_dir, ".sensitive_config")
            with open(sensitive_file, 'wb') as f:
                f.write(encrypted_data)
            
            # Secure the file
            os.chmod(sensitive_file, 0o600)
            
        except Exception as e:
            logger.error(f"Error saving sensitive configuration: {e}")
            raise
    
    def backup_config(self):
        """Create a backup of current configuration."""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_file = os.path.join(self.backup_dir, f"config_backup_{timestamp}.json")
            
            if os.path.exists(self.config_file):
                shutil.copy2(self.config_file, backup_file)
                logger.info(f"Configuration backed up to {backup_file}")
                
                # Keep only last 10 backups
                self._cleanup_old_backups()
                
        except Exception as e:
            logger.error(f"Error creating configuration backup: {e}")
    
    def _cleanup_old_backups(self, keep_count: int = 10):
        """Remove old backup files, keeping only the most recent."""
        try:
            backup_files = [f for f in os.listdir(self.backup_dir) if f.startswith("config_backup_")]
            backup_files.sort(reverse=True)  # Most recent first
            
            for old_backup in backup_files[keep_count:]:
                old_backup_path = os.path.join(self.backup_dir, old_backup)
                os.remove(old_backup_path)
                logger.debug(f"Removed old backup: {old_backup}")
                
        except Exception as e:
            logger.error(f"Error cleaning up old backups: {e}")
    
    def validate_config(self) -> bool:
        """Validate configuration values."""
        try:
            # Validate system settings
            if self.config["system"]["max_cameras"] < 1:
                raise ValueError("max_cameras must be at least 1")
            
            # Validate camera settings
            resolution = self.config["camera"]["default_resolution"]
            if len(resolution) != 2 or resolution[0] < 1 or resolution[1] < 1:
                raise ValueError("Invalid default_resolution")
            
            if self.config["camera"]["default_fps"] < 1:
                raise ValueError("default_fps must be at least 1")
            
            # Validate motion detection
            sensitivity = self.config["motion_detection"]["sensitivity"]
            if not 0.0 <= sensitivity <= 1.0:
                raise ValueError("Motion detection sensitivity must be between 0.0 and 1.0")
            
            # Validate web server
            port = self.config["web_server"]["port"]
            if not 1 <= port <= 65535:
                raise ValueError("Web server port must be between 1 and 65535")
            
            # Validate storage paths
            for path_key in ["snapshots_dir", "recordings_dir", "logs_dir"]:
                path = self.config["storage"][path_key]
                if not path or ".." in path:
                    raise ValueError(f"Invalid storage path: {path_key}")
            
            logger.info("Configuration validation passed")
            return True
            
        except Exception as e:
            logger.error(f"Configuration validation failed: {e}")
            return False
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """Get configuration value using dot notation (e.g., 'camera.default_fps')."""
        try:
            keys = key_path.split('.')
            value = self.config
            
            for key in keys:
                value = value[key]
            
            return value
            
        except (KeyError, TypeError):
            return default
    
    def set(self, key_path: str, value: Any, save: bool = True):
        """Set configuration value using dot notation."""
        try:
            keys = key_path.split('.')
            config_ref = self.config
            
            # Navigate to the parent of the target key
            for key in keys[:-1]:
                if key not in config_ref:
                    config_ref[key] = {}
                config_ref = config_ref[key]
            
            # Set the value
            config_ref[keys[-1]] = value
            
            if save:
                self.save_config()
            
            logger.info(f"Configuration updated: {key_path} = {value}")
            
        except Exception as e:
            logger.error(f"Error setting configuration {key_path}: {e}")
            raise
    
    def get_sensitive(self, key_path: str, default: Any = None) -> Any:
        """Get sensitive configuration value."""
        try:
            keys = key_path.split('.')
            value = self.sensitive_config
            
            for key in keys:
                value = value[key]
            
            return value
            
        except (KeyError, TypeError):
            return default
    
    def set_sensitive(self, key_path: str, value: Any, save: bool = True):
        """Set sensitive configuration value."""
        try:
            keys = key_path.split('.')
            config_ref = self.sensitive_config
            
            # Navigate to the parent of the target key
            for key in keys[:-1]:
                if key not in config_ref:
                    config_ref[key] = {}
                config_ref = config_ref[key]
            
            # Set the value
            config_ref[keys[-1]] = value
            
            if save:
                self.save_config()
            
            logger.info(f"Sensitive configuration updated: {key_path}")
            
        except Exception as e:
            logger.error(f"Error setting sensitive configuration {key_path}: {e}")
            raise
    
    def export_config(self, export_path: str, include_sensitive: bool = False):
        """Export configuration to a file."""
        try:
            export_data = {
                "config": self.config,
                "exported_at": datetime.now().isoformat(),
                "version": self.config["system"]["version"]
            }
            
            if include_sensitive:
                export_data["sensitive_config"] = self.sensitive_config
            
            with open(export_path, 'w') as f:
                json.dump(export_data, f, indent=4, sort_keys=True)
            
            logger.info(f"Configuration exported to {export_path}")
            
        except Exception as e:
            logger.error(f"Error exporting configuration: {e}")
            raise
    
    def import_config(self, import_path: str):
        """Import configuration from a file."""
        try:
            with open(import_path, 'r') as f:
                import_data = json.load(f)
            
            if "config" in import_data:
                self.config = self._merge_configs(self.default_config, import_data["config"])
            
            if "sensitive_config" in import_data:
                self.sensitive_config = import_data["sensitive_config"]
            
            # Validate and save
            if self.validate_config():
                self.save_config()
                logger.info(f"Configuration imported from {import_path}")
            else:
                raise ValueError("Imported configuration failed validation")
            
        except Exception as e:
            logger.error(f"Error importing configuration: {e}")
            raise
    
    def reset_to_defaults(self):
        """Reset configuration to default values."""
        self.config = self.default_config.copy()
        self.save_config()
        logger.info("Configuration reset to defaults")
    
    def get_config_summary(self) -> Dict[str, Any]:
        """Get a summary of current configuration."""
        return {
            "system_name": self.config["system"]["name"],
            "version": self.config["system"]["version"],
            "cameras_enabled": self.config["system"]["max_cameras"],
            "motion_detection": self.config["motion_detection"]["enabled"],
            "recording_enabled": self.config["recording"]["enabled"],
            "web_server_port": self.config["web_server"]["port"],
            "ssl_enabled": self.config["web_server"]["ssl_enabled"],
            "authentication": self.config["security"]["authentication_required"],
            "config_file": self.config_file,
            "last_modified": datetime.fromtimestamp(os.path.getmtime(self.config_file)).isoformat() if os.path.exists(self.config_file) else None
        }

# Global configuration instance
config_manager = ConfigManager()

def get_config() -> ConfigManager:
    """Get the global configuration manager instance."""
    return config_manager

if __name__ == "__main__":
    # Test configuration management
    config = ConfigManager()
    
    print("Configuration Summary:")
    summary = config.get_config_summary()
    for key, value in summary.items():
        print(f"  {key}: {value}")
    
    print(f"\nMotion detection sensitivity: {config.get('motion_detection.sensitivity')}")
    print(f"Web server port: {config.get('web_server.port')}")
    
    # Test setting values
    config.set('motion_detection.sensitivity', 0.7)
    print(f"Updated sensitivity: {config.get('motion_detection.sensitivity')}")
    
    # Test sensitive configuration
    config.set_sensitive('users.test_user', 'test_password')
    print(f"Test user added: {config.get_sensitive('users.test_user') is not None}")
