from pathlib import Path
import hashlib,json,gzip,argparse,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sha=lambda b:hashlib.sha256(b).hexdigest();hx=bytes.fromhex;le=lambda n,w=8:int(n).to_bytes(w,'little')
A=P/'archive-utxo-relative-anchor';UP=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';ROWS=[602,603,604,651,655,656,657]
# old root anchor, observation cutoff, explicitly modeled processing pruning
# point, parent cap, merge budget, deliberately omitted source edge rows.
CASES=[(602,602,0,81,64,[]),(602,603,0,81,64,[]),(604,604,0,81,64,[]),(651,651,0,81,64,[]),(651,655,0,81,64,[]),(656,656,0,81,64,[]),(656,657,0,81,64,[]),(657,657,206,81,64,[]),(651,652,0,81,64,[]),(657,658,206,81,64,[]),(656,656,0,81,64,[656]),(656,657,0,81,64,[657]),(604,604,0,81,64,[604]),(656,656,0,2,2,[]),(656,656,0,1,1,[]),(656,656,0,3,3,[]),(602,604,602,81,64,[]),(656,656,602,81,64,[]),(657,660,206,81,64,[]),(656,657,0,81,64,[655]),(656,657,0,81,64,[656,655])]
def gen(out,prior,write=False):
 out.mkdir(parents=True,exist_ok=True);f=json.load(open(A/'FIXTURES.json'));assert sha((A/'PACKAGE-SHA256.txt').read_bytes())=='12b974fd05c29d0a4d8981b6d927d8efbb24ce25d747d90cd54784cf593ea487';assert sha(UP.read_bytes())==f['original'];assert sha((prior/'headers.bin').read_bytes())==f['header_sha256'];(out/'headers.bin').write_bytes((prior/'headers.bin').read_bytes())
 for x in f['state_witnesses']:
  n=f"anchor-{x['row']}.bin";raw=(prior/n).read_bytes();assert sha(raw)==x['wire'];(out/n).write_bytes(raw)
 with gzip.open(UP,'rt')as z:c=json.loads(next(z));hs=[json.loads(next(z))['header']for _ in range(662)]
 assert c['blockrate']==dict(target_time_per_block=1000,ghostdag_k=20,past_median_time_sample_rate=10,difficulty_sample_rate=2,max_block_parents=81,mergeset_size_limit=64,merge_depth=128,finality_depth=200,pruning_depth=450,coinbase_maturity=200) and c['skip_proof_of_work'];ix={h['hash']:i for i,h in enumerate(hs)}
 def vv(v):return ' '.join(map(str,[len(v),*v]))
 def work(bits):
  m=bits&0x7fffff;e=bits>>24;n=m<<(8*(e-3))if e>=3 else m>>(8*(3-e));assert n>0;return (1<<256)//(n+1)
 def rank(j):return int(hs[j]['blueWork'],16),hs[j]['hash']
 txt=['KBVPS001',str(len(hs))];tips=set();tipmap={};past=[];sp=[];workbits={}
 for i,h in enumerate(hs):
  ps=[ix[x]for x in h['parentsByLevel'][0]]if i else [];p={i}
  for j in ps:p|=past[j];tips.discard(j)
  past.append(p);tips.add(i);tipmap[i]=sorted(tips,key=rank,reverse=True);s=max(ps,key=rank)if ps else 65535;sp.append(s);bl=[s]+sorted(p-{i}-past[s],key=rank)if ps else [];assert h['blueScore']==len(p)-1 and (not ps or ps[0]==s);w=work(h['bits']);workbits[h['bits']]=w;assert w<1<<64
  txt.append(' '.join(map(str,[h['hash'],h['bits'],h['blueScore'],h['blueWork'].zfill(48),ix[h['pruningPoint']]if i else 0,vv(ps),vv(bl)])))
 txt.append(str(len(ROWS)));snapshots={}
 for x in f['state_witnesses']:
  n=x['row'];raw=(prior/f'anchor-{n}.bin').read_bytes();pos=80;count=int.from_bytes(raw[pos:pos+8],'little');pos+=8;rs=[]
  for _ in range(count):k=int.from_bytes(raw[pos:pos+8],'little');pos+=8;rs.append(raw[pos:pos+k]);pos+=k
  assert pos==len(raw);snapshots[n]=rs;txt.extend([str(n),str(count),*[r.hex()for r in rs]])
 txt.append(str(len(CASES)));expected=[]
 for i,(old,cut,point,cap,budget,omit)in enumerate(CASES):
  txt.append(' '.join(map(str,[old,cut,point,cap,budget,vv(omit),vv(tipmap[cut])])));expected.append(dict(case=i,old=old,cutoff=cut,processing_point=point,cap=cap,budget=budget,omit=omit,tips=tipmap[cut]))
 raw=('\n'.join(txt)+'\n').encode();(out/'reference.txt').write_bytes(raw);r=dict(scope='Authentic complete source header tip antichains as explicit modeled body-tip input, actual root-bound selected anchor transitions, no observed status/current.',original_sha256=sha(UP.read_bytes()),prior_anchor_package=sha((A/'PACKAGE-SHA256.txt').read_bytes()),prior_anchor_receipt=sha((A/'VERIFICATION.json').read_bytes()),header_sha256=f['header_sha256'],input_sha256=sha(raw),rows=662,work_by_bits={str(k):v for k,v in sorted(workbits.items())},cases=expected)
 # Child605 and657 exact original canonical direct parent roster + color
 # score/work from this immutable source; runner verifies elected virtual.
 r['canonical_equivalents']={str(k):dict(row=k,id=hs[k]['hash'],parents=[ix[x]for x in hs[k]['parentsByLevel'][0]],blue_score=hs[k]['blueScore'],blue_work_be=hs[k]['blueWork'].zfill(48))for k in [605,657]}
 text=json.dumps(r,indent=2,sort_keys=True)+'\n';q=H/'FIXTURES.json';q.write_text(text)if write else None
 if not write:assert q.read_text()==text
 print('source virtual tip cases',[(j['case'],j['tips'])for j in expected],flush=True);return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--prior',type=Path,required=True);p.add_argument('--write',action='store_true');a=p.parse_args();gen(a.stage,a.prior,a.write)
