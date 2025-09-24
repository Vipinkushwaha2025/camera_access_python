#!/usr/bin/env python3
"""
Business Intelligence and Reporting Module
Advanced analytics, reporting, and business insights for camera system data.

Features:
- Customer traffic analysis
- Peak hours identification
- Dwell time analytics
- Heat map generation
- Conversion rate tracking
- Security incident reporting
- Performance dashboards
- Automated reports
- Trend analysis
- Predictive analytics
"""

import sqlite3
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
import json
import os
import logging
from typing import Dict, List, Any, Tuple, Optional
from collections import defaultdict, Counter
import threading
import time

logger = logging.getLogger(__name__)

class DatabaseManager:
    """Manage SQLite database for analytics data."""
    
    def __init__(self, db_path: str = "analytics.db"):
        self.db_path = db_path
        self.connection = None
        self._initialize_database()
    
    def _initialize_database(self):
        """Initialize database with required tables."""
        try:
            self.connection = sqlite3.connect(self.db_path, check_same_thread=False)
            self.connection.execute("PRAGMA foreign_keys = ON")
            
            # Create tables
            self._create_tables()
            logger.info(f"Database initialized: {self.db_path}")
            
        except Exception as e:
            logger.error(f"Database initialization failed: {e}")
    
    def _create_tables(self):
        """Create database tables."""
        tables = {
            'camera_events': '''
                CREATE TABLE IF NOT EXISTS camera_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    camera_id INTEGER NOT NULL,
                    event_type TEXT NOT NULL,
                    timestamp DATETIME NOT NULL,
                    data TEXT,
                    processed BOOLEAN DEFAULT FALSE
                )
            ''',
            'person_detections': '''
                CREATE TABLE IF NOT EXISTS person_detections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    camera_id INTEGER NOT NULL,
                    timestamp DATETIME NOT NULL,
                    person_count INTEGER NOT NULL,
                    confidence REAL,
                    bbox_data TEXT,
                    face_data TEXT
                )
            ''',
            'motion_events': '''
                CREATE TABLE IF NOT EXISTS motion_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    camera_id INTEGER NOT NULL,
                    timestamp DATETIME NOT NULL,
                    motion_area REAL NOT NULL,
                    duration REAL,
                    recording_path TEXT
                )
            ''',
            'business_metrics': '''
                CREATE TABLE IF NOT EXISTS business_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date DATE NOT NULL,
                    camera_id INTEGER NOT NULL,
                    metric_name TEXT NOT NULL,
                    metric_value REAL NOT NULL,
                    metadata TEXT
                )
            ''',
            'system_performance': '''
                CREATE TABLE IF NOT EXISTS system_performance (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME NOT NULL,
                    cpu_usage REAL,
                    memory_usage REAL,
                    disk_usage REAL,
                    camera_fps TEXT,
                    error_count INTEGER DEFAULT 0
                )
            '''
        }
        
        for table_name, create_sql in tables.items():
            self.connection.execute(create_sql)
        
        # Create indexes
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_camera_events_timestamp ON camera_events(timestamp)",
            "CREATE INDEX IF NOT EXISTS idx_person_detections_timestamp ON person_detections(timestamp)",
            "CREATE INDEX IF NOT EXISTS idx_motion_events_timestamp ON motion_events(timestamp)",
            "CREATE INDEX IF NOT EXISTS idx_business_metrics_date ON business_metrics(date)",
            "CREATE INDEX IF NOT EXISTS idx_system_performance_timestamp ON system_performance(timestamp)"
        ]
        
        for index_sql in indexes:
            self.connection.execute(index_sql)
        
        self.connection.commit()
    
    def insert_camera_event(self, camera_id: int, event_type: str, data: Dict[str, Any] = None):
        """Insert camera event into database."""
        try:
            self.connection.execute(
                "INSERT INTO camera_events (camera_id, event_type, timestamp, data) VALUES (?, ?, ?, ?)",
                (camera_id, event_type, datetime.now(), json.dumps(data) if data else None)
            )
            self.connection.commit()
        except Exception as e:
            logger.error(f"Error inserting camera event: {e}")
    
    def insert_person_detection(self, camera_id: int, person_count: int, confidence: float = None, 
                               bbox_data: List = None, face_data: List = None):
        """Insert person detection data."""
        try:
            self.connection.execute(
                "INSERT INTO person_detections (camera_id, timestamp, person_count, confidence, bbox_data, face_data) VALUES (?, ?, ?, ?, ?, ?)",
                (camera_id, datetime.now(), person_count, confidence, 
                 json.dumps(bbox_data) if bbox_data else None,
                 json.dumps(face_data) if face_data else None)
            )
            self.connection.commit()
        except Exception as e:
            logger.error(f"Error inserting person detection: {e}")
    
    def insert_motion_event(self, camera_id: int, motion_area: float, duration: float = None, recording_path: str = None):
        """Insert motion event data."""
        try:
            self.connection.execute(
                "INSERT INTO motion_events (camera_id, timestamp, motion_area, duration, recording_path) VALUES (?, ?, ?, ?, ?)",
                (camera_id, datetime.now(), motion_area, duration, recording_path)
            )
            self.connection.commit()
        except Exception as e:
            logger.error(f"Error inserting motion event: {e}")
    
    def get_data(self, query: str, params: Tuple = None) -> pd.DataFrame:
        """Execute query and return DataFrame."""
        try:
            return pd.read_sql_query(query, self.connection, params=params)
        except Exception as e:
            logger.error(f"Error executing query: {e}")
            return pd.DataFrame()

