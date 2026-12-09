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

"""Local profile CRUD foundation; not wired into live commentary yet."""
import json, re, os, tempfile
from pathlib import Path
from copy import deepcopy
DEFAULT={'schema_version':1,'style':'balanced','humor':True,'poetry':True,'intensity':7,'frequency':5,'instructions':[],'examples':[],'knowledge':[],'favorite_teams':[]}

def validate(p):
    if not isinstance(p,dict) or set(p)!=set(DEFAULT) or type(p['schema_version']) is not int or p['schema_version']!=1: raise ValueError('invalid profile schema')
    if not isinstance(p['style'],str) or not 1<=len(p['style'])<=80: raise ValueError('style')
    for k in ('humor','poetry'):
        if type(p[k]) is not bool: raise ValueError(k)
    for k in ('intensity','frequency'):
        if type(p[k]) is not int or not 0<=p[k]<=10: raise ValueError(k)
    for k in ('instructions','examples','knowledge','favorite_teams'):
        if not isinstance(p[k],list) or len(p[k])>100 or any(not isinstance(x,str) or not 1<=len(x.strip())<=500 for x in p[k]): raise ValueError(k)
    return deepcopy(p)

class ProfileStore:
    def __init__(self,root): self.root=Path(root)
    def path(self,name):
        if not isinstance(name,str) or not re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,39}',name) or name in {'default','con','prn','aux','nul',*(f'com{i}' for i in range(10)),*(f'lpt{i}' for i in range(10))}: raise ValueError('invalid or reserved name')
        return self.root/(name+'.json')
    def load(self,name):
        if name=='default': return deepcopy(DEFAULT)
        path=self.path(name)
        if path.stat().st_size>250000: raise ValueError('profile too large')
        return validate(json.loads(path.read_text(encoding='utf-8')))
    def save(self,name,profile,*,replace=False):
        path=self.path(name); p=validate(profile); self.root.mkdir(parents=True,exist_ok=True)
        if path.exists() and not replace: raise FileExistsError(path)
        fd,tmp=tempfile.mkstemp(dir=self.root,suffix='.tmp')
        try:
            with os.fdopen(fd,'w',encoding='utf-8') as f:
                json.dump(p,f,ensure_ascii=False,indent=2)
                f.flush(); os.fsync(f.fileno())
            if replace: os.replace(tmp,path)
            else: os.link(tmp,path)
        finally:
            Path(tmp).unlink(missing_ok=True)
    def delete(self,name): self.path(name).unlink()
    def names(self): return ['default']+sorted(p.stem for p in self.root.glob('*.json') if p.is_file() and p.stem!='default')
