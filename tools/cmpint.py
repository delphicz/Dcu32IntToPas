#!/usr/bin/env python3
"""Compare two DCU32INT listings procedure by procedure.
Usage: cmpint.py orig.int new.int [ProcName]  (with ProcName prints an instruction diff)"""
import re, sys, difflib

HDR = re.compile(r'^(procedure|function|constructor|destructor)\s+([\w.]+)')
INS = re.compile(r'^\s+([0-9A-F]{1,4}):')

def norm(ins):
    ins = re.sub(r'\{#?\$[0-9A-F]+\}', '', ins)          # fixup indexes
    ins = re.sub(r'&K\d+\s*', '', ins)                     # fixup kinds
    ins = re.sub(r'\{[^{}]*\}', '', ins)                   # annotations
    return ' '.join(ins.split())

def load(fn):
    procs, cur, body = {}, None, []
    impl = False
    for raw in open(fn, encoding='latin-1'):
        line = raw.rstrip('\r\n')
        if line.startswith('implementation'):
            impl = True
        if not impl:
            continue
        m = HDR.match(line)
        if m and cur is None:
            cur, body = m.group(2), []
            continue
        if cur is not None:
            if line.startswith('end;'):
                key = cur; n = 2
                while key in procs:
                    key = '%s#%d' % (cur, n); n += 1
                procs[key] = body; cur = None
            elif INS.match(line):
                parts = line.split('|')
                body.append((INS.match(line).group(1), parts[1].strip() if len(parts) > 2 else '',
                             norm(parts[-1])))
    return procs

if len(sys.argv) < 3: sys.exit(__doc__)
a, b = load(sys.argv[1]), load(sys.argv[2])
if len(sys.argv) > 3:
    p = sys.argv[3]
    la = ['%s %s' % (o, i) for o, _, i in a.get(p, [])]
    lb = ['%s %s' % (o, i) for o, _, i in b.get(p, [])]
    for d in difflib.unified_diff([x.split(' ', 1)[1] for x in la], [x.split(' ', 1)[1] for x in lb],
                                  'orig', 'new', n=3, lineterm=''):
        print(d)
    sys.exit()
for p in sorted(set(a) | set(b)):
    ia, ib = a.get(p), b.get(p)
    if ia is None or ib is None:
        print('%-45s %s' % (p, 'ONLY IN ' + ('NEW' if ia is None else 'ORIG'))); continue
    ba = ' '.join(x[1] for x in ia); bb = ' '.join(x[1] for x in ib)
    na = [x[2] for x in ia]; nb = [x[2] for x in ib]
    st = 'BYTES' if ba == bb else ('INSTR' if na == nb else
         'DIFF %d/%d (ratio %.2f)' % (len(na), len(nb), difflib.SequenceMatcher(None, na, nb).ratio()))
    print('%-45s %s' % (p, st))
