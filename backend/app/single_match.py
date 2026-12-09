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

"""Single active match consumer; no historical replay or handshake."""
import json
import time
from pathlib import Path
from copy import deepcopy
from .lifecycle_stream import LifecycleStream
from .prematch_scene import PrematchScene
from .commentary_memory import CommentaryMemory
from .commentary_scheduler import CommentaryScheduler
from .match_metadata import MatchMetadata
from .full_roster_cache import FullRosterCache
from .player_profile_resolver import PlayerProfileResolver
from .realtime_native_reader import RealtimeNativeReader
from .realtime_event_processor import RealtimeEventProcessor


class SingleMatch:
    def __init__(self, runtime, profiles, timeout=5, clock=time.monotonic, metadata=None, knowledge=None):
        self.root = Path(runtime)
        self.prematch_scene = PrematchScene(self.root)
        self.intro_ready = False
        self.profiles = profiles
        self.timeout, self.clock = timeout, clock
        self.token = None
        self.last_change = None
        self.match_id = self.reader = self.processor = None
        self.blocked = None
        self.status = 'WAITING'
        self.lifecycle = None
        self.lifecycle_events = []
        self.final_statistics = None
        self.lifecycle_error = None
        self.metadata = metadata if metadata is not None else MatchMetadata()
        self.knowledge = knowledge
        self.commentary_memory = CommentaryMemory()
        self.commentary_scheduler = CommentaryScheduler(self.commentary_memory, clock=clock)
        self.teams = None
        self.final_complete = None
        self.final_lineup = None
        self.final_players = None
        self._snapshot_processor = None
        self._snapshot_cache = {}
        self._knowledge_context_key = None
        self._pending_delta = None

    def clear(self):
        self._pending_delta = None
        self.reader = self.processor = None
        self._snapshot_processor = None
        self._snapshot_cache.clear()

    def _snapshot(self, name):
        if self._snapshot_processor is not self.processor:
            self._snapshot_cache.clear()
            self._snapshot_processor = self.processor
        if name not in self._snapshot_cache:
            method = getattr(self.processor, name)
            self._snapshot_cache[name] = method(allow_observed_candidates=True) if name == "player_statistics" else method()
        return deepcopy(self._snapshot_cache[name])

    def state(self):
        d = json.loads((self.root / 'match.json').read_text(encoding='utf-8'))
        if not isinstance(d['match_id'], str) or type(d['heartbeat']) is not int or d['status'] not in ('RESETTING','READY','PAUSED','ENDED','ERROR'):
            raise ValueError('Invalid state')
        return d

    @staticmethod
    def identity(d):
        return tuple(d[k] for k in ('match_id','status','home_team','away_team'))

    def context(self):
        lifecycle = self.lifecycle.snapshot() if self.lifecycle else None
        return dict(match_id=self.match_id, session_status=self.status,
                    lifecycle=lifecycle, intro_ready=self.intro_ready,
                    metadata=self.metadata.context(*self.teams, lifecycle) if self.teams else None,
                    statistics=self._snapshot("match_statistics") if self.processor else self.final_statistics,
                    lineup=self._snapshot("lineup_snapshot") if self.processor else self.final_lineup,
                    players=self._snapshot("player_statistics") if self.processor else self.final_players,
                    lifecycle_error=self.lifecycle_error,
                    final_statistics_complete=self.final_complete,
                    commentary_memory=self.commentary_memory.snapshot(),
                    knowledge=self.knowledge.snapshot() if self.knowledge else [])

    def poll(self):
        delta = self._poll_with_lifecycle()
        self.commentary_memory.sync(self.match_id if self.status in ('READY', 'PAUSED', 'RETRYING', 'ENDED') else None)
        life = self.lifecycle.snapshot() if self.lifecycle else None
        self.intro_ready = bool(self.status in ("READY", "RETRYING") and (life or {}).get("phase") == "PRE_MATCH" and self.prematch_scene.check(self.match_id))
        changed = isinstance(delta, dict) and bool(delta.get("upserts") or delta.get("removed"))
        key = (self.match_id, self.status, (life or {}).get("phase"))
        refresh = changed or key != self._knowledge_context_key
        self._knowledge_context_key = key
        if self.knowledge:
            metadata = self.metadata.context(*self.teams, life) if self.teams else None
            lineup = self._snapshot("lineup_snapshot") if self.processor and refresh and self.status == "READY" else None
            self.knowledge.update(self.match_id, self.status, metadata, lineup,
                                  phase=(life or {}).get("phase"),
                                  events=delta.get("upserts", ()) if isinstance(delta, dict) else (),
                                  players=self._snapshot("player_statistics") if self.processor and refresh and self.status == "READY" else None)
        self.commentary_scheduler.sync(dict(match_id=self.match_id, session_status=self.status,
            lifecycle=life, lifecycle_error=self.lifecycle_error, intro_ready=self.intro_ready), delta)
        return delta

    def next_commentary(self):
        if self.commentary_scheduler.inflight or self.commentary_scheduler.suspended:
            return None
        return self.commentary_scheduler.next(self.context())

    def commentary_is_current(self, match_id, token):
        return self.commentary_scheduler.is_current(match_id, token)

    def commentary_playback_state(self, match_id, token):
        return self.commentary_scheduler.playback_state(match_id, token)

    def finish_commentary(self, match_id, token, delivered, text=''):
        return self.commentary_scheduler.finish(match_id, token, delivered, text)

    def _poll_with_lifecycle(self):
        previous_id = self.match_id
        previous_processor = self.processor
        previous_reader = self.reader
        self.lifecycle_events = []
        delta = self._poll_native()
        if previous_id != self.match_id:
            self.lifecycle = None
            self.final_statistics = None
            self.final_complete = self.final_lineup = self.final_players = self.teams = None
            self.lifecycle_error = None
        if self.status not in ('READY', 'PAUSED', 'ENDED') or self.blocked == self.match_id or not self.match_id:
            if self.status in ('WAITING', 'ERROR', 'RESETTING'):
                self.lifecycle = None
                self.final_statistics = None
                self.final_complete = self.final_lineup = self.final_players = self.teams = None
            return delta
        try:
            before = self.state()
            if before['match_id'] != self.match_id or before['status'] != self.status:
                return []
            self.teams = (before['home_team'], before['away_team'])
            stream = self.lifecycle or LifecycleStream(self.root/'lifecycle.jsonl', self.match_id, self.metadata.stadium_resolver)
            observations, size = stream.read()
            if self.identity(self.state()) != self.identity(before):
                return []
            self.lifecycle_events = stream.commit(observations, size)
            self.lifecycle = stream
            self.lifecycle_error = None
            snapshot = stream.snapshot()
            if self.status == 'ENDED':
                if snapshot and snapshot['phase'] in ('FULL_TIME', 'POST_MATCH'):
                    if previous_id == self.match_id and previous_processor:
                        # Only a sealed producer count can prove final capture completeness.
                        self.final_complete = False
                        expected = before.get('final_records')
                        if type(expected) is int and expected >= 0 and previous_reader:
                            while previous_reader.next_sequence - 1 < expected:
                                batch = previous_reader.poll()
                                if self.identity(self.state()) != self.identity(before):
                                    self.lifecycle = None
                                    self.teams = None
                                    return []
                                if not batch:
                                    break
                                previous_processor.feed(batch)
                            self.final_complete = previous_reader.next_sequence - 1 == expected
                        if self.identity(self.state()) != self.identity(before):
                            self.lifecycle = None
                            self.teams = None
                            self.final_complete = None
                            return []
                        self.final_statistics = previous_processor.match_statistics()
                        self.final_lineup = previous_processor.lineup_snapshot()
                        self.final_players = previous_processor.player_statistics(allow_observed_candidates=True)
                else:
                    self.final_statistics = None
                    self.final_complete = self.final_lineup = self.final_players = None
                    if snapshot and snapshot['phase'] not in ('ABORTED',):
                        self.lifecycle = None
        except FileNotFoundError:
            self.lifecycle_error = 'Lifecycle journal unavailable'
        except (OSError, ValueError, RuntimeError) as exc:
            self.lifecycle_error = str(exc)
            if self.status == 'ENDED' and self.final_statistics is None:
                self.final_complete = False
        return delta

    def _poll_native(self):
        checkpoint = None
        try:
            d = self.state()
            token = (d['match_id'], d['heartbeat'])
            now = self.clock()
            if not d['match_id']:
                self.clear()
                self.match_id = ''
                self.blocked = None
                self.token = self.last_change = None
                self.status = 'WAITING'
                return []
            if d['match_id'] != self.match_id:
                self.clear()
                self.match_id, self.blocked = d['match_id'], None
                self.token, self.last_change = token, None
            elif token != self.token:
                self.token, self.last_change = token, now
            if self.last_change is None or now-self.last_change > self.timeout:
                self.clear(); self.status = 'WAITING'; self.blocked = self.match_id if self.last_change is not None else self.blocked; return []
            self.status = d['status']
            if self.status in ('RESETTING','ENDED','ERROR'):
                self.clear(); return []
            if self.blocked == self.match_id:
                self.status = 'ERROR'; return []
            if self.status == 'PAUSED':
                return []
            if self._pending_delta is not None:
                pending = self._pending_delta
                self._pending_delta = None
                return pending
            if not self.reader:
                r = json.loads((self.root/'prematch_roster.json').read_text(encoding='utf-8'))
                if r['schema_version'] != 2 or r['match_id'] != self.match_id or (r['home_team'],r['away_team']) != (d['home_team'],d['away_team']):
                    raise ValueError('Roster generation mismatch')
                rows = r['rows']
                if len(rows)!=80 or {(x['team'],x['slot']) for x in rows}!={(t,s) for t in (0,1) for s in range(40)}:
                    raise ValueError('Incomplete roster')
                roster = FullRosterCache(1,d['home_team'],d['away_team'],rows,r['starting_xi'],self.profiles)
                self.reader = RealtimeNativeReader(self.root/'native_events.bin')
                self.processor = RealtimeEventProcessor(roster=roster)
            offset, sequence = self.reader.offset, self.reader.next_sequence
            checkpoint = (self.reader, offset, sequence)
            batch = self.reader.poll()
            after = self.state()
            if self.identity(after) != self.identity(d):
                if after['match_id'] == self.match_id and after['status'] == 'PAUSED':
                    self.reader.offset, self.reader.next_sequence = offset, sequence
                    self.status = 'PAUSED'
                else:
                    self.clear(); self.status='WAITING'
                return []
            if batch:
                delta = self.processor.feed(batch)
                if delta.get("upserts") or delta.get("removed"):
                    self._snapshot_cache.clear()
                checkpoint = None
                self._pending_delta = delta
                after = self.state()
                if self.identity(after) != self.identity(d):
                    if after['match_id'] == self.match_id and after['status'] == 'PAUSED':
                        self.status = 'PAUSED'
                    else:
                        self.clear(); self.status='WAITING'
                    return []
                self._pending_delta = None
                return delta
            return []
        except (PermissionError, FileNotFoundError, json.JSONDecodeError) as exc:
            # A state replacement may briefly deny access on Windows.
            # Do not consume an unverified batch or permanently block this match.
            if checkpoint is not None:
                reader, offset, sequence = checkpoint
                reader.offset, reader.next_sequence = offset, sequence
            if self.last_change is not None and self.clock()-self.last_change > self.timeout:
                self.clear(); self.blocked = self.match_id
            self.status = 'WAITING' if self.reader is None else 'RETRYING'
            return []
        except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
            self.clear(); self.status='ERROR'; self.blocked=self.match_id
            print(f'READ_ERROR {exc}',flush=True)
            return []


