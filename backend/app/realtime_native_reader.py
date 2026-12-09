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

"""V1.0: bounded polling of one append-only Sider V3 capture."""
import struct
from pathlib import Path
import argparse
import time

RECORD = struct.Struct('<QQ200I')

class RealtimeNativeReader:
    def __init__(self, path, max_records=256):
        if not isinstance(max_records, int) or max_records < 1:
            raise ValueError('max_records must be positive')
        self.path = Path(path)
        self.max_records = max_records
        self.offset = 0
        self.next_sequence = 1
        self._identity = None
        self._failed = False

    def poll(self):
        """Return complete raw records as bytes; never advance over partial records."""
        if self._failed:
            raise RuntimeError('Reader stopped; create a new reader')
        try:
            f = self.path.open('rb')
        except FileNotFoundError:
            if self._identity is None:
                return b''
            self._failed = True
            raise RuntimeError('Capture disappeared')
        with f:
            import os
            st = os.fstat(f.fileno())
            identity = (st.st_dev, st.st_ino)
            if self._identity is not None and (identity != self._identity or st.st_size < self.offset):
                self._failed = True
                raise RuntimeError('Capture replaced or truncated')
            self._identity = identity
            f.seek(self.offset)
            data = f.read(self.max_records * RECORD.size)
        data = data[:len(data)//RECORD.size*RECORD.size]
        expected = self.next_sequence
        for row in RECORD.iter_unpack(data):
            if row[0] != expected:
                self._failed = True
                raise ValueError(f'Native sequence gap: expected {expected}, got {row[0]}')
            expected += 1
        self.offset += len(data)
        self.next_sequence = expected
        return data

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('capture')
    p.add_argument('--once', action='store_true', help='Drain currently available records and exit')
    args = p.parse_args()
    reader = RealtimeNativeReader(args.capture)
    try:
        while True:
            data = reader.poll()
            if data:
                print(f'READ={len(data)//RECORD.size} TOTAL={reader.next_sequence-1} OFFSET={reader.offset}', flush=True)
            elif args.once:
                break
            else:
                time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    print(f'TOTAL={reader.next_sequence-1} OFFSET={reader.offset}')

if __name__ == '__main__':
    main()
