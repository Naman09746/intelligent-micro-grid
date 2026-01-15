"""
Fault detection and anomaly detection for microgrid systems
Uses Isolation Forest for anomaly detection and classification for fault identification
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
import logging
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import classification_report

logger = logging.getLogger(__name__)


class FaultDetector:
    """
    Anomaly detection and fault classification for microgrid systems.
    Detects: battery_fault, solar_failure, sensor_anomaly, load_spike
    """
    
    def __init__(self, contamination: float = 0.01):
        self.contamination = contamination
        self.anomaly_detector = IsolationForest(
            contamination=contamination,
            n_estimators=100,
            random_state=42
        )
        self.fault_classifier = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=42
        )
        self.scaler = StandardScaler()
        self.label_encoder = LabelEncoder()
        self.is_trained = False
        self.feature_columns = [
            'load_kw', 'solar_kw', 'wind_kw', 
            'battery_soc_percent', 'energy_price'
        ]
    
    def extract_features(self, df: pd.DataFrame) -> np.ndarray:
        """Extract features for fault detection"""
        features = []
        
        for col in self.feature_columns:
            if col in df.columns:
                features.append(df[col].values)
        
        if len(features) == 0:
            return np.array([])
        
        X = np.column_stack(features)
        
        # Add rate-of-change features
        if len(df) > 1:
            deltas = np.diff(X, axis=0, prepend=X[0:1])
            X = np.hstack([X, deltas])
        
        return X
    
    def train(self, df: pd.DataFrame, fault_col: str = 'fault') -> Dict:
        """Train both anomaly detector and fault classifier"""
        X = self.extract_features(df)
        
        if len(X) == 0:
            return {"error": "No features extracted"}
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Train anomaly detector on normal data
        normal_mask = df[fault_col] == 'none'
        if normal_mask.sum() > 0:
            X_normal = X_scaled[normal_mask]
            self.anomaly_detector.fit(X_normal)
        
        # Train fault classifier
        y = df[fault_col].values
        self.label_encoder.fit(y)
        y_encoded = self.label_encoder.transform(y)
        
        self.fault_classifier.fit(X_scaled, y_encoded)
        self.is_trained = True
        
        # Evaluate on training data
        predictions = self.fault_classifier.predict(X_scaled)
        report = classification_report(
            y_encoded, predictions, 
            target_names=self.label_encoder.classes_,
            output_dict=True
        )
        
        logger.info("Fault detector trained successfully")
        
        return {
            "status": "trained",
            "accuracy": report['accuracy'],
            "classes": list(self.label_encoder.classes_)
        }
    
    def detect_anomalies(self, df: pd.DataFrame) -> np.ndarray:
        """
        Detect anomalies in data.
        Returns: array of -1 (anomaly) or 1 (normal)
        """
        X = self.extract_features(df)
        
        if len(X) == 0:
            return np.array([])
        
        X_scaled = self.scaler.transform(X)
        return self.anomaly_detector.predict(X_scaled)
    
    def classify_faults(self, df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        """
        Classify fault types.
        Returns: (predicted_classes, probabilities)
        """
        if not self.is_trained:
            return np.array(['none'] * len(df)), np.ones(len(df))
        
        X = self.extract_features(df)
        
        if len(X) == 0:
            return np.array(['none'] * len(df)), np.ones(len(df))
        
        X_scaled = self.scaler.transform(X)
        
        predictions = self.fault_classifier.predict(X_scaled)
        probabilities = self.fault_classifier.predict_proba(X_scaled).max(axis=1)
        
        classes = self.label_encoder.inverse_transform(predictions)
        
        return classes, probabilities
    
    def get_anomaly_score(self, df: pd.DataFrame) -> np.ndarray:
        """Get anomaly scores (lower = more anomalous)"""
        X = self.extract_features(df)
        
        if len(X) == 0:
            return np.array([])
        
        X_scaled = self.scaler.transform(X)
        return self.anomaly_detector.score_samples(X_scaled)
    
    def generate_alerts(
        self, 
        df: pd.DataFrame, 
        microgrid_id: str
    ) -> List[Dict]:
        """
        Generate alert objects for detected faults/anomalies.
        """
        alerts = []
        
        # Detect anomalies
        anomaly_flags = self.detect_anomalies(df)
        
        # Classify faults
        fault_classes, probabilities = self.classify_faults(df)
        
        for i, (anomaly, fault_class, prob) in enumerate(
            zip(anomaly_flags, fault_classes, probabilities)
        ):
            if anomaly == -1 or fault_class != 'none':
                severity = 'high' if prob > 0.8 else 'medium' if prob > 0.5 else 'low'
                
                if fault_class == 'battery_fault':
                    message = "Battery system anomaly detected - possible malfunction"
                    severity = 'critical'
                elif fault_class == 'solar_failure':
                    message = "Solar generation failure - panels may be offline"
                    severity = 'high'
                elif fault_class == 'sensor_anomaly':
                    message = "Sensor reading anomaly - data quality issue"
                    severity = 'medium'
                elif fault_class == 'load_spike':
                    message = "Unusual load spike detected - demand surge"
                    severity = 'high'
                else:
                    message = "Anomalous system behavior detected"
                    severity = 'medium'
                
                alerts.append({
                    'timestamp': df.iloc[i]['timestamp'] if 'timestamp' in df.columns else None,
                    'microgrid_id': microgrid_id,
                    'alert_type': 'fault' if fault_class != 'none' else 'anomaly',
                    'severity': severity,
                    'message': message,
                    'source': fault_class,
                    'confidence': float(prob)
                })
        
        return alerts


class RealTimeMonitor:
    """
    Real-time monitoring system that uses the fault detector
    to continuously monitor microgrid health.
    """
    
    def __init__(self, fault_detector: FaultDetector):
        self.detector = fault_detector
        self.alert_history: List[Dict] = []
        self.health_scores: Dict[str, float] = {}
    
    def update(
        self, 
        microgrid_id: str, 
        current_data: pd.DataFrame
    ) -> Dict:
        """
        Process new data and return health status.
        """
        # Get anomaly scores
        scores = self.detector.get_anomaly_score(current_data)
        
        # Calculate health score (0-100)
        if len(scores) > 0:
            # Normalize scores to 0-100 range
            min_score = scores.min()
            health = max(0, min(100, 50 + min_score * 50))
        else:
            health = 100
        
        self.health_scores[microgrid_id] = health
        
        # Generate alerts
        alerts = self.detector.generate_alerts(current_data, microgrid_id)
        self.alert_history.extend(alerts)
        
        # Keep only recent alerts
        if len(self.alert_history) > 1000:
            self.alert_history = self.alert_history[-500:]
        
        return {
            'microgrid_id': microgrid_id,
            'health_score': health,
            'status': 'healthy' if health > 80 else 'warning' if health > 50 else 'critical',
            'new_alerts': len(alerts),
            'alerts': alerts
        }
    
    def get_summary(self) -> Dict:
        """Get overall system health summary"""
        avg_health = np.mean(list(self.health_scores.values())) if self.health_scores else 100
        
        critical_count = sum(
            1 for a in self.alert_history[-100:] 
            if a.get('severity') == 'critical'
        )
        
        return {
            'overall_health': avg_health,
            'status': 'healthy' if avg_health > 80 else 'warning' if avg_health > 50 else 'critical',
            'microgrid_health': self.health_scores.copy(),
            'recent_critical_alerts': critical_count,
            'total_recent_alerts': len(self.alert_history[-100:])
        }
