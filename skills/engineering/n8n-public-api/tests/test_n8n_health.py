#!/usr/bin/env python3
"""Fixture tests for scripts/n8n_health.py. No live host, no secrets."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "n8n_health.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
NOW = "2026-11-30T07:00:00-06:00"


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def load_stdout(proc: subprocess.CompletedProcess):
    if proc.returncode != 0:
        raise AssertionError(f"rc={proc.returncode} stderr={proc.stderr}")
    return json.loads(proc.stdout)


class HealthTests(unittest.TestCase):
    def test_sanitize_strips_credentials_and_pindata(self):
        dirty = FIXTURES / "executions" / "ex-fail.json"
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp:
            out = Path(tmp.name)
        try:
            proc = run("sanitize", "--in", str(dirty), "--out", str(out))
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(out.read_text())
            dumped = json.dumps(data)
            self.assertNotIn("credentials", dumped)
            self.assertNotIn("pinData", dumped)
            self.assertNotIn("should-not-leak", dumped)
            self.assertEqual(data["id"], "ex-fail")
            self.assertEqual(data["status"], "error")
        finally:
            out.unlink(missing_ok=True)

    def test_inventory_flags_missing_error_workflow_and_active(self):
        rows = load_stdout(run("inventory", "--fixtures", str(FIXTURES)))
        by_id = {r["id"]: r for r in rows}
        self.assertTrue(by_id["wf-daily"]["active"])
        self.assertEqual(by_id["wf-daily"]["errorWorkflow"], "wf-error")
        self.assertIsNone(by_id["wf-never"]["errorWorkflow"])
        self.assertTrue(by_id["wf-never"]["has_schedule"])
        self.assertFalse(by_id["wf-inactive"]["active"])

    def test_missed_schedules_daily_overdue_quarter_ok_never_ran(self):
        findings = load_stdout(
            run("missed-schedules", "--fixtures", str(FIXTURES), "--now", NOW)
        )
        by_id = {f["id"]: f for f in findings}
        self.assertEqual(by_id["wf-daily"]["status"], "overdue")
        self.assertNotIn("wf-quarter", by_id)  # last run 10 minutes ago, cadence 15m, 2x=30m
        self.assertEqual(by_id["wf-never"]["status"], "never_ran")
        self.assertNotIn("wf-inactive", by_id)

    def test_forensics_strips_before_output(self):
        proc = run(
            "forensics",
            "--fixtures",
            str(FIXTURES),
            "--execution-id",
            "ex-fail",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        data = json.loads(proc.stdout)
        dumped = json.dumps(data)
        self.assertNotIn("credentials", dumped)
        self.assertNotIn("pinData", dumped)
        self.assertNotIn("should-not-leak", dumped)
        self.assertEqual(data["id"], "ex-fail")

    def test_snapshot_schema_no_instance_url_or_secrets(self):
        snap = load_stdout(
            run("snapshot", "--fixtures", str(FIXTURES), "--now", NOW)
        )
        for key in (
            "ts",
            "api_reachable",
            "workflows_total",
            "workflows_active",
            "workflows_inactive",
            "workflows_no_error_handler",
            "workflows_no_error_handler_list",
            "errors_7days",
            "errors_7days_list",
            "schedules_overdue",
            "schedules_overdue_list",
            "executions_waiting",
            "alerts",
        ):
            self.assertIn(key, snap)
        self.assertTrue(snap["api_reachable"])
        self.assertEqual(snap["workflows_total"], 5)
        self.assertGreaterEqual(snap["workflows_no_error_handler"], 2)  # never + inactive + error handler itself
        self.assertGreaterEqual(snap["errors_7days"], 1)
        self.assertGreaterEqual(snap["schedules_overdue"], 2)  # daily overdue + never ran
        self.assertEqual(snap["executions_waiting"], 1)
        dumped = json.dumps(snap)
        self.assertNotIn("192.168", dumped)
        self.assertNotIn("N8N_API_KEY", dumped)
        self.assertNotIn("credentials", dumped)
        self.assertNotIn("n8n_base_url", dumped)
        messages = " ".join(a["message"] for a in snap["alerts"])
        self.assertIn("error workflow", messages.lower())

    def test_live_mode_without_env_exits_2(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "inventory"],
            capture_output=True,
            text=True,
            env={"PATH": "/usr/bin:/bin"},  # no N8N_* 
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("N8N_API_KEY", proc.stderr)
        # Must mention the variable name only, never a value.
        self.assertNotRegex(proc.stderr, r"N8N_API_KEY=\S+")
        self.assertNotIn("n8n_api_", proc.stdout.lower())


if __name__ == "__main__":
    unittest.main()
