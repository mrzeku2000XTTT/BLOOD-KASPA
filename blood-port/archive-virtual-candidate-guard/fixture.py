from pathlib import Path
import json,hashlib,runpy,argparse,sys,shutil
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;A=P/'archive-virtual-parent-selection';sha=lambda b:hashlib.sha256(b).hexdigest();sys.dont_write_bytecode=True
# Complete actual source geometric tips, earlier root anchors and explicit
# hypothetical known-disqualified labels; non-original p656 only as an
# invalid/counterfactual processing-point fallback, never admission.
CASES=[(656,656,0,[655],[],[]),(602,603,0,[603],[],[]),(604,604,0,[603],[],[]),(656,657,0,[657],[],[]),(656,657,0,[657,655],[],[]),(657,658,206,[],[],[]),(657,658,206,[658],[],[]),(656,657,656,[],[],[]),(656,656,0,[],[],[655,656,653,652,654]),(656,657,0,[657],[655],[]),(604,604,0,[],[],[]),(656,656,0,[],[],[])]
def vv(x):return ' '.join(map(str,[len(x),*x]))
def gen(out,anchor_input,write=False):
 out.mkdir(parents=True,exist_ok=True);assert sha((A/'PACKAGE-SHA256.txt').read_bytes())=='5164b82f060904bb4772deab9d592852d8ed0bc276f1e8678d995d3b6e7ffba8';p=runpy.run_path(str(A/'fixture.py'),run_name='prior_virtual_source');f=p['gen'](out,anchor_input,False);lines=(out/'reference.txt').read_text().splitlines();first=lines[:-(len(f['cases'])+1)];tips={q['cutoff']:q['tips']for q in f['cases']};assert len(first)>7000
 first.append(str(len(CASES)));ac=[]
 for i,(old,cut,point,dq,omit,drop)in enumerate(CASES):
  first.append(' '.join(map(str,[old,cut,point,81,64,vv(omit),vv(tips[cut]),vv(dq),vv(drop)])));ac.append(dict(case=i,old=old,cutoff=cut,point=point,tips=tips[cut],disqualified=dq,omit=omit,drop=drop))
 # Authentic original small-view topology under explicit reduced test
 # depth, plus one labeled synthetic competing-long-branch budget case.
 models=[]
 old=json.load(open(P/'ghostdag-red-virtual-filter/source-receipt.json'));td=R/'testing/integration/testdata/dags'
 for name,roster in [('dag1.json',[14,26]),('dag4.json',[9])]:
  file=td/name;raw=file.read_bytes();g=json.loads(raw);m=next(x for x in old['models']if x['source']==name and x['merge_depth']==2);assert sha(raw)==m['source_sha256'];ids=[g['GenesisID']]+[x['ID']for x in g['Blocks']];ix={v:i for i,v in enumerate(ids)};ps=[[]]+[[ix[y]for y in x['Parents']]for x in g['Blocks']];models.append(dict(kind='original-topology-reduced-depth',name=name,source_sha256=sha(raw),ids=ids,parents=ps,k=g['K'],md=2,fd=4,own=1539502703,cases=[dict(kind=0,row=j,parents=ps[j],budget=64,cap=81)for j in roster]))
 ids=['G','A1','A2','A3','A4','A5','B1','B2','B3'];ps=[[],[0],[1],[2],[3],[4],[0],[6],[7]];models.append(dict(kind='synthetic-budget-replacement',name='two-competing-branches',ids=ids,parents=ps,k=20,md=128,fd=200,own=1,cases=[dict(kind=1,row=0,parents=[5,8],budget=2,cap=3)]))
 first.append(str(len(models)))
 for m in models:
  first.append(' '.join(map(str,[len(m['ids']),m['k'],m['md'],m['fd'],m['own']])));first.extend(' '.join([x.encode().ljust(32,b'\0').hex(),vv(y)])for x,y in zip(m['ids'],m['parents']));first.append(str(len(m['cases'])));first.extend(' '.join(map(str,[q['kind'],q['row'],q['cap'],q['budget'],vv(q['parents'])]))for q in m['cases'])
 raw=('\n'.join(first)+'\n').encode();(out/'guard-reference.txt').write_bytes(raw);r=dict(scope='Actual original source tips + explicit counterfactual known disqualification, invalid processing point and dropped tip; original public small DAG reduced depth and labeled synthetic budget replacement. No actual runtime/status or current.',prior=f,prior_package=sha((A/'PACKAGE-SHA256.txt').read_bytes()),input_sha256=sha(raw),archive_cases=ac,models=models);text=json.dumps(r,indent=2,sort_keys=True)+'\n';q=H/'FIXTURES.json';q.write_text(text)if write else None
 if not write:assert q.read_text()==text
 return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--prior',type=Path,required=True);p.add_argument('--write',action='store_true');a=p.parse_args();gen(a.stage,a.prior,a.write)
