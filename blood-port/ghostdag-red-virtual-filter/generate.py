#!/usr/bin/env python3
"""Original Rust reference graph fixtures; independent bitset/set oracle.
No real-network headers, no consensus admission. Reduced depth/work models
are explicit and never claimed as upstream executed original policies.
"""
from pathlib import Path
import hashlib,json,gzip,collections,argparse
H=Path(__file__).resolve().parent;R=H.parent.parent;TD=R/'testing/integration/testdata'
h=lambda b:hashlib.sha256(b).hexdigest()
le=lambda n:n.to_bytes(8,'little')
rv=lambda a:le(len(a))+b''.join(map(le,a))
def it(x):
 while x:
  y=x&-x;yield y.bit_length()-1;x-=y
def colors(ids,parents,k,own):
 n=len(ids);past=[];future=[1<<i for i in range(n)]
 for i,ps in enumerate(parents):
  assert len(set(ps))==len(ps) and all(0<=p<i for p in ps)
  for j,p in enumerate(ps):assert not any((past[q]>>p)&1 or (past[p]>>q)&1 for q in ps[:j])
  q=1<<i
  for p in ps:q|=past[p]
  past.append(q)
 for i in range(n-1,-1,-1):
  for p in parents[i]:future[p]|=future[i]
 C=[{'selected':n,'score':0,'blues':[],'reds':[],'ctx':0}]
 for i in range(1,n):
  sp=max(parents[i],key=lambda r:(C[r]['score']*own,ids[r]))
  c=C[sp]['ctx']|(1<<sp);blue=[sp];red=[]
  for j in sorted(it(past[i]&~(past[sp]|(1<<i))),key=lambda q:(C[q]['score']*own,ids[q])):
   # Independent full tentative cluster pair constraints, not maintained
   # incremental anticone counts from Blood source.
   anti=c&~(past[j]|future[j])
   if len(blue)==k+1 or anti.bit_count()>k or any((c&~(past[q]|future[q])).bit_count()>=k for q in it(anti)):red.append(j)
   else:blue.append(j);c|=1<<j
  C.append({'selected':sp,'score':C[sp]['score']+len(blue),'blues':blue,'reds':red,'ctx':c})
 return C,past
def chain(C,ancestor,b):
 n=len(C)
 while b<n:
  if b==ancestor:return True
  b=C[b]['selected']
 return False
def depth(C,sp,score,d):
 if sp==len(C):return sp
 if score<d:return 0
 required=score-d;cur=sp
 while cur and C[cur]['score']>=required:cur=C[cur]['selected']
 return cur
def classify(C,past,b,r,root):
 direct=[];kosher=[];w=[];bad=[]
 for x in r:
  if root==len(C) or (past[x]>>root)&1:direct.append(x)
  else:
   y=next((q for q in b if chain(C,root,q) and (past[q]>>x)&1),None)
   if y is None:bad.append(x)
   else:kosher.append(x);w.append(y)
 return [direct,kosher,w,bad]
def row_result(C,past,i,md,fd):
 c=C[i];mr=depth(C,c['selected'],c['score'],md);fp=depth(C,c['selected'],c['score'],fd)
 return mr,fp,classify(C,past,c['blues'],c['reds'],mr)
