"""
Production Monitoring and Metrics
System health monitoring, performance tracking, and alerting
"""

import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from collections import deque
import json
import threading


class PerformanceMonitor:
    """
    Monitor system performance metrics
    - Query latency
    - Error rates
    - Resource usage
    - Throughput
    """
    
    def __init__(self, window_size: int = 1000):
        """
        Initialize performance monitor
        
        Args:
            window_size: Number of recent operations to track
        """
        self.logger = logging.getLogger(__name__)
        self.window_size = window_size
        
        # Metrics storage (ring buffers)
        self.query_times = deque(maxlen=window_size)
        self.error_count = 0
        self.success_count = 0
        
        # Detailed metrics
        self.metrics = {
            'queries_per_minute': deque(maxlen=60),
            'slow_queries': [],
            'errors': [],
            'start_time': datetime.now()
        }
        
        self.logger.info("Performance monitor initialized")
    
    def record_query(self, duration_ms: float, success: bool, query: str = ""):
        """
        Record a query execution
        
        Args:
            duration_ms: Query duration in milliseconds
            success: Whether query succeeded
            query: Query text (optional)
        """
        self.query_times.append(duration_ms)
        
        if success:
            self.success_count += 1
        else:
            self.error_count += 1
            self.metrics['errors'].append({
                'timestamp': datetime.now().isoformat(),
                'query': query[:100],  # Truncate long queries
                'duration_ms': duration_ms
            })
        
        # Track slow queries (>100ms)
        if duration_ms > 100:
            self.metrics['slow_queries'].append({
                'timestamp': datetime.now().isoformat(),
                'query': query[:100],
                'duration_ms': duration_ms
            })
            
            # Keep only recent slow queries
            if len(self.metrics['slow_queries']) > 100:
                self.metrics['slow_queries'] = self.metrics['slow_queries'][-100:]
    
    def get_stats(self) -> Dict:
        """
        Get current performance statistics
        
        Returns:
            Dictionary of performance metrics
        """
        total_queries = self.success_count + self.error_count
        
        if len(self.query_times) > 0:
            avg_latency = sum(self.query_times) / len(self.query_times)
            min_latency = min(self.query_times)
            max_latency = max(self.query_times)
            
            # Calculate percentiles
            sorted_times = sorted(self.query_times)
            p50 = sorted_times[len(sorted_times) // 2]
            p95 = sorted_times[int(len(sorted_times) * 0.95)]
            p99 = sorted_times[int(len(sorted_times) * 0.99)]
        else:
            avg_latency = min_latency = max_latency = 0
            p50 = p95 = p99 = 0
        
        # Calculate uptime
        uptime = datetime.now() - self.metrics['start_time']
        
        # Calculate throughput
        queries_per_second = (
            total_queries / uptime.total_seconds() 
            if uptime.total_seconds() > 0 else 0
        )
        
        return {
            'total_queries': total_queries,
            'success_count': self.success_count,
            'error_count': self.error_count,
            'error_rate': (
                self.error_count / total_queries * 100 
                if total_queries > 0 else 0
            ),
            'latency': {
                'avg_ms': round(avg_latency, 2),
                'min_ms': round(min_latency, 2),
                'max_ms': round(max_latency, 2),
                'p50_ms': round(p50, 2),
                'p95_ms': round(p95, 2),
                'p99_ms': round(p99, 2)
            },
            'throughput': {
                'queries_per_second': round(queries_per_second, 2)
            },
            'slow_queries_count': len(self.metrics['slow_queries']),
            'uptime_seconds': round(uptime.total_seconds(), 2),
            'timestamp': datetime.now().isoformat()
        }
    
    def get_recent_errors(self, limit: int = 10) -> List[Dict]:
        """
        Get recent errors
        
        Args:
            limit: Maximum number of errors to return
        
        Returns:
            List of recent error dictionaries
        """
        return self.metrics['errors'][-limit:]
    
    def get_slow_queries(self, limit: int = 10) -> List[Dict]:
        """
        Get recent slow queries
        
        Args:
            limit: Maximum number of slow queries to return
        
        Returns:
            List of slow query dictionaries
        """
        return self.metrics['slow_queries'][-limit:]
    
    def reset(self):
        """Reset all metrics"""
        self.query_times.clear()
        self.error_count = 0
        self.success_count = 0
        self.metrics = {
            'queries_per_minute': deque(maxlen=60),
            'slow_queries': [],
            'errors': [],
            'start_time': datetime.now()
        }
        self.logger.info("Performance metrics reset")


class AlertManager:
    """
    Manage system alerts and notifications
    """
    
    def __init__(self, error_rate_threshold: float = 5.0):
        """
        Initialize alert manager
        
        Args:
            error_rate_threshold: Error rate % that triggers alert
        """
        self.logger = logging.getLogger(__name__)
        self.error_rate_threshold = error_rate_threshold
        self.alerts = []
        self.alert_cooldown = {}  # Prevent alert spam
        
        self.logger.info(f"Alert manager initialized with error rate threshold: {error_rate_threshold}%")
    
    def check_alerts(self, stats: Dict):
        """
        Check if any alerts should be triggered
        
        Args:
            stats: Performance statistics dictionary
        """
        alerts_triggered = []
        
        # Check error rate
        if stats['error_rate'] > self.error_rate_threshold:
            alert = self._create_alert(
                'HIGH_ERROR_RATE',
                f"Error rate {stats['error_rate']:.2f}% exceeds threshold {self.error_rate_threshold}%",
                severity='WARNING'
            )
            if alert:
                alerts_triggered.append(alert)
        
        # Check slow queries
        if stats.get('slow_queries_count', 0) > 10:
            alert = self._create_alert(
                'SLOW_QUERIES',
                f"{stats['slow_queries_count']} slow queries detected",
                severity='INFO'
            )
            if alert:
                alerts_triggered.append(alert)
        
        # Check high latency
        if stats['latency']['p95_ms'] > 200:
            alert = self._create_alert(
                'HIGH_LATENCY',
                f"P95 latency {stats['latency']['p95_ms']}ms exceeds 200ms",
                severity='WARNING'
            )
            if alert:
                alerts_triggered.append(alert)
        
        return alerts_triggered
    
    def _create_alert(self, alert_type: str, message: str, severity: str = 'INFO') -> Optional[Dict]:
        """
        Create an alert with cooldown to prevent spam
        
        Args:
            alert_type: Type of alert
            message: Alert message
            severity: Alert severity (INFO, WARNING, ERROR, CRITICAL)
        
        Returns:
            Alert dictionary or None if in cooldown
        """
        now = datetime.now()
        cooldown_minutes = 5
        
        # Check cooldown
        if alert_type in self.alert_cooldown:
            last_alert = self.alert_cooldown[alert_type]
            if now - last_alert < timedelta(minutes=cooldown_minutes):
                return None  # Still in cooldown
        
        # Create alert
        alert = {
            'type': alert_type,
            'message': message,
            'severity': severity,
            'timestamp': now.isoformat()
        }
        
        # Log alert
        log_method = getattr(self.logger, severity.lower(), self.logger.info)
        log_method(f"ALERT [{alert_type}]: {message}")
        
        # Record alert
        self.alerts.append(alert)
        self.alert_cooldown[alert_type] = now
        
        # Keep only recent alerts
        if len(self.alerts) > 100:
            self.alerts = self.alerts[-100:]
        
        return alert
    
    def get_recent_alerts(self, limit: int = 10) -> List[Dict]:
        """Get recent alerts"""
        return self.alerts[-limit:]


class HealthChecker:
    """
    Perform periodic health checks on the system
    """
    
    def __init__(self, check_interval_seconds: int = 60):
        """
        Initialize health checker
        
        Args:
            check_interval_seconds: Interval between health checks
        """
        self.logger = logging.getLogger(__name__)
        self.check_interval = check_interval_seconds
        self.health_history = deque(maxlen=100)
        self.is_running = False
        self.check_thread = None
        
        self.logger.info(f"Health checker initialized with {check_interval_seconds}s interval")
    
    def start_monitoring(self, retriever):
        """
        Start background health monitoring
        
        Args:
            retriever: QuestionRetriever instance to monitor
        """
        if self.is_running:
            self.logger.warning("Health monitoring already running")
            return
        
        self.is_running = True
        self.check_thread = threading.Thread(
            target=self._monitoring_loop,
            args=(retriever,),
            daemon=True
        )
        self.check_thread.start()
        self.logger.info("Background health monitoring started")
    
    def stop_monitoring(self):
        """Stop background health monitoring"""
        self.is_running = False
        if self.check_thread:
            self.check_thread.join(timeout=5)
        self.logger.info("Health monitoring stopped")
    
    def _monitoring_loop(self, retriever):
        """Background monitoring loop"""
        while self.is_running:
            try:
                health_status = retriever.health_check()
                self.health_history.append(health_status)
                
                if health_status['status'] != 'healthy':
                    self.logger.warning(f"Health check failed: {health_status}")
                
            except Exception as e:
                self.logger.error(f"Error in health check: {e}", exc_info=True)
            
            time.sleep(self.check_interval)
    
    def get_health_history(self, limit: int = 10) -> List[Dict]:
        """Get recent health check results"""
        return list(self.health_history)[-limit:]


class MetricsExporter:
    """
    Export metrics in various formats for monitoring tools
    """
    
    @staticmethod
    def to_prometheus(stats: Dict) -> str:
        """
        Export metrics in Prometheus format
        
        Args:
            stats: Performance statistics
        
        Returns:
            Prometheus-formatted metrics string
        """
        lines = [
            "# HELP queries_total Total number of queries",
            "# TYPE queries_total counter",
            f"queries_total {stats['total_queries']}",
            "",
            "# HELP queries_success Total successful queries",
            "# TYPE queries_success counter",
            f"queries_success {stats['success_count']}",
            "",
            "# HELP queries_errors Total failed queries",
            "# TYPE queries_errors counter",
            f"queries_errors {stats['error_count']}",
            "",
            "# HELP query_latency_ms Query latency in milliseconds",
            "# TYPE query_latency_ms summary",
            f"query_latency_ms{{quantile=\"0.5\"}} {stats['latency']['p50_ms']}",
            f"query_latency_ms{{quantile=\"0.95\"}} {stats['latency']['p95_ms']}",
            f"query_latency_ms{{quantile=\"0.99\"}} {stats['latency']['p99_ms']}",
            "",
            "# HELP throughput_qps Queries per second",
            "# TYPE throughput_qps gauge",
            f"throughput_qps {stats['throughput']['queries_per_second']}"
        ]
        
        return "\n".join(lines)
    
    @staticmethod
    def to_json(stats: Dict) -> str:
        """Export metrics as JSON"""
        return json.dumps(stats, indent=2)
    
    @staticmethod
    def to_cloudwatch(stats: Dict) -> List[Dict]:
        """
        Export metrics in AWS CloudWatch format
        
        Returns:
            List of CloudWatch metric data points
        """
        timestamp = datetime.now()
        
        return [
            {
                'MetricName': 'QueryLatencyP95',
                'Value': stats['latency']['p95_ms'],
                'Unit': 'Milliseconds',
                'Timestamp': timestamp
            },
            {
                'MetricName': 'ErrorRate',
                'Value': stats['error_rate'],
                'Unit': 'Percent',
                'Timestamp': timestamp
            },
            {
                'MetricName': 'Throughput',
                'Value': stats['throughput']['queries_per_second'],
                'Unit': 'Count/Second',
                'Timestamp': timestamp
            }
        ]


# Example usage
if __name__ == "__main__":
    import logging
    from config.logging_config import ProductionLogger
    
    # Setup logging
    ProductionLogger(log_level="INFO")
    logger = logging.getLogger(__name__)
    
    # Create monitors
    perf_monitor = PerformanceMonitor()
    alert_manager = AlertManager(error_rate_threshold=5.0)
    
    # Simulate some queries
    logger.info("Simulating queries...")
    
    for i in range(100):
        # Simulate query execution
        duration = 50 + (i % 50)  # Varying latency
        success = i % 20 != 0  # 5% error rate
        
        perf_monitor.record_query(duration, success, f"test query {i}")
    
    # Get statistics
    stats = perf_monitor.get_stats()
    
    logger.info("Performance Statistics:")
    logger.info(f"  Total Queries: {stats['total_queries']}")
    logger.info(f"  Error Rate: {stats['error_rate']:.2f}%")
    logger.info(f"  Avg Latency: {stats['latency']['avg_ms']}ms")
    logger.info(f"  P95 Latency: {stats['latency']['p95_ms']}ms")
    logger.info(f"  Throughput: {stats['throughput']['queries_per_second']} qps")
    
    # Check alerts
    alerts = alert_manager.check_alerts(stats)
    if alerts:
        logger.warning(f"Alerts triggered: {len(alerts)}")
        for alert in alerts:
            logger.warning(f"  {alert['type']}: {alert['message']}")
    
    # Export metrics
    print("\n" + "="*70)
    print("PROMETHEUS METRICS")
    print("="*70)
    print(MetricsExporter.to_prometheus(stats))
