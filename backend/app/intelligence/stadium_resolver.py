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


import re


class StadiumResolver:

    def __init__(self, database):

        self.database = database

    @staticmethod
    def normalize_name(
        name: str | None
    ) -> str | None:

        if not isinstance(name, str):
            return None

        name = name.strip()

        if not name:
            return None

        normalized = name.lower()

        invalid_names = {
            "nil",
            "none",
            "null",
            "unknown",
            "for production"
        }

        if normalized in invalid_names:
            return None

        if re.fullmatch(r"st_\d+", normalized):
            return None

        return name

    def resolve(
        self,
        game_stadium_id: int | None = None,
        server_stadium_id: str | None = None,
        server_stadium_name: str | None = None,
        server_stadium_path: str | None = None,
        allow_database_fallback: bool = False
    ) -> dict:

        result = {
            "game_stadium_id": game_stadium_id,
            "server_stadium_id": server_stadium_id,
            "name": None,
            "path": server_stadium_path,
            "source": None
        }

        # Priority 1: Stadium Server
        server_name = self.normalize_name(
            server_stadium_name
        )

        if server_name is not None:

            result["name"] = server_name
            result["source"] = "stadium_server"

            return result

        # Priority 2: PES Database
        if (
            allow_database_fallback
            and game_stadium_id is not None
        ):

            stadium = self.database.get_stadium(
                game_stadium_id
            )

            if stadium is not None:

                database_name = self.normalize_name(
                    stadium.get("name")
                )

                if database_name is not None:

                    result["name"] = database_name
                    result["source"] = "pesdb"

        # Priority 3: Unknown stadium
        return result