class TrafficAnalyzer:
    """Analyze customer traffic patterns."""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
    
    def analyze_hourly_traffic(self, days: int = 7) -> Dict[str, Any]:
        """Analyze hourly traffic patterns."""
        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)
            
            query = """
                SELECT 
                    strftime('%H', timestamp) as hour,
                    COUNT(*) as detection_count,
                    AVG(person_count) as avg_person_count,
                    MAX(person_count) as max_person_count
                FROM person_detections 
                WHERE timestamp >= ? AND timestamp <= ?
                GROUP BY hour
                ORDER BY hour
            """
            
            df = self.db.get_data(query, (start_date, end_date))
            
            if df.empty:
                return {'error': 'No data available'}
            
            # Convert hour to integer for better processing
            df['hour'] = df['hour'].astype(int)
            
            # Find peak hours
            peak_hours = df.nlargest(3, 'avg_person_count')['hour'].tolist()
            
            # Calculate traffic distribution
            total_detections = df['detection_count'].sum()
            df['traffic_percentage'] = (df['detection_count'] / total_detections * 100).round(2)
            
            return {
                'hourly_data': df.to_dict('records'),
                'peak_hours': peak_hours,
                'total_detections': int(total_detections),
                'busiest_hour': int(df.loc[df['avg_person_count'].idxmax(), 'hour']),
                'quietest_hour': int(df.loc[df['avg_person_count'].idxmin(), 'hour'])
            }
            
        except Exception as e:
            logger.error(f"Error in hourly traffic analysis: {e}")
            return {'error': str(e)}
    
    def analyze_daily_patterns(self, weeks: int = 4) -> Dict[str, Any]:
        """Analyze daily traffic patterns."""
        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(weeks=weeks)
            
            query = """
                SELECT 
                    strftime('%w', timestamp) as day_of_week,
                    DATE(timestamp) as date,
                    COUNT(*) as detection_count,
                    AVG(person_count) as avg_person_count
                FROM person_detections 
                WHERE timestamp >= ? AND timestamp <= ?
                GROUP BY date
                ORDER BY date
            """
            
            df = self.db.get_data(query, (start_date, end_date))
            
            if df.empty:
                return {'error': 'No data available'}
            
            # Map day of week numbers to names
            day_names = {0: 'Sunday', 1: 'Monday', 2: 'Tuesday', 3: 'Wednesday', 
                        4: 'Thursday', 5: 'Friday', 6: 'Saturday'}
            df['day_name'] = df['day_of_week'].astype(int).map(day_names)
            
            # Aggregate by day of week
            daily_summary = df.groupby('day_name').agg({
                'detection_count': ['mean', 'std'],
                'avg_person_count': ['mean', 'std']
            }).round(2)
            
            daily_summary.columns = ['avg_detections', 'std_detections', 'avg_people', 'std_people']
            daily_summary = daily_summary.reset_index()
            
            # Find busiest and quietest days
            busiest_day = daily_summary.loc[daily_summary['avg_people'].idxmax(), 'day_name']
            quietest_day = daily_summary.loc[daily_summary['avg_people'].idxmin(), 'day_name']
            
            return {
                'daily_summary': daily_summary.to_dict('records'),
                'busiest_day': busiest_day,
                'quietest_day': quietest_day,
                'total_days_analyzed': len(df)
            }
            
        except Exception as e:
            logger.error(f"Error in daily pattern analysis: {e}")
            return {'error': str(e)}
    
    def calculate_dwell_time(self, camera_id: int = None, hours: int = 24) -> Dict[str, Any]:
        """Calculate average dwell time based on detection patterns."""
        try:
            end_time = datetime.now()
            start_time = end_time - timedelta(hours=hours)
            
            # Query for motion events which indicate presence
            query = """
                SELECT 
                    camera_id,
                    timestamp,
                    motion_area,
                    duration
                FROM motion_events 
                WHERE timestamp >= ? AND timestamp <= ?
            """
            params = [start_time, end_time]
            
            if camera_id is not None:
                query += " AND camera_id = ?"
                params.append(camera_id)
            
            query += " ORDER BY camera_id, timestamp"
            
            df = self.db.get_data(query, tuple(params))
            
            if df.empty:
                return {'error': 'No motion data available'}
            
            # Group consecutive motion events to estimate dwell time
            dwell_times = []
            
            for cam_id in df['camera_id'].unique():
                cam_data = df[df['camera_id'] == cam_id].copy()
                cam_data['timestamp'] = pd.to_datetime(cam_data['timestamp'])
                cam_data = cam_data.sort_values('timestamp')
                
                # Find gaps between motion events
                cam_data['time_diff'] = cam_data['timestamp'].diff().dt.total_seconds()
                
                # Group events with gaps < 60 seconds as single visits
                visit_groups = []
                current_group = [cam_data.iloc[0]]
                
                for i in range(1, len(cam_data)):
                    if cam_data.iloc[i]['time_diff'] <= 60:  # 60 second threshold
                        current_group.append(cam_data.iloc[i])
                    else:
                        if len(current_group) > 1:
                            visit_duration = (current_group[-1]['timestamp'] - current_group[0]['timestamp']).total_seconds()
                            dwell_times.append(visit_duration)
                        current_group = [cam_data.iloc[i]]
                
                # Don't forget the last group
                if len(current_group) > 1:
                    visit_duration = (current_group[-1]['timestamp'] - current_group[0]['timestamp']).total_seconds()
                    dwell_times.append(visit_duration)
            
            if not dwell_times:
                return {'error': 'Insufficient data to calculate dwell time'}
            
            avg_dwell_time = np.mean(dwell_times)
            median_dwell_time = np.median(dwell_times)
            
            return {
                'average_dwell_time_seconds': round(avg_dwell_time, 2),
                'median_dwell_time_seconds': round(median_dwell_time, 2),
                'average_dwell_time_minutes': round(avg_dwell_time / 60, 2),
                'total_visits': len(dwell_times),
                'min_dwell_time': round(min(dwell_times), 2),
                'max_dwell_time': round(max(dwell_times), 2)
            }
            
        except Exception as e:
            logger.error(f"Error calculating dwell time: {e}")
            return {'error': str(e)}

