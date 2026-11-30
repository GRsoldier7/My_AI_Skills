#!/usr/bin/env python3
"""GET-only n8n health inventory, missed-schedule checks, sanitize, and snapshot.

Never prints API keys or instance URLs. Never sends POST/PUT/PATCH/DELETE.
Confirm paths in https://docs.n8n.io/api/api-reference/ before live calls.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ALLOWED_PREFIXES = ("/api/v1/workflows", "/api/v1/executions")
WINDOW_DAYS_DEFAULT = 7


def eprint(*a: Any) -> None:
    print(*a, file=sys.stderr)


def parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def iso(dt: datetime) -> str:
    return dt.isoformat()


def sanitize(obj: Any) -> Any:
    """Drop credentials and pinData keys at any depth."""
    if isinstance(obj, dict):
        return {
            k: sanitize(v)
            for k, v in obj.items()
            if k not in ("credentials", "pinData")
        }
    if isinstance(obj, list):
        return [sanitize(v) for v in obj]
    return obj


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path | None, obj: Any) -> None:
    text = json.dumps(obj, indent=2, default=str) + "\n"
    if path:
        path.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)


def data_list(payload: Any) -> list[dict]:
    if isinstance(payload, dict) and isinstance(payload.get("data"), list):
        return [x for x in payload["data"] if isinstance(x, dict)]
    if isinstance(payload, list):
        return [x for x in payload if isinstance(x, dict)]
    return []


# --- fixtures or live GET -------------------------------------------------


class TransportError(RuntimeError):
    pass


class FixtureStore:
    def __init__(self, root: Path):
        self.root = root

    def get(self, path: str, query: dict[str, str] | None = None) -> Any:
        query = query or {}
        if path == "/api/v1/workflows" or path == "/api/v1/workflows/":
            return load_json(self.root / "workflows.json")
        m = re.fullmatch(r"/api/v1/workflows/([^/]+)", path)
        if m:
            specific = self.root / "workflows" / f"{m.group(1)}.json"
            if specific.exists():
                return load_json(specific)
            for wf in data_list(load_json(self.root / "workflows.json")):
                if str(wf.get("id")) == m.group(1):
                    return wf
            raise TransportError(f"fixture workflow not found: {m.group(1)}")
        if path == "/api/v1/executions" or path == "/api/v1/executions/":
            return load_json(self.root / "executions.json")
        m = re.fullmatch(r"/api/v1/executions/([^/]+)", path)
        if m:
            specific = self.root / "executions" / f"{m.group(1)}.json"
            if specific.exists():
                return load_json(specific)
            for ex in data_list(load_json(self.root / "executions.json")):
                if str(ex.get("id")) == m.group(1):
                    return ex
            raise TransportError(f"fixture execution not found: {m.group(1)}")
        raise TransportError(f"path not allowlisted or no fixture: {path}")


class LiveStore:
    def __init__(self, base_url: str, api_key: str, timeout: int = 10):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout

    def get(self, path: str, query: dict[str, str] | None = None) -> Any:
        if not path.startswith(ALLOWED_PREFIXES):
            raise TransportError(f"path not allowlisted: {path}")
        qs = ""
        if query:
            qs = "?" + "&".join(
                f"{urllib.parse.quote(k)}={urllib.parse.quote(str(v))}"
                for k, v in query.items()
            )
        url = f"{self.base_url}{path}{qs}"
        req = urllib.request.Request(
            url,
            method="GET",
            headers={"X-N8N-API-KEY": self.api_key, "Accept": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8")
        except urllib.error.URLError as exc:
            raise TransportError(f"GET failed: {exc.__class__.__name__}") from exc
        try:
            return json.loads(raw)
        except json.JSONDecodeError as exc:
            raise TransportError("response was not JSON") from exc


def connect(args: argparse.Namespace):
    if args.fixtures:
        return FixtureStore(Path(args.fixtures)), True
    base = os.environ.get("N8N_BASE_URL", "").strip()
    key = os.environ.get("N8N_API_KEY", "").strip()
    if not base or not key:
        eprint("live mode needs N8N_BASE_URL and N8N_API_KEY in the environment; neither is printed.")
        return None, False
    return LiveStore(base, key), True


# --- schedule / cron ------------------------------------------------------

SCHEDULE_TYPE_HINTS = ("scheduletrigger", "n8n-nodes-base.cron", "cron")


def is_schedule_node(node: dict) -> bool:
    typ = str(node.get("type") or "").lower()
    return any(h in typ for h in SCHEDULE_TYPE_HINTS)


def _interval_from_rule(params: dict) -> timedelta | None:
    rule = params.get("rule") if isinstance(params.get("rule"), dict) else params
    interval = rule.get("interval") if isinstance(rule, dict) else None
    if isinstance(interval, list):
        # Use the first recognizable interval entry.
        for entry in interval:
            if not isinstance(entry, dict):
                continue
            field = str(entry.get("field") or entry.get("unit") or "").lower()
            if field in ("minutes", "minute"):
                n = entry.get("minutesInterval") or entry.get("minutes") or entry.get("interval")
            elif field in ("hours", "hour"):
                n = entry.get("hoursInterval") or entry.get("hours") or entry.get("interval")
            elif field in ("days", "day"):
                n = entry.get("daysInterval") or entry.get("days") or entry.get("interval")
            else:
                n = None
            try:
                n_int = int(n)
            except (TypeError, ValueError):
                continue
            if n_int <= 0:
                continue
            if field in ("minutes", "minute"):
                return timedelta(minutes=n_int)
            if field in ("hours", "hour"):
                return timedelta(hours=n_int)
            if field in ("days", "day"):
                return timedelta(days=n_int)
    if isinstance(interval, (int, float)) and interval > 0:
        return timedelta(minutes=int(interval))
    return None


def _cadence_from_cron(expr: str) -> timedelta | None:
    parts = expr.split()
    if len(parts) not in (5, 6):
        return None
    # Standard 5-field: minute hour dom month dow. Drop seconds if 6.
    if len(parts) == 6:
        parts = parts[1:]
    minute, hour, dom, month, dow = parts

    def step(field: str, unit_minutes: int) -> int | None:
        if field.startswith("*/"):
            try:
                n = int(field[2:])
            except ValueError:
                return None
            return n * unit_minutes if n > 0 else None
        return None

    if month == "*" and dom == "*" and dow == "*":
        s = step(minute, 1)
        if s and hour == "*":
            return timedelta(minutes=s)
        s = step(hour, 60)
        if s and (minute.isdigit() or minute == "0"):
            return timedelta(minutes=s)
        if (minute.isdigit() or minute == "0" or minute.startswith("*/") is False) and (
            hour.isdigit() or hour == "0"
        ):
            return timedelta(hours=24)
    if month == "*" and dom == "*" and dow != "*" and not dow.startswith("*"):
        # weekly (one or more weekdays): conservative 7-day cadence if a single day
        if re.fullmatch(r"\d", dow) or re.fullmatch(r"[0-6]", dow):
            return timedelta(days=7)
    return None


def extract_cadence(node: dict) -> tuple[timedelta | None, str]:
    params = node.get("parameters") if isinstance(node.get("parameters"), dict) else {}
    interval = _interval_from_rule(params)
    if interval:
        return interval, f"interval:{int(interval.total_seconds())}s"
    for key in ("cronExpression", "cron"):
        val = params.get(key)
        if isinstance(val, str) and val.strip():
            cad = _cadence_from_cron(val.strip())
            return cad, f"cron:{val.strip()}"
    rule = params.get("rule") if isinstance(params.get("rule"), dict) else {}
    for key in ("cronExpression", "cron"):
        val = rule.get(key)
        if isinstance(val, str) and val.strip():
            cad = _cadence_from_cron(val.strip())
            return cad, f"cron:{val.strip()}"
    return None, "unparsed"


def settings_error_workflow(wf: dict) -> str | None:
    settings = wf.get("settings") if isinstance(wf.get("settings"), dict) else {}
    val = settings.get("errorWorkflow")
    if val is None or val == "":
        return None
    return str(val)


def inventory(workflows: list[dict]) -> list[dict]:
    rows = []
    for wf in workflows:
        nodes = wf.get("nodes") if isinstance(wf.get("nodes"), list) else []
        sched = [n for n in nodes if isinstance(n, dict) and is_schedule_node(n)]
        rows.append(
            {
                "id": str(wf.get("id", "")),
                "name": wf.get("name"),
                "active": bool(wf.get("active")),
                "errorWorkflow": settings_error_workflow(wf),
                "has_schedule": bool(sched),
                "schedule_nodes": len(sched),
            }
        )
    return rows


def last_execution_for(executions: list[dict], workflow_id: str) -> dict | None:
    matches = [e for e in executions if str(e.get("workflowId")) == str(workflow_id)]
    if not matches:
        return None

    def key(e: dict):
        dt = parse_dt(str(e.get("startedAt") or e.get("stoppedAt") or ""))
        return dt or datetime.min.replace(tzinfo=timezone.utc)

    return max(matches, key=key)


def missed_schedules(
    workflows: list[dict],
    executions: list[dict],
    now: datetime,
    factor: float = 2.0,
) -> list[dict]:
    findings = []
    for wf in workflows:
        if not wf.get("active"):
            continue
        nodes = wf.get("nodes") if isinstance(wf.get("nodes"), list) else []
        sched_nodes = [n for n in nodes if isinstance(n, dict) and is_schedule_node(n)]
        if not sched_nodes:
            continue
        last = last_execution_for(executions, str(wf.get("id", "")))
        last_started = parse_dt(str((last or {}).get("startedAt") or (last or {}).get("stoppedAt") or ""))
        # Use the tightest (smallest) parsed cadence among schedule nodes.
        cadences = [extract_cadence(n) for n in sched_nodes]
        parsed = [(c, src) for c, src in cadences if c is not None]
        unparsed = [src for c, src in cadences if c is None]
        if not parsed:
            findings.append(
                {
                    "id": str(wf.get("id", "")),
                    "name": wf.get("name"),
                    "status": "cadence_unparsed",
                    "sources": unparsed,
                    "last_startedAt": iso(last_started) if last_started else None,
                }
            )
            continue
        cadence, src = min(parsed, key=lambda x: x[0])
        threshold = timedelta(seconds=cadence.total_seconds() * factor)
        if last_started is None:
            findings.append(
                {
                    "id": str(wf.get("id", "")),
                    "name": wf.get("name"),
                    "status": "never_ran",
                    "cadence_seconds": int(cadence.total_seconds()),
                    "source": src,
                    "threshold_seconds": int(threshold.total_seconds()),
                    "last_startedAt": None,
                }
            )
            continue
        gap = now - last_started
        if gap > threshold:
            findings.append(
                {
                    "id": str(wf.get("id", "")),
                    "name": wf.get("name"),
                    "status": "overdue",
                    "cadence_seconds": int(cadence.total_seconds()),
                    "source": src,
                    "threshold_seconds": int(threshold.total_seconds()),
                    "gap_seconds": int(gap.total_seconds()),
                    "last_startedAt": iso(last_started),
                }
            )
    return findings


def error_executions(executions: list[dict], now: datetime, window_days: int) -> list[dict]:
    since = now - timedelta(days=window_days)
    out = []
    for ex in executions:
        status = str(ex.get("status") or "").lower()
        if status not in ("error", "crashed", "failed"):
            continue
        when = parse_dt(str(ex.get("stoppedAt") or ex.get("startedAt") or ""))
        if when is None or when < since:
            continue
        err = ex.get("error")
        message = None
        if isinstance(err, dict):
            message = err.get("message") or err.get("description")
        elif isinstance(err, str):
            message = err
        out.append(
            {
                "id": str(ex.get("id", "")),
                "workflowId": ex.get("workflowId"),
                "status": status,
                "stoppedAt": iso(when),
                "error_message": message,
            }
        )
    return out


def waiting_count(executions: list[dict]) -> int:
    return sum(1 for ex in executions if str(ex.get("status") or "").lower() == "waiting")


def build_snapshot(
    workflows: list[dict],
    executions: list[dict],
    now: datetime,
    window_days: int,
    reachable: bool,
) -> dict:
    inv = inventory(workflows)
    overdue = missed_schedules(workflows, executions, now)
    overdue_ids = [x for x in overdue if x.get("status") in ("overdue", "never_ran")]
    missing = [r for r in inv if not r.get("errorWorkflow")]
    errors = error_executions(executions, now, window_days)
    alerts: list[dict] = []
    if not reachable:
        alerts.append({"severity": "page", "message": "n8n API not reachable"})
    if missing:
        alerts.append(
            {
                "severity": "warning",
                "message": f"{len(missing)} workflows lack an error workflow",
            }
        )
    if errors:
        alerts.append(
            {
                "severity": "info",
                "message": f"{len(errors)} error or crashed executions in {window_days} days",
            }
        )
    if overdue_ids:
        alerts.append(
            {
                "severity": "warning",
                "message": f"{len(overdue_ids)} scheduled workflows overdue or never ran",
            }
        )
    return {
        "ts": iso(now),
        "api_reachable": reachable,
        "workflows_total": len(inv),
        "workflows_active": sum(1 for r in inv if r["active"]),
        "workflows_inactive": sum(1 for r in inv if not r["active"]),
        "workflows_no_error_handler": len(missing),
        "workflows_no_error_handler_list": [r["id"] for r in missing],
        "errors_7days": len(errors),
        "errors_7days_list": errors,
        "schedules_overdue": len(overdue_ids),
        "schedules_overdue_list": overdue_ids,
        "executions_waiting": waiting_count(executions),
        "execution_pruning_note": (
            "Pruning settings are not read (env/settings endpoints are not allowlisted). "
            "Older failures may be missing if execution pruning is on."
        ),
        "alerts": alerts,
    }


def load_sets(store) -> tuple[list[dict], list[dict]]:
    wfs = data_list(sanitize(store.get("/api/v1/workflows")))
    exs = data_list(sanitize(store.get("/api/v1/executions")))
    return wfs, exs


def cmd_inventory(store, args) -> int:
    wfs, _ = load_sets(store)
    write_json(Path(args.out) if args.out else None, inventory(wfs))
    return 0


def cmd_missed(store, args) -> int:
    wfs, exs = load_sets(store)
    now = parse_dt(args.now) if args.now else datetime.now(timezone.utc)
    assert now is not None
    write_json(Path(args.out) if args.out else None, missed_schedules(wfs, exs, now))
    return 0


def cmd_sanitize(args) -> int:
    src = load_json(Path(args.input))
    write_json(Path(args.out) if args.out else None, sanitize(src))
    return 0


def cmd_forensics(store, args) -> int:
    path = f"/api/v1/executions/{args.execution_id}"
    query = {}
    if args.include_data:
        query["includeData"] = "true"
    payload = sanitize(store.get(path, query or None))
    write_json(Path(args.out) if args.out else None, payload)
    # Fail closed if sanitization missed a credentials/pinData key.
    dumped = json.dumps(payload)
    if '"credentials"' in dumped or '"pinData"' in dumped:
        eprint("sanitize failed: credentials or pinData still present")
        return 1
    return 0


def cmd_snapshot(store, args, reachable: bool) -> int:
    try:
        wfs, exs = load_sets(store)
    except TransportError:
        now = parse_dt(args.now) if args.now else datetime.now(timezone.utc)
        assert now is not None
        snap = build_snapshot([], [], now, args.window_days, reachable=False)
        write_json(Path(args.out) if args.out else None, snap)
        return 1
    now = parse_dt(args.now) if args.now else datetime.now(timezone.utc)
    assert now is not None
    snap = build_snapshot(wfs, exs, now, args.window_days, reachable=reachable)
    write_json(Path(args.out) if args.out else None, snap)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="GET-only n8n health and forensics.")
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("--fixtures", help="Fixture directory (no live network).")
    shared.add_argument("--out", help="Write JSON to this path instead of stdout.")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("inventory", parents=[shared], help="List workflows: active flag and errorWorkflow coverage.")

    ms = sub.add_parser("missed-schedules", parents=[shared], help="Flag overdue or never-run scheduled workflows.")
    ms.add_argument("--now", help="ISO-8601 instant (default: current UTC).")

    sm = sub.add_parser("sanitize", parents=[shared], help="Strip credentials and pinData from a JSON file.")
    sm.add_argument("--in", dest="input", required=True, help="Input JSON path.")

    fr = sub.add_parser("forensics", parents=[shared], help="Load one execution (optionally includeData) and sanitize it.")
    fr.add_argument("--execution-id", required=True)
    fr.add_argument("--include-data", action="store_true", default=True)
    fr.add_argument("--no-include-data", action="store_false", dest="include_data")

    sn = sub.add_parser("snapshot", parents=[shared], help="Watchdog health snapshot JSON.")
    sn.add_argument("--now", help="ISO-8601 instant (default: current UTC).")
    sn.add_argument("--window-days", type=int, default=WINDOW_DAYS_DEFAULT)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.cmd == "sanitize":
        return cmd_sanitize(args)
    store, ok = connect(args)
    if not ok or store is None:
        return 2
    if args.cmd == "inventory":
        return cmd_inventory(store, args)
    if args.cmd == "missed-schedules":
        return cmd_missed(store, args)
    if args.cmd == "forensics":
        return cmd_forensics(store, args)
    if args.cmd == "snapshot":
        return cmd_snapshot(store, args, reachable=True)
    eprint(f"unknown command: {args.cmd}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
