#!/usr/bin/env python3
"""Place source lines at fixed line numbers: a line '@N' means the next line must be line N
(blank lines are inserted). Usage: layout.py draft.txt out.pas"""
import sys
if len(sys.argv) != 3: sys.exit(__doc__)
src = open(sys.argv[1], encoding='utf-8').read().split('\n')
out = []
for l in src:
    if l.startswith('@') and l[1:].strip().isdigit():
        n = int(l[1:])
        if len(out) + 1 > n:
            sys.exit('line %d: already at %d (%s)' % (n, len(out) + 1, out[-1] if out else ''))
        while len(out) + 1 < n: out.append('')
        continue
    out.append(l)
while out and out[-1] == '': out.pop()
open(sys.argv[2], 'w', encoding='utf-8-sig', newline='\r\n').write('\n'.join(out) + '\n')
print(sys.argv[2], len(out), 'lines')