class SecurityAnalyzer:
    """Analyze security-related events and incidents."""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
    
    def analyze_security_incidents(self, days: int = 30) -> Dict[str, Any]:
        """Analyze security incidents and patterns."""
        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)
            
            # Query for motion events during off-hours (example: 10 PM to 6 AM)
            query = """
                SELECT 
                    camera_id,
                    timestamp,
                    motion_area,
                    strftime('%H', timestamp) as hour
                FROM motion_events 
                WHERE timestamp >= ? AND timestamp <= ?
                AND (CAST(strftime('%H', timestamp) AS INTEGER) >= 22 OR CAST(strftime('%H', timestamp) AS INTEGER) <= 6)
                ORDER BY timestamp DESC
            """
            
            df = self.db.get_data(query, (start_date, end_date))
            
            if df.empty:
                return {'total_incidents': 0, 'incidents_by_camera': {}, 'incidents_by_hour': {}}
            
            # Analyze incidents by camera
            incidents_by_camera = df['camera_id'].value_counts().to_dict()
            
            # Analyze incidents by hour
            incidents_by_hour = df['hour'].value_counts().to_dict()
            
            # Find high-risk periods
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            df['date'] = df['timestamp'].dt.date
            
            # Group incidents by date to find patterns
            daily_incidents = df.groupby('date').size()
            high_risk_days = daily_incidents[daily_incidents > daily_incidents.mean() + daily_incidents.std()].index.tolist()
            
            return {
                'total_incidents': len(df),
                'incidents_by_camera': incidents_by_camera,
                'incidents_by_hour': incidents_by_hour,
                'high_risk_days': [str(day) for day in high_risk_days],
                'average_incidents_per_day': round(daily_incidents.mean(), 2),
                'most_active_camera': max(incidents_by_camera, key=incidents_by_camera.get) if incidents_by_camera else None
            }
            
        except Exception as e:
            logger.error(f"Error in security incident analysis: {e}")
            return {'error': str(e)}
    
    def detect_anomalies(self, camera_id: int = None, sensitivity: float = 2.0) -> Dict[str, Any]:
        """Detect anomalous activity patterns."""
        try:
            # Get recent motion data
            query = """
                SELECT 
                    camera_id,
                    timestamp,
                    motion_area,
                    strftime('%H', timestamp) as hour
                FROM motion_events 
                WHERE timestamp >= datetime('now', '-7 days')
            """
            params = []
            
            if camera_id is not None:
                query += " AND camera_id = ?"
                params.append(camera_id)
            
            df = self.db.get_data(query, tuple(params) if params else None)
            
            if df.empty:
                return {'anomalies': [], 'total_events': 0}
            
            # Calculate statistical thresholds
            mean_motion = df['motion_area'].mean()
            std_motion = df['motion_area'].std()
            threshold = mean_motion + (sensitivity * std_motion)
            
            # Find anomalous events
            anomalies = df[df['motion_area'] > threshold].copy()
            anomalies['anomaly_score'] = (anomalies['motion_area'] - mean_motion) / std_motion
            
            # Group anomalies by camera and time
            anomaly_summary = []
            for _, row in anomalies.iterrows():
                anomaly_summary.append({
                    'camera_id': int(row['camera_id']),
                    'timestamp': row['timestamp'],
                    'motion_area': float(row['motion_area']),
                    'anomaly_score': round(float(row['anomaly_score']), 2),
                    'hour': int(row['hour'])
                })
            
            return {
                'anomalies': anomaly_summary,
                'total_events': len(df),
                'anomaly_count': len(anomalies),
                'anomaly_rate': round(len(anomalies) / len(df) * 100, 2),
                'threshold_used': round(threshold, 2)
            }
            
        except Exception as e:
            logger.error(f"Error in anomaly detection: {e}")
            return {'error': str(e)}

