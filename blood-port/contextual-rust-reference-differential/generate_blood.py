#!/usr/bin/env python3
"""Generate direct Blood numerical fixtures from actual compiled Rust outputs."""
from pathlib import Path
import argparse,json,hashlib
from run_reference import compare,load_inputs,Read,MISS
H=Path(__file__).resolve().parent;P=H.parent
def hx(v):return 'unhex(b"'+v+'")'
def nlist(v):return '['+','.join(f'{x}u64' for x in v)+']'
def mrow(id,bits,ts,work,score=0,daa=0):
 return f'kaspa.archive_windows.Meta{{id:{hx(id)},bits:{bits}u32,timestamp:{ts}u64,blue_score:{score}u64,blue_work_be:{hx(work)},daa_score:{daa}u64}}'
def generate(stage):
 summary,current,cases=compare(stage)
 common='''namespace kaspa.contextual_diff
priv fn unhex(s:[u8])->Vec<u8>{
    if s.len()%2!=0 {return []}
    let out:Vec<u8>=[]
    for i in 0..s.len()/2 {
        let a=s[2*i];let b=s[2*i+1]
        let x=if a>=97 {a-87} else {a-48}
        let y=if b>=97 {b-87} else {b-48}
        out.push(x*16+y)
    }
    out
}
priv fn projected_current()->kaspa.archive_windows.Rules {
    let max=Vec.filled(32,255u8);max[0]=127
    kaspa.archive_windows.Rules{difficulty_capacity:661,difficulty_min:150,difficulty_interval:40,pmt_capacity:27,pmt_interval:100,target_time_ms:100,max_target_be:move max,k:124}
}
priv fn be(v:u64,n:u64)->Vec<u8>{
    let out=Vec.filled(n,0u8)
    for i in 0..8 {out[n-1-i]=((v>>(8*i))&255).to_u8()}
    out
}
priv fn row_style(style:u64,n:u64,p:u64,parent:u32,t0:u64,selected:u64)->Vec<kaspa.archive_windows.Meta>{
    let out:Vec<kaspa.archive_windows.Meta>=[kaspa.archive_windows.Meta{id:Vec.filled(32,if selected==0 {220u8} else {221u8}),bits:if selected==0 {511705087u32} else {parent},timestamp:t0,blue_score:0,blue_work_be:Vec.filled(24,0u8),daa_score:0}]
    let pattern:[u32;3]=[511705087u32,486604799u32,503381?u32]
    for i in 0..n+p {
        let bits=if style==3 {545259519u32} else if style==7 {511705087u32} else {pattern[i%3]}
        let ts=if style==3 {t0+i*100000} else if style==2 || style==5 {if i<n {t0} else {t0+i}} else if style==7 {t0+i*7000} else {t0+(i*7919)%100000}
        out.push(kaspa.archive_windows.Meta{id:be(1+n+p-i,32),bits:bits,timestamp:ts,blue_score:0,blue_work_be:be(i/7+1,24),daa_score:0})
    }
    out
}
priv fn check_numbers(r:kaspa.archive_windows.Rules,m:[kaspa.archive_windows.Meta],ds:[u64],ps:[u64],sp:u64,bits:u32,median:u64) {
    let .Some(t)=kaspa.archive_windows.sampled_target(r,m,ds,sp) else {assert false;return}
    assert t.bits==bits
    let .Some(v)=kaspa.archive_windows.sampled_pmt(r,m,ps,sp) else {assert false;return}
    assert v==median
}
'''
 common=common.replace('503381?u32',str(0x1e00ffff)+'u32')
 # Exact previously verified Blood fixed-proof comparison and measured level.
 for path,start,end in [('tn10-header-bundle-context/isolation.blood','fn proof_level(','// Extra canonical-shape'),('pow-validation/pow.blood','fn at_or_below(','\n}\n')]:
  assert hashlib.sha256((P/path).read_bytes()).hexdigest()=={'tn10-header-bundle-context/isolation.blood':'e385d97e0eed5bda7b1a154825b7886548045b7d5bc7caf72b929160e84e5f46','pow-validation/pow.blood':'ff96f5828e13cad3cb30b1cea2885b77dd4cfdee5545bdb64e713637539a4ed1'}[path]
  s=(P/path).read_text();x=s.index(start);y=s.index(end,x)
  snippet=s[x:y+2] if end=='\n}\n' else s[x:y].rstrip()
  common+='\npriv '+snippet+'\n'
 # Compare each actual captured target once and *every* measured PoW/level.
 # Grouping by declared target only avoids rerunning the same expensive
 # wide division; all 251 independent original captures have own digest.
 small=[];large=[]
 for i,(x,expected)in enumerate(zip(cases,summary['synthetic'])):
  sp=0
  order=lambda ids:sorted(ids,key=lambda j:(x['rows'][j]['work'],x['rows'][j]['id']))
  ds=[j+1 for j in order(range(x['n']))];ps=[j+1 for j in order(range(x['n'],x['n']+x['p']))]
  s=f'''test "synthetic current-rule {x['style']} Rust parity" {{
 let m=row_style({i},{x['n']},{x['p']},{x['parent']}u32,{x['t0']},{x['selected']})
 check_numbers(projected_current(),m,{nlist(ds)},{nlist(ps)},0,{expected['bits']}u32,{expected['pmt']})
}}
'''
  (large if x['n']>150 else small).append(s)
 groups={}
 for x in current:groups.setdefault(x['bits'],[]).append(x)
 for j,(bit,rows)in enumerate(sorted(groups.items())):
  assert len(set((x['work'],x['target'])for x in rows))==1
  s=f'''test "current measured fixed target group {j} ({len(rows)} headers)" {{
 let .Some(t)=kaspa.difficulty.decode_compact_be({bit}u32) else {{assert false;return}}
 assert t=={hx(rows[0]['target'])}
 let .Some(w)=kaspa.blockwork.calc_work_be({bit}u32) else {{assert false;return}}
 assert w=={hx(rows[0]['work'])}
 assert kaspa.difficulty.encode_compact_be(t)==.Some({bit}u32)
'''
  for i,x in enumerate(rows):
   s+=f' let p{i}={hx(x["pow"])};assert at_or_below(p{i},t);assert proof_level(p{i},250u8)==.Some({x["level"]}u8)\n'
  s+='}\n';small.append(s)
 # Seven actual original sampled cache-miss contexts, using only the
 # original selected parent/header metadata and Rust-derived rosters.
 # Expected numeric output from compiled original methods.
 h,e,*_=load_inputs();r=Read(stage/'miss.bin',b'KBCMISS1');assert r.u()==len(MISS)
 for row in MISS:
  row2,bit,daa,pm=[r.u()for _ in range(4)];ds=r.v();ps=r.v();assert row==row2
  ix=[e[row]['selected']]+sorted((set(ds)|set(ps))-{e[row]['selected']})
  mp={x:j for j,x in enumerate(ix)}
  meta=[mrow(h[q]['hash'],h[q]['bits'],h[q]['timestamp'],h[q]['blueWork'].zfill(48),h[q]['blueScore'],h[q]['daaScore'])for q in ix]
  s=f'''test "actual historical cold window row {row} Rust parity" {{
 let m=[{','.join(meta)}]
 check_numbers(kaspa.archive_windows.custom_1bps(),m,{nlist([mp[q]for q in ds])},{nlist([mp[q]for q in ps])},0,{bit}u32,{pm})
}}
'''
  small.append(s)
 r.end()
 files={'helpers.blood':common,'small_tests.blood':'namespace kaspa.contextual_diff\n'+'\n'.join(small),'large_tests.blood':'namespace kaspa.contextual_diff\n'+'\n'.join(large)}
 return files
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--rust-stage',required=True,type=Path);a.add_argument('--check',action='store_true');x=a.parse_args()
 files=generate(x.rust_stage)
 for name,content in files.items():
  if x.check:assert (H/name).read_text()==content,name
  else:(H/name).write_text(content)
 print('generated fixtures unchanged' if x.check else 'generated fixtures',len(files))
