#!/usr/bin/env python3
from pathlib import Path
import json,hashlib,argparse
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def generate(write):
 s=P/'smt-incremental-batch';v=P/'archive-processed-virtual-commit'
 assert sha(s/'PACKAGE-SHA256.txt')=='3eba9e9b01106a97e90acb47dd9d931d5831676ee74973883ea0ba40120d2e00'
 assert sha(v/'PACKAGE-SHA256.txt')=='6556302676b1614650dc01842ea2b23803cf1219237414837953245ce31655bb'
 for old in (s,v):
  for l in (old/'PACKAGE-SHA256.txt').read_text().splitlines():
   h,n=l.split('  ',1);assert sha(old/n)==h,(old.name,n)
 sf=json.load(open(s/'FIXTURES.json'));vf=json.load(open(v/'FIXTURES.json'));c=sf['cases'][0]
 assert c['name']=='archive_655_657_660'and c['steps'][0]['blue']==657 and c['steps'][1]['blue']==658
 assert vf['lane_seed_656']['parent_root']==c['initial_root'] and vf['virtual_657']['parent_root']==c['steps'][0]['canonical_root'] and vf['virtual_657']['lanes_root']==c['steps'][1]['canonical_root']
 rows={x['row']:x for x in vf['body_rows']}
 assert rows[657]['id']==c['steps'][0]['block'] and rows[660]['id']==c['steps'][1]['block'] and rows[655]['id']!=rows[656]['id']
 x=lambda t:'['+','.join(map(str,bytes.fromhex(t)))+']'
 text=['namespace kaspa.archive_virtual_selection','priv struct SmtPin{parent_row:u64,block:Vec<u8>,root:Vec<u8>,rows_digest:Vec<u8>,bytes:u64,rows:u64,blue:u64,branches:u64,max_depth:u64,payload:Vec<u8>,shortcut:Vec<u8>,count:u64}','priv fn qualified_smt_pin(row:u64)->Option<SmtPin>{']
 for row,parent,z in zip([657,660],[655,657],c['steps']):
  text.append(f' if row=={row}{{return .Some(SmtPin{{parent_row:{parent},block:{x(z["block"])},root:{x(z["canonical_root"])},rows_digest:{x(z["rows_sha256"])},bytes:{z["reference_bytes"]},rows:{z["rows"]},blue:{z["blue"]},branches:{z["branches"]},max_depth:{z["max_depth"]},payload:{x(z["metadata"]["payload"])},shortcut:{x(z["metadata"]["shortcut"])},count:{z["metadata"]["count"]}}})}}')
 text.extend([' .None','}','priv fn qualified_claim_fixture()->SmtClaim{SmtClaim{'+','.join([f'parent_id:{x(rows[655]["id"])}',f'parent_root:{x(c["initial_root"])}',f'qualified_id:{x(rows[657]["id"])}',f'qualified_root:{x(c["steps"][0]["canonical_root"])}',f'qualified_sequence:{x(vf["virtual_657"]["past_sequence"])}',f'child_id:{x(rows[660]["id"])}',f'child_root:{x(c["steps"][1]["canonical_root"])}',f'child_sequence:{x(vf["virtual_657"]["sequence"])}'])+'}}'])
 f=dict(scope='Opaque prior Qualified657/VirtualCommit witnessed by actual child660; rederive acceptance source lane transitions, create exact original SMT rows. Archive skip-PoW only; no database writes or authority.',prior_qualified_package=sha(v/'PACKAGE-SHA256.txt'),prior_qualified_receipt=sha(v/'VERIFICATION.json'),prior_qualified_fixture=sha(v/'FIXTURES.json'),prior_smt_package=sha(s/'PACKAGE-SHA256.txt'),prior_smt_receipt=sha(s/'VERIFICATION.json'),prior_smt_fixture=sha(s/'FIXTURES.json'),prior_original_rust=sha(s/'RUST-REFERENCE.json'),narrow_wire=vf['wire_sha256'],headers=vf['header_source'],rows=[655,657,660],same_state_wrong_parent=rows[656]['id'],case=c,state657=vf['virtual_657']['past_root'],sequence657=vf['virtual_657']['past_sequence'],state660=vf['virtual_657']['root'],sequence660=vf['virtual_657']['sequence'])
 for p,w in ((H/'pins.blood','\n'.join(text)+'\n'),(H/'FIXTURES.json',json.dumps(f,sort_keys=True,indent=2)+'\n')):
  if write:p.write_text(w)
  else:assert p.read_text()==w
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');generate(p.parse_args().write)
