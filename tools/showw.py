#!/usr/bin/env python3
"""Compact Win32 listing: code and line numbers only, no raw bytes or fixup noise.
Usage: showw.py file.int ProcName     one routine, e.g. TForm1.Button1Click
       showw.py file.int FROM TO      range of lines of the listing"""
import re, sys

def select(args):
    """Return the requested part of a listing as a list of lines."""
    lines = [l.rstrip('\r') for l in open(args[0], encoding='latin-1').read().split('\n')]
    if len(args) == 3:
        return lines[int(args[1]) - 1:int(args[2])]
    start = next((i for i, l in enumerate(lines) if l.startswith('implementation')), 0)
    hdr = re.compile(r'^(?:class )?(?:procedure|function|constructor|destructor)\s+%s(?![\w.])' % re.escape(args[1]))
    out, inside = [], False
    for l in lines[start:]:
        if not inside and hdr.match(l): inside = True
        if inside:
            out.append(l)
            if l.startswith('end;'): inside = False
    if not out: sys.exit('routine not found: ' + args[1])
    return out

def compact(lines):
    out, after_ret = [], False
    for l in lines:
        m = re.match(r'^\s+([0-9A-F]{1,4}):.*?[|\[].*?\|\s*(.*)$', l)
        if not m:
            after_ret = False
            ml = re.match(r'^\s*// -- Line #(-?\d+) --', l)
            if ml:
                n = int(ml.group(1))
                out.append('// L%d' % (n & 0xFFFFF if n < 0 else n))
            elif l.strip(): out.append(l)
            continue
        # data (literals) after the final RET of a routine is skipped
        if after_ret: continue
        ins = m.group(2)
        if ins.startswith('RET'): after_ret = True
        ins = re.sub(r'&K\d+ ', '', re.sub(r'\{#\$[0-9A-F]+\}', '', ins))
        out.append(m.group(1) + ' ' + ins)
    return out

if __name__ == '__main__':
    if len(sys.argv) not in (3, 4): sys.exit(__doc__)
    sys.stdout.reconfigure(errors='replace')
    print('\n'.join(compact(select(sys.argv[1:]))))
