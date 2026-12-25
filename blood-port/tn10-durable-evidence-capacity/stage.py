#!/usr/bin/env python3
"""Deterministically expand bounded evidence only in a fresh staged native
unified workspace. Prior source packages and existing file schemas unchanged.
"""
import argparse,hashlib,importlib.util,json,sys
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;U=P/'tn10-unified-native-node'
sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest()
# Actual exact published, verified original unified source. These are all
# and only the staged files that change. Reuse the prior entire ledger.
BASE_LEDGER='c42483ae8afb67a4ba63c55f70694cf20e32cf274ab8fc52081578ccbfed6cf4'
BASE_STAGE='748ae832df83d71186a1cc13768ba1a935907740ce77f6e469d7b1222763769f'
BASE={
 'catalog/catalog.blood':'b5a9167854becba8bf7eae6777d670a15d51d6576dd27b35dbf1e7b5154a8cea',
 'catalog/evidence.blood':'bd2bccf81a7c36ee5426241e0fab8b9f3d809973c8cc21480a46e8ba1fb41a46',
 'native-acquire/acquisition_node.blood':'f80c37153db7a9eb3106f47d4c1a5bfc01840430a4fae064dad794fe245ca598',
 'native-acquire/multiroute_bridge.blood':'e6441bcd3b1d54fa93d9ba7353b72ecc9ba6e2d078acbddb2b02289d2fcaa630',
 'progress/disk.blood':'c712c5444a2d9e2c63ea4e1389739d50802a704c4dd08868089b60ef260b09da',
 'progress/progress.blood':'f5f7faf07d45d8046cf8e3ef04365903f79556c5ccccc2ce5db3e06eff23d337',
 'startup/startup.blood':'fdfc48c58fbdcdc4a22fb39fc8cf589bc1987368495a39a9712229c2e485158f',
}
PATCH={
 'catalog/catalog.blood':[('pub const MAX_MANIFEST:u64=8192','pub const MAX_MANIFEST:u64=16384')],
 'catalog/evidence.blood':[('pub const MAX_ITEMS:u64=64','pub const MAX_ITEMS:u64=128')],
 'native-acquire/acquisition_node.blood':[('kaspa.tn10_sync_progress.offer(mut p,row,body)','kaspa.tn10_sync_progress.offer_unique(mut p,row,body)')],
 'native-acquire/multiroute_bridge.blood':[('kaspa.tn10_sync_progress.offer(mut p,row,body)','kaspa.tn10_sync_progress.offer_unique(mut p,row,body)')],
 'progress/disk.blood':[('count>64||n<10','count>kaspa.node_candidates.MAX_ITEMS||n<10')],
 'progress/progress.blood':[('pub const MAX_EVENTS:u64=64','pub const MAX_EVENTS:u64=128'),('p.candidates.len()>=64','p.candidates.len()>=kaspa.node_candidates.MAX_ITEMS')],
 'startup/startup.blood':[
  ('rev>=64||get(a,169,4)==0','rev>=kaspa.tn10_sync_progress.MAX_EVENTS||get(a,169,4)==0'),
  ('count>64||get(a,174,2)>4096','count>kaspa.node_candidates.MAX_ITEMS||get(a,174,2)>4096'),
  ('let prior:u64=64;let first=true','let prior:u64=kaspa.tn10_sync_progress.MAX_EVENTS;let first=true'),
  ('for _ in 0..64{','for _ in 0..kaspa.tn10_sync_progress.MAX_EVENTS{'),
 ],
}
ADD='''
// Current runtime submission must add one new evidence identity. Legacy
// tape replay uses offer() unchanged, so previously valid tape bytes (even
// idempotent legacy body events) remain readable. A duplicate body request
// cannot consume a new persistent event or advance the catalog/lifecycle.
pub fn offer_unique(mut p:Progress,row:u64,body:Vec<Vec<u8>>)->Result<(),Error>{
    let .Some(r)=kaspa.tn10_node_evidence.report(p.coordinator,row) else{return .Err(.Bounds)}
    if r.body.is_some(){return .Err(.Existing)}
    let q=p.clone()
    offer(mut q,row,body)?
    if q.candidates.len()!=p.candidates.len()+1{return .Err(.Binding)}
    p=move q;.Ok(())
}
'''
def stage(root,base="unified"):
    if base=="unified":
        u,ledger_pin,stage_pin=U,BASE_LEDGER,BASE_STAGE
    else:
        assert base=="readiness"
        u=P/"tn10-unified-state-readiness";ledger_pin="f7b0ebb8b8c752d7eb2c5f67d3a1e1d8e10fb893863e30fb412f6e536aae340b";stage_pin="1159ce8f74c1b1b53f0a3b0954de5db2cc1cb790ccf95fbd14a2d0aa10646fa9"
    assert sha((u/'STAGED-SHA256.txt').read_bytes())==ledger_pin
    assert sha((u/'stage.py').read_bytes())==stage_pin
    assert not root.exists();root.mkdir(parents=True)
    spec=importlib.util.spec_from_file_location('base_unified_stage',u/'stage.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);m.stage(root)
    before={f:sha((root/f).read_bytes())for f in BASE};assert before==BASE
    after={}
    for f,changes in PATCH.items():
        p=root/f;s=p.read_text()
        for x,y in changes:
            assert s.count(x)==1,(f,x,s.count(x));s=s.replace(x,y,1)
        if f=='progress/progress.blood':s+=ADD
        p.write_text(s);after[f]=sha(p.read_bytes())
    original={n:h for h,n in (x.split('  ')for x in (u/'STAGED-SHA256.txt').read_text().splitlines())}
    actual={str(x.relative_to(root)):sha(x.read_bytes())for x in root.rglob('*')if x.is_file()and '.blood'not in x.relative_to(root).parts and(x.suffix=='.blood'or x.name=='LICENSE')}
    assert set(original)==set(actual)
    assert {f for f in actual if actual[f]!=original[f]}==set(PATCH)
    ledger=dict(scope='Capacity-only source overlay, exact prior schema and no current authority. Production runtime offers reject body duplicates; legacy event replay unchanged.',base_ledger_sha256=ledger_pin,base_stage_sha256=stage_pin,changes=[dict(path=f,before=before[f],after=after[f])for f in sorted(PATCH)],candidate_count=128,event_count=128,catalog_manifest_bytes=16384,source_rows=32,candidate_total_bytes=16777216,tape_bytes=8388608)
    return ledger
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--record',action='store_true');a.add_argument('--base',choices=['unified','readiness'],default='unified');z=a.parse_args();d=stage(z.stage,z.base);s=json.dumps(d,indent=2,sort_keys=True)+'\n'
    f=H/('PATCH-RECEIPT.json'if z.base=='unified'else 'READINESS-PATCH-RECEIPT.json')
    if z.record:f.write_text(s)
    else:assert f.read_text()==s
    print('Capacity overlay: exactly seven staged production source changes; 128 candidate/event caps, existing source32 and byte caps unchanged; legacy schemas and no-admission invariants retained.',flush=True)
