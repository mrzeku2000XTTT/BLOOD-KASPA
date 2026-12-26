from pathlib import Path
import json,argparse
H=Path(__file__).resolve().parent;v=lambda a:'['+','.join(map(str,a))+']';h=lambda a:v(bytes.fromhex(a))
def emit(write=False):
 f=json.load(open(H/'FIXTURES.json'));r=json.load(open(H/'RUST-REFERENCE.json'));s=['namespace kaspa.archive_virtual_selection',f'priv fn source_pin()->Vec<u8>{{{h(f["header_sha256"])}}}','priv struct TestCase{old:u64,cut:u64,point:u64,cap:u64,budget:u64,omit:Vec<u64>,fp:u64,tips:Vec<u64>,filtered:Vec<u64>,attempts:Vec<u64>,rev:Vec<u64>,fwd:Vec<u64>,gate:u64,sink:u64,candidates:Vec<u64>,parents:Vec<u64>,blue:Vec<u64>,red:Vec<u64>,score:u64,work:Vec<u8>,mr:u64,cf:u64,vf:u64,missing:u64,pre:u64,canonical:u64}','priv fn cases()->Vec<TestCase>{[']
 for x,y in zip(f['cases'],r['cases']):
  a={k:x[k]for k in ['old','point']if k in x};a.update(cut=x['cutoff'],point=x['processing_point'],cap=x['cap'],budget=x['budget'],omit=x['omit'],fp=y['finality'],tips=y['tips'],filtered=y['filtered'],attempts=y['attempts'],rev=y['reverse'],fwd=y['forward'],gate=y['gate'],sink=y.get('sink',65535),candidates=y.get('candidates',[]),parents=y.get('parents',[]),blue=y.get('blues',[]),red=y.get('reds',[]),score=y.get('score',0),work=list(bytes.fromhex(y.get('work_le',''))),mr=y.get('merge_root',65535),cf=y.get('computed_finality',65535),vf=y.get('virtual_finality',65535),missing=y.get('missing_child',65535),pre=y.get('missing_parent',65535),canonical=y.get('canonical_equivalent',65535));s.append('TestCase{'+','.join(k+':'+(v(z)if isinstance(z,list)else str(z))for k,z in a.items())+'},')
 s+= [']}'];t='\n'.join(s)+'\n';q=H/'vectors.blood'
 if write:q.write_text(t)
 else:assert q.read_text()==t
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');emit(p.parse_args().write)
