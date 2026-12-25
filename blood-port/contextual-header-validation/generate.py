"""Original expected selected-parent fixtures, and independent PMT sample vectors."""
import argparse,gzip,hashlib,json,random
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
def lit(x):return '['+','.join(map(str,x))+']'
def pmt(samples,selected):
    if not samples:return selected
    s=sorted(samples);n=min(len(s),11);end=(len(s)+n+1)//2
    return (sum(s[end-n:end])+n//2)//n
def generate():
    out=['// Original expected-selected-parent values, independent median fixture calculations.','namespace kaspa.context_header','']
    manifest=[]
    for p in sorted((ROOT/'testing/integration/testdata/dags').glob('dag*.json')):
        d=json.loads(p.read_text());names=[d['GenesisID']]+[b['ID'] for b in d['Blocks']]
        pos={x:i for i,x in enumerate(names)}
        offsets=[0,0];edges=[]
        for row,b in enumerate(d['Blocks'],1):
            ps=[pos[x] for x in b['Parents']]
            assert all(i<row for i in ps) and len(set(ps))==len(ps)
            edges+=ps; offsets.append(len(edges))
        out += [f'test "original {p.stem} selected parent and qualification scope" {{',
                f'    let .Some(rs)=fixture_rows({json.dumps(names)},{lit(offsets)},{lit(edges)},{d["K"]}) else {{ assert false; return }}',
                f'    let .Some(s)=snapshot(rs,{lit(offsets)},{lit(edges)}) else {{ assert false; return }}']
        for i,b in enumerate(d['Blocks'],1):
            parent_expr='['+','.join('label_id('+json.dumps(x)+')' for x in b['Parents'])+']'
            expected='label_id('+json.dumps(b['ExpectedSelectedParent'])+')'
            first='label_id('+json.dumps(b['Parents'][0])+')'
            scope='.Matched' if b['ExpectedSelectedParent']==b['Parents'][0] else f'.WrongSelectedParentOrder({expected},{first})'
            out += [f'    let h{i}=candidate({parent_expr})',
                    f'    assert validate_parent_relations(h{i},s) is .Ok(_)',
                    f'    assert selected_parent(h{i},s)==.Ok({expected})',
                    f'    assert selected_parent_order(h{i},s,.HeaderOnly)==.NotApplicable',
                    f'    assert selected_parent_order(h{i},s,.ToccataChainQualification)=={scope}']
        out+=['}','']
        manifest.append({'fixture':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'selected_parent_checks':len(d['Blocks'])})
    rng=random.Random(43082)
    for n in [0,1,2,3,10,11,12,13,14,16,26,27]:
        samples=[rng.randrange(1_790_000_000_000,1_790_000_100_000) for _ in range(n)]
        selected=1_790_000_005_000
        out += [f'test "independent sorted trimmed-average sample count {n}" {{',
                f'    assert past_median_time({lit(samples)},{selected})==.Some({pmt(samples,selected)}u64)',
                '}','']
    src=ROOT/'blood-port/live-header-fixtures/fixtures/tn10-getblocks.json'
    data=json.loads(src.read_text())['capture']['response']['blocks']
    times=[int(b['header']['timestamp']) for b in data]
    selected=times[0]
    out += ['test "archived timestamp sample aggregation not a verified network window" {',
            f'    assert past_median_time({lit(times)},{selected})==.Some({pmt(times,selected)}u64)',
            '}','']
    manifest.append({'fixture':str(src.relative_to(ROOT)),'sha256':hashlib.sha256(src.read_bytes()).hexdigest(),
                     'timestamps':times,'expected_average':pmt(times,selected),'window_scope':'synthetic grouping of archived timestamps; not actual DAA-selected window'})
    return '\n'.join(out),json.dumps(manifest,indent=2)+'\n'
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');args=p.parse_args()
    text,m=generate()
    for path,data in [(HERE/'fixture_tests.blood',text),(HERE/'fixture-manifest.json',m)]:
        if args.check:
            if path.read_text()!=data:raise SystemExit('fixture drift '+path.name)
        else:path.write_text(data)
    print('ok: 84 original selected-parent rows across 6 DAGs; 13 independent sampled-time cases')
