#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Checkmk check plugins for BigBlueButton 4.x (and coturn)

Sections (sent by the agent plugin "bbb_stats"):
  bbb_stats   -> services "BigBlueButton Meetings", "BigBlueButton Recording processing"
  bbb_coturn  -> service  "Coturn TURN/STUN"

Requires Checkmk 2.3 or newer (cmk.agent_based.v2).
"""

import json
import time

from cmk.agent_based.v2 import (
    AgentSection,
    CheckPlugin,
    CheckResult,
    DiscoveryResult,
    Metric,
    Result,
    Service,
    State,
    StringTable,
    check_levels,
    render,
)


def _parse_json(string_table: StringTable):
    for line in string_table:
        if line and line[0].strip().startswith("{"):
            try:
                return json.loads(line[0])
            except ValueError:
                return None
    return None


agent_section_bbb_stats = AgentSection(
    name="bbb_stats",
    parse_function=_parse_json,
)

agent_section_bbb_coturn = AgentSection(
    name="bbb_coturn",
    parse_function=_parse_json,
)


# ----------------------------------------------------------------------
# BigBlueButton Meetings
# ----------------------------------------------------------------------

_NO_LEVELS = ("no_levels", None)

# (key in params, metric name, label)
_TOTALS = [
    ("meetings", "bbb_meetings", "Meetings"),
    ("participants", "bbb_participants", "Participants"),
    ("moderators", "bbb_moderators", "Moderators"),
    ("voice", "bbb_voice_participants", "Audio"),
    ("listeners", "bbb_listeners", "Listen only"),
    ("videos", "bbb_videos", "Webcams"),
]


def discover_bbb_meetings(section) -> DiscoveryResult:
    if section is not None:
        yield Service()


def check_bbb_meetings(params, section) -> CheckResult:
    if section is None:
        return

    if not section.get("api_ok"):
        yield Result(
            state=State(params.get("api_error_state", 2)),
            summary="API call failed: %s" % section.get("error", "unknown error"),
        )
        return

    meetings = section.get("meetings", [])
    running = [m for m in meetings if m.get("running")]
    main_rooms = [m for m in meetings if not m.get("breakout")]

    totals = {
        "meetings": len(main_rooms) if params.get("exclude_breakouts", False) else len(meetings),
        "participants": sum(m.get("participants", 0) for m in meetings),
        "moderators": sum(m.get("moderators", 0) for m in meetings),
        "voice": sum(m.get("voice", 0) for m in meetings),
        "listeners": sum(m.get("listeners", 0) for m in meetings),
        "videos": sum(m.get("videos", 0) for m in meetings),
    }

    for key, metric, label in _TOTALS:
        notice_only = key in ("moderators", "listeners")
        yield from check_levels(
            totals[key],
            levels_upper=params.get(key, _NO_LEVELS),
            metric_name=metric,
            label=label,
            render_func=lambda v: "%d" % v,
            notice_only=notice_only,
        )

    largest = max((m.get("participants", 0) for m in meetings), default=0)
    yield from check_levels(
        largest,
        levels_upper=params.get("largest_meeting", _NO_LEVELS),
        metric_name="bbb_largest_meeting",
        label="Largest meeting",
        render_func=lambda v: "%d participants" % v,
        notice_only=True,
    )

    breakouts = len([m for m in meetings if m.get("breakout")])
    yield Metric("bbb_breakout_rooms", breakouts)
    recording = len([m for m in meetings if m.get("recording") and m.get("running")])
    yield Metric("bbb_recording_meetings", recording)
    yield Result(
        state=State.OK,
        notice="Running: %d, breakout rooms: %d, recording: %d"
        % (len(running), breakouts, recording),
    )

    if "api_response_time" in section:
        yield from check_levels(
            section["api_response_time"],
            levels_upper=params.get("api_response_time", _NO_LEVELS),
            metric_name="bbb_api_response_time",
            label="API response time",
            render_func=render.timespan,
            notice_only=True,
        )

    details = []
    if section.get("bbb_version"):
        details.append("BigBlueButton version: %s" % section["bbb_version"])
    details.append("API URL: %s" % section.get("api_url", "?"))
    details.append("Credentials from: %s" % section.get("credential_source", "?"))
    details.append("Checksum algorithm: %s" % section.get("checksum_algorithm", "?"))
    details.append("Agent plugin version: %s" % section.get("plugin_version", "?"))
    for line in details:
        yield Result(state=State.OK, notice=line)


check_plugin_bbb_meetings = CheckPlugin(
    name="bbb_meetings",
    service_name="BigBlueButton Meetings",
    sections=["bbb_stats"],
    discovery_function=discover_bbb_meetings,
    check_function=check_bbb_meetings,
    check_default_parameters={
        "api_error_state": 2,
        "api_response_time": ("fixed", (2.0, 5.0)),
    },
    check_ruleset_name="bbb_meetings",
)


# ----------------------------------------------------------------------
# BigBlueButton Recording processing (BBB >= 4.0.5)
# ----------------------------------------------------------------------

def discover_bbb_recordings(section) -> DiscoveryResult:
    if section and section.get("recordings", {}).get("supported"):
        yield Service()


def check_bbb_recordings(params, section) -> CheckResult:
    if section is None:
        return
    rec = section.get("recordings")
    if not section.get("api_ok") or not rec:
        yield Result(state=State.UNKNOWN,
                     summary="No data (%s)" % section.get("error", "API not reachable"))
        return
    if "error" in rec:
        yield Result(state=State.UNKNOWN, summary=rec["error"])
        return

    yield Result(state=State.OK,
                 summary="Processing" if rec.get("processing") else "Idle")
    yield from check_levels(rec.get("queued", 0), metric_name="bbb_rec_queued",
                            levels_upper=params.get("queued", _NO_LEVELS),
                            label="Queued", render_func=lambda v: "%d" % v)
    yield from check_levels(rec.get("running", 0), metric_name="bbb_rec_running",
                            label="Running", render_func=lambda v: "%d" % v)
    yield from check_levels(rec.get("failed", 0), metric_name="bbb_rec_failed",
                            levels_upper=params.get("failed", _NO_LEVELS),
                            label="Failed", render_func=lambda v: "%d" % v)

    now = section.get("time") or time.time()
    for key, label, param in (("oldest_queued", "Oldest queued job", "oldest_queued_age"),
                              ("oldest_running", "Oldest running step", "oldest_running_age")):
        if key in rec:
            yield from check_levels(max(0.0, now - rec[key]),
                                    levels_upper=params.get(param, _NO_LEVELS),
                                    label=label, render_func=render.timespan)
    if rec.get("failed"):
        yield Result(state=State.OK, notice=(
            "Failed recordings: ls /var/bigbluebutton/recording/status/*/*.fail ; "
            "rebuild with bbb-record --rebuild <record-id>"))


check_plugin_bbb_recordings = CheckPlugin(
    name="bbb_recordings",
    service_name="BigBlueButton Recording processing",
    sections=["bbb_stats"],
    discovery_function=discover_bbb_recordings,
    check_function=check_bbb_recordings,
    check_default_parameters={
        "failed": ("fixed", (1, 10)),
        "oldest_queued_age": ("fixed", (3600.0, 4 * 3600.0)),
        "oldest_running_age": ("fixed", (3 * 3600.0, 8 * 3600.0)),
    },
    check_ruleset_name="bbb_recordings",
)


# ----------------------------------------------------------------------
# Coturn TURN/STUN
# ----------------------------------------------------------------------

_TEST_LABELS = {
    "stun_udp": "STUN UDP",
    "stun_tcp": "STUN TCP",
    "turn_allocate": "TURN allocation",
    "tls": "TLS",
}


def discover_bbb_coturn(section) -> DiscoveryResult:
    if section is not None:
        yield Service()


def check_bbb_coturn(params, section) -> CheckResult:
    if section is None:
        return

    state = section.get("systemd_state", "unknown")
    summary = "Service %s: %s" % (section.get("service", "coturn"), state)
    if section.get("systemd_state_error"):
        summary += " (%s)" % section["systemd_state_error"]
    yield Result(
        state=State.OK if state == "active" else State(params.get("service_inactive_state", 2)),
        summary=summary,
    )
    if section.get("systemd_enabled") not in ("enabled", "static", "alias", "unknown"):
        yield Result(state=State(params.get("service_disabled_state", 1)),
                     summary="not enabled at boot (%s)" % section.get("systemd_enabled"))
    if not section.get("config_found"):
        yield Result(state=State.WARN,
                     summary="config not readable: %s" % section.get("config_error", ""))

    yield Result(state=State.OK, notice="Target: %s:%s, realm: %s"
                 % (section.get("host"), section.get("port"), section.get("realm") or "-"))

    tests = section.get("tests", {})
    for key in ("stun_udp", "stun_tcp", "turn_allocate", "tls"):
        test = tests.get(key)
        if test is None:
            continue
        label = _TEST_LABELS[key]
        if test.get("ok") is None:
            yield Result(state=State.OK, notice="%s: skipped (%s)" % (label, test.get("error")))
            continue
        if not test.get("ok"):
            yield Result(state=State(params.get("test_failed_state", 2)),
                         summary="%s failed: %s" % (label, test.get("error", "?")))
            continue

        if key == "stun_udp":
            yield from check_levels(test["rtt"], metric_name="bbb_stun_rtt",
                                    levels_upper=params.get("stun_rtt", _NO_LEVELS),
                                    label="STUN UDP", render_func=render.timespan)
            if test.get("mapped_address"):
                yield Result(state=State.OK, notice="Mapped address: %s" % test["mapped_address"])
            if test.get("software"):
                yield Result(state=State.OK, notice="Server software: %s" % test["software"])
        elif key == "stun_tcp":
            yield Result(state=State.OK, notice="STUN TCP: OK (%s)" % render.timespan(test["rtt"]))
        elif key == "turn_allocate":
            yield from check_levels(test["time"], metric_name="bbb_turn_allocate_time",
                                    levels_upper=params.get("turn_allocate_time", _NO_LEVELS),
                                    label="TURN allocation", render_func=render.timespan)
            if test.get("relayed_address"):
                yield Result(state=State.OK, notice="Relayed address: %s" % test["relayed_address"])
        elif key == "tls":
            yield Result(state=State.OK, summary="TLS %s on port %s"
                         % (test.get("tls_version", ""), test.get("port")))
            if test.get("cert_expires"):
                now = time.time()
                remaining = test["cert_expires"] - now
                yield from check_levels(
                    remaining,
                    levels_lower=params.get("cert_days", ("fixed", (30 * 86400.0, 14 * 86400.0))),
                    metric_name="bbb_turn_cert_validity",
                    label="Certificate valid for",
                    render_func=render.timespan,
                )


check_plugin_bbb_coturn = CheckPlugin(
    name="bbb_coturn",
    service_name="Coturn TURN/STUN",
    sections=["bbb_coturn"],
    discovery_function=discover_bbb_coturn,
    check_function=check_bbb_coturn,
    check_default_parameters={
        "service_inactive_state": 2,
        "service_disabled_state": 1,
        "test_failed_state": 2,
        "stun_rtt": ("fixed", (0.5, 1.0)),
        "turn_allocate_time": ("fixed", (1.0, 2.0)),
        "cert_days": ("fixed", (30 * 86400.0, 14 * 86400.0)),
    },
    check_ruleset_name="bbb_coturn",
)
