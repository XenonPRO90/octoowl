"""
Health Check Module for OctoOwl Bot
Monitors bot health, connectivity, and resource usage
"""

import asyncio
import logging
import os
import psutil
import sys
from datetime import datetime
from typing import Dict, Any

import aiohttp
from aiogram import Bot

logger = logging.getLogger(__name__)


class HealthChecker:
    """Monitors bot health and system resources"""

    def __init__(self, bot_token: str):
        self.bot_token = bot_token
        self.bot = Bot(token=bot_token)
        self.start_time = datetime.now()

    async def check_bot_connection(self) -> Dict[str, Any]:
        """Check if bot can connect to Telegram"""
        try:
            me = await self.bot.get_me()
            return {
                "status": "healthy",
                "bot_id": me.id,
                "username": me.username,
                "error": None
            }
        except Exception as e:
            logger.error(f"Bot connection check failed: {e}")
            return {
                "status": "unhealthy",
                "error": str(e)
            }

    async def check_database_connection(self, db_url: str = None) -> Dict[str, Any]:
        """Check database connectivity"""
        if not db_url:
            return {"status": "skipped", "message": "No database configured"}

        try:
            # For PostgreSQL
            import asyncpg
            conn = await asyncpg.connect(db_url)
            await conn.execute("SELECT 1")
            await conn.close()

            return {
                "status": "healthy",
                "type": "postgresql",
                "error": None
            }
        except Exception as e:
            logger.error(f"Database connection check failed: {e}")
            return {
                "status": "unhealthy",
                "error": str(e)
            }

    async def check_redis_connection(self, redis_url: str = None) -> Dict[str, Any]:
        """Check Redis connectivity"""
        if not redis_url:
            return {"status": "skipped", "message": "No Redis configured"}

        try:
            import redis.asyncio as aioredis
            client = aioredis.from_url(redis_url)
            await client.ping()
            await client.close()

            return {
                "status": "healthy",
                "error": None
            }
        except Exception as e:
            logger.error(f"Redis connection check failed: {e}")
            return {
                "status": "unhealthy",
                "error": str(e)
            }

    def check_system_resources(self) -> Dict[str, Any]:
        """Check system resource usage"""
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')

            return {
                "status": "healthy" if cpu_percent < 90 and memory.percent < 90 else "warning",
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_available_mb": memory.available / (1024 * 1024),
                "disk_percent": disk.percent,
                "disk_free_gb": disk.free / (1024 * 1024 * 1024)
            }
        except Exception as e:
            logger.error(f"Resource check failed: {e}")
            return {
                "status": "error",
                "error": str(e)
            }

    def get_uptime(self) -> Dict[str, Any]:
        """Get bot uptime"""
        uptime = datetime.now() - self.start_time
        return {
            "start_time": self.start_time.isoformat(),
            "uptime_seconds": int(uptime.total_seconds()),
            "uptime_human": str(uptime)
        }

    async def run_all_checks(self, db_url: str = None, redis_url: str = None) -> Dict[str, Any]:
        """Run all health checks"""
        logger.info("Running health checks...")

        checks = {
            "timestamp": datetime.now().isoformat(),
            "uptime": self.get_uptime(),
            "bot": await self.check_bot_connection(),
            "database": await self.check_database_connection(db_url),
            "redis": await self.check_redis_connection(redis_url),
            "system": self.check_system_resources()
        }

        # Determine overall status
        statuses = [
            checks["bot"]["status"],
            checks["database"]["status"],
            checks["redis"]["status"],
            checks["system"]["status"]
        ]

        if "unhealthy" in statuses:
            checks["overall_status"] = "unhealthy"
        elif "warning" in statuses:
            checks["overall_status"] = "warning"
        else:
            checks["overall_status"] = "healthy"

        logger.info(f"Health check complete. Overall status: {checks['overall_status']}")
        return checks

    async def close(self):
        """Close bot session"""
        await self.bot.session.close()


async def send_health_alert(webhook_url: str, health_data: Dict[str, Any]):
    """Send health alert to webhook (e.g., Telegram)"""
    if not webhook_url:
        return

    try:
        async with aiohttp.ClientSession() as session:
            message = f"""
🏥 Health Check Alert

Status: {health_data['overall_status'].upper()}
Time: {health_data['timestamp']}
Uptime: {health_data['uptime']['uptime_human']}

Bot: {health_data['bot']['status']}
Database: {health_data['database']['status']}
Redis: {health_data['redis']['status']}
System: {health_data['system']['status']}

CPU: {health_data['system'].get('cpu_percent', 'N/A')}%
Memory: {health_data['system'].get('memory_percent', 'N/A')}%
"""
            await session.post(webhook_url, json={"text": message})
    except Exception as e:
        logger.error(f"Failed to send health alert: {e}")


async def main():
    """Main health check runner"""
    from dotenv import load_dotenv
    load_dotenv()

    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    db_url = os.getenv("DATABASE_URL")
    redis_url = os.getenv("REDIS_URL")
    webhook_url = os.getenv("HEALTH_WEBHOOK_URL")

    if not bot_token:
        print("Error: TELEGRAM_BOT_TOKEN not set")
        sys.exit(1)

    checker = HealthChecker(bot_token)

    try:
        # Run health checks
        health_data = await checker.run_all_checks(db_url, redis_url)

        # Print results
        import json
        print(json.dumps(health_data, indent=2))

        # Send alert if unhealthy
        if health_data["overall_status"] in ["unhealthy", "warning"] and webhook_url:
            await send_health_alert(webhook_url, health_data)

        # Exit with appropriate code
        sys.exit(0 if health_data["overall_status"] == "healthy" else 1)

    finally:
        await checker.close()


if __name__ == "__main__":
    asyncio.run(main())