class ReportGenerator:
    """Generate comprehensive reports and visualizations."""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
        self.traffic_analyzer = TrafficAnalyzer(db_manager)
        self.security_analyzer = SecurityAnalyzer(db_manager)
        
        # Create reports directory
        os.makedirs("reports", exist_ok=True)
    
    def generate_daily_report(self, date: datetime = None) -> Dict[str, Any]:
        """Generate comprehensive daily report."""
        if date is None:
            date = datetime.now().date()
        
        try:
            start_time = datetime.combine(date, datetime.min.time())
            end_time = datetime.combine(date, datetime.max.time())
            
            # Traffic summary
            traffic_query = """
                SELECT 
                    camera_id,
                    COUNT(*) as detection_count,
                    AVG(person_count) as avg_people,
                    MAX(person_count) as max_people
                FROM person_detections 
                WHERE DATE(timestamp) = ?
                GROUP BY camera_id
            """
            
            traffic_df = self.db.get_data(traffic_query, (date,))
            
            # Motion events summary
            motion_query = """
                SELECT 
                    camera_id,
                    COUNT(*) as motion_count,
                    AVG(motion_area) as avg_motion_area,
                    SUM(CASE WHEN duration IS NOT NULL THEN duration ELSE 0 END) as total_duration
                FROM motion_events 
                WHERE DATE(timestamp) = ?
                GROUP BY camera_id
            """
            
            motion_df = self.db.get_data(motion_query, (date,))
            
            # System performance
            performance_query = """
                SELECT 
                    AVG(cpu_usage) as avg_cpu,
                    AVG(memory_usage) as avg_memory,
                    AVG(disk_usage) as avg_disk,
                    SUM(error_count) as total_errors
                FROM system_performance 
                WHERE DATE(timestamp) = ?
            """
            
            performance_df = self.db.get_data(performance_query, (date,))
            
            report = {
                'date': str(date),
                'traffic_summary': traffic_df.to_dict('records') if not traffic_df.empty else [],
                'motion_summary': motion_df.to_dict('records') if not motion_df.empty else [],
                'system_performance': performance_df.to_dict('records')[0] if not performance_df.empty else {},
                'total_detections': int(traffic_df['detection_count'].sum()) if not traffic_df.empty else 0,
                'total_motion_events': int(motion_df['motion_count'].sum()) if not motion_df.empty else 0
            }
            
            # Save report
            report_path = f"reports/daily_report_{date.strftime('%Y%m%d')}.json"
            with open(report_path, 'w') as f:
                json.dump(report, f, indent=2, default=str)
            
            logger.info(f"Daily report generated: {report_path}")
            return report
            
        except Exception as e:
            logger.error(f"Error generating daily report: {e}")
            return {'error': str(e)}
    
    def generate_weekly_summary(self, weeks_back: int = 1) -> Dict[str, Any]:
        """Generate weekly summary report."""
        try:
            end_date = datetime.now().date()
            start_date = end_date - timedelta(weeks=weeks_back)
            
            # Get traffic analysis
            traffic_analysis = self.traffic_analyzer.analyze_hourly_traffic(days=7 * weeks_back)
            daily_patterns = self.traffic_analyzer.analyze_daily_patterns(weeks=weeks_back)
            
            # Get security analysis
            security_analysis = self.security_analyzer.analyze_security_incidents(days=7 * weeks_back)
            
            # Calculate week-over-week changes
            current_week_query = """
                SELECT COUNT(*) as current_detections
                FROM person_detections 
                WHERE timestamp >= datetime('now', '-7 days')
            """
            
            previous_week_query = """
                SELECT COUNT(*) as previous_detections
                FROM person_detections 
                WHERE timestamp >= datetime('now', '-14 days') 
                AND timestamp < datetime('now', '-7 days')
            """
            
            current_week_df = self.db.get_data(current_week_query)
            previous_week_df = self.db.get_data(previous_week_query)
            
            current_detections = current_week_df.iloc[0]['current_detections'] if not current_week_df.empty else 0
            previous_detections = previous_week_df.iloc[0]['previous_detections'] if not previous_week_df.empty else 0
            
            week_over_week_change = 0
            if previous_detections > 0:
                week_over_week_change = ((current_detections - previous_detections) / previous_detections) * 100
            
            summary = {
                'period': f"{start_date} to {end_date}",
                'traffic_analysis': traffic_analysis,
                'daily_patterns': daily_patterns,
                'security_analysis': security_analysis,
                'week_over_week_change': round(week_over_week_change, 2),
                'current_week_detections': current_detections,
                'previous_week_detections': previous_detections
            }
            
            # Save summary
            report_path = f"reports/weekly_summary_{end_date.strftime('%Y%m%d')}.json"
            with open(report_path, 'w') as f:
                json.dump(summary, f, indent=2, default=str)
            
            logger.info(f"Weekly summary generated: {report_path}")
            return summary
            
        except Exception as e:
            logger.error(f"Error generating weekly summary: {e}")
            return {'error': str(e)}

