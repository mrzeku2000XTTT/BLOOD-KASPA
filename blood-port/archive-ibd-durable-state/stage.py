#!/usr/bin/env python3
"""Exact immutable prior gate+physical shard sources, narrow scoped additive adapter."""
from pathlib import Path
import sys, importlib.util, hashlib, shutil, json, argparse
H=Path(__file__).resolve().parent; P=H.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def exact(p,d):assert sha(p)==d,(p,sha(p));return p
def overlay(root):
    prior=P/'archive-ibd-proof-backed-replay'
    spec=importlib.util.spec_from_file_location('gate_stage',prior/'stage.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.stage(root)
    # Add typed archive-only accessors to formerly report-only sealed proof,
    # preserving all prior replay/authority gates; no old source file edited.
    r=root/'gate/replay.blood';exact(r,'eeb556170f7d223ba3bfdc0a71ce17f6a8a9b724396f3d0448920439612f802b')
    s=r.read_text();old='pub struct Proof{priv report:Report}';new='pub struct Proof{priv report:Report,priv low:kaspa.archive_pruning_body.Snapshot,priv high:kaspa.archive_history.Checkpoint,priv history:kaspa.archive_history.History,priv authority:kaspa.archive_pruning_body.Authority}'
    assert s.count(old)==1;s=s.replace(old,new)
    old='.Ok(Proof{report:Report{receipt:sha(rec)';new='.Ok(Proof{low:snap.clone(),high:tip_cp.clone(),history:h.clone(),authority:body.clone(),report:Report{receipt:sha(rec)'
    assert s.count(old)==1;s=s.replace(old,new)
    s+='''\n// Opaque archival proof only: existing state/query types retain their own restrictions.
pub fn verified_low(p:Proof)->kaspa.archive_pruning_body.Snapshot{p.low.clone()}
pub fn verified_high(p:Proof)->kaspa.archive_history.Checkpoint{p.high.clone()}
pub fn verified_history(p:Proof)->kaspa.archive_history.History{p.history.clone()}
pub fn verified_body_authority(p:Proof)->kaspa.archive_pruning_body.Authority{p.authority.clone()}
'''
    r.write_text(s)
    # Staging uses pure gate API, no duplicate prior executable entry/capabilities.
    (root/'gate/cli.blood').unlink()
    r=root/'gate/package.blood';s=r.read_text();old=',entry:"kaspa.archive_ibd_gate.main",caps:[.Fs,.Env,.Stdio]';assert s.count(old)==1;r.write_text(s.replace(old,',caps:[]'))
    # Prior shard engine and prior dependencies (unchanged); narrower new scope3.
    for d,src,names in [('large','historical-large-state-replay',['package','large','archive_roster']),('key','storage-codec',['package','key']),('value','storage-value',['package','value']),('persist','utxo-persistence',['package','codec','fs']),('journal','storage-journal',['package','journal','disk']),('shards','archive-sharded-state',['package','shards','disk'])]:
        dest=root/d;dest.mkdir()
        for n in names:shutil.copyfile(P/src/(n+'.blood'),dest/(n+'.blood'))
    r=root/'shards/shards.blood';exact(r,'df87124d5be8aea028a8d255bccca82e8f29724fb9d2577f84d1801d84df42af')
    s=r.read_text()
    old='(scope!=1&&scope!=2)||count>MAX_ROWS';new='(scope!=1&&scope!=2&&scope!=3)||(scope==3&&row!=206&&row!=320)||count>MAX_ROWS'
    assert s.count(old)==1;s=s.replace(old,new)
    old='if !check_delta(w,next){return .Err(.Root)}';new='if w.scope==3&&!((w.row==206&&next.row==320)||(w.row==320&&next.row==206)){return .Err(.Authority)}\n        '+old
    assert s.count(old)==1;s=s.replace(old,new);r.write_text(s)
    exact(root/'shards/disk.blood','5539355488cee39a9c87f946cd4cc2c342d650dae0605a1d5bd994bec85c9870')
    r=root/'shards/package.blood';exact(r,'bfa1a9483b3ac013f77ae9bcfc9f846757d463c6d7379cc7fc3f261c0187d289')
    s=r.read_text();old='deps:[Dep{name:"kaspa_archive_history_bridge"}';new='deps:[Dep{name:"kaspa_archive_ibd_proof_backed_replay"},Dep{name:"kaspa_archive_pruning_body_authority"},Dep{name:"kaspa_archive_history_bridge"}'
    assert s.count(old)==1;r.write_text(s.replace(old,new))
    shutil.copyfile(H/'app/range.blood',root/'shards/range.blood')
    shutil.copyfile(H/'app/tests.blood',root/'shards/ibd_tests.blood')
    g=root/'durable';g.mkdir()
    for n in ('package.blood','cli.blood'):shutil.copyfile(H/'app'/n,g/n)
    ms=sorted(x.name for x in root.iterdir()if x.is_dir() and (x/'package.blood').exists())
    (root/'workspace.blood').write_text('Workspace {members: '+json.dumps(ms)+',toolchain:"0.0.22"}\n')
    files=sorted(x for x in root.rglob('*.blood') if '.blood' not in x.relative_to(root).parts)
    ledger=''.join(f'{sha(x)}  {x.relative_to(root)}\n' for x in files)
    if (H/'STAGED-SHA256.txt').exists():assert ledger==(H/'STAGED-SHA256.txt').read_text()
    return ledger
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--record',action='store_true');a=p.parse_args();a.stage.mkdir(parents=True,exist_ok=True);s=overlay(a.stage)
    if a.record:(H/'STAGED-SHA256.txt').write_text(s)
    print(f'Actual archive IBD gate + prior shard journal, {len(s.splitlines())} staged files; no response bodies.')
