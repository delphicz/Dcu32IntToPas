#!/usr/bin/env python3
"""List string literals (UnicodeString/AnsiString constants) stored in a .dcu file.
Usage: strs.py file.dcu"""
import struct, sys
if len(sys.argv) != 2: sys.exit(__doc__)
d = open(sys.argv[1], 'rb').read()
i = 0
while True:
    i = d.find(b'\xff\xff\xff\xff', i)
    if i < 0: break
    cp, es = struct.unpack('<HH', d[i-4:i]); n = struct.unpack('<i', d[i+4:i+8])[0]
    if es == 2 and 0 < n < 400 and cp == 1200:
        print('U', repr(d[i+8:i+8+2*n].decode('utf-16-le', 'replace')))
    elif es == 1 and 0 < n < 400:
        print('A%d' % cp, repr(d[i+8:i+8+n]))
    i += 1