class BusinessIntelligenceEngine:
    """Main business intelligence engine."""
    
    def __init__(self, db_path: str = "analytics.db"):
        self.db_manager = DatabaseManager(db_path)
        self.traffic_analyzer = TrafficAnalyzer(self.db_manager)
        self.security_analyzer = SecurityAnalyzer(self.db_manager)
        self.report_generator = ReportGenerator(self.db_manager)
        
        # Start background data collection
        self.data_collection_active = False
        self.start_data_collection()
    
    def start_data_collection(self):
        """Start background data collection."""
        if not self.data_collection_active:
            self.data_collection_active = True
            collection_thread = threading.Thread(target=self._data_collection_worker, daemon=True)
            collection_thread.start()
            logger.info("Business intelligence data collection started")
    
    def _data_collection_worker(self):
        """Background worker for collecting system performance data."""
        while self.data_collection_active:
            try:
                # Collect system performance metrics
                import psutil
                
                cpu_usage = psutil.cpu_percent()
                memory_usage = psutil.virtual_memory().percent
                disk_usage = psutil.disk_usage('/').percent
                
                # Insert performance data
                self.db_manager.connection.execute(
                    "INSERT INTO system_performance (timestamp, cpu_usage, memory_usage, disk_usage) VALUES (?, ?, ?, ?)",
                    (datetime.now(), cpu_usage, memory_usage, disk_usage)
                )
                self.db_manager.connection.commit()
                
                # Sleep for 5 minutes
                time.sleep(300)
                
            except Exception as e:
                logger.error(f"Error in data collection worker: {e}")
                time.sleep(60)  # Wait 1 minute before retrying
    
    def process_camera_data(self, camera_id: int, detections: List[Dict], motion_data: Dict = None):
        """Process incoming camera data for analytics."""
        try:
            # Count people in detections
            person_count = len([d for d in detections if d.get('class_name') == 'person'])
            
            if person_count > 0:
                # Calculate average confidence
                person_detections = [d for d in detections if d.get('class_name') == 'person']
                avg_confidence = sum(d.get('confidence', 0) for d in person_detections) / len(person_detections)
                
                # Extract bounding box data
                bbox_data = [d.get('bbox') for d in person_detections]
                
                # Insert person detection
                self.db_manager.insert_person_detection(camera_id, person_count, avg_confidence, bbox_data)
            
            # Process motion data
            if motion_data:
                motion_area = motion_data.get('motion_area', 0)
                duration = motion_data.get('duration')
                recording_path = motion_data.get('recording_path')
                
                if motion_area > 0:
                    self.db_manager.insert_motion_event(camera_id, motion_area, duration, recording_path)
            
            # Insert general camera event
            self.db_manager.insert_camera_event(camera_id, 'detection_processed', {
                'person_count': person_count,
                'total_detections': len(detections),
                'motion_detected': motion_data is not None
            })
            
        except Exception as e:
            logger.error(f"Error processing camera data: {e}")
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        """Get real-time dashboard data."""
        try:
            # Current hour statistics
            current_hour = datetime.now().replace(minute=0, second=0, microsecond=0)
            
            current_hour_query = """
                SELECT 
                    COUNT(*) as detections,
                    AVG(person_count) as avg_people,
                    MAX(person_count) as max_people
                FROM person_detections 
                WHERE timestamp >= ?
            """
            
            current_hour_df = self.db_manager.get_data(current_hour_query, (current_hour,))
            
            # Today's statistics
            today = datetime.now().date()
            today_query = """
                SELECT 
                    COUNT(*) as total_detections,
                    SUM(person_count) as total_people_detected,
                    COUNT(DISTINCT camera_id) as active_cameras
                FROM person_detections 
                WHERE DATE(timestamp) = ?
            """
            
            today_df = self.db_manager.get_data(today_query, (today,))
            
            # Recent motion events
            recent_motion_query = """
                SELECT 
                    camera_id,
                    timestamp,
                    motion_area
                FROM motion_events 
                WHERE timestamp >= datetime('now', '-1 hour')
                ORDER BY timestamp DESC
                LIMIT 10
            """
            
            recent_motion_df = self.db_manager.get_data(recent_motion_query)
            
            # System status
            latest_performance_query = """
                SELECT 
                    cpu_usage,
                    memory_usage,
                    disk_usage,
                    timestamp
                FROM system_performance 
                ORDER BY timestamp DESC 
                LIMIT 1
            """
            
            performance_df = self.db_manager.get_data(latest_performance_query)
            
            dashboard_data = {
                'current_hour': current_hour_df.to_dict('records')[0] if not current_hour_df.empty else {},
                'today_summary': today_df.to_dict('records')[0] if not today_df.empty else {},
                'recent_motion': recent_motion_df.to_dict('records'),
                'system_performance': performance_df.to_dict('records')[0] if not performance_df.empty else {},
                'last_updated': datetime.now().isoformat()
            }
            
            return dashboard_data
            
        except Exception as e:
            logger.error(f"Error getting dashboard data: {e}")
            return {'error': str(e)}

