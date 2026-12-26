#!/usr/bin/env python3
"""Blood differential test expectations come ONLY from compiled Rust output."""
from pathlib import Path
import sys,tempfile,json,hashlib,argparse
from run_reference import inputs
H=Path(__file__).resolve().parent;PIN='7860547dde93a58423ae1661647a4b91a3a58b8b1b5fd10f71120e362999fd1f'
h=lambda b:hashlib.sha256(b).hexdigest()
num=lambda x:str(x)+'u64'
arr=lambda a:'['+','.join(map(num,a))+']'
def generate(ref,check):
 b=(H/'rust-reference-receipt.json').read_bytes();assert h(b)==PIN
 r=json.loads(b)
 with tempfile.TemporaryDirectory()as td:
  p=Path(td)/'input';meta=inputs(ref,p);assert h(p.read_bytes())==r['fixture_input_sha256']
 small='namespace kaspa.scalable_proof\n';large=small
 for o,m in zip(r['models'],meta):
  assert o['model']==m['model']and o['source']==m['source']and o['source_sha256']==m['source_sha256']
  ids=m['ids'];parents=m['parents'];offset=[0];edges=[]
  for v in parents:edges+=v;offset.append(len(edges))
  if m['kind']=='text':ks='red_test_text(['+','.join(json.dumps(x)for x in ids)+'],'+num(m['own'])+')'
  else:ks='red_test_numeric('+arr(ids)+','+num(m['own'])+')'
  s=f'test "compiled Rust virtual parent and finality model {m["model"]}" {{\n let .Ok(m)=build_red_model({ks},{arr(offset)},{arr(edges)},{num(m["k"])},{num(m["md"])},{num(m["fd"])}) else{{assert false;return}}\n assert red_summary(m).pin==unhex(b"{o["rust_model_pin"]}")\n'
  for j,c in enumerate(o['caps']):
   q=c['rust_output']
   s+=f' let .Ok(c{j})=controlled_pick(m,{num(c["selected"])},{arr(c["candidates"])},{num(c["cap"])},{num(c["budget"])},{num(c["point"])}) else{{assert false;return}}\n'
   s+=f' assert controlled_cap_pin(c{j})==unhex(b"{q["pin"]}")&&c{j}.parents=={arr(q["parents"])}&&!c{j}.current_admission\n'
   if o['model']==13 and c['budget']==2:s+=f' assert c{j}.rejected_candidates>0\n'
   if len(c['candidates'])>c['cap']*3:s+=f' assert c{j}.considered_limit=={num(c["cap"]*3)}&&c{j}.initial_candidate_count=={num(len(c["candidates"]))}\n'
  for j,c in enumerate(o['finality']):
   s+=f' let .Ok(f{j})=controlled_finality(m,{arr(c["parents"])},{num(c["point"])}) else{{assert false;return}}\n assert controlled_finality_pin(f{j})==unhex(b"{c["pin"]}")&&f{j}.computed=={num(c["computed"])}&&f{j}.virtual_point=={num(c["virtual"])}&&!f{j}.current_admission\n'
   if o['model']==1 and c['point']==18:s+=f' assert f{j}.retained_cache_below_point&&f{j}.fallback\n'
  s+='}\n'
  if m['rows']==512:large+=s
  else:small+=s
 for f,s in [('small_tests.blood',small),('large_tests.blood',large)]:
  p=H/f
  if check:assert p.read_text()==s,f
  else:p.write_text(s)
 print('compiled Rust expected fixture outputs, cap16 finality42, exact fixture input and Rust receipt pin',PIN)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--reference',type=Path,default=H.parent.parent);a.add_argument('--check',action='store_true');o=a.parse_args();generate(o.reference.absolute(),o.check)
