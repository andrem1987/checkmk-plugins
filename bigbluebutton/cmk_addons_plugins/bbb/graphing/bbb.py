#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Metrics, graphs and perf-o-meters for the BigBlueButton checks."""

from cmk.graphing.v1 import Title
from cmk.graphing.v1.graphs import Graph, MinimalRange
from cmk.graphing.v1.metrics import Color, DecimalNotation, Metric, TimeNotation, Unit
from cmk.graphing.v1.perfometers import Closed, FocusRange, Open, Perfometer

UNIT_COUNT = Unit(DecimalNotation(""))
UNIT_TIME = Unit(TimeNotation())

# --- meetings ------------------------------------------------------------
metric_bbb_meetings = Metric(name="bbb_meetings", title=Title("Meetings"),
                             unit=UNIT_COUNT, color=Color.BLUE)
metric_bbb_breakout_rooms = Metric(name="bbb_breakout_rooms", title=Title("Breakout rooms"),
                                   unit=UNIT_COUNT, color=Color.LIGHT_BLUE)
metric_bbb_recording_meetings = Metric(name="bbb_recording_meetings",
                                       title=Title("Meetings being recorded"),
                                       unit=UNIT_COUNT, color=Color.RED)
metric_bbb_participants = Metric(name="bbb_participants", title=Title("Participants"),
                                 unit=UNIT_COUNT, color=Color.GREEN)
metric_bbb_moderators = Metric(name="bbb_moderators", title=Title("Moderators"),
                               unit=UNIT_COUNT, color=Color.ORANGE)
metric_bbb_voice_participants = Metric(name="bbb_voice_participants",
                                       title=Title("Participants with audio"),
                                       unit=UNIT_COUNT, color=Color.PURPLE)
metric_bbb_listeners = Metric(name="bbb_listeners", title=Title("Listen-only participants"),
                              unit=UNIT_COUNT, color=Color.LIGHT_PURPLE)
metric_bbb_videos = Metric(name="bbb_videos", title=Title("Webcams"),
                           unit=UNIT_COUNT, color=Color.YELLOW)
metric_bbb_largest_meeting = Metric(name="bbb_largest_meeting",
                                    title=Title("Participants in the largest meeting"),
                                    unit=UNIT_COUNT, color=Color.DARK_GREEN)
metric_bbb_api_response_time = Metric(name="bbb_api_response_time",
                                      title=Title("BigBlueButton API response time"),
                                      unit=UNIT_TIME, color=Color.CYAN)

graph_bbb_meetings = Graph(
    name="bbb_meetings",
    title=Title("BigBlueButton meetings"),
    simple_lines=["bbb_meetings", "bbb_breakout_rooms", "bbb_recording_meetings"],
    minimal_range=MinimalRange(0, 5),
)
graph_bbb_participants = Graph(
    name="bbb_participants",
    title=Title("BigBlueButton participants"),
    simple_lines=["bbb_participants", "bbb_moderators", "bbb_largest_meeting"],
    minimal_range=MinimalRange(0, 10),
)
graph_bbb_media = Graph(
    name="bbb_media",
    title=Title("BigBlueButton audio and webcams"),
    simple_lines=["bbb_voice_participants", "bbb_listeners", "bbb_videos"],
    minimal_range=MinimalRange(0, 10),
)

perfometer_bbb_participants = Perfometer(
    name="bbb_participants",
    focus_range=FocusRange(Closed(0), Open(200)),
    segments=["bbb_participants"],
)

# --- recordings ----------------------------------------------------------
metric_bbb_rec_queued = Metric(name="bbb_rec_queued", title=Title("Recordings queued"),
                               unit=UNIT_COUNT, color=Color.BLUE)
metric_bbb_rec_running = Metric(name="bbb_rec_running", title=Title("Recordings processing"),
                                unit=UNIT_COUNT, color=Color.GREEN)
metric_bbb_rec_failed = Metric(name="bbb_rec_failed", title=Title("Recordings failed"),
                               unit=UNIT_COUNT, color=Color.RED)

graph_bbb_recordings = Graph(
    name="bbb_recordings",
    title=Title("BigBlueButton recording processing"),
    simple_lines=["bbb_rec_queued", "bbb_rec_running", "bbb_rec_failed"],
    minimal_range=MinimalRange(0, 5),
)

# --- coturn --------------------------------------------------------------
metric_bbb_stun_rtt = Metric(name="bbb_stun_rtt", title=Title("STUN response time"),
                             unit=UNIT_TIME, color=Color.BLUE)
metric_bbb_turn_allocate_time = Metric(name="bbb_turn_allocate_time",
                                       title=Title("TURN allocation time"),
                                       unit=UNIT_TIME, color=Color.GREEN)
metric_bbb_turn_cert_validity = Metric(name="bbb_turn_cert_validity",
                                       title=Title("TURN TLS certificate validity"),
                                       unit=UNIT_TIME, color=Color.ORANGE)

graph_bbb_coturn = Graph(
    name="bbb_coturn",
    title=Title("Coturn response times"),
    simple_lines=["bbb_stun_rtt", "bbb_turn_allocate_time"],
)

perfometer_bbb_stun_rtt = Perfometer(
    name="bbb_stun_rtt",
    focus_range=FocusRange(Closed(0), Open(0.2)),
    segments=["bbb_stun_rtt"],
)
