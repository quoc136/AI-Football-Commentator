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


class TacticalAnalyzer:

    @staticmethod
    def analyze(team_stats):
        stats = (
            team_stats.model_dump()
            if hasattr(team_stats, "model_dump")
            else team_stats
        )

        possession = stats["possession"]

        shots = stats["shots"]
        shots_on_target = stats["shots_on_target"]

        passes_attempted = stats["passes_attempted"]
        passes_completed = stats["passes_completed"]

        pass_accuracy = None

        if passes_attempted > 0:
            pass_accuracy = round(
                passes_completed / passes_attempted * 100,
                2
            )

        observations = []

        if possession >= 60:
            observations.append(
                "High ball possession"
            )
        elif possession <= 40:
            observations.append(
                "Low ball possession"
            )

        if shots >= 10:
            observations.append(
                "High number of shots"
            )

        if shots > 0:
            shot_accuracy = round(
                shots_on_target / shots * 100,
                2
            )

            if shot_accuracy >= 50:
                observations.append(
                    "Good shooting accuracy"
                )

        if pass_accuracy is not None:
            if pass_accuracy >= 85:
                observations.append(
                    "High passing accuracy"
                )
            elif pass_accuracy < 60:
                observations.append(
                    "Low passing accuracy"
                )

        return {
            "match_id": stats["match_id"],
            "team": stats["team"],
            "metrics": {
                "possession": possession,
                "shots": shots,
                "shots_on_target": shots_on_target,
                "pass_accuracy": pass_accuracy
            },
            "observations": observations
        }
