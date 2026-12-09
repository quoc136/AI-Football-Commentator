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

"""Single-match test bridge. Explicit capture pairing is required."""
import json
from pathlib import Path
from .full_roster_cache import FullRosterCache
from .player_profile_resolver import PlayerProfileResolver


def load_roster(path, profiles, home_team, away_team):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    if data['schema_version'] != 1 or (data['home_team'], data['away_team']) != (home_team, away_team):
        raise ValueError('Roster schema or team mismatch')
    rows = data['rows']
    if len(rows) != 80 or {(r['team'], r['slot']) for r in rows} != {(t,s) for t in (0,1) for s in range(40)}:
        raise ValueError('Incomplete roster')
    return FullRosterCache(1, home_team, away_team, rows, data['starting_xi'], profiles)


def main():
    import argparse
    import time
    from .realtime_native_reader import RealtimeNativeReader
    from .realtime_event_processor import RealtimeEventProcessor
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('roster'); p.add_argument('--home', type=int, required=True); p.add_argument('--away', type=int, required=True)
    p.add_argument('--capture'); p.add_argument('--once', action='store_true'); p.add_argument('--output')
    args = p.parse_args()
    profiles = PlayerProfileResolver()
    while True:
        try:
            roster = load_roster(args.roster, profiles, args.home, args.away)
            break
        except (FileNotFoundError, json.JSONDecodeError):
            if args.once: raise
            time.sleep(.2)
    print(f'ROSTER_READY PLAYERS={len(roster)}', flush=True)
    if not args.capture: return
    reader = RealtimeNativeReader(args.capture)
    processor = RealtimeEventProcessor(roster=roster)
    try:
        while True:
            batch = reader.poll()
            if batch:
                processor.feed(batch)
                print(f'RECORDS={reader.next_sequence-1}', flush=True)
            elif args.once: break
            else: time.sleep(.1)
    except KeyboardInterrupt: pass
    result = dict(lineup=processor.lineup_snapshot(), statistics=processor.match_statistics(), raw_pass_statistics=processor.pass_statistics(), players=processor.player_statistics(allow_observed_candidates=True), events=processor.snapshot())
    if args.output: Path(args.output).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result['statistics']),flush=True)

if __name__ == '__main__': main()
