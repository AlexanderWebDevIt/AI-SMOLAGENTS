from app.tools.base import BaseTool
import threading
import os

class SetTimerSkill(BaseTool):
    name = "set_timer"
    description = "Устанавливает таймер на указанное количество секунд."
    parameters = {"seconds": {"type": "integer", "description": "Количество секунд"}}
    def execute(self, seconds: int) -> str:
        timer = threading.Timer(seconds, self._timer_finished, args=[seconds])
        timer.start()
        return f"Таймер установлен на {seconds} секунд."

    def _timer_finished(self, seconds):
        print(f"[Timer] Таймер на {seconds} секунд сработал.")

class CancelTimerSkill(BaseTool):
    name = "cancel_timer"
    description = "Отменить активный таймер."
    parameters = {"seconds": {"type": "integer", "description": "Количество секунд (необязательно, отменит любой активный таймер)"}}
    def execute(self, seconds: int = None) -> str:
        if not hasattr(self, "_active_timer") or self._active_timer is None:
            return "Нет активных таймеров."
        self._active_timer.cancel()
        self._active_timer = None
        return "Таймер отменён."

    def set_timer(self, seconds: int):
        self._active_timer = threading.Timer(seconds, self._timer_finished, args=[seconds])
        self._active_timer.start()
        return f"Таймер установлен на {seconds} секунд."

    def _timer_finished(self, seconds):
        print(f"[Timer] Таймер на {seconds} секунд сработал.")

class GetTimeSkill(BaseTool):
    name = "get_time"
    description = "Получить текущее время в локальном часовом поясе."
    parameters = {}
    def execute(self) -> str:
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        return now.strftime("%Y-%m-%d %H:%M:%S UTC")
