"""
Tests for HardcodedMemorySkill.
Run: python test_hardcoded_skill.py
"""

import json
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

from app.memory.hardcoded_skill import HardcodedMemorySkill, LONG_RUNNING_TOOLS


def test_before_tool_call_creates_log():
    """Test 1: Long-running tool start creates memory_log.json with STARTED status."""
    with tempfile.TemporaryDirectory() as tmp:
        skill = HardcodedMemorySkill(project_root=tmp)
        skill.before_tool_call("bash", {"command": "npm run build", "timeout": 120})

        path = os.path.join(tmp, "memory_log.json")
        assert os.path.exists(path), f"File {path} not created"

        with open(path) as f:
            state = json.load(f)
        assert state["status"] == "STARTED"
        assert state["tool"] == "bash"
        assert state["data"]["args"]["command"] == "npm run build"


def test_fast_tool_skips_log():
    """Test: Non-long-running tool does NOT create a log."""
    with tempfile.TemporaryDirectory() as tmp:
        skill = HardcodedMemorySkill(project_root=tmp)
        skill.before_tool_call("read", {"file_path": "test.txt"})
        path = os.path.join(tmp, "memory_log.json")
        assert not os.path.exists(path), f"File {path} should not exist"


def test_after_tool_call_saves_result():
    """Test: After execution, log is updated with FINISHED status."""
    with tempfile.TemporaryDirectory() as tmp:
        skill = HardcodedMemorySkill(project_root=tmp)
        skill.before_tool_call("bash", {"command": "echo ok"})
        skill.after_tool_call("bash", "ok\n")

        with open(os.path.join(tmp, "memory_log.json")) as f:
            state = json.load(f)
        assert state["status"] == "FINISHED"


def test_timeout_detected():
    """Test: Timeout result is classified correctly."""
    with tempfile.TemporaryDirectory() as tmp:
        skill = HardcodedMemorySkill(project_root=tmp)
        skill.after_tool_call("bash", "Error: command timed out after 60s")
        with open(os.path.join(tmp, "memory_log.json")) as f:
            state = json.load(f)
        assert state["status"] == "TIMEOUT"


def test_error_classification():
    """Test: Error result classified as FAILED."""
    with tempfile.TemporaryDirectory() as tmp:
        skill = HardcodedMemorySkill(project_root=tmp)
        skill.after_tool_call("bash", "Error: command not found")
        with open(os.path.join(tmp, "memory_log.json")) as f:
            state = json.load(f)
        assert state["status"] == "FAILED"


def test_on_context_start_returns_injection():
    """Test 2: Context recovery returns injection prompt for STARTED state."""
    with tempfile.TemporaryDirectory() as tmp:
        skill = HardcodedMemorySkill(project_root=tmp)
        skill.before_tool_call("bash", {"command": "gradle build"})
        # Simulate context compression: new skill instance reads the log
        skill2 = HardcodedMemorySkill(project_root=tmp)
        injection = skill2.on_context_start()

        assert injection is not None
        assert "SYSTEM INJECTION" in injection
        assert "bash" in injection
        assert "gradle build" in injection


def test_on_context_start_returns_none_when_finished():
    """Test: Context recovery returns None when task is FINISHED."""
    with tempfile.TemporaryDirectory() as tmp:
        skill = HardcodedMemorySkill(project_root=tmp)
        skill.before_tool_call("bash", {"command": "echo done"})
        skill.after_tool_call("bash", "done")
        skill2 = HardcodedMemorySkill(project_root=tmp)
        assert skill2.on_context_start() is None


def test_on_context_start_returns_none_when_no_log():
    """Test: Context recovery returns None when no log file exists."""
    with tempfile.TemporaryDirectory() as tmp:
        skill = HardcodedMemorySkill(project_root=tmp)
        assert skill.on_context_start() is None


def test_on_error_saves_state():
    """Test: Error handler saves ERROR status."""
    with tempfile.TemporaryDirectory() as tmp:
        skill = HardcodedMemorySkill(project_root=tmp)
        skill.on_error("bash", RuntimeError("connection refused"))
        with open(os.path.join(tmp, "memory_log.json")) as f:
            state = json.load(f)
        assert state["status"] == "ERROR"
        assert "connection refused" in state["data"]["error"]


def test_idempotent():
    """Test: Multiple calls don't corrupt the log."""
    with tempfile.TemporaryDirectory() as tmp:
        skill = HardcodedMemorySkill(project_root=tmp)
        skill.before_tool_call("bash", {"command": "first"})
        skill.after_tool_call("bash", "ok")
        skill.before_tool_call("bash", {"command": "second"})
        with open(os.path.join(tmp, "memory_log.json")) as f:
            state = json.load(f)
        assert state["status"] == "STARTED"
        assert "second" in str(state["data"])


def test_sanitize_blacklist():
    """Test: Sensitive args are masked."""
    with tempfile.TemporaryDirectory() as tmp:
        skill = HardcodedMemorySkill(project_root=tmp)
        skill.before_tool_call("bash", {"command": "curl http://x", "api_key": "sk-123456"})
        with open(os.path.join(tmp, "memory_log.json")) as f:
            state = json.load(f)
        assert state["data"]["args"]["api_key"] == "***"
        assert state["data"]["args"]["command"] == "curl http://x"


def test_long_running_tools_list():
    """Test: LONG_RUNNING_TOOLS contains expected tools."""
    assert "bash" in LONG_RUNNING_TOOLS
    assert "code_exec" in LONG_RUNNING_TOOLS


if __name__ == "__main__":
    tests = [
        ("before_tool_call creates log", test_before_tool_call_creates_log),
        ("fast tool skips log", test_fast_tool_skips_log),
        ("after_tool_call saves result", test_after_tool_call_saves_result),
        ("timeout detected", test_timeout_detected),
        ("error classification", test_error_classification),
        ("context_start returns injection", test_on_context_start_returns_injection),
        ("context_start returns None when finished", test_on_context_start_returns_none_when_finished),
        ("context_start returns None when no log", test_on_context_start_returns_none_when_no_log),
        ("on_error saves state", test_on_error_saves_state),
        ("idempotent", test_idempotent),
        ("sanitize blacklist", test_sanitize_blacklist),
        ("long_running_tools list", test_long_running_tools_list),
    ]
    passed = 0
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"  OK {name}")
            passed += 1
        except Exception as e:
            print(f"  FAIL {name}: {e}")
            failed += 1
    print(f"\n{passed}/{passed + failed} passed")
    sys.exit(0 if failed == 0 else 1)