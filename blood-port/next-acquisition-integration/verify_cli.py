"""Compare actual offline native entry to the exact compiled upstream negotiation method."""
import argparse,hashlib,json,os,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def oracle(src,w,rustc):
 p=src/'protocol/flows/src/ibd/negotiate.rs'
 assert sha(p.read_bytes())=='ee10809db1a8af684fffae5eb8191f52b18a4ba24e5bac4207cb8a6bc0d61fc3'
 s=p.read_text();fn=s[s.index('    pub(super) async fn negotiate_missing_syncer_chain_segment'):s.index('    async fn get_syncer_chain_block_locator')]
 (w/'oracle.rs').write_text((HERE/'oracle-template.rs').read_text().replace('__UPSTREAM_FUNCTION__',fn))
 subprocess.run([rustc,'--edition=2021','-o',str(w/'oracle'),str(w/'oracle.rs')],check=True)
def v(n):
 b=bytearray()
 while n>=128:b.append((n&127)|128);n>>=7
 b.append(n);return bytes(b)
def envelope(ids):
 data=b''.join(b'\x0a\x22\x0a\x20'+bytes.fromhex(i) for i in ids)
 return v(54*8+2)+v(len(data))+data
def check(exe,src,w,rustc):
 w.mkdir();oracle(src,w,rustc);f=w/'fixtures';f.mkdir()
 a=src/'blood-port/tn10-native-acquisition-node'
 subprocess.run(['python3',str(a/'generate.py'),'--check','--emit',str(f)],check=True)
 m=json.loads((f/'manifest.json').read_text());r=f/'initial.roster';rp=m['files'][r.name]['sha256'];prefix=w/'node'
 def call(*args):return subprocess.run([str(exe),'--offline-acquire',str(prefix),str(r),rp,*map(str,args)],capture_output=True,text=True,timeout=120)
 def good(*args):
  p=call(*args);assert p.returncode==0,(args,p.stderr);return json.loads(p.stdout)
 def tree():return {x.name:sha(x.read_bytes())for x in w.glob('node-*') if x.is_file()}
 g,t=m['configured_genesis'],m['target']; ids={1:g,2:t,3:'03'*32,**{i:i.to_bytes(32,'little').hex() for i in range(4,70)}}
 assert len(set(ids.values()))==len(ids)
 good('init');s=good('seed',m['source_pins']['initial8'],t,1,400)
 assert s['progress']['target']==t and s['progress']['visibleHeaders']==1
 s=good('body',t,f/'body8.bin',m['files']['body8.bin']['sha256'])
 assert s['progress']['isolatedBodies']==1 and s['localKnownStatusRows']==1
 base=tree();digest=s['lifecycleDigest']
 def write(b,i):
  p=w/f'locator{i}.pbuf';p.write_bytes(b);return [p,sha(b)]
 def run(args):
  z=call('locator-review',*args);assert tree()==base
  if z.returncode==2:return 'reject'
  assert z.returncode==0,(args,z.stderr);r=json.loads(z.stdout)
  assert r['lifecycleDigest']==digest and r['localKnownStatusRows']==1 and not any(r[k]for k in ['admissionAllowed','networkStarted','synced'])
  vals={'negotiated':['highestKnown'],'needs-zoom':['zoomLow','zoomHigh']}.get(r['phase'],[])
  inv={v:k for k,v in ids.items()};return ' '.join([r['phase'],*(str(inv[r[k]])for k in vals)])
 cases=[[[1]],[[2]],[[3]],[[1,2]],[[2,1]],[[3,2,1]],[[1,3,2]],[[2,3]],[[2,1],[2,1]],[[3,2,1],[2,1]],[[2,1],[1,2]],[[2,1],[]],[[]],[list(range(2,65))+[1]],[list(range(2,66))+[1]]]
 for frames in cases:
  args=sum((write(envelope([ids[n] for n in row]),i) for i,row in enumerate(frames)),[])
  expected=subprocess.check_output([str(w/'oracle'),*(','.join(map(str,row)) or 'empty' for row in frames)],text=True).strip()
  assert run(args)==expected,(frames,expected)
 valid=envelope([g])
 # Each test rewrites its own exact bytes; never reuse a path with stale fixtures.
 extras=[[envelope([g,g])],[b'\x00'],[valid+b'\xa8\x06\x01'],[b'\x00'*2353],[valid,valid]]
 for group in extras:assert run(sum((write(b,i) for i,b in enumerate(group)),[]))=='reject'
 assert run([*write(valid,0)[:1],'00'*32])=='reject'
 return dict(compiled_rust_parity=len(cases),extra_refusals=len(extras)+1,identical_state_checks=len(cases)+len(extras)+1,persisted_current_candidate=t,genesis=g,initially_isolated_body_count=1,scope='local offline first locator with at most one zoom; no current sync')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('exe',type=Path);p.add_argument('source',type=Path);p.add_argument('work',type=Path);p.add_argument('--rustc',default=os.environ.get('RUSTC','rustc'));a=p.parse_args()
 print(json.dumps(check(a.exe,a.source,a.work,a.rustc),indent=2))
