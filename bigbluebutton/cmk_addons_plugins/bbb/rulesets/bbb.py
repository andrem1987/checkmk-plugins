#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rulesets (Setup > Services > Service monitoring rules) for the BigBlueButton checks."""

from cmk.rulesets.v1 import Help, Label, Title
from cmk.rulesets.v1.form_specs import (
    BooleanChoice,
    DefaultValue,
    DictElement,
    Dictionary,
    Integer,
    LevelDirection,
    ServiceState,
    SimpleLevels,
    TimeMagnitude,
    TimeSpan,
)
from cmk.rulesets.v1.rule_specs import CheckParameters, HostCondition, Topic


def _count_levels(title, warn, crit, unit=""):
    return SimpleLevels(
        title=title,
        form_spec_template=Integer(unit_symbol=unit),
        level_direction=LevelDirection.UPPER,
        prefill_fixed_levels=DefaultValue((warn, crit)),
    )


def _time_levels(title, warn, crit, magnitudes, direction=LevelDirection.UPPER):
    return SimpleLevels(
        title=title,
        form_spec_template=TimeSpan(displayed_magnitudes=magnitudes),
        level_direction=direction,
        prefill_fixed_levels=DefaultValue((warn, crit)),
    )


_SEC_MS = [TimeMagnitude.SECOND, TimeMagnitude.MILLISECOND]
_HOURS = [TimeMagnitude.HOUR, TimeMagnitude.MINUTE]
_DAYS = [TimeMagnitude.DAY]


# ----------------------------------------------------------------------

def _meetings_form():
    return Dictionary(
        title=Title("BigBlueButton meetings"),
        help_text=Help("Upper levels for the totals over all meetings of the "
                       "BigBlueButton server (as returned by the getMeetings API call)."),
        elements={
            "meetings": DictElement(parameter_form=_count_levels(
                Title("Number of meetings"), 20, 40)),
            "participants": DictElement(parameter_form=_count_levels(
                Title("Number of participants"), 200, 300)),
            "moderators": DictElement(parameter_form=_count_levels(
                Title("Number of moderators"), 50, 100)),
            "voice": DictElement(parameter_form=_count_levels(
                Title("Number of participants with audio"), 150, 250)),
            "listeners": DictElement(parameter_form=_count_levels(
                Title("Number of listen-only participants"), 150, 250)),
            "videos": DictElement(parameter_form=_count_levels(
                Title("Number of webcams"), 50, 100)),
            "largest_meeting": DictElement(parameter_form=_count_levels(
                Title("Participants in the largest meeting"), 100, 150)),
            "api_response_time": DictElement(parameter_form=_time_levels(
                Title("API response time"), 2.0, 5.0, _SEC_MS)),
            "exclude_breakouts": DictElement(parameter_form=BooleanChoice(
                title=Title("Do not count breakout rooms as meetings"),
                label=Label("Count main rooms only"),
                prefill=DefaultValue(False),
            )),
            "api_error_state": DictElement(parameter_form=ServiceState(
                title=Title("State if the API call fails"),
                prefill=DefaultValue(ServiceState.CRIT),
            )),
        },
    )


rule_spec_bbb_meetings = CheckParameters(
    name="bbb_meetings",
    title=Title("BigBlueButton meetings"),
    topic=Topic.APPLICATIONS,
    parameter_form=_meetings_form,
    condition=HostCondition(),
)


# ----------------------------------------------------------------------

def _recordings_form():
    return Dictionary(
        title=Title("BigBlueButton recording processing"),
        help_text=Help("Levels for the recording pipeline as reported by the "
                       "getRecordingProcessingInfo API call (BigBlueButton 4.0.5 and newer)."),
        elements={
            "queued": DictElement(parameter_form=_count_levels(
                Title("Queued recordings"), 10, 20)),
            "failed": DictElement(parameter_form=_count_levels(
                Title("Failed recordings"), 1, 10)),
            "oldest_queued_age": DictElement(parameter_form=_time_levels(
                Title("Age of the oldest queued job"), 3600.0, 4 * 3600.0, _HOURS)),
            "oldest_running_age": DictElement(parameter_form=_time_levels(
                Title("Runtime of the oldest running step"), 3 * 3600.0, 8 * 3600.0, _HOURS)),
        },
    )


rule_spec_bbb_recordings = CheckParameters(
    name="bbb_recordings",
    title=Title("BigBlueButton recording processing"),
    topic=Topic.APPLICATIONS,
    parameter_form=_recordings_form,
    condition=HostCondition(),
)


# ----------------------------------------------------------------------

def _coturn_form():
    return Dictionary(
        title=Title("Coturn TURN/STUN server"),
        elements={
            "service_inactive_state": DictElement(parameter_form=ServiceState(
                title=Title("State if the systemd service is not active"),
                prefill=DefaultValue(ServiceState.CRIT),
            )),
            "service_disabled_state": DictElement(parameter_form=ServiceState(
                title=Title("State if the service is not enabled at boot"),
                prefill=DefaultValue(ServiceState.WARN),
            )),
            "test_failed_state": DictElement(parameter_form=ServiceState(
                title=Title("State if a STUN/TURN/TLS test fails"),
                prefill=DefaultValue(ServiceState.CRIT),
            )),
            "stun_rtt": DictElement(parameter_form=_time_levels(
                Title("STUN response time (UDP)"), 0.5, 1.0, _SEC_MS)),
            "turn_allocate_time": DictElement(parameter_form=_time_levels(
                Title("Duration of the TURN allocation"), 1.0, 2.0, _SEC_MS)),
            "cert_days": DictElement(parameter_form=_time_levels(
                Title("Remaining validity of the TLS certificate"),
                30 * 86400.0, 14 * 86400.0, _DAYS, LevelDirection.LOWER)),
        },
    )


rule_spec_bbb_coturn = CheckParameters(
    name="bbb_coturn",
    title=Title("Coturn TURN/STUN server"),
    topic=Topic.APPLICATIONS,
    parameter_form=_coturn_form,
    condition=HostCondition(),
)
