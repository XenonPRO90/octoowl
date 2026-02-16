"""
Prometheus Metrics Exporter for OctoOwl Bot
Exposes metrics for monitoring with Prometheus
"""

import asyncio
import logging
import os
import sys
import time
from datetime import datetime

from aiohttp import web
import psutil

logger = logging.getLogger(__name__)


class PrometheusExporter:
    """Prometheus metrics exporter"""

    def __init__(self, port: int = 9090):
        self.port = port
        self.app = web.Application()
        self.start_time = time.time()

        # Metrics storage
        self.metrics = {
            "requests_total": 0,
            "errors_total": 0,
            "active_users": 0,
            "predictions_total": 0,
        }

        # Setup routes
        self._setup_routes()

    def _setup_routes(self):
        """Setup API routes"""
        self.app.router.add_get("/metrics", self.handle_metrics)
        self.app.router.add_get("/health", self.handle_health)

    def increment_metric(self, metric_name: str, value: int = 1):
        """Increment a metric"""
        if metric_name in self.metrics:
            self.metrics[metric_name] += value

    def set_metric(self, metric_name: str, value: int):
        """Set a metric value"""
        self.metrics[metric_name] = value

    def _get_system_metrics(self) -> dict:
        """Get system metrics"""
        try:
            cpu_percent = psutil.cpu_percent(interval=0.1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')

            return {
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_used_mb": memory.used / (1024 * 1024),
                "memory_available_mb": memory.available / (1024 * 1024),
                "disk_percent": disk.percent,
                "disk_used_gb": disk.used / (1024 * 1024 * 1024),
                "disk_free_gb": disk.free / (1024 * 1024 * 1024),
            }
        except Exception as e:
            logger.error(f"Failed to get system metrics: {e}")
            return {}

    def _format_prometheus_metric(self, name: str, value, metric_type: str = "gauge", help_text: str = "") -> str:
        """Format a metric in Prometheus format"""
        lines = []
        if help_text:
            lines.append(f"# HELP {name} {help_text}")
        lines.append(f"# TYPE {name} {metric_type}")
        lines.append(f"{name} {value}")
        return "\n".join(lines)

    async def handle_metrics(self, request: web.Request) -> web.Response:
        """Metrics endpoint for Prometheus"""
        try:
            metrics_lines = []

            # Uptime
            uptime_seconds = int(time.time() - self.start_time)
            metrics_lines.append(
                self._format_prometheus_metric(
                    "octoowl_uptime_seconds",
                    uptime_seconds,
                    "counter",
                    "Bot uptime in seconds"
                )
            )

            # Application metrics
            for metric_name, value in self.metrics.items():
                prometheus_name = f"octoowl_{metric_name}"
                metrics_lines.append(
                    self._format_prometheus_metric(
                        prometheus_name,
                        value,
                        "counter"
                    )
                )

            # System metrics
            system_metrics = self._get_system_metrics()
            for metric_name, value in system_metrics.items():
                prometheus_name = f"octoowl_system_{metric_name}"
                metrics_lines.append(
                    self._format_prometheus_metric(
                        prometheus_name,
                        value,
                        "gauge"
                    )
                )

            # Process metrics
            process = psutil.Process()
            metrics_lines.append(
                self._format_prometheus_metric(
                    "octoowl_process_cpu_percent",
                    process.cpu_percent(),
                    "gauge",
                    "Process CPU usage"
                )
            )
            metrics_lines.append(
                self._format_prometheus_metric(
                    "octoowl_process_memory_mb",
                    process.memory_info().rss / (1024 * 1024),
                    "gauge",
                    "Process memory usage in MB"
                )
            )
            metrics_lines.append(
                self._format_prometheus_metric(
                    "octoowl_process_threads",
                    process.num_threads(),
                    "gauge",
                    "Number of threads"
                )
            )

            # Python metrics
            metrics_lines.append(
                self._format_prometheus_metric(
                    "octoowl_python_info",
                    1,
                    "gauge",
                    f"Python version {sys.version}"
                )
            )

            # Timestamp
            metrics_lines.append(
                self._format_prometheus_metric(
                    "octoowl_scrape_timestamp",
                    int(time.time()),
                    "gauge",
                    "Last scrape timestamp"
                )
            )

            metrics_text = "\n\n".join(metrics_lines) + "\n"

            return web.Response(
                text=metrics_text,
                content_type="text/plain; version=0.0.4"
            )

        except Exception as e:
            logger.error(f"Failed to generate metrics: {e}")
            return web.Response(
                text=f"# Error generating metrics: {str(e)}\n",
                content_type="text/plain",
                status=500
            )

    async def handle_health(self, request: web.Request) -> web.Response:
        """Health check endpoint"""
        return web.json_response({
            "status": "healthy",
            "service": "prometheus_exporter",
            "timestamp": datetime.now().isoformat()
        })

    def run(self):
        """Run the exporter"""
        logger.info(f"Starting Prometheus exporter on port {self.port}")
        web.run_app(self.app, host="0.0.0.0", port=self.port)


# Global exporter instance
_exporter: PrometheusExporter = None


def get_exporter(port: int = 9090) -> PrometheusExporter:
    """Get global exporter instance"""
    global _exporter
    if _exporter is None:
        _exporter = PrometheusExporter(port=port)
    return _exporter


def increment_metric(metric_name: str, value: int = 1):
    """Increment a metric (convenience function)"""
    if _exporter:
        _exporter.increment_metric(metric_name, value)


def set_metric(metric_name: str, value: int):
    """Set a metric value (convenience function)"""
    if _exporter:
        _exporter.set_metric(metric_name, value)


async def main():
    """Main exporter runner"""
    from dotenv import load_dotenv
    load_dotenv()

    # Configuration
    port = int(os.getenv("METRICS_PORT", "9090"))

    # Logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('logs/prometheus_exporter.log')
        ]
    )

    # Create and run exporter
    exporter = get_exporter(port)
    exporter.run()


if __name__ == "__main__":
    asyncio.run(main())
