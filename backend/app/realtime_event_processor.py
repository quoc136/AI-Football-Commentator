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

"""V1.0 provisional streaming projection; not an append-only API publisher."""
from copy import deepcopy
import struct
if __package__:
    from .active_lineup_manager import ActiveLineupManager
    from .player_match_statistics import build_player_statistics
    from .pass_statistics import PassStatistics
    from .unified_event_decoder import RECORD, decode_unified_events
else:
    from active_lineup_manager import ActiveLineupManager
    from player_match_statistics import build_player_statistics
    from pass_statistics import PassStatistics
    from unified_event_decoder import RECORD, decode_unified_events

class RealtimeEventProcessor:
    def __init__(self, goalkeeper_slots=None, max_records=100000, *, roster=None):
        self._pass_stats = PassStatistics()
        self._data = bytearray()
        self._totals = [[0, 0], [0, 0]]
        self._player_cache = {}
        self._substitutions = None
        self.decode_calls = 0
        self._events = {}
        self.goalkeeper_slots = None if goalkeeper_slots is None else frozenset(goalkeeper_slots)
        self.max_records = max_records
        self._roster = roster
        self._lineup = ActiveLineupManager(roster) if roster is not None else None
        self._lineup_errors = []

    def feed(self, data: bytes):
        """Return provisional upserts and removed keys. Empty batch is a no-op."""
        if not data:
            return {'upserts': [], 'removed': []}
        if len(data) % RECORD.size:
            raise ValueError('Incomplete native record')
        n = len(self._data)//RECORD.size
        if n + len(data)//RECORD.size > self.max_records:
            raise ValueError('Capture limit exceeded; start a new processor for a new capture')
        relevant = False
        raw_passes = []
        for expected, offset in enumerate(range(0, len(data), RECORD.size), n+1):
            sequence, _, code = struct.unpack_from("<QQI", data, offset)
            if sequence != expected:
                raise ValueError('Native sequence gap or duplicate')
            if code == 24:
                raw_passes.append((sequence, code, struct.unpack_from("<I", data, offset + 0x28)[0]))
            relevant |= code in (4, 7, 23, 24, 30, 31, 36, 37, 41, 47)
        # Only these native codes can add or revise normalized events.
        # Keep all other records: adjacency and match boundaries still matter.
        if not relevant:
            self._data.extend(data)
            return {'upserts': [], 'removed': []}
        # Avoid copying the full capture on every relevant batch.
        self._data.extend(data)
        try:
            result = decode_unified_events(self._data, self.goalkeeper_slots)
        finally:
            del self._data[n * RECORD.size:]
        self.decode_calls += 1
        events = result['events']
        substitutions = [e for e in events if e['event_type'] == 'SUBSTITUTION']
        rebuild = substitutions != self._substitutions
        lineup = (ActiveLineupManager(self._roster) if rebuild else self._lineup) if self._roster is not None else None
        errors = [] if rebuild else self._lineup_errors
        if lineup is not None:
            enriched = []
            for event in sorted(events, key=lambda e: e['sequence']):
                if event['match_index'] != lineup.match_index:
                    enriched.append(event)
                    continue
                e = self._roster.enrich_event(event)
                a = e.get('attributes', {})
                if e['event_type'] in ('SHOT_SAVED', 'SHOT_BLOCKED'):
                    defender = self._roster.resolve(a.get('defender_team'), a.get('defender_slot'))
                    if defender:
                        a.update(defender_player_id=defender['player_id'],
                                 defender_player_name=defender.get('name'),
                                 defender_identity_confidence='observed_slot_candidate')
                if rebuild and e['event_type'] == 'SUBSTITUTION':
                    try:
                        lineup.apply(e)
                    except ValueError as exc:
                        errors.append(dict(sequence=e['sequence'], reason=str(exc)))
                if e['event_type'] == 'SUBSTITUTION':
                    a['lineup_validated'] = any(h['sequence']==e['sequence'] for h in lineup.history())
                enriched.append(e)
            events = enriched
        current = {(e['match_index'], e['sequence']): e for e in events}
        delta = {'upserts': [e for k,e in current.items() if self._events.get(k)!=e],
                 'removed': [list(k) for k in self._events if k not in current]}
        # Count only newly accepted raw records, not provisional upserts.
        for sequence, code, side in raw_passes:
            self._pass_stats.process(sequence, code, side)
        changed_old = [self._events[tuple(k)] for k in delta['removed']]
        changed_old.extend(self._events[k] for e in delta['upserts']
                           if (k := (e['match_index'], e['sequence'])) in self._events)
        for e in changed_old:
            self._adjust_totals(e, -1)
        for e in delta['upserts']:
            self._adjust_totals(e, 1)
        # Invalidate only matches whose player-statistics inputs changed.
        affected = {e['match_index'] for e in (*changed_old, *delta['upserts'])
                    if self._affects_player_statistics(e)}
        for key in tuple(self._player_cache):
            if key[0] in affected:
                del self._player_cache[key]
        self._substitutions = substitutions
        self._data.extend(data)
        self._events = current
        self._lineup, self._lineup_errors = lineup, errors
        return deepcopy(delta)

    @staticmethod
    def _affects_player_statistics(e):
        if e.get('phase') not in (1, 3, 5, 7):
            return False
        source, kind = e.get('source'), e['event_type']
        return ((source == 'goal' and kind == 'GOAL') or
                (source == 'shot' and kind.startswith('SHOT_')) or
                (source == 'ball' and kind.startswith('PASS_')) or
                (source == 'foul' and kind == 'FOUL'))

    def pass_statistics(self):
        """Capture-wide raw pass counts; one processor per match capture."""
        return self._pass_stats.get_statistics()

    def _adjust_totals(self, event, sign):
        team = event.get('team')
        if team not in (0, 1) or event.get('phase') not in (1, 3, 5, 7):
            return
        if event.get('source') == 'ball' and event['event_type'].startswith('PASS_'):
            self._totals[0][team] += sign
        if event.get('source') == 'shot' and event['event_type'].startswith('SHOT_'):
            self._totals[1][team] += sign

    def match_statistics(self):
        passes, shots = self._totals
        return {'home': {'passes': passes[0], 'shots': shots[0]},
                'away': {'passes': passes[1], 'shots': shots[1]},
                'total': {'passes': sum(passes), 'shots': sum(shots)}}

    def player_statistics(self, match_index=1, *, allow_observed_candidates=False):
        key = (match_index, allow_observed_candidates)
        if key not in self._player_cache:
            self._player_cache[key] = build_player_statistics(self._events.values(), match_index,
                allow_observed_candidates=allow_observed_candidates)
        return deepcopy(self._player_cache[key])

    def lineup_snapshot(self):
        if self._lineup is None:
            return None
        return dict(match_index=self._lineup.match_index,
                    starting={t: list(self._lineup.starting_slots(t)) for t in (0, 1)},
                    active={t: self._lineup.active_players(t) for t in (0, 1)},
                    starting_players={t: [self._roster.resolve(t, slot) for slot in self._lineup.starting_slots(t)] for t in (0, 1)},
                    substitutions=self._lineup.history(),
                    errors=deepcopy(self._lineup_errors),
                    complete=not self._lineup_errors,
                    identity_confidence='observed_slot_candidate')

    def snapshot(self):
        return deepcopy(list(self._events.values()))

if __name__ == '__main__':
    import argparse, time, json
    from .realtime_native_reader import RealtimeNativeReader
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('capture'); p.add_argument('--once',action='store_true'); p.add_argument('--output')
    args=p.parse_args(); reader=RealtimeNativeReader(args.capture); processor=RealtimeEventProcessor()
    try:
        while True:
            batch=reader.poll()
            if batch:
                delta=processor.feed(batch)
                print(f'RECORDS={reader.next_sequence-1} EVENTS={len(processor.snapshot())} UPSERTS={len(delta["upserts"])} REMOVED={len(delta["removed"])}',flush=True)
            elif args.once: break
            else: time.sleep(.1)
    except KeyboardInterrupt: pass
    print(f"PASS_STATISTICS={json.dumps(processor.pass_statistics())}", flush=True)
    print(f"MATCH_STATISTICS={json.dumps(processor.match_statistics())}", flush=True)
    print(f"PLAYER_STATISTICS={json.dumps(processor.player_statistics(), ensure_ascii=False)}", flush=True)
    if args.output:
        from pathlib import Path
        Path(args.output).write_text(json.dumps({'events':processor.snapshot()},indent=2),encoding='utf-8')
