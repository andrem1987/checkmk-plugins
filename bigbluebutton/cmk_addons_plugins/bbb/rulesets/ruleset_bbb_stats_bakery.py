#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agent Bakery rule (commercial editions):
Setup > Agents > Windows, Linux, Solaris, AIX > Agent rules > "BigBlueButton & coturn (Linux)"

Deploys the agent plugin "bbb_stats" and writes /etc/check_mk/bbb_stats.cfg.
The bakery plugin is lib/check_mk/base/cee/plugins/bakery/bbb_stats.py.
"""

from cmk.rulesets.v1 import Help, Label, Title
from cmk.rulesets.v1.form_specs import (
    BooleanChoice,
    CascadingSingleChoice,
    CascadingSingleChoiceElement,
    DefaultValue,
    DictElement,
    Dictionary,
    FixedValue,
    Integer,
    SingleChoice,
    SingleChoiceElement,
    String,
    TimeMagnitude,
    TimeSpan,
)
from cmk.rulesets.v1.rule_specs import AgentConfig, Topic


def _mode(title, help_text, default="auto"):
    return SingleChoice(
        title=title,
        help_text=help_text,
        elements=[
            SingleChoiceElement(name="auto", title=Title("Automatic (if installed)")),
            SingleChoiceElement(name="yes", title=Title("Always")),
            SingleChoiceElement(name="no", title=Title("Never")),
        ],
        prefill=DefaultValue(default),
    )


def _bool(title, default=True, label=None):
    return BooleanChoice(title=title, label=label, prefill=DefaultValue(default))


def _deploy_settings():
    return Dictionary(
        elements={
            "interval": DictElement(parameter_form=TimeSpan(
                title=Title("Run asynchronously"),
                help_text=Help("Run the plugin only every N seconds and cache the result. "
                               "Leave unset to run it with every agent call (recommended)."),
                displayed_magnitudes=[TimeMagnitude.MINUTE, TimeMagnitude.SECOND],
                prefill=DefaultValue(300.0),
            )),
            "timeout": DictElement(parameter_form=Integer(
                title=Title("Timeout for API calls and TURN tests"),
                unit_symbol="s",
                prefill=DefaultValue(10),
            )),
            # --- BigBlueButton ---------------------------------------------
            "bbb_enabled": DictElement(parameter_form=_mode(
                Title("Query the BigBlueButton API"),
                Help("Automatic: only if bbb-conf or /etc/bigbluebutton/bbb-web.properties "
                     "exists on the host."),
            )),
            "bbb_conf": DictElement(parameter_form=String(
                title=Title("Path of bbb-conf"),
                help_text=Help("API URL and shared secret are read from 'bbb-conf --secret'."),
                prefill=DefaultValue("bbb-conf"),
            )),
            "api_url": DictElement(parameter_form=String(
                title=Title("Override API URL"),
                help_text=Help("Default: URL from 'bbb-conf --secret' + 'api/'. To query bbb-web "
                               "directly (without nginx/TLS) use "
                               "http://127.0.0.1:8090/bigbluebutton/api/"),
                prefill=DefaultValue("http://127.0.0.1:8090/bigbluebutton/api/"),
            )),
            "checksum_algorithms": DictElement(parameter_form=String(
                title=Title("Checksum algorithms (in this order)"),
                help_text=Help("Space separated, tried in this order until the server "
                               "accepts the checksum."),
                prefill=DefaultValue("sha256 sha512 sha384 sha1"),
            )),
            "verify_tls": DictElement(parameter_form=_bool(
                Title("Verify TLS certificate of the API"), True,
                Label("Verify certificate"))),
            "recording_info": DictElement(parameter_form=_bool(
                Title("Query recording processing (getRecordingProcessingInfo)"), True,
                Label("Enabled (BigBlueButton 4.0.5 and newer)"))),
            # --- coturn ----------------------------------------------------
            "coturn_enabled": DictElement(parameter_form=_mode(
                Title("Check coturn (TURN/STUN)"),
                Help("Automatic: only if the coturn configuration file exists on the host."),
            )),
            "coturn_conf": DictElement(parameter_form=String(
                title=Title("coturn configuration file"),
                prefill=DefaultValue("/etc/turnserver.conf"),
            )),
            "coturn_service": DictElement(parameter_form=String(
                title=Title("systemd unit of coturn"),
                prefill=DefaultValue("coturn"),
            )),
            "turn_host": DictElement(parameter_form=String(
                title=Title("Target host of the STUN/TURN tests"),
                help_text=Help("Default: listening-ip from the coturn configuration, "
                               "else 127.0.0.1"),
            )),
            "turn_port": DictElement(parameter_form=Integer(
                title=Title("Target port of the STUN/TURN tests"),
                help_text=Help("Default: listening-port from the coturn configuration, "
                               "else 3478"),
                prefill=DefaultValue(3478),
            )),
            "turn_auth_test": DictElement(parameter_form=_bool(
                Title("TURN allocation test"), True,
                Label("Allocate a relay with the static-auth-secret (TURN REST API)"))),
            "turn_tcp_test": DictElement(parameter_form=_bool(
                Title("STUN test via TCP"), True, Label("Enabled"))),
            "turn_tls_test": DictElement(parameter_form=_mode(
                Title("TLS test"),
                Help("Automatic: only if cert= and tls-listening-port= are configured."),
            )),
            "turn_tls_host": DictElement(parameter_form=String(
                title=Title("Hostname for the TLS certificate check (SNI)"),
                help_text=Help("Default: realm from the coturn configuration"),
            )),
        },
    )


def _parameter_form():
    return CascadingSingleChoice(
        title=Title("BigBlueButton & coturn (Linux)"),
        help_text=Help("Deploys the agent plugin bbb_stats. It queries the BigBlueButton API "
                       "(credentials from 'bbb-conf --secret') and optionally checks the coturn "
                       "TURN/STUN server. Settings that are not set use the defaults of the "
                       "plugin."),
        elements=[
            CascadingSingleChoiceElement(
                name="deploy",
                title=Title("Deploy the BigBlueButton plugin"),
                parameter_form=_deploy_settings(),
            ),
            CascadingSingleChoiceElement(
                name="do_not_deploy",
                title=Title("Do not deploy the BigBlueButton plugin"),
                parameter_form=FixedValue(value=None),
            ),
        ],
        prefill=DefaultValue("deploy"),
    )


rule_spec_bbb_stats_bakery = AgentConfig(
    name="bbb_stats",
    title=Title("BigBlueButton & coturn (Linux)"),
    topic=Topic.APPLICATIONS,
    parameter_form=_parameter_form,
)
