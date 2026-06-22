import asyncio
import logging
from datetime import datetime
from typing import Callable, Dict
import winsound

logger = logging.getLogger("NeoAssistant")

class TaskScheduler:
    def __init__(self, ui_update_callback: Callable):
        self.ui_update = ui_update_callback
        self.reminders: Dict[str, str] = {}
        self.alarms: Dict[str, str] = {}  # time_str -> label
        self._running = False
        self.active_alarm = False

    def add_reminder(self, time_str: str, task: str):
        self.reminders[time_str] = task
        logger.info(f"Reminder set: {time_str} - {task}")

    def add_alarm(self, time_str: str, label: str = "Alarm"):
        self.alarms[time_str] = label
        logger.info(f"Alarm set: {time_str} - {label}")

    def stop_alarm(self):
        if self.active_alarm:
            self.active_alarm = False
            # Stop any playing system sounds
            winsound.PlaySound(None, 0)
            logger.info("Alarm stopped.")
            self.ui_update("✨ Ready", "#f8fafc")

    async def start(self):
        self._running = True
        logger.info("Scheduler started.")
        while self._running:
            now = datetime.now().strftime("%H:%M")
            
            # Check reminders
            if now in self.reminders:
                task = self.reminders.pop(now)
                logger.info(f"TRIGGERING REMINDER: {task}")
                self.ui_update(f"🔔 Reminder: {task}", "#ef4444")
                # Play brief notification beep
                winsound.PlaySound("SystemQuestion", winsound.SND_ALIAS | winsound.SND_ASYNC)
                
            # Check alarms
            if now in self.alarms:
                label = self.alarms.pop(now)
                logger.info(f"TRIGGERING ALARM: {label}")
                self.active_alarm = True
                self.ui_update(f"⏰ ALARM: {label}!", "#ff453a")
                # Loop the SystemHand/Alert sound asynchronously
                winsound.PlaySound("SystemHand", winsound.SND_ALIAS | winsound.SND_ASYNC | winsound.SND_LOOP)
                
            await asyncio.sleep(20) # Check every 20 seconds for high accuracy

    def stop(self):
        self._running = False
        self.stop_alarm()
