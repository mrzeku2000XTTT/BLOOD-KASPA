#!/usr/bin/env python3
"""Exact prior live-state graph plus verified new archived SMT stage; no prior edits."""
from pathlib import Path
import hashlib,json,sys,shutil,runpy,argparse,re
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;sys.dont_write_bytecode=True
L=P/'archive-live-ibd-state-loopback';S=P/'archive-smt-witness-loopback'
sha=lambda b:hashlib.sha256(b).hexdigest()
def sources(write=False,provisional=False):
 for line in (L/'PACKAGE-SHA256.txt').read_text().splitlines():
  h,n=line.split('  ');assert sha((L/n).read_bytes())==h,n
 if not provisional:
  for line in (S/'PACKAGE-SHA256.txt').read_text().splitlines():
   h,n=line.split('  ');assert sha((S/n).read_bytes())==h,n
  files=[S/n for n in ('PACKAGE-SHA256.txt','SOURCE-SHA256.txt','STAGED-SHA256.txt','ACTUAL-ARCHIVE-SMT.json','VERIFICATION.json','stage.py','generate.py','transport_anchor.blood','common/wire.blood','common/pins.blood')]
 else:
  files=[S/n for n in ('SOURCE-SHA256.txt','STAGED-SHA256.txt','stage.py','generate.py','transport_anchor.blood','common/wire.blood','common/pins.blood')]
 files += [L/n for n in ('PACKAGE-SHA256.txt','SOURCE-SHA256.txt','STAGED-SHA256.txt','ACTUAL-LIVE-STATE-IBD.json','VERIFICATION.json','stage.py','generate.py','app/state_handoff.blood','client/client.blood')]
 text=''.join(f'{sha(p.read_bytes())}  {p.relative_to(U)}\n'for p in sorted(set(files)));f=D/'SOURCE-SHA256.txt'
 if write:f.write_text(text)
 elif not provisional:assert f.read_text()==text,'source mismatch'
 print(len(text.splitlines()),'exact prior live+SMT source pins',flush=True)
def package_map(root):
 out={}
 for p in root.rglob('package.blood'):
  m=re.search(r'name\s*:\s*"([^"]+)"',p.read_text())
  if m:assert m[1] not in out;out[m[1]]=p.parent
 return out
def stage(root,netroot,smtroot,write=False):
 a=runpy.run_path(str(L/'stage.py'),run_name='old_live_state_stage');a['sources'](False);a['stage'](root,netroot,False)
 b=runpy.run_path(str(S/'stage.py'),run_name='old_smt_stage');b['sources'](False);b['stage'](smtroot,False)
 old=package_map(root);smt=package_map(smtroot)
 # Exact previous read-only current observer prefix, extend only with the
 # original verified SMT suffix. Historical archive255 observer untouched.
 c=old['kaspa_peer_pruning_wire_sync']/'wire.blood';n=smt['kaspa_peer_pruning_wire_sync']/'wire.blood'
 assert n.read_bytes().startswith(c.read_bytes()),'current wire prefix no longer exact'
 c.write_bytes(n.read_bytes())
 # Exact sequence primitives already staged by previous complete state engine.
 a=old['kaspa_sequence_commit'];b=smt['kaspa_sequence_commit']
 for f in b.glob('*.blood'):
  if f.name!='package.blood':assert (a/f.name).read_bytes()==f.read_bytes(),f
 # Prior same namespace scaled proof graph, previously exact original source;
 # append only previously independently verified SMT projection+anchor sources.
 a=old['kaspa_scalable_pruning_proof_context'];b=smt['kaspa_scalable_pruning_proof_context']
 for f in ('context.blood','apply.blood','cover.blood','archive_projection.blood','builder.blood','coloring.blood','compact.blood'):
  assert (a/f).read_bytes()==(b/f).read_bytes(),f
 for f in ('archive_snapshot_link.blood','smt_context.blood','received_smt_expected.blood','layout_pins.blood','transport_anchor.blood'):
  if (a/f).exists():assert (a/f).read_bytes()==(b/f).read_bytes()
  else:shutil.copyfile(b/f,a/f)
 m=a/'package.blood';text=m.read_text().strip();assert text.endswith(']}') and 'kaspa_kip21_smt_proof_stream' not in text
 m.write_text(text[:-2]+',Dep{name:"kaspa_kip21_smt_proof_stream"}]}\n')
 shutil.copytree(smt['kaspa_kip21_smt_proof_stream'],root/'smt-core')
 shutil.copytree(smt['kaspa_archive_smt_wire'],root/'smt-wire')
 # Same-package read-only accessor of existing sealed partial proof/UTXO
 # after original opaque gate; no prior file changed or authority exposed.
 a=old['kaspa_archive_complete_ibd'];shutil.copyfile(D/'app/partial_pruning.blood',a/'partial_pruning.blood')
 # Existing private archived state handlers remain byte-identical; add
 # one new explicit SMT-checked projection wrapper in same staged namespace.
 a=old['kaspa_archive_complete'];shutil.copyfile(D/'app/smt_state_handoff.blood',a/'smt_state_handoff.blood')
 m=a/'package.blood';text=m.read_text().strip();assert text.endswith(']}')
 m.write_text(text[:-2]+',Dep{name:"kaspa_archive_smt_complete"},Dep{name:"kaspa_archive_smt_wire"}]}\n')
 w=root/'workspace.blood';members=json.loads(w.read_text().split('members:',1)[1].split(',toolchain:',1)[0])
 members.remove('live-client');shutil.rmtree(root/'live-client')
 for dest,src in [('smt-live-wire','common'),('smt-live-client','client'),('smt-live-server','server')]:
  shutil.copytree(D/src,root/dest);members.append(dest)
 members+=['smt-core','smt-wire']
 w.write_text('Workspace{members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
 text=''.join(f'{sha(p.read_bytes())}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file());f=D/'STAGED-SHA256.txt'
 if write:f.write_text(text)
 else:assert f.read_text()==text,'staged source mismatch'
 print(len(text.splitlines()),'exact staged full-live-state + SMT source graph',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--network-stage',type=Path,required=True);a.add_argument('--smt-stage',type=Path,required=True);a.add_argument('--write-pins',action='store_true');a.add_argument('--provisional',action='store_true');o=a.parse_args()
 sources(o.write_pins,o.provisional);o.stage.mkdir();o.network_stage.mkdir();o.smt_stage.mkdir();stage(o.stage,o.network_stage,o.smt_stage,o.write_pins)
