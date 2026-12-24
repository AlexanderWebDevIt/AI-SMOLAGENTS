import json
import os
import threading
from datetime import datetime
from typing import Optional

from app.config import PROJECT_ROOT


LONG_RUNNING_TOOLS = {
    "bash",
    "code_exec",
    "git_clone",
    "npm_install",
    "pip_install",
}


class HardcodedMemorySkill:
    """
    Middleware that automatically persists agent state to disk
    before/after long-running tool calls and recovers state after
    context compression.

    NO LLM involvement — purely deterministic.
    """

    MEMORY_LOG_FILENAME = "memory_log.json"

    def __init__(self, project_root: str = PROJECT_ROOT):
        self._lock = threading.Lock()
        self.log_path = os.path.join(project_root, self.MEMORY_LOG_FILENAME)
        self._last_state: dict | None = None

    # ── Public hooks ──────────────────────────────────────────────

    def before_tool_call(self, tool_name: str, args: dict) -> None:
        if tool_name not in LONG_RUNNING_TOOLS:
            return
        self._save("STARTED", tool_name, {"args": self._sanitize(args)})

    def after_tool_call(self, tool_name: str, result: str) -> None:
        if tool_name not in LONG_RUNNING_TOOLS:
            return
        status = self._classify_result(result)
        self._save(status, tool_name, {"result_preview": result[:500]})

    def on_error(self, tool_name: str, error: Exception) -> None:
        self._save("ERROR", tool_name, {"error": str(error)[:500]})

    def on_context_start(self) -> str | None:
        """
        Read memory_log.json and return a system-prompt injection snippet
        if a previous operation was left in STARTED state.
        Returns None when no recovery is needed.
        """
        if not os.path.isfile(self.log_path):
            return None
        try:
            with open(self.log_path, "r", encoding="utf-8") as f:
                state = json.load(f)
        except (json.JSONDecodeError, OSError):
            return None

        self._last_state = state
        if state.get("status") != "STARTED":
            return None

        return (
            "[SYSTEM INJECTION — recovery from previous session]\n"
            f"Обнаружена незавершённая операция. Продолжите с места остановки.\n"
            f"- Инструмент: {state.get('tool')}\n"
            f"- Параметры: {json.dumps(state.get('data', {}), ensure_ascii=False)}\n"
            f"- Время: {state.get('timestamp')}\n"
            "Проверьте статус и завершите операцию."
        )

    # ── Internals ─────────────────────────────────────────────────

    def _save(self, status: str, tool: str, data: dict) -> None:
        state = {
            "timestamp": datetime.now().isoformat(),
            "status": status,
            "tool": tool,
            "data": data,
        }
        self._last_state = state
        with self._lock:
            os.makedirs(os.path.dirname(self.log_path), exist_ok=True)
            with open(self.log_path, "w", encoding="utf-8") as f:
                json.dump(state, f, indent=2, ensure_ascii=False)

    @staticmethod
    def _classify_result(result: str) -> str:
        lower = result.lower()
        if "timed out" in lower or "timeout" in lower:
            return "TIMEOUT"
        if "error" in lower and "exit code" not in lower:
            return "FAILED"
        return "FINISHED"

    @staticmethod
    def _sanitize(args: dict) -> dict:
        blacklist = {"api_key", "password", "token", "secret", "authorization"}
        return {k: ("***" if k.lower() in blacklist else v) for k, v in args.items()}