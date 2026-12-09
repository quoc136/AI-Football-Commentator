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

"""Shared position-independent milestones from current player statistics."""
def milestone(player):
    s = player.get('statistics') or {}
    for field, threshold in [('goals',1), ('saves',3), ('shots',3), ('blocks',3), ('passes',10)]:
        n = s.get(field,0)
        if n >= threshold:
            return f'{field}:{n if field == "goals" else threshold}'
    return None
