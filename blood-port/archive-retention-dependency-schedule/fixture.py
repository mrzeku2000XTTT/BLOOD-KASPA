from pathlib import Path
import gzip,json,hashlib,runpy,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest();le=lambda n,w=8:int(n).to_bytes(w,'little');vv=lambda v:' '.join(map(str,[len(v),*v]));B=P/'archive-trusted-status-retention-contract';assert sha((B/'VERIFICATION.json').read_bytes())=='48451fcbca40084e64d4c389e421d28e48938b5eae5bfb8191ab79c09d2700d0'
CASES=[(206,320,206,0),(206,320,269,1),(206,657,425,1),(206,657,425,3),(206,657,657,2),(206,657,425,4),(206,657,206,5),(206,657,425,6),(602,657,602,0),(602,720,663,1),(602,1052,820,1),(602,1052,820,3),(602,1052,1052,2),(602,1052,820,4),(602,1052,602,5),(602,1052,820,6),(206,657,206,0),(602,1052,602,0)]
VIRTUAL=[(206,206,320,0),(206,206,320,1),(206,206,320,2),(206,206,320,3),(206,656,657,0),(206,656,657,4),(602,602,720,0),(602,602,720,2),(602,602,720,3),(602,656,657,0),(602,656,657,4)]
def build(out):
 a=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';assert sha(a.read_bytes())=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 with gzip.open(a,'rt')as f:cfg=json.loads(next(f));h=[json.loads(next(f))['header']for _ in range(1053)]
 assert cfg['skip_proof_of_work'];ix={x['hash']:i for i,x in enumerate(h)};assert len(ix)==len(h);past=[];sp=[];scores=[x['blueScore']for x in h];rank=lambda j:(int(h[j]['blueWork'],16),h[j]['hash']);n=len(h);lines=['KBRDS001',str(n)]
 for j,g in enumerate(h):
  lv=g['parentsByLevel'];work=bytes.fromhex(g['blueWork']).lstrip(b'\0');pre=le(g['version'],2)+le(len(lv))+b''.join(le(len(l))+b''.join(bytes.fromhex(x)for x in l)for l in lv)+b''.join(bytes.fromhex(g[k])for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))+le(g['timestamp'])+le(g['bits'],4)+le(g['nonce'])+le(g['daaScore'])+le(g['blueScore'])+le(len(work))+work+bytes.fromhex(g['pruningPoint']);assert hashlib.blake2b(pre,key=b'BlockHash',digest_size=32).hexdigest()==g['hash']
  ps=[ix[x]for x in lv[0]]if lv else [];p={j};
  for r in ps:p|=past[r]
  past.append(p);s=max(ps,key=rank)if ps else n;sp.append(s);bl=[s]+sorted(p-{j}-past[s],key=rank)if ps else [];assert not ps or ps[0]==s;assert scores[j]==len(p)-1
  lines.append(' '.join(map(str,[g['hash'],g['bits'],g['timestamp'],g['blueScore'],g['blueWork'].zfill(48),g['daaScore'],ix[g['pruningPoint']]if j else n,s,vv(ps),vv(bl)])))
 c=json.load(open(P/'trusted-cover-rust-reference-differential/VERIFICATION.json'));assert c['cases'][0]['point']==206 and c['cases'][1]['point']==602
 lines.append(vv(c['cases'][0]['owners']));lines.append(vv(c['cases'][1]['owners']));lines.append(str(len(CASES)));lines.extend(' '.join(map(str,x))for x in CASES);lines.append(str(len(VIRTUAL)));lines.extend(' '.join(map(str,x))for x in VIRTUAL)
 raw=('\n'.join(lines)+'\n').encode();out.write_bytes(raw);return sha(raw)
def geometry(d):
 # Independent original-row level0 role reconstruction from the exact prior
 # fixture's already-compiled original descriptor/cover role inputs.
 prev=P/'archive-trusted-status-retention-contract';f=d/'role-input.txt';runpy.run_path(str(prev/'fixture.py'),run_name='frozen_original_roles')['build'](f);it=iter(f.read_text().split());assert next(it)=='KBRET001';n=int(next(it));levels=[];parents=[];ids=[]
 def v():return [int(next(it))for _ in range(int(next(it)))]
 for j in range(n):ids.append(bytes.fromhex(next(it)));levels.append(int(next(it)));parents.append([v()for _ in range(int(next(it)))])
 expected=json.load(open(prev/'RUST-REFERENCE.json'))['roles'];assert int(next(it))==2;maps={};past=[]
 def par(j,l):return parents[j][l]if l<len(parents[j])else([0]if j else [])
 for j in range(n):p={j};[p.update(past[x])for x in par(j,0)];past.append(p)
 for q in expected:
  point,relay=int(next(it)),int(next(it));owners=v();meta=v();legacy=v();tail=v();hist=v();proof=[v()for _ in range(255)];assert q['point']==point and q['relay']==relay
  aff={x:0 for x in owners+meta+legacy+tail+proof[0]}
  for l in range(1,255):
   for j in proof[l]+[p for j in owners if l>levels[j]for p in par(j,l)]:aff.setdefault(j,l)
  wire=b'KBROLE01'+b''.join(map(le,[point,relay,relay+1]));
  for j in range(relay+1):wire+=le(j)+ids[j]+le(j in owners)+le(aff.get(j,65535))+le(j in hist)
  assert sha(wire)==q['role_digest'];maps[point]=(aff,owners)
 a=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';f=gzip.open(a,'rt');next(f);h=[json.loads(next(f))['header']for _ in range(n)];f.close();rank=lambda j:(int(h[j]['blueWork'],16),h[j]['hash']);sp=[max(par(j,0),key=rank)if j else None for j in range(n)];result=[]
 for point,high in sorted(set((p,h)for p,h,_,_ in CASES)):
  aff,owners=maps[point];path=[];j=high
  while j!=point:path.append(j);j=sp[j];assert j is not None
  order=[]
  for j in reversed(path):order.extend(x for x in [sp[j]]+sorted(past[j]-{j}-past[sp[j]],key=rank)if x not in past[point])
  order.append(high);assert len(order)==len(set(order)) and set(order)==past[high]-past[point]
  present={j for j,l in aff.items()if l==0};need=[];ext=set()
  for j in order:
   if j in present:continue
   ps=set(par(j,0))-present;assert not ps.intersection(order);ext.update(ps);need.append(j);present.add(j)
  result.append(dict(point=point,high=high,needed=need,external=sorted(ext),trusted=sorted(owners)))
 return result
