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


import json

from app.pesdb.loader import PESDatabase


db = PESDatabase().load()

print("=" * 80)
print("PES DATABASE LOADER TEST")
print("=" * 80)

print("\nDATABASE STATISTICS")

print(json.dumps(
    db.statistics(),
    indent=4,
    ensure_ascii=False
))

print("\nMANCHESTER UNITED")
print("-" * 80)

team = db.get_team(100)

if team is None:
    raise RuntimeError("Team not found")

print("Team ID:", team["team_id"])
print("Team name:", team["name"])

coach = team["coach"]

print(
    "Coach:",
    coach["name"] if coach else "UNKNOWN"
)

print("Total players:", len(team["roster"]))

print("\nPLAYER ROSTER")
print("-" * 80)

for player in team["roster"]:

    print(
        f"Index={player['roster_index']:2} | "
        f"Shirt={player['jersey_number']:3} | "
        f"ID={player['player_id']:7} | "
        f"{player['name']}"
    )

print("\nTACTICS")
print("-" * 80)

for tactic in team["tactics"]:

    print(
        f"Tactics ID={tactic['tactics_id']} | "
        f"Formation records="
        f"{len(tactic['formation'])}"
    )

    for block in range(3):

        records = [
            record
            for record in tactic["formation"]
            if record["block"] == block
        ]

        print(f"  Block {block}: {len(records)} slots")

print("\nTEST COMPLETE")
