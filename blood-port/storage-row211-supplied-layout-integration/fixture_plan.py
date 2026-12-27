#!/usr/bin/env python3
"""Derive one deterministic local fixture stream from exact earlier Python/original Rust receipts.
Default computes hashes/counts only in memory. Optional --out creates a NEW local file (unrun here).
"""
from pathlib import Path
import argparse,sys,hashlib,io,contextlib,runpy,json
p=argparse.ArgumentParser()
for n in ('raw_reference','serde_receipt','expected_layout','edge_controls','edge_receipt','prior_revised_controls','prior_revised_receipt','depth_reference','depth_receipt','original_rust','native_join','physical_review','root_cross_receipt','edge_source_pins'):
 p.add_argument(n,type=Path)
p.add_argument('--out',type=Path);a=p.parse_args()
h=lambda b:hashlib.sha256(b).hexdigest()
le=lambda n,w:int(n).to_bytes(w,'little')
def sha_file(p):return h(p.read_bytes())
for name,expected in {'edge_source_pins': 'cf8ed576dfd3db946ed9bd550468db9af8c2a45e36729ba9c489caf4b9853852', 'edge_receipt': '517ecb528c93f23ca0240d158b4c0c43c349252ed332a7f827f47af9bfc2fdfe', 'prior_revised_receipt': 'a44f5e06e56b823df903b0f264b00128ce38ffc9232ee06c06834a9219873914', 'depth_reference': '553683bf73daf46af37e037a36c74213ae8889213129341245d527a2daea07f1', 'depth_receipt': '171d136e015f98e9e37562b0e787d8abac91b29cfaa5534561488cad5187a2b6', 'serde_receipt': 'c3939a8fbe5b3fd309eece95c9a797d50a10617da144cce286e22d82175301c3', 'expected_layout': 'b82154e73fc3f2934204832a931af8ac80cd7b5e544c4b5ffabe217372655829', 'root_cross_receipt': 'e5c04e432ddf1aecd132746726fe154c9ad4a7ae3705d4a0f0234537c29751fd'}.items():assert sha_file(getattr(a,name))==expected,name
pins=json.loads(a.edge_source_pins.read_text());assert sha_file(a.prior_revised_controls)==pins['proposed_output_shas']['proposed/revised_controls.py']
assert sha_file(a.edge_controls)=='3f3105250bb4361eb629d7d4c7a800692c80f1c9687e5489efd639d5e50e5056'
# Execute only own previously frozen independent source/control oracles, not external code or any compiler.
def read_script(f,args,expected):
 save=sys.argv[:];sys.argv=[str(f)]+list(map(str,args));b=io.StringIO()
 try:
  with contextlib.redirect_stdout(b):r=runpy.run_path(str(f),run_name='__main__')
 finally:sys.argv=save
 assert b.getvalue().encode()==expected.read_bytes(),f
 return r
common=(a.raw_reference,a.serde_receipt,a.expected_layout)
edge=read_script(a.edge_controls,common,a.edge_receipt)
prior=read_script(a.prior_revised_controls,common,a.prior_revised_receipt)
depth=read_script(a.depth_reference,(a.original_rust,a.native_join,a.physical_review),a.depth_receipt)
assert len(edge['fixture_rows'])==62 and len(prior['cases_h'])+len(prior['cases_g'])==31 and len(depth['tests'])==12
hb=edge['hb'];gbs=edge['gbs'];assert len(hb)==500 and len(gbs)==4
gb=gbs[0];original_set={hb,*gbs}
cases=[]
def add(suite,group,name,x,y,shape,exact,origin):
 cases.append((suite,group,name,x,y,shape,exact,origin))
for z,x in edge['fixture_rows']:
 add(0,1 if z['group']=='header'else 2,z['case'],x,b'',int(z['structural_profile_shape']),int(z['exact_sealed_scope']),0 if x in original_set else 1)
for group,rows in ((1,prior['cases_h']),(2,prior['cases_g'])):
 for name,x,shape,exact in rows:add(1,group,name,x,b'',int(shape),int(exact),0 if x in original_set else 1)
for name,x,y,exact in depth['tests']:add(2,3,name,x,y,2,int(exact),2)
assert len(cases)==105
# Framing: magic8 count LEu16, base actual header/gd length u32+bytes each,
# each: suite,group,shape,expect_exact,origin (u8), ordinal u16,
# A len u32, B len u32, A/B bytes. Group1/2 B empty, group3 independent 03/04.
fixture=b'KBL211W1'+le(len(cases),2)+le(len(hb),4)+hb+le(len(gb),4)+gb
rows=[]
for i,(suite,group,name,x,y,shape,exact,origin) in enumerate(cases):
 assert len(x)<=16384 and len(y)<=128
 assert (group in (1,2)and shape in (0,1)and origin in (0,1)and len(y)==0) or (group==3 and suite==2 and shape==2 and origin==2)
 fixture+=bytes([suite,group,shape,exact,origin])+le(i,2)+le(len(x),4)+le(len(y),4)+x+y
 rows.append(dict(ordinal=i,suite=suite,group=group,case=name,shape=shape,exact=exact,origin_class=origin,a_len=len(x),b_len=len(y),a_sha=h(x),b_sha=h(y)))
assert len(fixture)<=131072
full=[r for r in rows if r['group']!=3];modeled=[r for r in rows if r['group']==3]
assert len(full)==93 and sum(x['exact']for x in full)==30 and sum(x['shape']==0 for x in full)==40 and sum(x['shape']==1 and x['exact']==0 for x in full)==23
assert sum(x['origin_class']==0 for x in full)==10 and sum(x['origin_class']==1 and x['exact']==1 for x in full)==20
assert len(modeled)==12 and sum(x['exact']for x in modeled)==1
assert sum(s==0 and g in (1,2)and o==0 for s,g,n,x,y,sh,e,o in cases)==5
# same prior actual cross read pins, separate semantic and physical owners
cross=json.loads(a.root_cross_receipt.read_text());layout=json.loads(a.expected_layout.read_text());modeled_layout=json.loads(a.depth_receipt.read_text())
assert cross['native_record_preview_executed'] and cross['strict_fixed_pow_actual_failed_before_physical_lookup'] and not cross['common_consensus_generation']
counts=[105,93,30,40,23,10,20,12,1,11,500,1280]
expect={}
for rev,pin in cross['expected_actual_cross_pins'].items():
 msg=b'KBR211W1'+bytes.fromhex(pin)+hashlib.sha256(fixture).digest()+bytes.fromhex(layout['join_pin']+layout['predicted_header_layout_sha']+layout['normalized_ghost_pin']+modeled_layout['non_daa_layout_sha']+modeled_layout['depth_layout_sha'])+b''.join(le(x,8)for x in counts)
 expect[rev]=h(msg)
if a.out:
 with a.out.open('xb')as f:f.write(fixture)
print(json.dumps(dict(scope='fixture plan for prior actual original-source bincode output + synthetic controls + source-derived modeled 03/04; new Blood uncompiled/unrun',bytes=len(fixture),fixture_sha=h(fixture),base_header_sha=h(hb),base_gd_sha=h(gb),case_counts=counts,expected_layout_read_pins=expect,materialized=bool(a.out),compiled_blood=False,current_admission=False,actual_status=False,actual_write=False,physical_records_present=False,rows=rows),sort_keys=True,indent=2))
