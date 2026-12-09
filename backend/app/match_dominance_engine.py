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


class MatchDominanceEngine:

    def __init__(
        self,
        pass_weight=0.4,
        shot_weight=0.6,
        min_passes=10,
        min_shots=4
    ):
        if pass_weight < 0 or shot_weight < 0:
            raise ValueError("Invalid weights")

        total_weight = pass_weight + shot_weight

        if total_weight <= 0:
            raise ValueError("Weights must be positive")

        self.pass_weight = pass_weight / total_weight
        self.shot_weight = shot_weight / total_weight
        self.min_passes = min_passes
        self.min_shots = min_shots

    @staticmethod
    def ratio(home, away):
        total = home + away

        if total == 0:
            return 0.5

        return home / total

    @staticmethod
    def classify(value):

        if value >= 0.75:
            return "HOME_DOMINANT"

        if value >= 0.60:
            return "HOME_ADVANTAGE"

        if value <= 0.25:
            return "AWAY_DOMINANT"

        if value <= 0.40:
            return "AWAY_ADVANTAGE"

        return "BALANCED"

    def analyze(self, statistics):

        home = statistics["home"]
        away = statistics["away"]

        hp = home["passes"]
        ap = away["passes"]

        hs = home["shots"]
        ass = away["shots"]

        passing_ratio = self.ratio(hp, ap)
        attacking_ratio = self.ratio(hs, ass)

        overall_ratio = (
            passing_ratio * self.pass_weight
            + attacking_ratio * self.shot_weight
        )

        enough_data = (
            hp + ap >= self.min_passes
            or hs + ass >= self.min_shots
        )

        return {
            "passing": {
                "home": round(passing_ratio * 100, 2),
                "away": round(
                    (1 - passing_ratio) * 100, 2
                ),
                "status": (
                    self.classify(passing_ratio)
                    if hp + ap >= self.min_passes
                    else "INSUFFICIENT_DATA"
                )
            },

            "attacking": {
                "home": round(attacking_ratio * 100, 2),
                "away": round(
                    (1 - attacking_ratio) * 100, 2
                ),
                "status": (
                    self.classify(attacking_ratio)
                    if hs + ass >= self.min_shots
                    else "INSUFFICIENT_DATA"
                )
            },

            "overall": {
                "home": round(overall_ratio * 100, 2),
                "away": round(
                    (1 - overall_ratio) * 100, 2
                ),
                "status": (
                    self.classify(overall_ratio)
                    if enough_data
                    else "INSUFFICIENT_DATA"
                )
            },

            "sample_size": {
                "passes": hp + ap,
                "shots": hs + ass
            },

            "enough_data": enough_data,
            "source": "decoded_passes_and_shots",
            "possession": None
        }
