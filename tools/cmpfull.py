#!/usr/bin/env python3
"""Diff of two full (-a) listings with address/index noise removed.
Usage: cmpfull.py orig.all.int new.all.int"""
import re, difflib, sys
def L(fn):
    out = []
    for l in open(fn, encoding='latin-1'):
        l = l.rstrip('\r\n')
        if re.match(r'^\s+[0-9A-F]{1,4}:\s', l) and '|' in l: continue
        l = re.sub(r'#\$[0-9A-F]+|\{\$[0-9A-F]+\}|_N[a-z]_[0-9A-F]+', '#', l)
        l = re.sub(r'^(\s*[0-9A-F]+)_[0-9A-F]+:', r'\1:', l)
        l = re.sub(r'(hAddr|V|NdxFE|Ofs|hDef|hDecl): ?\$?[0-9A-F]+', r'\1:#', l)
        l = re.sub(r'\bat \$[0-9A-F]+', 'at #', l)
        l = re.sub(r'\{T#[0-9A-F]+\}', '{T#}', l)
        l = re.sub(r'\(T#[0-9A-F]+\)', '(T#)', l)
        l = re.sub(r'\{[0-9A-F]+=>', '{#=>', l)
        out.append(l)
    return out
if len(sys.argv) != 3: sys.exit(__doc__)
sys.stdout.reconfigure(errors='replace')
a, b = L(sys.argv[1]), L(sys.argv[2])
d = list(difflib.unified_diff(a, b, 'orig', 'new', n=2, lineterm=''))
print('\n'.join(d) if d else 'IDENTICAL (noise removed)')
