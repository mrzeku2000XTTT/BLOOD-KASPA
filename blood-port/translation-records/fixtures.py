"""Render behavior observed from a compiled Rust reference into actual Blood tests."""
import csv, sys
from pathlib import Path
lines = ['namespace kaspa.recordport','']
n = 0
for n, row in enumerate(csv.reader(Path(sys.argv[1]).read_text().splitlines()),1):
    a,b,x,y,p,q=map(int,row)
    assert all(0 <= v < 2**64 for v in (a,b,x,y,p,q))
    lines.extend([f'test "upstream-record-{n:03}" {{',f'    let a: u64 = {a}',f'    let b: u64 = {b}',
                  '    let x = ctor_new(a, b)',f'    let expected_x: u64 = {x}',f'    let expected_y: u64 = {y}',
                  '    assert x.fld_target_blue_score == expected_x','    assert x.fld_min_blue_score == expected_y',
                  '    let p = ctor_for_pov(a, b)',f'    let expected_p: u64 = {p}',f'    let expected_q: u64 = {q}',
                  '    assert p.fld_target_blue_score == expected_p','    assert p.fld_min_blue_score == expected_q','}',''])
if n != 164: raise ValueError('unexpected vector count')
Path(sys.argv[2]).write_text('\n'.join(lines))