def wire_cls(x):return b''.join(map(rv,x))
def filter_result(ids,parents,k,own,C,past,idx,md,fd):
 c=C[idx];mr,fp,cl=row_result(C,past,idx,md,fd)
 after=[p for p in parents[idx]if not any((past[p]>>r)&1 for r in cl[3])]
 assert c['selected'] in after
 changed=after!=parents[idx]
 if changed:
  graph=parents[:idx]+[after];D,dpa=colors(ids[:idx+1],graph,k,own);a=D[idx]
  assert a['selected']==c['selected']
  am,af,ac=row_result(D,dpa,idx,md,fd)
 else:a=c;am,af,ac=mr,fp,cl
 w=b'KBREDV01'+le(idx)+le(c['selected'])+rv(parents[idx])+rv(after)+rv(c['blues'])+rv(c['reds'])+le(c['score'])+(c['score']*own).to_bytes(24,'little')+le(mr)+le(fp)+wire_cls(cl)+rv(a['blues'])+rv(a['reds'])+le(a['score'])+(a['score']*own).to_bytes(24,'little')+le(am)+le(af)+wire_cls(ac)+bytes([changed])
 pairs={(mr,r)for r in c['reds']}
 pairs|={(mr,q)for q in cl[2]}
 pairs|={(r,q)for r,q in zip(cl[1],cl[2])}
 pairs|={(r,p)for r in cl[3]for p in parents[idx]}
 pairs|={(fp,c['selected']),(mr,c['selected'])}
 relations=[[a,b,bool((past[b]>>a)&1),chain(C,a,b)]for a,b in sorted(pairs)if a<len(C) and b<len(C)]
 return {'row':idx,'pin':h(w),'selected':c['selected'],'before_parents':parents[idx],'after_parents':after,'before_blues':c['blues'],'before_reds':c['reds'],'before_score':c['score'],'root':mr,'finality':fp,'classes':cl,'after_blues':a['blues'],'after_reds':a['reds'],'after_score':a['score'],'after_root':am,'after_finality':af,'after_classes':ac,'recomputed':changed,'relations':relations}
def model(ids,parents,k,own,md,fd):
 C,past=colors(ids,parents,k,own);n=len(ids)
 w=b'KBRED001'+le(n)+le(k)+le(md)+le(fd)
 totals=[0,0,0,0];allr=[]
 for i,c in enumerate(C):
  mr,fp,cl=row_result(C,past,i,md,fd)
  w+=le(i)+le(c['selected'])+le(c['score'])+(c['score']*own).to_bytes(24,'little')+rv(c['blues'])+rv(c['reds'])+le(mr)+le(fp)+wire_cls(cl)
  totals[0]+=bool(c['reds']);totals[1]+=len(cl[0]);totals[2]+=len(cl[1]);totals[3]+=len(cl[3]);allr.append((mr,fp,cl))
 # Choose independent actual original rows with meaningful distinctions.
 # Every original row contributes to the model pin even if not filtered.
 chosen=[]
 for i in range(1,n):
  cl=allr[i][2]
  if not C[i]['reds']:continue
  for label,yes in [('direct_only',bool(cl[0]) and not cl[1] and not cl[3]),('kosher_only',bool(cl[1]) and not cl[3]),('bad_only',bool(cl[3]) and not cl[0] and not cl[1]),('mixed_direct_bad',bool(cl[0]) and bool(cl[3])),('mixed_kosher_bad',bool(cl[1]) and bool(cl[3])),('multiple_removed_parents',sum(any((past[p]>>r)&1 for r in cl[3])for p in parents[i])>1)]:
   if yes and not any(label==z[0] for z in chosen):chosen.append((label,i))
 kept=list(dict.fromkeys([i for _,i in chosen]+[n-1]))
 cases=[filter_result(ids,parents,k,own,C,past,i,md,fd)for i in kept]
 return {'pin':h(w),'rows':n,'k':k,'own':own,'merge_depth':md,'finality_depth':fd,'totals':totals,'merge_roots':sum(mr not in (0,n)for mr,fp,cl in allr),'finality_roots':sum(fp not in (0,n)for mr,fp,cl in allr),'cases':cases,'chosen':chosen},C
