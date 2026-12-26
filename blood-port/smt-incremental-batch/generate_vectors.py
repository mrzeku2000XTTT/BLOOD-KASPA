#!/usr/bin/env python3
from pathlib import Path
import json,argparse
H=Path(__file__).resolve().parent
def generate(write):
 f=json.load(open(H/'FIXTURES.json'));out=['// Generated from independent canonical root and original compiled batch byte reference.','namespace kaspa.smt_incremental','priv fn vx(s:[u8])->Vec<u8>{let b:Vec<u8>=[];for i in 0..s.len()/2{let a=s[2*i];let c=s[2*i+1];let hi=if a<=57{a-48}else{a-87};let lo=if c<=57{c-48}else{c-87};b.push((hi<<4u8)|lo)};b}','priv fn vl(mut b:Vec<u8>,x:u64){for i in 0..8{b.push(((x>>(8*i))&255).to_u8())}}','priv fn vw(a:[Row])->Vec<u8>{let b:Vec<u8>=[];vl(mut b,a.len());for x in a{vl(mut b,x.key.len());b.push_bytes(x.key);vl(mut b,x.value.len());b.push_bytes(x.value)};b}']
 x=lambda s:f'vx(b"{s}")'
 def lane(a):return f'Lane{{key:{x(a["key"])},tip:{x(a["tip"])},score:{a["score"]}}}'
 def edit(a):return f'Edit{{key:{x(a["key"])},tip:'+('.None'if a['tip']is None else '.Some('+x(a['tip'])+')')+'}'
 # Keep native sequential replays and allocation-budget independent split
 # tests. Splits reconstruct exact previous full lane map without trusting
 # the expected root alone, retaining exact compiled-original reference bytes.
 cases=list(f['cases'])
 for old in f['cases']:
  if old['name'] not in ('synthetic_promote_split','synthetic_shared_prefix'):continue
  lanes={l['key']:l.copy() for l in old['lanes']};score=old['score'];root=old['initial_root'];initial=old['original_initial_branches']
  # Compute canonical branch-count from independent fixture reference (not
  # using previous differential output as input).
  import runpy
  canon=runpy.run_path(str(H/'fixture.py'),run_name='canonical_only')['canon']
  for i,step in enumerate(old['steps']):
   rr,ns=canon(lanes);assert rr==root
   cases.append(dict(name=f'single_{old["name"]}_{i}',score=score,lanes=list(lanes.values()),steps=[step],initial_root=root,original_initial_branches=len(ns)))
   for ed in step['edits']:
    if ed['tip'] is None:lanes.pop(ed['key'],None)
    else:lanes[ed['key']]=dict(key=ed['key'],tip=ed['tip'],score=step['blue'])
   score=step['blue'];root=step['canonical_root']
 for case in cases:
  out+=[f'test "exact original {case["name"]}" {{',f' let .Ok(t)=from_lanes({case["score"]},['+','.join(map(lane,case['lanes']))+f'],{x(case["initial_root"])}) else{{assert false;return}}',f' assert tree_nodes(t).len()=={case["original_initial_branches"]}']
  for i,s in enumerate(case['steps']):
   inp=f'build(t,{s["blue"]},{x(s["block"])},['+','.join(map(edit,s['edits']))+f'],.Some({x(s["canonical_root"])}))'
   if s['reject_inconsistent']:out+=[f' assert {inp} is .Err(.Inconsistent)'];continue
   out+=[f' let prior_{i}=tree_root(t)',f' let .Ok(b)= {inp} else{{assert false;return}}',
      f' assert tree_root(next(b))=={x(s["original_root"])}&&changes(b).len()=={s["branches"]}&&max_depth(b)=={s["max_depth"]}',
      f' let row=rows(b)',f' assert updated(b)==['+','.join(map(x,s['updated']))+']',f' assert structural(b)==['+','.join(map(x,s['structural']))+']',
      f' let tomb_{i}:u64=0;for d in changes(b){{if d.value.len()==0{{tomb_{i}+=1}}}};assert tomb_{i}=={s["tombstones"]}']
   if s['metadata']:
    m=s['metadata'];out+=[f' let .Some(meta)=metadata_row({x(s["block"])},{x(m["payload"])},{m["count"]},{x(m["shortcut"])}) else{{assert false;return}};row.push(meta)']
   out+=[f' assert row.len()=={s["rows"]}',f' let raw=vw(row);assert raw.len()=={s["reference_bytes"]}&&cp(std.crypto.sha256(raw))=={x(s["rows_sha256"])}',f' assert tree_root(t)==prior_{i}',f' let .Ok(rt)=from_lanes({s["blue"]},tree_lanes(next(b)),tree_root(next(b))) else{{assert false;return}};assert same_nodes(tree_nodes(rt),tree_nodes(next(b)))',f' t=next(b)']
  out+=['}']
 # Actual archival from_transition path (not caller-provided edit list).
 case=f['cases'][0];lanes={l['key']:l for l in case['lanes']};score=case['score'];root=case['initial_root']
 for j,s in enumerate(case['steps']):
  out+=[f'test "actual archive derived lane transition {j}" {{',f' let .Ok(t)=from_lanes({score},['+','.join(map(lane,lanes.values()))+f'],{x(root)}) else{{assert false;return}}']
  for e in s['edits']:
   if e['tip'] is None:lanes.pop(e['key'])
   else:lanes[e['key']]=dict(key=e['key'],tip=e['tip'],score=s['blue'])
  l='['+','.join(map(lane,lanes.values()))+']'
  out+=[f' let .Ok(b)=from_transition(t,{s["blue"]},{x(s["block"])},{l},{x(s["canonical_root"])}) else{{assert false;return}}',f' let row=rows(b)']
  m=s['metadata'];out+=[f' let .Some(meta)=metadata_row({x(s["block"])},{x(m["payload"])},{m["count"]},{x(m["shortcut"])}) else{{assert false;return}};row.push(meta)',f' assert row.len()=={s["rows"]}&&cp(std.crypto.sha256(vw(row)))=={x(s["rows_sha256"])}',f' assert from_transition(t,{s["blue"]},{x(s["block"])},{l},{x(root)}) is .Err(.Root)','}']
  score=s['blue'];root=s['canonical_root']
 text='\n'.join(out)+'\n';p=H/'vectors.blood'
 if write:p.write_text(text)
 else:assert p.read_text()==text
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--write',action='store_true');generate(a.parse_args().write)
