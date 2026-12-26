#!/usr/bin/env python3
"""Exact scope6 native overlay with separate cold proof and reader-only APIs."""
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys,json
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-dynamic-joint-replay';C=P/'archive-dynamic-candidate-journal';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def rep(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def ledger(root):return ''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file())
def overlay(root,record=False):
 assert sha(OLD/'STAGED-SHA256.txt')=='6db44ff6dfa0ded683ab3bea4f36432dc69c931f0c9d31f19ac786a0e881ca96'
 assert ledger(root)==(OLD/'STAGED-SHA256.txt').read_text()
 for l in (H/'SOURCE-SHA256.txt').read_text().splitlines():
  d,n=l.split('  ');assert sha(P/n)==d,n
 z=root/'dynamic-receiver'
 # Only archival proof values freshly rederived from the distinct recorded
 # candidate store can enter cold plans. No Acquired creation or live proof.
 f=z/'admission.blood';s=f.read_text();s=s.replace('ArchiveProof','ColdArchiveProof').replace('ArchiveReport','ColdArchiveReport').replace('DynamicCurrentAuthority','ColdCurrentAuthority').replace('bind_archival','bind_cold_archive').replace('a:Acquired','a:CandidatePrefix')
 s=rep(s,' let r=report(a)',' let r=candidate_report(a);let .Some(g)=a.graph else{return .Err(.Acquisition)}')
 s=rep(s,'if r.point!=l.point||r.known!=l.tip','if r.source!=l.source||a.local.source!=l.source||r.phase!=.Complete||r.events!=146||r.actual_live_receive_claim||r.transcript_pin!=arc_hex(b"f0d5e42691f96af0d2e94cbdbeefdcbe286056b01f7fd6e109f257df41e1140f")||r.report_pin!=arc_hex(b"1d0c5cf0432a169c810d4f972f454937e16bcb517132d0d9883f95aba416b157")||r.point!=l.point||r.low!=l.tip')
 s=s.replace('r.zoom!=4','r.zooms!=4').replace('r.local_echo','r.echo').replace('r.all_direct_ancestry_closed','r.structural_ancestry_complete').replace('r.body_pin','r.body_prefix_pin').replace('acquired_block(a,i)','candidate_block(a,i)')
 s=s.replace('a.graph.received','g.received').replace('a.graph.missing','g.missing')
 s=rep(s,' let .Some(hi)=arc_ancestors(h,320)',' let .Some(g)=a.graph else{return .Err(.Acquisition)};let .Some(hi)=arc_ancestors(h,320)')
 s=s.replace('a.graph.graph_pin.clone()','candidate_report(a).graph_pin.clone()').replace('a.body_pin.clone()','candidate_report(a).body_prefix_pin.clone()')
 s=s.replace('// Public only over opaque actual receiver evidence and original local\n// authority. No path for arbitrary captured envelopes to issue Acquired.','// Recorded-only cold historical proof. No live Acquired or live ArchiveProof.')
 s=s.replace('pub fn archive_report','pub fn cold_archive_report').replace('pub fn archived_history','pub fn cold_archived_history').replace('pub fn archived_low','pub fn cold_archived_low').replace('pub fn archived_high','pub fn cold_archived_high').replace('pub fn request_current','pub fn cold_request_current')
 # No direct public cold proof issuance other than exact saved candidate gate.
 s=s.replace('pub fn bind_cold_archive','priv fn bind_cold_archive')
 f.write_text(s)
 # Retain exact candidate replayer and only its read-only disk functions.
 shutil.copyfile(C/'replay.blood',z/'cold_candidate_replay.blood')
 s=(C/'disk.blood').read_text();a=s.index('pub struct CandidatePlan');b=s.index('priv fn c_path',a);s=s[:a]+s[b:]
 a=s.index('priv fn c_stable');b=s.index('priv fn c_active',a);s=s[:a]+s[b:]
 s=s[:s.index('priv fn c_plan')];(z/'cold_candidate_disk.blood').write_text(s)
 # New cold proof type cannot be used with original live writer.
 f=z/'joint_range.blood';s=f.read_text().replace('kaspa.archive_dynamic.ArchiveReport','kaspa.archive_dynamic.ColdArchiveReport').replace('kaspa.archive_dynamic.ArchiveProof','kaspa.archive_dynamic.ColdArchiveProof').replace('kaspa.archive_dynamic.archive_report','kaspa.archive_dynamic.cold_archive_report').replace('kaspa.archive_dynamic.request_current','kaspa.archive_dynamic.cold_request_current').replace('kaspa.archive_dynamic.archived_','kaspa.archive_dynamic.cold_archived_').replace('dyn_range(', 'cold_dyn_range(');f.write_text(s)
 f=z/'joint_storage_map.blood';s=f.read_text().replace('kaspa.archive_dynamic.ArchiveProof','kaspa.archive_dynamic.ColdArchiveProof').replace('kaspa.archive_dynamic.archive_report','kaspa.archive_dynamic.cold_archive_report').replace('kaspa.archive_dynamic.archived_history','kaspa.archive_dynamic.cold_archived_history').replace('dyn_range(p)','cold_dyn_range(p)').replace('JointMilestones','ColdJointMilestones').replace('joint_milestones(','cold_joint_milestones(')
 a=s.index('// Exactly one physical active marker');b=s.index('// Generation-pinned read-only',a);s=s[:a]+s[b:];f.write_text(s)
 f=z/'joint_storage_disk.blood';s=f.read_text();a=s.index('priv fn immutable(');b=s.index('priv fn load(',a);s=s[:a]+s[b:];f.write_text(s)
 for n in ('entry.blood','post_receive.blood','joint_route.blood','controls.blood'):
  (z/n).unlink()
 for n in ('entry.blood','package.blood','cold_gate.blood','reader.blood','reader_controls.blood'):shutil.copyfile(H/n,z/n)
 w=root/'workspace.blood';members=json.loads(w.read_text().split('members:',1)[1].split(',toolchain:',1)[0])
 for n in ('smt-live-client','smt-live-server'):
  if n in members:members.remove(n);shutil.rmtree(root/n)
 w.write_text('Workspace{members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
 txt=ledger(root);f=H/'STAGED-SHA256.txt'
 if record:f.write_text(txt)
 else:assert f.read_text()==txt
 print('Exact scope6 cold-only native sources',len(txt.splitlines()),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--net',type=Path);a.add_argument('--smt',type=Path);a.add_argument('--base',type=Path);a.add_argument('--record',action='store_true');o=a.parse_args()
 if o.base:
  assert ledger(o.base)==(OLD/'STAGED-SHA256.txt').read_text();shutil.copytree(o.base,o.stage)
 else:
  assert o.net and o.smt
  for p in (o.stage,o.net,o.smt):p.mkdir()
  m=runpy.run_path(str(P/'archive-dynamic-admission/stage.py'),run_name='exact_prior_dynamic_archive');m['stage'](o.stage,o.net,o.smt,False)
  runpy.run_path(str(OLD/'stage.py'),run_name='exact_prior_scope6')['overlay'](o.stage,False)
 overlay(o.stage,o.record)
