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


import struct
import sys
from pathlib import Path

from app.pass_statistics import PassStatistics

RECORD_SIZE = 816

OFFSET_SEQUENCE = 0x00
OFFSET_EVENT_CODE = 0x10
OFFSET_TEAM_SIDE = 0x28


def analyze_file(file_path):

    data = Path(file_path).read_bytes()

    if len(data) % RECORD_SIZE != 0:
        raise ValueError("Invalid record size")

    stats = PassStatistics()
    record_count = len(data) // RECORD_SIZE

    print("=" * 60)
    print("NATIVE PASS STATISTICS")
    print("=" * 60)

    print(f"File: {file_path}")
    print(f"Records: {record_count}")
    print()

    for offset in range(0, len(data), RECORD_SIZE):

        record = data[offset:offset + RECORD_SIZE]

        sequence_id = struct.unpack_from(
            "<Q", record, OFFSET_SEQUENCE
        )[0]

        event_code = struct.unpack_from(
            "<I", record, OFFSET_EVENT_CODE
        )[0]

        team_side = struct.unpack_from(
            "<I", record, OFFSET_TEAM_SIDE
        )[0]

        accepted = stats.process(
            sequence_id,
            event_code,
            team_side
        )

        if accepted:
            team = "HOME" if team_side == 0 else "AWAY"

            print(
                f"PASS | Sequence={sequence_id:05d}"
                f" | Team={team}"
            )

    result = stats.get_statistics()

    print()
    print("=" * 60)
    print("FINAL STATISTICS")
    print("=" * 60)

    print(f"Home passes : {result['home_passes']}")
    print(f"Away passes : {result['away_passes']}")
    print(f"Total passes: {result['total_passes']}")


if __name__ == "__main__":

    if len(sys.argv) != 2:
        print("Usage: python verify_pass_statistics.py <bin_file>")
        sys.exit(1)

    analyze_file(sys.argv[1])
