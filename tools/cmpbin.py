#!/usr/bin/env python3
"""Byte diff of two .dcu files (summary of differing regions).
Usage: cmpbin.py orig.dcu new.dcu"""
import difflib, sys
if len(sys.argv) != 3: sys.exit(__doc__)
a = open(sys.argv[1], 'rb').read(); b = open(sys.argv[2], 'rb').read()
ops = [o for o in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if o[0] != 'equal']
print('size %d / %d, differing regions: %d' % (len(a), len(b), len(ops)))
for tag, a1, a2, b1, b2 in ops:
    print('  %-7s $%X..$%X / $%X..$%X  %s | %s' % (tag, a1, a2, b1, b2, a[a1:a2][:24].hex(' '), b[b1:b2][:24].hex(' ')))
