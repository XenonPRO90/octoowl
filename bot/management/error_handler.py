"""
Error Handler Module for OctoOwl Bot
Handles errors, auto-recovery, and error notifications
"""

import asyncio
import logging
import sys
import traceback
from datetime import datetime
from typing import Optional, Callable, Any
from functools import wraps

import aiohttp

logger = logging.getLogger(__name__)


class ErrorHandler:
    """Central error handler with auto-recovery"""

    def __init__(
        self,
        webhook_url: Optional[str] = None,
        admin_chat_id: Optional[int] = None,
        bot_token: Optional[str] = None
    ):
        self.webhook_url = webhook_url
        self.admin_chat_id = admin_chat_id
        self.bot_token = bot_token
        self.error_count = {}
        self.max_errors_per_function = 5

    async def send_error_notification(self, error_info: dict):
        """Send error notification via webhook or Telegram"""
        message = f"""
🚨 Error in OctoOwl Bot

Time: {error_info['timestamp']}
Function: {error_info['function']}
Error Type: {error_info['error_type']}

Error Message:
{error_info['error_message']}

Traceback:
{error_info['traceback'][:1000]}

Count: {error_info['count']} errors in this function
"""

        # Send to webhook
        if self.webhook_url:
            try:
                async with aiohttp.ClientSession() as session:
                    await session.post(
                        self.webhook_url,
                        json={"text": message},
                        timeout=aiohttp.ClientTimeout(total=10)
                    )
                logger.info("Error notification sent to webhook")
            except Exception as e:
                logger.error(f"Failed to send webhook notification: {e}")

        # Send to admin via Telegram
        if self.admin_chat_id and self.bot_token:
            try:
                from aiogram import Bot
                bot = Bot(token=self.bot_token)
                await bot.send_message(
                    self.admin_chat_id,
                    message,
                    parse_mode=None
                )
                await bot.session.close()
                logger.info("Error notification sent to admin")
            except Exception as e:
                logger.error(f"Failed to send Telegram notification: {e}")

    def handle_error(self, function_name: str, error: Exception):
        """Handle and log error"""
        # Count errors
        if function_name not in self.error_count:
            self.error_count[function_name] = 0
        self.error_count[function_name] += 1

        # Get traceback
        tb = traceback.format_exc()

        # Create error info
        error_info = {
            "timestamp": datetime.now().isoformat(),
            "function": function_name,
            "error_type": type(error).__name__,
            "error_message": str(error),
            "traceback": tb,
            "count": self.error_count[function_name]
        }

        # Log error
        logger.error(
            f"Error in {function_name}: {error_info['error_type']} - {error_info['error_message']}\n{tb}"
        )

        # Send notification asynchronously
        asyncio.create_task(self.send_error_notification(error_info))

        # Check if too many errors
        if self.error_count[function_name] >= self.max_errors_per_function:
            logger.critical(
                f"Too many errors in {function_name} ({self.error_count[function_name]}). "
                "Consider restarting the service."
            )

    def with_error_handling(self, func: Callable) -> Callable:
        """Decorator for async functions with error handling"""
        @wraps(func)
        async def wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                self.handle_error(func.__name__, e)
                # Return None or raise depending on criticality
                if isinstance(e, (ConnectionError, TimeoutError)):
                    # Recoverable errors
                    await asyncio.sleep(5)  # Wait before retry
                    return None
                else:
                    # Critical errors
                    raise
        return wrapper

    def with_retry(self, max_retries: int = 3, delay: float = 1.0):
        """Decorator for automatic retry on failure"""
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            async def wrapper(*args, **kwargs):
                last_error = None
                for attempt in range(max_retries):
                    try:
                        return await func(*args, **kwargs)
                    except Exception as e:
                        last_error = e
                        if attempt < max_retries - 1:
                            logger.warning(
                                f"Attempt {attempt + 1}/{max_retries} failed for {func.__name__}: {e}"
                            )
                            await asyncio.sleep(delay * (attempt + 1))
                        else:
                            logger.error(f"All {max_retries} attempts failed for {func.__name__}")
                            self.handle_error(func.__name__, e)
                raise last_error
            return wrapper
        return decorator


# Global error handler instance
_error_handler: Optional[ErrorHandler] = None


def get_error_handler() -> ErrorHandler:
    """Get global error handler instance"""
    global _error_handler
    if _error_handler is None:
        import os
        from dotenv import load_dotenv
        load_dotenv()

        _error_handler = ErrorHandler(
            webhook_url=os.getenv("ERROR_WEBHOOK_URL"),
            admin_chat_id=int(os.getenv("ADMIN_CHAT_ID", "0")) or None,
            bot_token=os.getenv("TELEGRAM_BOT_TOKEN")
        )
    return _error_handler


# Convenience decorators
def with_error_handling(func: Callable) -> Callable:
    """Decorator to add error handling to async functions"""
    return get_error_handler().with_error_handling(func)


def with_retry(max_retries: int = 3, delay: float = 1.0):
    """Decorator to add retry logic to async functions"""
    return get_error_handler().with_retry(max_retries, delay)


# Exception types for auto-recovery
class RecoverableError(Exception):
    """Error that can be recovered from"""
    pass


class CriticalError(Exception):
    """Critical error that requires immediate attention"""
    pass


# Auto-recovery strategies
async def recover_from_connection_error(error: Exception):
    """Recover from connection errors"""
    logger.warning(f"Connection error detected: {error}")
    logger.info("Waiting 10 seconds before reconnection...")
    await asyncio.sleep(10)
    logger.info("Attempting to reconnect...")


async def recover_from_rate_limit(error: Exception):
    """Recover from rate limit errors"""
    logger.warning(f"Rate limit detected: {error}")
    logger.info("Waiting 60 seconds before retry...")
    await asyncio.sleep(60)
    logger.info("Resuming operations...")


# Example usage
@with_error_handling
async def example_function():
    """Example function with error handling"""
    # Your code here
    pass


@with_retry(max_retries=3, delay=2.0)
async def example_with_retry():
    """Example function with retry logic"""
    # Your code here
    pass


# Graceful shutdown handler
class GracefulShutdown:
    """Handle graceful shutdown on signals"""

    def __init__(self):
        self.shutdown_requested = False
        self.cleanup_tasks = []

    def request_shutdown(self):
        """Request graceful shutdown"""
        logger.info("Shutdown requested")
        self.shutdown_requested = True

    def add_cleanup_task(self, task: Callable):
        """Add cleanup task to run on shutdown"""
        self.cleanup_tasks.append(task)

    async def cleanup(self):
        """Run all cleanup tasks"""
        logger.info("Running cleanup tasks...")
        for task in self.cleanup_tasks:
            try:
                if asyncio.iscoroutinefunction(task):
                    await task()
                else:
                    task()
            except Exception as e:
                logger.error(f"Error during cleanup: {e}")
        logger.info("Cleanup complete")


# Global shutdown handler
_shutdown_handler = GracefulShutdown()


def get_shutdown_handler() -> GracefulShutdown:
    """Get global shutdown handler"""
    return _shutdown_handler


# Setup signal handlers
def setup_signal_handlers():
    """Setup signal handlers for graceful shutdown"""
    import signal

    def signal_handler(signum, frame):
        logger.info(f"Received signal {signum}")
        _shutdown_handler.request_shutdown()

    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)


if __name__ == "__main__":
    # Test error handler
    async def test():
        handler = get_error_handler()

        @handler.with_error_handling
        async def failing_function():
            raise ValueError("Test error")

        await failing_function()

    asyncio.run(test())
