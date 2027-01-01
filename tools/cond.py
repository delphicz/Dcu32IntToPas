#!/usr/bin/env python3
"""One output line per source line: constants, strings, field offsets and calls.
Needs a Win32 unit compiled with $D+ (line numbers) and showw.py next to it.
Usage: cond.py file.int ProcName | cond.py file.int FROM TO"""
import re, sys
from showw import compact, select

if len(sys.argv) not in (3, 4): sys.exit(__doc__)
sys.stdout.reconfigure(errors='replace')
cur, items = None, []
def flush():
    if cur is not None: print(cur, ' ; '.join(items))
for l in compact(select(sys.argv[1:])):
    if l.startswith('// L'):
        flush(); cur, items = l[3:], []; continue
    if not re.match(r'^[0-9A-F]+ ', l):
        flush(); cur, items = None, []; print(l); continue
    ins = l.split(' ', 1)[1]
    m = re.search(r"'(.*)' \{", ins)
    if m: items.append("'" + m.group(1)[:30].replace("'#0'", '') + "'"); continue
    if ins.startswith('CALL'): items.append(ins.replace('CALL ', 'call ')); continue
    m = re.search(r'(PUSH|MOV [A-Z]{2,3},)\s*\$([0-9A-F]+)$', ins)
    if m: items.append('#' + str(int(m.group(2), 16))); continue
    m = re.search(r'MOV (DL|CL|AL),\$([0-9A-F]+)', ins)
    if m: items.append('b' + str(int(m.group(2), 16))); continue
    m = re.search(r'\[EAX\+(\d+)\]$|\[EDX\+(\d+)\],EAX', ins)
    if m: items.append('+' + (m.group(1) or m.group(2))); continue
    m = re.search(r'\b(T\w+\.\w+)$', ins)
    if m: items.append('@' + m.group(1))
flush()
