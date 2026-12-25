#!/usr/bin/env python3
"""Differential of existing Blood comparator against compiled original v2.3.0 Rust."""
import argparse,hashlib,importlib.util,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;BASE=P/'pruning-proof-comparison'
PINS={
 'compare.blood':'ea752af886b44c5b690d4ae2cca6dcd33577c88ef1692478ad37839a0d88137c',
 'derive.blood':'d1b9a190056825aa6ad6d2e26adfaa6feb5b4ac5c4dd4dd8b4cc66ca2c7704b1',
 'structure.blood':'7626f8b1cd61d1cf66ed000bd53f510eb7595b109d4eec2fb35c51048c5bc9ba',
 'header.blood':'da7fccc284e7e8cd74e39448808ec62fed2935608625af9d930805560a5ca6d5',
 'pow.blood':'ff96f5828e13cad3cb30b1cea2885b77dd4cfdee5545bdb64e713637539a4ed1',
 'target.blood':'ce91d6971e207b63b5f5c91feda9f7270a96c8748bbd291ebbdc5a66b0c0205d',
 'work.blood':'5c418d94e7578945f7abe131e58c5fae0db32b6834169774c5f460a176998f29',
 'coloring.blood':'915fceeabe27098dcc8c410c78bc40e552b940fccecb66761dd791a9da5d6d35',
 'oracle_tests.blood':'71ae4156c86585191f5128ddb11e7aa848847c01a4ff503f17c9e3d90945a661',
 'boundaries.blood':'240dadb00d25d2d626602c5a4380b68f0d7855ace521a3255064dbd15ff4fa10',
 'tools/generate_vectors.py':'5a0e962c66aaef2ebdfb5a3424150c1252c609cf3045e20978a073edea52c051',
 'tools/level_oracle.py':'2436e450f6de2a8de2b84ce99f57cc2ee84a9a178e3009e4424b0d9d65bb4dd1',
}
def pin(path,h):x=path.read_bytes();assert hashlib.sha256(x).hexdigest()==h,path;return x
def read(n):return pin(BASE/n,PINS[n])
def rust(root):
 s=pin(root/'consensus/src/processes/pruning_proof/validate.rs','b63bb0528b6288a02bb45a51d6153bca76abcb511ffce157c749882d7578ca3f').decode()
 a=s[s.index("impl ProofLevelContext<'_> {"):s.index('impl ProofContext {')]
 b=s[s.index('    fn compare_proofs_inner('):]
 b=b[:b.index('    /// Compares two MLS pruning proofs')]
 return (H/'oracle.template.rs').read_text().replace('/*LEVEL_CONTEXT*/',a).replace('/*ORIGINAL_COMPARE*/',b)
MAX=(1<<192)-1
REASONS=['SuperiorCommonWork','InsufficientBlueWork','DefenderGenesis','SuperiorHigherThreshold','NotEnoughHeaders']
def hh(x):return x.to_bytes(32,'big').hex() if x is not None else 'fe'*32
def ww(x):return x.to_bytes(24,'big').hex()
def raw(x):return str(list(x.to_bytes(32,'big')))
def workbytes(x):return str(list(x.to_bytes(24,'big')))
def side_line(levels,pp,ppwork):
 a=[hh(pp),ww(ppwork)]
 for level in levels:
  a.append(str(len(level)))
  for r in level:a.extend([hh(r['hash']),hh(r['sp']),str(r['score']),ww(r['work'])])
 return a
def line(case):
 _,dl,dp,dpp,cl,cp,cpp,top,m,g,dr,cr,_=case
 return ' '.join([str(top),str(m),hh(g),ww(dr),ww(cr)]+side_line(dl,dp,dpp)+side_line(cl,cp,cpp))
def want(result):
 return [str(REASONS.index(result['reason'])),str(result['level']),'-' if result['common'] is None else hh(result['common'])]+[ww(result[k])for k in ('dper','cper','dd','cd','dt','ct')]
def archived():
 for x in PINS:read(x)
 sys.path.insert(0,str(BASE/'tools'))
 try:
  spec=importlib.util.spec_from_file_location('existing_comparison_generator',BASE/'tools/generate_vectors.py')
  m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 finally:sys.path.pop(0)
 old=m.emit;cases=[]
 def emit(name,a,b,top,depth,k,dr,cr):
  text,expected=old(name,a,b,top,depth,k,dr,cr)
  dl,dp,dpp=m.derive_side(a,top,depth,k);cl,cp,cpp=m.derive_side(b,top,depth,k)
  g=int.from_bytes(a['pool'][a['genesis']],'big')
  cases.append((name,dl,dp,dpp,cl,cp,cpp,top,depth,g,dr,cr,expected))
  return text,expected
 m.emit=emit
 text=m.gen()
 assert text.encode()==read('oracle_tests.blood') and len(cases)==22
 return cases