def test_business_intelligence():
    """Test business intelligence functionality."""
    print("Testing Business Intelligence System...")
    
    # Initialize BI engine
    bi_engine = BusinessIntelligenceEngine()
    
    # Simulate some data
    import random
    
    for i in range(100):
        camera_id = random.randint(0, 2)
        person_count = random.randint(0, 5)
        
        # Simulate detections
        detections = []
        for j in range(person_count):
            detections.append({
                'class_name': 'person',
                'confidence': random.uniform(0.7, 0.95),
                'bbox': [random.randint(0, 640), random.randint(0, 480), 
                        random.randint(50, 200), random.randint(50, 200)]
            })
        
        # Simulate motion data
        motion_data = None
        if random.random() > 0.5:
            motion_data = {
                'motion_area': random.uniform(500, 5000),
                'duration': random.uniform(1, 30)
            }
        
        bi_engine.process_camera_data(camera_id, detections, motion_data)
    
    print("Sample data inserted")
    
    # Test analytics
    traffic_analysis = bi_engine.traffic_analyzer.analyze_hourly_traffic(days=1)
    print(f"Traffic Analysis: {json.dumps(traffic_analysis, indent=2)}")
    
    security_analysis = bi_engine.security_analyzer.analyze_security_incidents(days=1)
    print(f"Security Analysis: {json.dumps(security_analysis, indent=2)}")
    
    # Generate reports
    daily_report = bi_engine.report_generator.generate_daily_report()
    print(f"Daily Report: {json.dumps(daily_report, indent=2)}")
    
    # Get dashboard data
    dashboard = bi_engine.get_dashboard_data()
    print(f"Dashboard Data: {json.dumps(dashboard, indent=2)}")

if __name__ == "__main__":
    test_business_intelligence()
