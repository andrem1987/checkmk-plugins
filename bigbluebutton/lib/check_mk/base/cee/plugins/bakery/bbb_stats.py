#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agent Bakery plugin (commercial editions, Checkmk 2.3/2.4, bakery API v1)

Rule:   Setup > Agents > ... > Agent rules > "BigBlueButton & coturn (Linux)"
Bakes:  /usr/lib/check_mk_agent/plugins[/<interval>]/bbb_stats
        /etc/check_mk/bbb_stats.cfg
"""

from pathlib import Path
from typing import Any

from .bakery_api.v1 import OS, FileGenerator, Plugin, PluginConfig, register

# rule key -> key in bbb_stats.cfg
_CFG_KEYS = {
    "bbb_enabled": "BBB_ENABLED",
    "bbb_conf": "BBB_CONF",
    "api_url": "API_URL",
    "checksum_algorithms": "CHECKSUM_ALGORITHMS",
    "verify_tls": "VERIFY_TLS",
    "timeout": "TIMEOUT",
    "recording_info": "RECORDING_INFO",
    "coturn_enabled": "COTURN_ENABLED",
    "coturn_conf": "COTURN_CONF",
    "coturn_service": "COTURN_SERVICE",
    "turn_host": "TURN_HOST",
    "turn_port": "TURN_PORT",
    "turn_auth_test": "TURN_AUTH_TEST",
    "turn_tcp_test": "TURN_TCP_TEST",
    "turn_tls_test": "TURN_TLS_TEST",
    "turn_tls_host": "TURN_TLS_HOST",
}


def _settings(conf: Any):
    """Rule value is ("deploy", {...}) or ("do_not_deploy", None)."""
    if isinstance(conf, tuple):
        mode, settings = conf
        return settings if mode == "deploy" else None
    if isinstance(conf, dict):  # tolerate a plain dictionary
        return conf
    return None


def _value(value: Any) -> str:
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).replace("\n", " ").strip()


def get_bbb_stats_files(conf: Any) -> FileGenerator:
    settings = _settings(conf)
    if settings is None:
        return

    interval = settings.get("interval")
    yield Plugin(
        base_os=OS.LINUX,
        source=Path("bbb_stats"),
        interval=int(interval) if interval else None,
    )

    lines = []
    for key, cfg_key in _CFG_KEYS.items():
        if key in settings and settings[key] is not None and _value(settings[key]) != "":
            lines.append("%s=%s" % (cfg_key, _value(settings[key])))

    yield PluginConfig(
        base_os=OS.LINUX,
        lines=lines,
        target=Path("bbb_stats.cfg"),
        include_header=True,
    )


register.bakery_plugin(
    name="bbb_stats",
    files_function=get_bbb_stats_files,
)
