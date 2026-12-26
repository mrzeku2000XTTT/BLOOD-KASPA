from pathlib import Path
import gzip,hashlib,json,runpy,sys,argparse
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest();le=lambda n,w=8:int(n).to_bytes(w,'little');hx=bytes.fromhex
ROWS=[602,603,604,651,655,656,657]
CASES=[(602,603,[]),(603,604,[]),(604,603,[]),(651,657,[]),(656,657,[]),(657,656,[]),(657,651,[]),(655,656,[]),(656,657,[656]),(656,657,[655]),(656,657,[657]),(656,657,[656,655]),(602,603,[603]),(651,651,[])]
UP=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
ORACLE=P/'historical-transaction-replay-later/generate_vectors.py';PREV=P/'archive-continuous-pruning-advance/source-receipt.json'
def vector(v):return le(len(v))+b''.join(v)
def snapshot(rows):return vector([le(len(r))+r for r in sorted(rows,key=lambda z:z[:36])])
def diff(a,b):
 x={r[:36]:r for r in a};y={r[:36]:r for r in b};assert len(x)==len(a) and len(y)==len(b)
 return ([y[k]for k in sorted(y)if x.get(k)!=y[k]],[x[k]for k in sorted(x)if y.get(k)!=x[k]])
def dbytes(d):return snapshot(d[0])+snapshot(d[1])
def gen(out,write=False):
 out.mkdir(parents=True,exist_ok=True);assert sha(UP.read_bytes())=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 with gzip.open(UP,'rt')as f:cfg=json.loads(next(f));B=[json.loads(next(f))for _ in range(1200)]
 assert cfg['skip_proof_of_work'];q=runpy.run_path(str(ORACLE),run_name='original_public_replay');Hh=[b['header']for b in B];ids=[hx(h['hash'])for h in Hh];ix={h:i for i,h in enumerate(ids)}
 pre=[q['hb'](h)for h in Hh];assert all(hashlib.blake2b(p,digest_size=32,key=b'BlockHash').digest()==j for p,j in zip(pre,ids));head=b'KBPFAU01'+le(len(B))+b''.join(i+le(len(p))+p for i,p in zip(ids,pre));assert sha(head)=='6433399f4bb735394818ce02a6cd92453231846e7685a72791a26cb9398abf25';(out/'headers.bin').write_bytes(head)
 steps,states,order,stats=q['replay']('Custom450',B,657,321,set(ROWS),None)
 assert len(steps)==337 and not stats['declined_source_evaluations'];prev=json.load(open(PREV));assert set(states)==set(ROWS)
 states={n:sorted([q['rb'](x)for x in rs],key=lambda x:x[:36])for n,rs in states.items()};rings=[]
 for n,rs in states.items():
  h=Hh[n];root=h['utxoCommitment'];state=snapshot(rs);assert root==steps[n]['root'].hex() and root==prev['frames'][n-321]['root'];pin=sha(state)
  if str(n)in prev['states']:assert pin==prev['states'][str(n)]['state_digest']
  wire=b'KBANCH01'+le(n)+ids[n]+hx(root)+state;(out/f'anchor-{n}.bin').write_bytes(wire);rings.append(dict(row=n,id=ids[n].hex(),root=root,sequence=h['acceptedIdMerkleRoot'],count=len(rs),state=pin,wire=sha(wire),bytes=len(wire)))
 assert states[603]==states[604] and states[655]==states[656]
 sp={j:ix[hx(Hh[j]['parentsByLevel'][0][0])]for j in range(1,658)}
 ed={n:diff(states[sp[n]],states[n])for n in ROWS if sp[n]in states};assert sorted(ed)==[603,604,655,656,657]
 edges=[dict(parent=sp[n],child=n,add=len(d[0]),remove=len(d[1]),digest=sha(dbytes(d)))for n,d in ed.items()]
 # Reference input: exact ORIGINAL canonical-record bytes and independent
 # selected-chain row mapping, no generated statuses or commit authority.
 txt=['KBRAREF1',str(len(sp)+1),*(str(sp.get(j,65535))for j in range(658)),str(len(states))]
 for n,rs in states.items():txt += [str(n),str(len(rs)),*[x.hex()for x in rs]]
 txt.append(str(len(CASES)));res=[]
 for i,(a,b,missing)in enumerate(CASES):
  txt+=[' '.join(map(str,[a,b,len(missing),*missing]))];rev=[];fwd=[];x,y=a,b
  while x!=y:
   if x>y:rev.append(x);x=sp[x]
   else:fwd.append(y);y=sp[y]
  fwd.reverse();assert all(n in ed for n in rev+fwd)
  miss=next((n for n in rev+fwd if n in missing),None);direction='Reverse'if miss in rev else 'Forward'if miss is not None else 'None'
  d=diff(states[a],states[b]);res.append(dict(case=i,from_row=a,to_row=b,split=x,reverse=rev,forward=fwd,omitted=missing,missing=miss,direction=direction,aggregate=sha(dbytes(d))if miss is None else None,add=len(d[0])if miss is None else 0,remove=len(d[1])if miss is None else 0))
 raw=('\n'.join(txt)+'\n').encode();(out/'reference.txt').write_bytes(raw)
 r=dict(scope='Authentic original Custom450 prior source independently replayed from genesis to657; archive-only skip-PoW root-bound snapshots and selected paths, no actual runtime status or live authority.',original=sha(UP.read_bytes()),prior_accepted_state_receipt=sha(PREV.read_bytes()),oracle_sha256=sha(ORACLE.read_bytes()),header_sha256=sha(head),reference_input_sha256=sha(raw),state_witnesses=rings,edges=edges,cases=res)
 data=json.dumps(r,indent=2,sort_keys=True)+'\n';p=H/'FIXTURES.json'
 if write:p.write_text(data)
 else:assert p.read_text()==data
 print('actual root anchors',[(x['row'],x['count'],x['root'][:8])for x in rings],'edges',edges,flush=True);return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--write',action='store_true');a=p.parse_args();gen(a.stage,a.write)