def expected(dl,dp,dpp,cl,cp,cpp,top,m,g,dr,cr):
 dper=max(0,dr-dpp);cper=max(0,cr-cpp);default=dict(level=65535,common=None,dper=dper,cper=cper,dd=0,cd=0,dt=0,ct=0)
 for l in range(top+1):
  if cl[l][-1]['score']<2*m:continue
  dm={r['hash']:r for r in dl[l]};cm={r['hash']:r for r in cl[l]}
  path=[cl[l][-1]]
  while path[-1]['sp'] is not None:path.append(cm[path[-1]['sp']])
  common=next((r for r in path if r['hash']in dm),None)
  if common is not None:
   dd=max(0,dl[l][-1]['work']-dm[common['hash']]['work']);cd=max(0,cl[l][-1]['work']-common['work'])
   dt=min(MAX,dd+dper);ct=min(MAX,cd+cper)
   return dict(superior=ct>dt,reason=REASONS[0 if ct>dt else 1],level=l,common=common['hash'],dper=dper,cper=cper,dd=dd,cd=cd,dt=dt,ct=ct)
 if dp==g:return dict(default,superior=True,reason=REASONS[2])
 for l in reversed(range(top+1)):
  if cl[l][-1]['score']>=2*m and dl[l][-1]['score']<2*m:return dict(default,superior=True,reason=REASONS[3],level=l)
 return dict(default,superior=False,reason=REASONS[4])
def rec(h,sp,s,w):return dict(hash=h,sp=sp,score=s,work=w)
def branch(root,tip,score,weight,rootwork=0):
 return [rec(root,None,0,rootwork),rec(tip,root,score,weight)]
def compact_cases():
 # Synthetic compact STORE records only. Scores up to 2000 represent
 # boundary inputs to source comparator, never reconstructed/admitted DAG.
 out=[]
 def add(name,dl,cl,dp=8,cp=9,dpp=100,cpp=100,dr=100,cr=100,g=0):
  top=len(dl)-1;m=1000
  assert len(dl)==len(cl)
  r=expected(dl,dp,dpp,cl,cp,cpp,top,m,g,dr,cr)
  out.append((name,dl,dp,dpp,cl,cp,cpp,top,m,g,dr,cr,r))
 d0=branch(1,8,2000,99);d1=branch(2,8,2000,100)
 add('actual_m_1999_skips_lower_level', [d0,d1],[branch(1,9,1999,1),branch(2,9,2000,101)])
 add('actual_m_2000_equal_lower_first_decides', [d0,d1],[branch(1,9,2000,99),branch(2,9,2000,1000)])
 add('actual_m_2000_strict_lower_first_wins', [d0,d1],[branch(1,9,2000,100),branch(2,9,2000,1)])
 add('actual_m_saturating_both_max_tie', [d0,d1],[branch(1,9,2000,99),branch(2,9,2000,1000)],dpp=0,cpp=0,dr=MAX,cr=MAX)
 # Shared header 7 exists outside challenger selected chain; not common.
 d=[rec(1,None,0,0),rec(7,1,4,4),rec(8,1,2000,200)]
 c=[rec(2,None,0,0),rec(7,2,5,6),rec(9,2,2000,400)]
 add('common_off_challenger_chain_not_common',[d],[c])
 # Defender has shared 7 on side branch, still source common membership.
 c=[rec(2,None,0,0),rec(7,2,5,6),rec(9,7,2000,400)]
 add('common_off_defender_chain_qualifies',[d],[c])
 add('actual_m_no_common_descending_highest',[branch(1,8,1999,100)]*3,[branch(2,9,1999,1),branch(3,9,2000,50),branch(4,9,2000,51)])
 add('source_genesis_exception_conditional_only',[[rec(0,None,0,0)]]*2,[branch(2,9,1999,50)]*2,dp=0,dpp=0,dr=0)
 add('relay_below_pp_clamps_zero',[d0],[branch(1,9,2000,100)],dpp=1000,cpp=1000,dr=1,cr=0)
 return out
