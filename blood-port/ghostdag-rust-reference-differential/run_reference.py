#!/usr/bin/env python3
"""Compile exact original pinned Rust algorithms with bounded std-only store adapters.
Compare outputs against prior actual Blood VM/native verified model/filter pins.
Supplemental deterministic virtual-cap/finality fixture outputs come FROM Rust.
"""
from pathlib import Path
import argparse,os,sys,hashlib,json,gzip,subprocess,tempfile,shutil,runpy,struct
from stage_reference import stage,PINS
H=Path(__file__).resolve().parent;P=H.parent;prev=P/'ghostdag-red-virtual-filter'
h=lambda b:hashlib.sha256(b).hexdigest()
receipt=json.loads((prev/'source-receipt.json').read_text())
prior=runpy.run_path(str(prev/'generate.py'),run_name='old_red_oracle')
def packed_list(v):return [str(len(v)),*map(str,v)]
def chain(C,a,b):
 n=len(C)
 while b<n:
  if b==a:return True
  b=C[b]['selected']
 return False
def inputs(ref,out):
 TD=ref/'testing/integration/testdata';lines=['KBRUST01 14'];meta=[]
 for mi,m in enumerate(receipt['models']):
  file=TD/('dags' if m['source'].endswith('.json')else'reachability')/m['source'];raw=file.read_bytes();assert h(raw)==m['source_sha256']
  if file.suffix=='.json':
   g=json.loads(raw);names=[g['GenesisID']]+[x['ID']for x in g['Blocks']];ix={v:i for i,v in enumerate(names)}
   ids=[x.encode().ljust(32,b'\0')for x in names];ps=[[]]+[[ix[y]for y in x['Parents']]for x in g['Blocks']]
   input_kind='text';source_ids=names
  else:
   a=json.loads(gzip.decompress(raw))[:512];ix={x['id']:i for i,x in enumerate(a)}
   vals=[int(x['id'])+1 for x in a];ids=[bytes(24)+v.to_bytes(8,'little')for v in vals];ps=[[ix[q]for q in x['parents']]for x in a]
   input_kind='numeric';source_ids=vals
  n=len(ids);assert n==m['rows'];k=m['k'];own=m['own'];md=m['merge_depth'];fd=m['finality_depth']
  # Prior independent verified model chooses inputs only, not new cap/finality answers.
  C,_=prior['colors'](ids,ps,k,own)
  choices=[]
  for i in range(1,n):
   sp=C[i]['selected'];cand=[q for q in ps[i]if q!=sp]
   if len(cand)>=2 and all(C[q]['score']<C[sp]['score']for q in cand):
    cand.sort(key=lambda q:(C[q]['score'],ids[q]),reverse=True);choices.append((len(cand),i,sp,cand))
  caps=[]
  if choices:
   _,row,sp,cand=max(choices,key=lambda q:(q[0],q[1]))
   for c,budget in [(1,64),(2,64),(3,3),(3,2)]:
    caps.append({'source_row':row,'selected':sp,'cap':c,'budget':budget,'point':0,'candidates':cand})
  # finality at original row's parent roster, with genesis and known
  # non-genesis point near SP or incompatible branch. Explicit fallback.
  row=n-1;sp=C[row]['selected'];roster=ps[row]
  finals=[{'row':row,'point':0,'parents':roster}]
  if sp!=0:finals.append({'row':row,'point':sp,'parents':roster})
  off=next((q for q in range(1,row)if not chain(C,q,sp)),None)
  if off is not None:finals.append({'row':row,'point':off,'parents':roster})
  lines.append(f'{mi} {n} {k} {md} {fd} {own}')
  for key,p in zip(ids,ps):lines.append(' '.join([key.hex(),*packed_list(p)]))
  lines.append(' '.join(packed_list([c['row']for c in m['cases']])))
  lines.append(str(len(caps)))
  for c in caps:lines.append(' '.join([str(c[x])for x in ('selected','cap','budget','point')]+packed_list(c['candidates'])))
  lines.append(str(len(finals)))
  for q in finals:lines.append(' '.join([str(q['point']),*packed_list(q['parents'])]))
  meta.append({'model':mi,'source':m['source'],'source_sha256':m['source_sha256'],'rows':n,'k':k,'own':own,'md':md,'fd':fd,'kind':input_kind,'ids':source_ids,'parents':ps,'caps':caps,'finality':finals})
 out.write_text('\n'.join(lines)+'\n');return meta
