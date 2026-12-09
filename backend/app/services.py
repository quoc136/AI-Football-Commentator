# ============================================================
# AI Football Commentator (AIFC)
# Copyright (c) 2026 Quốc Nguyễn
#
# Project Creator: Quốc Nguyễn
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Licensed under the GNU General Public License,
# version 3 or any later version.
# See LICENSE for details.
# ============================================================


from threading import RLock

from app.pesdb.loader import PESDatabase
from app.lineup.detector import LineupDetector
from app.lifecycle.engine import MatchLifecycleEngine

from app.intelligence.match_memory_registry import (
    MatchMemoryRegistry,
)

from app.intelligence.match_context import (
    MatchContextService,
)

from app.intelligence.stadium_resolver import (
    StadiumResolver,
)

from app.intelligence.own_goal_detector import (
    OwnGoalDetector,
)

from app.intelligence.goal_service import (
    GoalService,
)


# Shared lock for match observation writes.

match_write_lock = RLock()


# PES Database

pes_database = PESDatabase().load()


# Match Memory

match_registry = MatchMemoryRegistry()


# Lineup Intelligence

lineup_detector = LineupDetector(
    database=pes_database
)


# Stadium Intelligence

stadium_resolver = StadiumResolver(
    database=pes_database
)


# Match Lifecycle

lifecycle_engine = MatchLifecycleEngine(
    stadium_resolver=stadium_resolver
)


# Own Goal Intelligence

own_goal_detector = OwnGoalDetector(
    max_clock_gap=5
)


# Goal Service

goal_service = GoalService(
    database=pes_database,
    registry=match_registry,
    own_goal_detector=own_goal_detector,
)


# Unified Match Context

match_context_service = MatchContextService(
    database=pes_database,
    registry=match_registry,
    lineup_detector=lineup_detector,
    lifecycle_engine=lifecycle_engine,
)
