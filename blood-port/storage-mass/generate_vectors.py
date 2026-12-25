"""Independent integer oracle for pinned KIP-9 storage-mass vectors (offline)."""
from pathlib import Path
import random,json
C=10**12
MAX=2**64-1
def oracle(ins,outs,coef=C):
    ip=sum(p for p,a in ins);op=sum(p for p,a in outs)
    out=sum(coef*p*p//a for p,a in outs)
    if out>MAX:return None
    relax=op==1 or ip==1 or (op==ip==2)
    inp=sum(coef*p*p//a for p,a in ins) if relax else ip*(coef//max(1,sum(a for p,a in ins)//ip))
    return max(0,out-min(inp,MAX))
def units(x):return [(1,a) for a in x]
cases=[('upstream_compound',units([100,200,300]),units([300,300])),('upstream_asymmetry',units([100,200,300]),units([50,550])),('upstream_two_two',units([100,200]),units([50,250])),('upstream_two_two_equal',units([100,200]),units([100,200])),('upstream_two_one',units([100,200]),units([50])),('v05_live_amount_fixture',units([100_000_000_000]),units([100_000_000,99_899_000_000])),('large_output_plurality',[(1,500)],[(2,400)]),('large_input_plurality',[(1,300),(2,400)],[(1,200),(1,200),(1,200),(1,100)]),('mixed_plurality',[(1,350),(1,400)],[(1,300),(2,400)]),('plurality_above_amount',[(3,1),(4,1)],[(2,1)]),('input_harmonic_saturation',[(1,1)]*3,[(1,1)]),('arithmetic_rounding',[(2,100),(1,101)],[(2,100),(1,99)])]
rng=random.Random(230)
for n in range(40):
    ins=[(rng.randrange(1,5),rng.randrange(1,10**9)) for _ in range(rng.randrange(1,6))]
    outs=[(rng.randrange(1,5),rng.randrange(1,10**9)) for _ in range(rng.randrange(1,6))]
    cases.append((f'seeded_{n:02}',ins,outs))
def render(cells):return '['+', '.join(f'Cell {{ plurality: {p}, amount: {a} }}' for p,a in cells)+']'
out=['namespace kaspa.mass','']
for name,ins,outs in cases:
    expected=oracle(ins,outs)
    out.extend([f'test "{name}" {{',f'    let .Some(actual) = calculate(false, {render(ins)}, {render(outs)}, storage_param()) else {{ assert false; return }}',f'    assert actual == {expected}','}'])
Path('parity_tests.blood').write_text('\n'.join(out)+'\n')
Path('vectors.json').write_text(json.dumps([dict(name=n,inputs=i,outputs=o,expected=oracle(i,o)) for n,i,o in cases],indent=2)+'\n')