def main():
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--runtime',default='../runtime')
    p.add_argument('--knowledge', action='store_true', help='Deprecated compatibility flag; no external knowledge fetching')
    p.add_argument("--native-audio", action="store_true")
    p.add_argument("--ai-config", default="config/ai_config.json")
    p.add_argument("--confirm-free-tier", action="store_true")
    args=p.parse_args()
    if args.native_audio and not args.confirm_free_tier: p.error("Verify provider quota before enabling audio")
    knowledge=None
    if args.knowledge: print('KNOWLEDGE_DISABLED: model-native storytelling', flush=True)
    engine=SingleMatch(args.runtime,PlayerProfileResolver(),knowledge=knowledge)
    previous=None
    try:
        if args.native_audio:
            import asyncio
            from .live_commentary import run
            asyncio.run(run(engine, args.ai_config))
            return
        while True:
            engine.poll()
            current=(engine.match_id,engine.status,engine.reader.next_sequence-1 if engine.reader else 0)
            if current!=previous:
                print(f'MATCH={current[0]} STATUS={current[1]} RECORDS={current[2]}',flush=True)
                if engine.processor:
                    print(json.dumps(engine.processor.match_statistics()),flush=True)
                previous=current
            if engine.lifecycle_events:
                print(json.dumps([e.model_dump(mode="json") for e in engine.lifecycle_events]),flush=True)
            time.sleep(.1)
    except KeyboardInterrupt:
        pass
    finally:
        if knowledge: knowledge.close()

if __name__=='__main__': main()
