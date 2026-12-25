"""Offline public queue fixtures and independent dependency/order oracle."""
import argparse,hashlib,json,runpy,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
SRC=HERE.parent/'cli-replay'/'public-tn10-same-block'
sys.dont_write_bytecode=True
def arr(x): return '['+','.join(map(str,x))+']'
def hx(x): return bytes.fromhex(x)
def ident(x): return x.to_bytes(8,'little')+bytes(24)
def opt_id(x): return '.None' if x is None else '.Some('+arr(ident(x))+')'
def ids(x): return '['+','.join(arr(ident(i)) for i in x)+']'
def generate():
    check=runpy.run_path(str(HERE.parent/'cli-replay'/'smoke_same_block.py'),run_name='same_block_reference')
    public=check['check']()[:3]
    lines=['// Generated offline; same-block raw inputs plus independent dependency vectors.',
           'namespace kaspa.block_queue']
    for i,r in enumerate(public):
        lines.append(f'''fn public_{i}() -> Fixture {{
    Fixture {{pre:{arr(hx(r['header_hex']))},id:{arr(hx(r['hash']))},
        body:[{','.join(arr(hx(x)) for x in r['tx_preimages'])}],
        root:{arr(hx(r['root']))},now_ms:{r['now_ms']}}}
}}''')
    # Independent ordered combinations including missing-first/invalid-last.
    combos=[('-', '-', '-'),('H','-','B'),('B','B','B'),('H','H','H'),
        ('-','I','B'),('I','-','I'),('H','B','I'),('B','-','H'),
        ('-','B','-'),('B','H','B'),('H','I','-'),('B','B','H')]
    names={'H':'.Header','B':'.Body','I':'.Invalid'}
    info=[]
    for k,states in enumerate(combos):
        keys=[1,2,3]
        state=dict(zip(keys,states))
        order=keys[::-1] if k%2==0 else keys
        invalid=next((p for p in order if state[p]=='I'),None)
        missing=[] if invalid is not None else [p for p in order if state[p]=='-']
        bodies=[] if invalid is not None else [p for p in order if state[p]!='B']
        setup='\n'.join(f'    assert note_trusted(mut q,{arr(ident(p))},{names[s]})==.Inserted' for p,s in zip(keys,states) if s!='-')
        lines.append(f'''test "independent dependency vector {k}" {{
    let q=new_queue()
{setup}
    let d=dependencies(q,{ids(order)})
    assert d.invalid_parent=={opt_id(invalid)}
    assert d.missing_headers=={ids(missing)}
    assert d.missing_bodies=={ids(bodies)}
}}''')
        info.append(dict(states=state,declared_order=order,invalid=invalid,missing_headers=missing,missing_bodies=bodies))
    # Independently canonical synthetic body that matches header root but is
    # not coinbase. No PoW is attempted/generated for this fixture.
    body=runpy.run_path(str(HERE.parent/'block-body-validation'/'generate.py'),run_name='body_reference')
    header=runpy.run_path(str(HERE.parent/'header-consensus-pipeline'/'generate.py'),run_name='header_reference')
    a=body['tx']()
    h=header['synth'](10100,0)
    h['hashMerkleRoot']=body['root']([a]).hex()
    raw=header['encode'](h)
    lines.append(f'''fn committed_invalid_body() -> Fixture {{
    Fixture {{pre:{arr(raw)},id:{arr(header['digest'](raw))},body:[{arr(body['full'](a))}],
        root:{arr(hx(h['hashMerkleRoot']))},now_ms:10100}}
}}''')
    report=dict(source=str((SRC/'source.json').relative_to(HERE.parent.parent)),
        source_sha256=hashlib.sha256((SRC/'source.json').read_bytes()).hexdigest(),
        public=[dict(identity=r['hash'],transactions=r['transaction_count'],root=r['root']) for r in public],
        vectors=info, synthetic_committed_invalid_body=dict(identity=header['digest'](raw).hex(),root=h['hashMerkleRoot'],
            expected_body_rule='FirstTxNotCoinbase',proof='not evaluated'))
    return '\n\n'.join(lines)+'\n',json.dumps(report,indent=2)+'\n'
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');args=p.parse_args()
    for name,data in zip(['fixture_tests.blood','fixture-manifest.json'],generate()):
        path=HERE/name
        if args.check:
            if path.read_text()!=data: raise SystemExit('fixture drift '+name)
        else: path.write_text(data)
    print('ok: 12 independent dependency order vectors, 3 complete public same-block queues, 1 committed invalid synthetic body')