def parse_cap(b):
 assert b[:8]==b'KBRCAP01';at=8
 def u():
  nonlocal at
  n=int.from_bytes(b[at:at+8],'little');at+=8;return n
 def v():return [u()for _ in range(u())]
 parents=v();selected=u();blue=v();red=v();score=u();work=b[at:at+24].hex();at+=24;mr=u();fr=u();vf=u();assert at==len(b)
 return {'parents':parents,'selected':selected,'blues':blue,'reds':red,'score':score,'work_le':work,'merge_root':mr,'computed_finality':fr,'virtual_finality':vf,'pin':h(b)}
def main(ref,compiler,check):
 assert (prev/'source-receipt.json').is_file()
 with tempfile.TemporaryDirectory(prefix='rust-direct-reference-',dir=os.environ.get('TMPDIR'))as td:
  d=Path(td);pins=stage(ref,d);shutil.copyfile(H/'reference.rs',d/'reference.rs')
  inp=d/'fixture.txt';meta=inputs(ref,inp);od=d/'outputs';od.mkdir()
  env=os.environ|{'RUSTC_BOOTSTRAP':'1'}
  ver=subprocess.check_output([compiler,'--version','--verbose'],env=env,text=True).strip()
  subprocess.run([compiler,'--edition=2024','-C','opt-level=1','-C','debuginfo=0','-o',str(d/'reference'),str(d/'reference.rs')],env=env,check=True)
  subprocess.run([str(d/'reference'),str(inp),str(od)],check=True)
  refdata=[]
  for m,n in zip(receipt['models'],meta):
   mi=n['model'];actual=(od/f'model{mi}.bin').read_bytes();assert h(actual)==m['pin'],('model',mi,h(actual),m['pin'])
   filters=[]
   for c in m['cases']:
    f=(od/f"filter{mi}_{c['row']}.bin").read_bytes();assert h(f)==c['pin'],('filter',mi,c['row'],h(f),c['pin']);filters.append({'row':c['row'],'pin':h(f)})
   caps=[]
   for i,c in enumerate(n['caps']):caps.append(c|{'rust_output':parse_cap((od/f'cap{mi}_{i}.bin').read_bytes())})
   finals=[]
   for i,c in enumerate(n['finality']):
    b=(od/f'final{mi}_{i}.bin').read_bytes();assert b[:8]==b'KBRFIN01'and len(b)==24;f,v=struct.unpack('<QQ',b[8:]);finals.append(c|{'computed':f,'virtual':v,'pin':h(b)})
   refdata.append({'model':mi,'source':n['source'],'source_sha256':n['source_sha256'],'rows':n['rows'],'k':n['k'],'own':n['own'],'md':n['md'],'fd':n['fd'],'prior_blood_model_pin':m['pin'],'rust_model_pin':h(actual),'filters':filters,'caps':caps,'finality':finals})
  result={'scope':'Independent compiled original pinned Rust algorithm bodies on complete semantic test stores, deterministic identity RNG test adapter, no Cargo, proof, live or status authority','rustc':ver,'source_pins':json.loads(pins.read_text()),'prior_blood_receipt_sha256':h((prev/'source-receipt.json').read_bytes()),'fixture_input_sha256':h(inp.read_bytes()),'models':refdata}
  data=json.dumps(result,indent=2)+'\n'
  p=H/'rust-reference-receipt.json'
  if check:assert p.read_text()==data
  else:p.write_text(data)
  print('actual compiled Rust full model pins',len(refdata),'filter pins',sum(len(x['filters'])for x in refdata),'new cap outputs',sum(len(x['caps'])for x in refdata),'new finality outputs',sum(len(x['finality'])for x in refdata),'receipt SHA256',h(data.encode()))
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--reference',type=Path,default=H.parent.parent);a.add_argument('--rustc',default=os.environ.get('RUSTC','rustc'));a.add_argument('--check',action='store_true');o=a.parse_args();main(o.reference.absolute(),o.rustc,o.check)
