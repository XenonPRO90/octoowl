"""
Management API Server for OctoOwl Bot
Provides REST API for bot management and monitoring
"""

import asyncio
import logging
import os
import sys
from datetime import datetime
from typing import Dict, Any

from aiohttp import web
import aiohttp_cors

from bot.management.health_check import HealthChecker

logger = logging.getLogger(__name__)


class ManagementAPI:
    """Management API server for bot control"""

    def __init__(
        self,
        bot_token: str,
        db_url: str = None,
        redis_url: str = None,
        port: int = 8080,
        api_key: str = None
    ):
        self.bot_token = bot_token
        self.db_url = db_url
        self.redis_url = redis_url
        self.port = port
        self.api_key = api_key
        self.app = web.Application()
        self.health_checker = HealthChecker(bot_token)
        self.start_time = datetime.now()

        # Setup routes
        self._setup_routes()
        self._setup_cors()

    def _check_auth(self, request: web.Request) -> bool:
        """Check API key authentication"""
        if not self.api_key:
            return True  # No auth required

        auth_header = request.headers.get("Authorization", "")
        return auth_header == f"Bearer {self.api_key}"

    def _setup_cors(self):
        """Setup CORS"""
        cors = aiohttp_cors.setup(
            self.app,
            defaults={
                "*": aiohttp_cors.ResourceOptions(
                    allow_credentials=True,
                    expose_headers="*",
                    allow_headers="*",
                )
            },
        )

        # Apply CORS to all routes
        for route in list(self.app.router.routes()):
            cors.add(route)

    def _setup_routes(self):
        """Setup API routes"""
        self.app.router.add_get("/", self.handle_root)
        self.app.router.add_get("/health", self.handle_health)
        self.app.router.add_get("/status", self.handle_status)
        self.app.router.add_get("/metrics", self.handle_metrics)
        self.app.router.add_post("/restart", self.handle_restart)
        self.app.router.add_post("/update", self.handle_update)

    async def handle_root(self, request: web.Request) -> web.Response:
        """Root endpoint"""
        return web.json_response({
            "service": "OctoOwl Bot Management API",
            "version": "1.0.0",
            "status": "running",
            "endpoints": [
                "GET /health - Health check",
                "GET /status - Bot status",
                "GET /metrics - Prometheus metrics",
                "POST /restart - Restart bot (requires auth)",
                "POST /update - Update bot (requires auth)"
            ]
        })

    async def handle_health(self, request: web.Request) -> web.Response:
        """Health check endpoint"""
        try:
            health_data = await self.health_checker.run_all_checks(
                self.db_url,
                self.redis_url
            )

            status_code = 200 if health_data["overall_status"] == "healthy" else 503

            return web.json_response(health_data, status=status_code)

        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return web.json_response(
                {"status": "error", "message": str(e)},
                status=500
            )

    async def handle_status(self, request: web.Request) -> web.Response:
        """Get bot status"""
        try:
            uptime = datetime.now() - self.start_time

            status = {
                "status": "running",
                "uptime_seconds": int(uptime.total_seconds()),
                "uptime_human": str(uptime),
                "start_time": self.start_time.isoformat(),
                "timestamp": datetime.now().isoformat()
            }

            return web.json_response(status)

        except Exception as e:
            logger.error(f"Status check failed: {e}")
            return web.json_response(
                {"status": "error", "message": str(e)},
                status=500
            )

    async def handle_metrics(self, request: web.Request) -> web.Response:
        """Prometheus metrics endpoint"""
        try:
            health_data = await self.health_checker.run_all_checks(
                self.db_url,
                self.redis_url
            )

            # Format as Prometheus metrics
            metrics = []

            # Uptime
            uptime = datetime.now() - self.start_time
            metrics.append(f"octoowl_uptime_seconds {int(uptime.total_seconds())}")

            # Health status (1 = healthy, 0 = unhealthy)
            health_value = 1 if health_data["overall_status"] == "healthy" else 0
            metrics.append(f"octoowl_health_status {health_value}")

            # System metrics
            if "system" in health_data:
                sys_data = health_data["system"]
                if "cpu_percent" in sys_data:
                    metrics.append(f"octoowl_cpu_percent {sys_data['cpu_percent']}")
                if "memory_percent" in sys_data:
                    metrics.append(f"octoowl_memory_percent {sys_data['memory_percent']}")
                if "disk_percent" in sys_data:
                    metrics.append(f"octoowl_disk_percent {sys_data['disk_percent']}")

            # Component status
            for component in ["bot", "database", "redis"]:
                if component in health_data:
                    status = health_data[component]["status"]
                    value = 1 if status == "healthy" else 0
                    metrics.append(f"octoowl_{component}_status {value}")

            metrics_text = "\n".join(metrics) + "\n"

            return web.Response(
                text=metrics_text,
                content_type="text/plain"
            )

        except Exception as e:
            logger.error(f"Metrics generation failed: {e}")
            return web.Response(
                text=f"# Error: {str(e)}\n",
                content_type="text/plain",
                status=500
            )

    async def handle_restart(self, request: web.Request) -> web.Response:
        """Restart bot endpoint (requires auth)"""
        if not self._check_auth(request):
            return web.json_response(
                {"error": "Unauthorized"},
                status=401
            )

        try:
            # Get restart method from request
            data = await request.json()
            method = data.get("method", "docker")

            logger.info(f"Restart requested via API (method: {method})")

            # Import restart function
            from bot.management.auto_updater import AutoUpdater
            updater = AutoUpdater()

            # Restart in background
            asyncio.create_task(self._do_restart(updater, method))

            return web.json_response({
                "status": "restarting",
                "message": f"Bot restart initiated (method: {method})"
            })

        except Exception as e:
            logger.error(f"Restart failed: {e}")
            return web.json_response(
                {"status": "error", "message": str(e)},
                status=500
            )

    async def _do_restart(self, updater, method: str):
        """Actually perform the restart"""
        await asyncio.sleep(2)  # Give time to send response
        updater.restart_service(method)

    async def handle_update(self, request: web.Request) -> web.Response:
        """Update bot endpoint (requires auth)"""
        if not self._check_auth(request):
            return web.json_response(
                {"error": "Unauthorized"},
                status=401
            )

        try:
            logger.info("Update requested via API")

            # Import updater
            from bot.management.auto_updater import AutoUpdater
            updater = AutoUpdater()

            # Check for updates
            update_info = updater.check_for_updates()

            if update_info.get("error"):
                return web.json_response(
                    {"status": "error", "message": update_info["error"]},
                    status=500
                )

            if not update_info["has_updates"]:
                return web.json_response({
                    "status": "up_to_date",
                    "message": "No updates available",
                    "current_commit": update_info["current_commit"]
                })

            # Apply update
            if updater.apply_update():
                # Get restart method from request
                data = await request.json()
                method = data.get("method", "docker")

                # Restart in background
                asyncio.create_task(self._do_restart(updater, method))

                return web.json_response({
                    "status": "updated",
                    "message": "Update applied successfully. Restarting...",
                    "previous_commit": update_info["current_commit"],
                    "new_commit": update_info["remote_commit"],
                    "changes": update_info["changes"]
                })
            else:
                return web.json_response(
                    {"status": "error", "message": "Failed to apply update"},
                    status=500
                )

        except Exception as e:
            logger.error(f"Update failed: {e}")
            return web.json_response(
                {"status": "error", "message": str(e)},
                status=500
            )

    async def start(self):
        """Start the API server"""
        runner = web.AppRunner(self.app)
        await runner.setup()
        site = web.TCPSite(runner, "0.0.0.0", self.port)
        await site.start()
        logger.info(f"Management API server started on port {self.port}")

    def run(self):
        """Run the API server"""
        logger.info(f"Starting Management API server on port {self.port}")
        web.run_app(self.app, host="0.0.0.0", port=self.port)


async def main():
    """Main API server runner"""
    from dotenv import load_dotenv
    load_dotenv()

    # Configuration
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    db_url = os.getenv("DATABASE_URL")
    redis_url = os.getenv("REDIS_URL")
    port = int(os.getenv("API_PORT", "8080"))
    api_key = os.getenv("API_KEY")

    if not bot_token:
        print("Error: TELEGRAM_BOT_TOKEN not set")
        sys.exit(1)

    # Logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('logs/api_server.log')
        ]
    )

    # Create and run API server
    api = ManagementAPI(
        bot_token=bot_token,
        db_url=db_url,
        redis_url=redis_url,
        port=port,
        api_key=api_key
    )

    api.run()


if __name__ == "__main__":
    asyncio.run(main())
