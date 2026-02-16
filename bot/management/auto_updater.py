"""
Auto-Update Module for OctoOwl Bot
Automatically checks for updates from Git and restarts the bot
"""

import asyncio
import logging
import os
import subprocess
import sys
from datetime import datetime
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


class AutoUpdater:
    """Handles automatic updates from Git repository"""

    def __init__(
        self,
        repo_path: str = ".",
        branch: str = "main",
        check_interval: int = 3600,
        auto_restart: bool = True
    ):
        self.repo_path = repo_path
        self.branch = branch
        self.check_interval = check_interval
        self.auto_restart = auto_restart
        self.current_commit = self._get_current_commit()

    def _run_git_command(self, command: list) -> Optional[str]:
        """Run git command and return output"""
        try:
            result = subprocess.run(
                ["git", "-C", self.repo_path] + command,
                capture_output=True,
                text=True,
                timeout=30
            )
            if result.returncode == 0:
                return result.stdout.strip()
            else:
                logger.error(f"Git command failed: {result.stderr}")
                return None
        except Exception as e:
            logger.error(f"Failed to run git command: {e}")
            return None

    def _get_current_commit(self) -> Optional[str]:
        """Get current commit hash"""
        return self._run_git_command(["rev-parse", "HEAD"])

    def check_for_updates(self) -> Dict[str, Any]:
        """Check if updates are available"""
        logger.info("Checking for updates...")

        # Fetch latest changes
        fetch_result = self._run_git_command(["fetch", "origin", self.branch])
        if fetch_result is None:
            return {"has_updates": False, "error": "Failed to fetch from origin"}

        # Get remote commit
        remote_commit = self._run_git_command(["rev-parse", f"origin/{self.branch}"])
        if not remote_commit:
            return {"has_updates": False, "error": "Failed to get remote commit"}

        # Compare commits
        has_updates = remote_commit != self.current_commit

        if has_updates:
            # Get commit log
            log = self._run_git_command([
                "log",
                f"{self.current_commit}..{remote_commit}",
                "--pretty=format:%h - %s (%an, %ar)"
            ])

            return {
                "has_updates": True,
                "current_commit": self.current_commit[:7],
                "remote_commit": remote_commit[:7],
                "changes": log,
                "error": None
            }
        else:
            return {
                "has_updates": False,
                "current_commit": self.current_commit[:7],
                "error": None
            }

    def apply_update(self) -> bool:
        """Apply the update by pulling latest changes"""
        logger.info("Applying update...")

        # Stash any local changes
        self._run_git_command(["stash"])

        # Pull latest changes
        pull_result = self._run_git_command(["pull", "origin", self.branch])
        if pull_result is None:
            logger.error("Failed to pull updates")
            return False

        # Update Python dependencies
        if os.path.exists("requirements.txt"):
            logger.info("Updating Python dependencies...")
            try:
                subprocess.run(
                    [sys.executable, "-m", "pip", "install", "-r", "requirements.txt"],
                    check=True,
                    timeout=300
                )
            except Exception as e:
                logger.error(f"Failed to update dependencies: {e}")
                return False

        self.current_commit = self._get_current_commit()
        logger.info(f"Update applied successfully. New commit: {self.current_commit[:7]}")
        return True

    def restart_service(self, method: str = "docker"):
        """Restart the service"""
        logger.info(f"Restarting service using {method}...")

        try:
            if method == "docker":
                # Restart Docker container
                subprocess.run(
                    ["docker-compose", "-f", "docker-compose.production.yml", "restart", "bot"],
                    check=True,
                    timeout=60
                )
            elif method == "systemd":
                # Restart systemd service
                subprocess.run(
                    ["systemctl", "restart", "octoowl.service"],
                    check=True,
                    timeout=60
                )
            else:
                logger.warning(f"Unknown restart method: {method}")
                return False

            logger.info("Service restarted successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to restart service: {e}")
            return False

    async def send_update_notification(self, webhook_url: str, update_info: Dict[str, Any]):
        """Send update notification via webhook"""
        if not webhook_url:
            return

        try:
            import aiohttp

            message = f"""
🔄 Bot Update Available

Current: {update_info['current_commit']}
New: {update_info['remote_commit']}

Changes:
{update_info['changes']}

Time: {datetime.now().isoformat()}
"""
            async with aiohttp.ClientSession() as session:
                await session.post(webhook_url, json={"text": message})

        except Exception as e:
            logger.error(f"Failed to send notification: {e}")

    async def run(self, webhook_url: str = None, restart_method: str = "docker"):
        """Main update loop"""
        logger.info(f"Auto-updater started. Checking every {self.check_interval} seconds")
        logger.info(f"Current commit: {self.current_commit[:7]}")

        while True:
            try:
                # Check for updates
                update_info = self.check_for_updates()

                if update_info.get("error"):
                    logger.error(f"Update check failed: {update_info['error']}")
                elif update_info["has_updates"]:
                    logger.info("Updates found!")

                    # Send notification
                    if webhook_url:
                        await self.send_update_notification(webhook_url, update_info)

                    if self.auto_restart:
                        # Apply update
                        if self.apply_update():
                            # Restart service
                            self.restart_service(restart_method)
                            # Exit after restart (service manager will restart us)
                            break
                    else:
                        logger.info("Auto-restart disabled. Skipping update.")
                else:
                    logger.debug("No updates available")

            except Exception as e:
                logger.error(f"Error in update loop: {e}")

            # Wait for next check
            await asyncio.sleep(self.check_interval)


async def main():
    """Main auto-updater runner"""
    from dotenv import load_dotenv
    load_dotenv()

    # Configuration
    repo_path = os.getenv("REPO_PATH", "/opt/octoowl")
    branch = os.getenv("GIT_BRANCH", "main")
    check_interval = int(os.getenv("UPDATE_INTERVAL", "3600"))
    auto_restart = os.getenv("AUTO_RESTART", "true").lower() == "true"
    webhook_url = os.getenv("UPDATE_WEBHOOK_URL")
    restart_method = os.getenv("RESTART_METHOD", "docker")

    # Logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('logs/auto_updater.log')
        ]
    )

    # Create updater
    updater = AutoUpdater(
        repo_path=repo_path,
        branch=branch,
        check_interval=check_interval,
        auto_restart=auto_restart
    )

    # Run updater
    await updater.run(webhook_url, restart_method)


if __name__ == "__main__":
    asyncio.run(main())
