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

import time
from app.football_knowledge import FootballKnowledge, subjects

def wait(service, match='a'):
    for _ in range(200):
        service.update(match,'READY',{'home':{'name':'Bayern'}},phase='PRE_MATCH')
        if service.snapshot(): return
        time.sleep(.005)
    assert False, 'lookup did not finish'

def test_subjects():
    assert subjects({'home':{'name':'Bayern','coach':{'name':'Coach'}},'tournament':{'name':'Cup'}},{'active':{0:[{'name':'Player'}]}})==[('team','Bayern'),('coach','Coach'),('player','Player')]

def test_cache_reset(tmp_path):
    calls=[]
    def provider(*key):
        calls.append(key); return {'name':key[1]}
    s=FootballKnowledge(tmp_path/'cache.db',provider)
    try:
        wait(s); assert s.snapshot()==[{'name':'Bayern'}]
        s.update('b','RESETTING'); assert not s.snapshot()
        wait(s,'b'); assert len(calls)==1
    finally: s.close()

def test_failure_and_pause(tmp_path):
    calls=[]
    def provider(*key):
        calls.append(key); raise OSError('offline')
    s=FootballKnowledge(tmp_path/'cache.db',provider)
    try:
        meta={'home':{'name':'Bayern'}}
        s.update('a','PAUSED',meta,phase='PRE_MATCH'); assert not s.pending
        s.update('a','READY',meta,phase='PRE_MATCH')
        next(iter(s.pending.values())).exception(timeout=2)
        s.update('a','READY',meta,phase='PRE_MATCH'); assert not s.snapshot() and not s.pending and len(calls)==1
    finally: s.close()

def test_event_only(tmp_path):
    s=FootballKnowledge(tmp_path/'db',lambda *k: {'name':k[1]})
    lineup={'active':{0:[{'name':'A','player_id':1},{'name':'B','player_id':2}]}}
    try:
        s.update('a','READY',{},lineup,phase='PRE_MATCH'); assert not s.pending
        s.update('a','READY',{},lineup,phase='FIRST_HALF',events=[{'event_type':'SHOT_UNKNOWN','phase':1,'player_id':1}])
        next(iter(s.pending.values())).result(timeout=2)
        s.update('a','READY',{},lineup,phase='FIRST_HALF'); assert s.snapshot()==[{'name':'A'}]
        s.update('a','READY',{},lineup,phase='SECOND_HALF',events=[{'event_type':'FOUL','phase':1,'player_id':2}]); assert not s.pending
    finally: s.close()
