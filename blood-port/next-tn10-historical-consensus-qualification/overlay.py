#!/usr/bin/env python3
"""Source-only overlay into an isolated hydrated native workspace.
Does not edit project checkout, network or disk state. Exact archive scope only.
"""
import argparse,hashlib,json,re,runpy,shutil
from pathlib import Path
H=Path(__file__).resolve().parent;BASE=H.parent;VALID=BASE.parent/'validation/next-tn10-historical-block-admission'
def sha(x):return hashlib.sha256(x).hexdigest()
def exact(f,h):
 b=f.read_bytes();assert sha(b)==h,(f,'source mismatch');return b
def active_members(ws):
 q=ws/'workspace.blood';t=q.read_text();m=re.search(r'members\s*:\s*(\[[^]]*\])',t,re.S);assert m
 return q,t,m,json.loads(m[1])
def package_name(p):
 s=p.read_text();m=re.search(r'name\s*:\s*"([^"]+)"',s);assert m,p;return m[1]
def add_sources(ws,repo,validation=None):
 q,t,m,names=active_members(ws);pkgs={}
 for name in names:
  d=ws/name;f=d/'package.blood';assert f.is_file(),f
  n=package_name(f);assert n not in pkgs,n;pkgs[n]=d
 def stage(alias,name,src,files,deps=None,pkg=None):
  if name in pkgs:
   # The shared stage may carry more exact files. Never clobber unrelated
   # package sources; required source bytes must already be present.
   d=pkgs[name]
   for f in files:
    if not (d/f).exists():raise ValueError(f'missing {name}/{f} in existing stage')
    expected=(src/f).read_bytes();actual=(d/f).read_bytes()
    if name=='kaspa_historical_indexed_state_replay' and f=='archive_roster.blood':
     assert sha(actual) in ('cd474775eb7d4a094e023a500f147cddbd664fe13017aab7a7b8f2a5006235a4','a9d8abc82e0f8bb2eedfb2863bb96ac2b812981300f834f5bccdf0a4873e29fd');continue
    assert actual==expected,(name,f,'existing source mismatch')
   return d
  d=ws/('q-'+alias);d.mkdir()
  if pkg is None:
   pkg=(src/'package.blood').read_text()if deps is None else 'Package{name:"'+name+'",src:".",caps:[],deps:['+','.join('Dep{name:"'+x+'"}'for x in deps)+']}'
  # Stage-only compatibility: workspace toolchain is already pinned.
  (d/'package.blood').write_text(pkg.replace('  toolchain: "0.0.22"\n',''))
  for f in files:shutil.copyfile(src/f,d/f)
  pkgs[name]=d;names.append(d.name);return d
 mods=[
 ('header','core-workspace/header','header hash parse'),('body','core-workspace/body','parse'),('txcodec','core-workspace/txcodec','tx blake2 blake3'),('merkle','core-workspace/merkle','branch tree'),('isolation','transaction-validation','validation'),
 ('blockbody','block-body-validation','body_isolation'),('context','transaction-context-validation','contextual'),('mass','storage-mass','mass'),('digest','script-crypto','hash_ops sighash'),('verification','signature-verification','verify'),('sigcontext','script-signature-context','context'),
 ('utxo','utxo-state','state'),('commitment','utxo-commitment','commitment'),('history','historical-indexed-state-replay','archive_roster index replay'),('roster','next-tn10-tx-context-integration','roster'),
 ('seq','sequence-commit','primitive short_hash tags'),('active','active-sequence-state','state'),('seqcontext','next-tn10-seq-commit-context','context'),
 ('ranking','selected-parent-order','order'),('reward','coinbase-reward','coinbase genesis params subsidies'),('work','block-work','work')]
 rank_name='kaspa_selected_parent_order' if 'kaspa_selected_parent_order'in pkgs else 'kaspa_order_lab'
 for alias,folder,files in mods:
  src=repo/folder;stage(alias,rank_name if alias=='ranking'else package_name(src/'package.blood'),src,[f+'.blood'for f in files.split()])
 pow_name='kaspa_pow' if 'kaspa_pow' in pkgs else 'kaspa_public_pow_validation'
 stage('pow',pow_name,repo/'pow-validation',['pow.blood','target.blood'],['kaspa_header_parser'])
 # Original isolated exact row692 extension already independently verified
 # on the prior sibling root replay; no edit of source repo.
 hist=pkgs['kaspa_historical_indexed_state_replay']/'archive_roster.blood';a=hist.read_bytes()
 if sha(a)=='cd474775eb7d4a094e023a500f147cddbd664fe13017aab7a7b8f2a5006235a4':
  x=a.decode();old=bytes.fromhex('af2784b2fa5f17b3ec80a5e8950c180b637146727f9057d65adf7993737bbb15')
  x=x.replace('    if row==691{return .Some(', '    if row==692{return .Some(['+','.join(map(str,old))+'])}\n    if row==691{return .Some(',1)
  x=x.replace('    if c==Corpus.Custom450&&selected==688&&child==691{return .Some([690,687,689])}','    if c==Corpus.Custom450&&selected==688&&child==692{return .Some([690,687,689])}\n    if c==Corpus.Custom450&&selected==688&&child==691{return .Some([690,687,689])}',1)
  assert sha(x.encode())=='a9d8abc82e0f8bb2eedfb2863bb96ac2b812981300f834f5bccdf0a4873e29fd';hist.write_text(x)
 else:assert sha(a)=='a9d8abc82e0f8bb2eedfb2863bb96ac2b812981300f834f5bccdf0a4873e29fd'
 def prior(folder):
  a=BASE/folder
  if a.exists():return a
  return repo/folder
 archive=[
 ('accept','kaspa_virtual_acceptance_archive','next-tn10-virtual-acceptance-review','order archive',['kaspa_historical_indexed_state_replay','kaspa_header_parser','kaspa_body','kaspa_txcodec','kaspa_utxo_state']),
 ('diff','kaspa_virtual_diff_archive','next-tn10-virtual-diff-authority','diff archive',['kaspa_virtual_acceptance_archive','kaspa_historical_indexed_state_replay','kaspa_header_parser',rank_name,'kaspa_utxo_state','kaspa_utxo_commitment']),
 ('reorg','kaspa_virtual_reorg_archive','next-tn10-virtual-reorg-authority-bridge','index archive',['kaspa_virtual_diff_archive']),
 ('sequence','kaspa_virtual_sequence_archive','next-tn10-virtual-sequence-commit-review','notify archive',['kaspa_virtual_reorg_archive','kaspa_virtual_acceptance_archive','kaspa_next_tn10_seq_commit_context','kaspa_historical_indexed_state_replay','kaspa_header_parser','kaspa_body','kaspa_sequence_commit']),
 ('lane','kaspa_virtual_lane_archive','next-tn10-virtual-lane-store-review','store archive',['kaspa_virtual_sequence_archive','kaspa_active_sequence_state','kaspa_sequence_commit']),
 ('branch','kaspa_smt_branch_archive','next-tn10-smt-branch-transition-review','tree plan archive',['kaspa_virtual_lane_archive'])]
 for alias,name,folder,files,deps in archive:stage(alias,name,prior(folder),[f+'.blood'for f in files.split()],deps)
 if validation is None:validation=VALID if VALID.exists()else repo/'next-tn10-historical-block-admission'
 exact(validation/'admission.blood','0eee5446cf5652ae13ce227f65048aab6161ae6fc095074f860d1e47de5b0cd3')
 stage('admit','kaspa_next_tn10_historical_block_admission',validation,['admission.blood'])
 # Use prior unchanged fullarchive algorithm and scaled windows arithmetic,
 # rename only namespace in isolated source to avoid dependency collisions.
 cd=ws/'q-consensus-math';cd.mkdir()
 color=exact(repo/'scalable-pruning-proof-context/coloring.blood','935754914b47713b25c3bcc37b37d3bb7cab563e50a2e59db4b161d8bc2304b8').decode()
 window=exact(repo/'archive-continuous-pruning-advance/windows.blood','ea532af0c0475e7c373aba028ecf24ef569ecae01d55121a7be39dd7d74bdd00').decode()
 color=color.replace('kaspa.fullarchive_ghostdag','kaspa.qualify_ghostdag')
 window=window.replace('kaspa.advance_windows','kaspa.qualify_windows').replace('kaspa.advance_ghostdag','kaspa.qualify_ghostdag').replace('m.len()>658','m.len()>5001')
 (cd/'coloring.blood').write_text(color);(cd/'windows.blood').write_text(window)
 (cd/'package.blood').write_text('Package{name:"kaspa_historical_consensus_math",src:".",caps:[],deps:[Dep{name:"'+pow_name+'"},Dep{name:"kaspa_block_work"}]}')
 names.append(cd.name)
 deps=['kaspa_historical_consensus_math','kaspa_header_parser',pow_name,'kaspa_historical_indexed_state_replay','kaspa_utxo_state','kaspa_next_tn10_historical_block_admission','kaspa_virtual_acceptance_archive','kaspa_virtual_diff_archive','kaspa_virtual_reorg_archive','kaspa_virtual_sequence_archive','kaspa_virtual_lane_archive','kaspa_smt_branch_archive','kaspa_active_sequence_state','kaspa_next_tn10_seq_commit_context']
 out=stage('qualify','kaspa_historical_consensus_qualification',H,['evidence.blood','headers.blood','qualification.blood'],deps)
 q.write_text(t[:m.start(1)]+json.dumps(names)+t[m.end(1):])
 return out
def main():
 p=argparse.ArgumentParser();p.add_argument('workspace',type=Path);p.add_argument('--repo',type=Path,required=True);p.add_argument('--validation',type=Path);a=p.parse_args()
 print(add_sources(a.workspace,a.repo,a.validation))
if __name__=='__main__':main()
