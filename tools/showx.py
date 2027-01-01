#!/usr/bin/env python3
"""Disassemble procedures of a Win64 dcu listing with objdump (SSE/REX aware).
Usage: showx.py <file.int> <file.dcu> [ProcName]
Code bytes are taken from the .dcu (located via the first listed bytes),
size from the $pdata '[$0..$xx)' range."""
import os, re, sys, subprocess, tempfile
if len(sys.argv) < 3: sys.exit(__doc__)
intf, dcuf = sys.argv[1], sys.argv[2]
want = sys.argv[3] if len(sys.argv) > 3 else None
txt = open(intf, encoding='latin-1').read().replace('\r', '')
dcu = open(dcuf, 'rb').read()
impl = txt[txt.index('\nimplementation'):]
sizes = {m.group(1): int(m.group(2), 16) for m in re.finditer(r'\(\.pdata of (\S+?)\{#\$[0-9A-F]+\}\[\$0\.\.\$([0-9A-F]+)\)', impl)}
for m in re.finditer(r'\n((?:function|procedure) (\w+)[^\n]*(?:\n  [^\n]*)*)\n(?:var\n(?:  [^\n]*\n)*)?begin\n((?:[^\n]*\n)*?)end;', impl):
    name = m.group(2)
    if want and name != want: continue
    hexs = []
    for l in m.group(3).split('\n')[:6]:
        mm = re.search(r'[\[|]([0-9A-F ()]+?)\s*\|', l)
        if not mm: break
        h = mm.group(1)
        if '(' in h: hexs += h.split('(')[0].split(); break
        hexs += h.split()
    pat = bytes(int(x, 16) for x in hexs)
    pos = dcu.find(pat)
    size = sizes.get(name)
    print('=====', name, 'pos', pos, 'size', size)
    if pos < 0 or size is None or dcu.find(pat, pos + 1) >= 0 and len(pat) < 4:
        print('  !! cannot locate'); continue
    code = dcu[pos:pos + size]
    with tempfile.NamedTemporaryFile(suffix='.bin', delete=False) as f:
        f.write(code)
    out = subprocess.run(['objdump', '-D', '-b', 'binary', '-m', 'i386:x86-64', '-M', 'intel', f.name], capture_output=True, text=True).stdout
    os.unlink(f.name)
    for l in out.split('\n')[7:]:
        p = l.split('\t')
        if len(p) >= 3: print('%5s %s' % (p[0].strip().rstrip(':'), p[2]))
