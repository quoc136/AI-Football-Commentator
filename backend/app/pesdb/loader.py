
import struct

from pathlib import Path
from collections import defaultdict


PROJECT_ROOT = Path(__file__).resolve().parents[3]

DATABASE_DIR = PROJECT_ROOT / "pesdb" / "decoded"

STADIUM_RECORD_SIZE = 392
REQUIRED_FILES = ("Coach.raw", "Player.raw", "Team.raw", "PlayerAssignment.raw", "Tactics.raw", "TacticsFormation.raw")


class PESDatabase:

    def __init__(self, database_dir=DATABASE_DIR):

        self.database_dir = Path(database_dir)

        self.players = {}
        self.teams = {}
        self.coaches = {}
        self.rosters = defaultdict(list)
        self.tactics = defaultdict(list)
        self.formations = defaultdict(list)
        self.stadiums: dict[int, dict] = {}

    @staticmethod
    def decode_string(data):

        raw = data.split(b"\x00", 1)[0]

        try:
            return raw.decode("utf-8").strip()
        except UnicodeDecodeError:
            return raw.decode(
                "cp1252", errors="replace"
            ).strip()

    def read_records(self, filename, record_size):

        path = self.database_dir / filename

        data = path.read_bytes()

        if len(data) % record_size != 0:
            raise ValueError(
                f"Invalid record size: {filename}"
            )

        for offset in range(0, len(data), record_size):

            yield data[offset:offset + record_size]

    # ==============================================
    # COACH
    # ==============================================

    def load_coaches(self):

        self.coaches.clear()

        for record in self.read_records(
            "Coach.raw", 100
        ):

            coach_id, field2 = struct.unpack_from(
                "<II", record, 0
            )

            self.coaches[coach_id] = {
                "coach_id": coach_id,
                "name": self.decode_string(
                    record[8:54]
                ),
                "field2": field2
            }

    # ==============================================
    # PLAYER
    # ==============================================

    def load_players(self):

        self.players.clear()

        for record in self.read_records(
            "Player.raw", 312
        ):

            player_id = struct.unpack_from(
                "<I", record, 8
            )[0]

            self.players[player_id] = {
                "player_id": player_id,
                "name": self.decode_string(
                    record[0x44:0x81]
                )
            }

    # ==============================================
    # TEAM
    # ==============================================

    def load_teams(self):

        self.teams.clear()

        for record in self.read_records(
            "Team.raw", 1532
        ):

            coach_id = struct.unpack_from(
                "<I", record, 0
            )[0]

            team_id = struct.unpack_from(
                "<I", record, 8
            )[0]

            self.teams[team_id] = {
                "team_id": team_id,
                "name": self.decode_string(
                    record[0x170:0x1B0]
                ),
                "coach_id": coach_id
            }

    # ==============================================
    # PLAYER ASSIGNMENT
    # ==============================================

    def load_assignments(self):

        self.rosters.clear()

        for record in self.read_records(
            "PlayerAssignment.raw", 16
        ):

            assignment_id, player_id, team_id, packed = (
                struct.unpack("<IIII", record)
            )

            roster_index = packed >> 10

            jersey_number = (packed & 0x3FF) + 1

            self.rosters[team_id].append({
                "assignment_id": assignment_id,
                "player_id": player_id,
                "roster_index": roster_index,
                "jersey_number": jersey_number
            })

        for roster in self.rosters.values():

            roster.sort(
                key=lambda item: item["roster_index"]
            )

    # ==============================================
    # TACTICS
    # ==============================================

    def load_tactics(self):

        self.tactics.clear()

        for record in self.read_records(
            "Tactics.raw", 12
        ):

            tactics_id, team_id, packed = (
                struct.unpack("<III", record)
            )

            self.tactics[team_id].append({
                "tactics_id": tactics_id,
                "packed": packed
            })

    # ==============================================
    # FORMATION
    # ==============================================

    def load_formations(self):

        self.formations.clear()

        for record in self.read_records(
            "TacticsFormation.raw", 12
        ):

            tactics_id, role_code, packed = (
                struct.unpack("<III", record)
            )

            index = packed >> 16

            self.formations[tactics_id].append({
                "index": index,
                "block": index // 16,
                "slot": index % 16,
                "role_code": role_code,
                "b0": packed & 0xFF,
                "b1": (packed >> 8) & 0xFF
            })

        for formation in self.formations.values():

            formation.sort(
                key=lambda item: item["index"]
            )

    # ==============================================
    # LOAD ALL DATABASES
    # ==============================================

    def load(self):

        missing = [name for name in REQUIRED_FILES if not (self.database_dir / name).is_file()]
        if missing:
            raise FileNotFoundError(f"Local game database missing in {self.database_dir}: {', '.join(missing)}. See docs/INSTALLATION.md; use python -m app.demo for offline development.")

        self.load_coaches()
        self.load_players()
        self.load_teams()
        self.load_assignments()
        self.load_tactics()
        self.load_formations()
        self.load_stadiums()

        return self

    # ==============================================
    # GET TEAM INFORMATION
    # ==============================================

    def get_team(self, team_id):

        team = self.teams.get(team_id)

        if team is None:
            return None

        coach = self.coaches.get(
            team["coach_id"]
        )

        players = []

        for assignment in self.rosters.get(
            team_id, []
        ):

            player = self.players.get(
                assignment["player_id"]
            )

            players.append({
                **assignment,
                "name": (
                    player["name"]
                    if player else None
                )
            })

        tactics = []

        for tactic in self.tactics.get(team_id, []):

            tactics.append({
                **tactic,
                "formation": self.formations.get(
                    tactic["tactics_id"], []
                )
            })

        return {
            **team,
            "coach": coach,
            "roster": players,
            "tactics": tactics
        }

    def statistics(self):

        return {
            "players": len(self.players),
            "teams": len(self.teams),
            "coaches": len(self.coaches),
            "teams_with_rosters": len(self.rosters),
            "assignments": sum(
                len(r) for r in self.rosters.values()
            ),
            "tactics": sum(
                len(t) for t in self.tactics.values()
            ),
            "formation_groups": len(self.formations),
            "formation_records": sum(
                len(f) for f in self.formations.values()
            ),
            "stadiums": len(self.stadiums),
        }
    
    def get_stadium(self, stadium_id: int):

        return self.stadiums.get(stadium_id)
    

    def load_stadiums(self):

        self.stadiums.clear()

        path = self.database_dir / "Stadium.raw"

        # Stadium database is optional.
        if not path.exists():
            return

        data = path.read_bytes()

        if len(data) % STADIUM_RECORD_SIZE != 0:
            raise ValueError(
                "Invalid Stadium.raw record size"
            )

        for offset in range(
            0, len(data), STADIUM_RECORD_SIZE
        ):

            record = data[
                offset:offset + STADIUM_RECORD_SIZE
            ]

            stadium_id = int.from_bytes(
                record[4:6],
                byteorder="little"
            )

            name = record[189:370].split(
                b"\x00", 1
            )[0].decode("utf-8").strip()

            is_valid_name = bool(name) and (
                name.lower() != "for production"
                and not name.lower().startswith("st_")
            )

            self.stadiums[stadium_id] = {
                "stadium_id": stadium_id,
                "name": name if is_valid_name else None
            }



