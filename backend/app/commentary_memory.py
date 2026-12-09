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

"""Single-match delivery ledger; owned by the backend orchestration thread."""
from collections import deque
from itertools import count
import sqlite3


class CommentaryMemory:
    SINGLE = frozenset({'greeting','lineup','stadium','rivalry','halftime','analysis','fulltime','secondhalf','kickoff'})
    SUBJECT = frozenset({'coach','player_bio','club_fact','player_performance','event','added_time','story','poetry','phase_transition','extra_analysis','shootout_atmosphere'})

    def __init__(self, history_path=None):
        self._history = None
        self._history_matches = []
        self._history_keys = set()
        if history_path is not None:
            try:
                self._history = sqlite3.connect(str(history_path), timeout=0.1)
                self._history.execute('CREATE TABLE IF NOT EXISTS story_history (match_id TEXT, subject TEXT, PRIMARY KEY(match_id,subject))')
                self._history.commit()
            except sqlite3.Error:
                self._history = None
        self._serial = count(1)
        self.match_id = None
        self._spoken = set()
        self._pending = {}
        self._recent = deque(maxlen=20)

    def sync(self, match_id):
        if match_id != self.match_id:
            self.match_id = match_id
            self._spoken.clear()
            self._pending.clear()
            self._recent.clear()
            self._history_keys.clear()
            if self._history is not None and match_id:
                try:
                    self._history_keys = {r[0] for r in self._history.execute('SELECT subject FROM story_history WHERE match_id IN (SELECT match_id FROM story_history GROUP BY match_id ORDER BY MAX(rowid) DESC LIMIT 10)')}
                except sqlite3.Error: pass

    def story_rank(self, subject):
        return int(subject in self._history_keys or ('story',subject) in self._spoken)

    def reserve(self, match_id, topic, subject=None):
        """Return a delivery token, or None for a duplicate/stale request.

        Subject is a stable ID (event ID for events, fact ID for club facts).
        Player performance uses a distinct milestone ID, not the biography key.
        """
        if not match_id or match_id != self.match_id:
            return None
        if topic in self.SINGLE:
            if subject is not None:
                raise ValueError('Singleton topic cannot have subject')
        elif topic in self.SUBJECT:
            if not isinstance(subject, (str, int)) or isinstance(subject, bool) or subject == '':
                raise ValueError('Stable subject required')
        else:
            raise ValueError('Unknown topic')
        key = (topic, subject)
        if key in self._spoken or key in self._pending.values():
            return None
        token = next(self._serial)
        self._pending[token] = key
        return token

    def finish(self, match_id, token, delivered, text=''):
        """Commit only after delivery; cancel releases a reservation."""
        if match_id != self.match_id or token not in self._pending:
            return False
        key = self._pending.pop(token)
        if delivered:
            self._spoken.add(key)
            if key[0] == 'story':
                self._history_keys.add(key[1])
                if self._history is not None:
                    try:
                        self._history.execute('INSERT OR IGNORE INTO story_history VALUES (?,?)',(match_id,str(key[1])))
                        self._history.commit()
                    except sqlite3.Error: pass
            self._recent.append({'topic':key[0], 'subject':key[1], 'text':str(text)[:500]})
        return True

    def cancel_pending(self):
        self._pending.clear()

    def snapshot(self):
        return {'match_id':self.match_id,
                'spoken':[{'topic':t,'subject':s} for t,s in sorted(self._spoken,key=repr)],
                'pending_count':len(self._pending),
                'recent':[dict(x) for x in self._recent]}