def num(x):return str(x)+'u64'
def arr(xs):return '['+','.join(map(num,xs))+']'
def emit_test(name,kind,source_ids,parents,k,own,model):
 offsets=[0];edges=[]
 for q in parents:edges+=q;offsets.append(len(edges))
 if kind=='text':id_arg='['+','.join(json.dumps(s)for s in source_ids)+']';keys='red_test_text('+id_arg+','+num(own)+')'
 else:keys='red_test_numeric('+arr(source_ids)+','+num(own)+')'
 d=model
 out=f'test "{name}" {{\n let .Ok(m)=build_red_model({keys},{arr(offsets)},{arr(edges)},{num(k)},{num(d["merge_depth"])},{num(d["finality_depth"])}) else{{assert false;return}}\n let s=red_summary(m)\n assert s.pin==unhex(b"{d["pin"]}")&&s.vertices=={num(d["rows"])}&&s.red_rows=={num(d["totals"][0])}&&s.direct=={num(d["totals"][1])}&&s.kosher=={num(d["totals"][2])}&&s.bad=={num(d["totals"][3])}&&s.merge_roots=={num(d["merge_roots"])}&&s.finality_roots=={num(d["finality_roots"])}&&!s.current_admission\n'
 for j,case in enumerate(d['cases']):
  out+=f' let .Ok(f{j})=filter_virtual_row(m,{num(case["row"])}) else{{assert false;return}}\n assert red_filter_pin(f{j})==unhex(b"{case["pin"]}")&&!f{j}.current_admission\n'
  for a,b,dag,ch in case['relations']:
   out+=f' assert observed_relation(m,{num(a)},{num(b)})==.Some([{str(dag).lower()},{str(ch).lower()}])\n'
 out+='}\n'
 return out
def main(check):
 small='namespace kaspa.scalable_proof\n';large=small;receipts=[]
 for p in sorted((TD/'dags').glob('dag*.json')):
  raw=p.read_bytes();a=json.loads(raw);names=[a['GenesisID']]+[b['ID']for b in a['Blocks']]
  ix={x:i for i,x in enumerate(names)};ids=[x.encode().ljust(32,b'\0')for x in names]
  ps=[[]]+[[ix[x]for x in b['Parents']]for b in a['Blocks']]
  own=(1<<256)//((182835<<208)+1);k=a['K']
  for md,fd in [(36000,432000),(2,4)]:
   d,C=model(ids,ps,k,own,md,fd)
   for i,b in enumerate(a['Blocks'],1):
    assert C[i]['selected']==ix[b['ExpectedSelectedParent']] and C[i]['score']==b['ExpectedScore']
    assert C[i]['blues']==[ix[x]for x in b['ExpectedBlues']] and C[i]['reds']==[ix[x]for x in b['ExpectedReds']]
   d|={'source':p.name,'source_sha256':h(raw),'policy':'original Mainnet current blockrate depth' if md==36000 else 'explicit reduced depth diagnostic, not original policy','original_gd_fields_matched':len(names)-1}
   receipts.append(d);small+=emit_test(f'{p.stem} official colors depth {md}','text',names,ps,k,own,d)
 for p in sorted((TD/'reachability').glob('*2^12*')):
  raw=p.read_bytes();a=json.loads(gzip.decompress(raw))[:512];ix={b['id']:i for i,b in enumerate(a)}
  vals=[int(b['id'])+1 for b in a];ids=[bytes(24)+x.to_bytes(8,'little')for x in vals]
  ps=[[ix[x]for x in b['parents']]for b in a]
  assert all(all(q<i for q in ps[i])for i in range(len(ps)))
  d,_=model(ids,ps,18,1,128,200)
  d|={'source':p.name,'source_sha256':h(raw),'policy':'original public reachability topology, modeled uniform work, K18 and explicit 128/200 depth; no header/PoW or original GD expected fields','original_gd_fields_matched':0}
  receipts.append(d);name=p.name.split('-dag')[0]
  large+=emit_test(f'{name} historical reachability graph 512 contextual red filters','numeric',vals,ps,18,1,d)
 outputs={'small_tests.blood':small,'large_tests.blood':large,'source-receipt.json':json.dumps({'scope':'Original public Rust test topology; original small GHOSTDAG expected fields plus explicit reduced-policy diagnostic; larger graph no upstream GHOSTDAG answer or production validity; no current','models':receipts},indent=2)+'\n'}
 for f,data in outputs.items():
  p=H/f
  if check:assert p.read_text()==data,f
  else:p.write_text(data)
 for x in receipts:print(x['source'],x['merge_depth'],x['totals'],'cases',len(x['cases']),x['pin'])
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');main(a.parse_args().check)