def lit_side(levels,pp,globalwork,g):
 # Typed derived test-store vectors, directly target comparison kernel.
 # No validity claim; full public compare_trusted remains gated separately.
 hashes=sorted({g,pp}|{r['hash']for level in levels for r in level})
 ix={x:i for i,x in enumerate(hashes)}
 pool=list(b''.join(x.to_bytes(32,'big') for x in hashes))
 hs=[]
 for x in hashes:
  hs.append(f'HeaderMeta{{hash_id:{ix[x]},level:0,blue_score:0,daa_score:0,work_be:{workbytes(globalwork if x==pp else 0)},offsets:[0],parents:[]}}')
 proofs=[];derived=[]
 for l in levels:
  proofs.append('ProofRows{headers:'+str([ix[r['hash']]for r in l])+'}')
  rs=[]
  for r in l:
   sp=65535 if r['sp'] is None else ix[r['sp']]
   rs.append(f'DerivedRow{{header:{ix[r["hash"]]},selected_parent:{sp},blues:[],reds:[],blue_score:{r["score"]},blue_work_be:{workbytes(r["work"])}}}')
  derived.append('DerivedLevel{rows:['+','.join(rs)+']}')
 a=f'ProofInput{{pool:{pool},headers:['+','.join(hs)+'],bits:[],proof:['+','.join(proofs)+f'],genesis_id:{ix[g]}}}'
 d=f'DerivedProof{{structure:StructureOnly{{pruning_point:{ix[pp]},roots:[],tips:[],counts:[],next_level_anchors:[]}},levels:['+','.join(derived)+'],canonical_pow_checked:false}'
 return a,d
def compact_blood(cases):
 out=['namespace kaspa.pruningproofstructure','// SYNTHETIC compact store boundary inputs only; no valid proof or authority.']
 for name,dl,dp,dpp,cl,cp,cpp,top,m,g,dr,cr,e in cases:
  a,da=lit_side(dl,dp,dpp,g);b,db=lit_side(cl,cp,cpp,g)
  ctx=f'TrustedContext{{genesis_hash:{raw(g)},defender_pruning_point:{raw(dp)},defender_proof_digest:[],defender_daa:[],challenger_daa:[],defender_relay_work_be:{workbytes(dr)},challenger_claimed_relay_work_be:{workbytes(cr)},max_level:{top},m:{m},max_parents:16,k:124}}'
  out += [f'test "{name} compiled Rust compact-store boundary" {{',f'let a={a}',f'let da={da}',f'let b={b}',f'let db={db}',f'let c={ctx}','let r=compare_levels(a,da,b,db,c)',f'assert r.superior=={str(e["superior"]).lower()} && r.reason is .{e["reason"]}',f'assert r.level=={e["level"]} && r.common_hash=='+('[]'if e['common']is None else raw(e['common']))]
  for field,key in [('defender_period_work','dper'),('challenger_period_work','cper'),('defender_level_diff','dd'),('challenger_level_diff','cd'),('defender_total','dt'),('challenger_total','ct')]:
   out.append(f'assert r.{field}=={workbytes(e[key])}')
  out.append('}')
 return '\n'.join(out)+'\n'
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--rust-root',required=True,type=Path);ap.add_argument('--blood',default='blood');ap.add_argument('--rustc',default='rustc');a=ap.parse_args()
 env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
 def run(cmd,**kwargs):return subprocess.run(cmd,env=env,check=True,**kwargs)
 old=archived();new=compact_cases();cases=old+new
 with tempfile.TemporaryDirectory(prefix='tn10-proof-comparison-')as t:
  t=Path(t);pkg=t/'pkg';pkg.mkdir()
  (t/'oracle.rs').write_text(rust(a.rust_root));run([a.rustc,'--version'])
  run([a.rustc,'--edition=2024','-A','warnings',t/'oracle.rs','-o',t/'oracle'])
  actual=run([t/'oracle'],input='\n'.join(map(line,cases))+'\n',text=True,capture_output=True).stdout.splitlines()
  assert len(actual)==len(cases)
  for case,v in zip(cases,actual):assert v.split()==want(case[-1]),(case[0],v,want(case[-1]))
  print('PASS compiled original Rust comparator and method-derived exact receipts',len(cases),'cases',len(old),'previous independently derived graph fixtures,',len(new),'actual-M=1000 typed compact-store boundaries',flush=True)
  for x in new:print(x[0],x[-1]['reason'],'decisive level',x[-1]['level'],flush=True)
  for n in PINS:
   if n.endswith('.blood'):(pkg/n).write_bytes(read(n))
  shutil.copyfile(H/'package.blood',pkg/'package.blood')
  (pkg/'compact_reference_tests.blood').write_text(compact_blood(new))
  for cmd in (['check'],['lint'],['test','--engine','vm','--timeout','180'],['test','--engine','native','--timeout','180']):
   run([a.blood,'--db',t/'db',*cmd],cwd=pkg)
if __name__=='__main__':main()
