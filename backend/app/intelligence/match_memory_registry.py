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


from .match_memory import MatchMemory


class MatchMemoryRegistry:

    def __init__(self, max_events=50):

        self.max_events = max_events

        self.memories: dict[str, MatchMemory] = {}

        self.snapshots: dict[str, dict] = {}

        self.current_match_id: str | None = None

    def get_or_create(self, match_id: str) -> MatchMemory:

        if match_id not in self.memories:

            memory = MatchMemory(
                max_events=self.max_events
            )

            memory.reset(match_id)

            self.memories[match_id] = memory

        return self.memories[match_id]

    def get_memory(self, match_id: str):

        return self.memories.get(match_id)

    def get_snapshot(self, match_id: str):

        snapshot = self.snapshots.get(match_id)

        return snapshot.copy() if snapshot else None

    def update_snapshot(self, snapshot: dict):

        match_id = snapshot["match_id"]

        self.get_or_create(match_id)

        self.snapshots[match_id] = snapshot.copy()

        self.current_match_id = match_id

    def add_events(self, match_id: str, events):

        events = list(events)

        for event in events:

            if event.match_id != match_id:

                raise ValueError(
                    "Event match_id does not match"
                )

        memory = self.get_or_create(match_id)

        memory.add_events(events)

    def get_events(self, match_id: str):

        memory = self.get_memory(match_id)

        if memory is None:
            return []

        return memory.get_events()

    def build_context(self, match_id: str):

        memory = self.get_memory(match_id)

        snapshot = self.get_snapshot(match_id)

        if memory is None or snapshot is None:
            return None

        return memory.build_context(snapshot)

    def get_current_context(self):

        if self.current_match_id is None:
            return None

        return self.build_context(
            self.current_match_id
        )

    def reset(self, match_id: str):

        self.memories.pop(match_id, None)

        self.snapshots.pop(match_id, None)

        if self.current_match_id == match_id:

            self.current_match_id = None
