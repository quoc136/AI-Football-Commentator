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


class PlayerAnalyzer:

    @staticmethod
    def analyze(player):
        stats = (
            player.model_dump()
            if hasattr(player, "model_dump")
            else player
        )

        passes_attempted = stats["passes_attempted"]
        passes_completed = stats["passes_completed"]

        shots = stats["shots"]
        shots_on_target = stats["shots_on_target"]

        # Calculate pass accuracy
        pass_accuracy = None

        if passes_attempted > 0:
            pass_accuracy = round(
                passes_completed / passes_attempted * 100,
                2
            )

        # Calculate shot accuracy
        shot_accuracy = None

        if shots > 0:
            shot_accuracy = round(
                shots_on_target / shots * 100,
                2
            )

        observations = []

        if stats["goals"] > 0:
            observations.append(
                f"{stats['player_name']} scored "
                f"{stats['goals']} goal(s)"
            )

        if stats["assists"] > 0:
            observations.append(
                f"{stats['player_name']} made "
                f"{stats['assists']} assist(s)"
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

        if shot_accuracy is not None and shots >= 3:
            if shot_accuracy >= 60:
                observations.append(
                    "Good shot accuracy"
                )
            elif shot_accuracy < 30:
                observations.append(
                    "Low shot accuracy"
                )

        return {
            "player_id": stats["player_id"],
            "player_name": stats["player_name"],
            "team": stats["team"],
            "position": stats["position"],
            "minutes_played": stats["minutes_played"],
            "metrics": {
                "goals": stats["goals"],
                "assists": stats["assists"],
                "pass_accuracy": pass_accuracy,
                "shot_accuracy": shot_accuracy,
                "tackles": stats["tackles"],
                "interceptions": stats["interceptions"]
            },
            "observations": observations
        }
