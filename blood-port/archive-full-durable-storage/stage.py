#!/usr/bin/env python3
"""Add full sealed archive proof issuer and path-gated current-free writes
to the actual prior 64-prefix disk engine in an already-staged full replay
workspace. Prior source remains unchanged; old KBBIDX64/WAL bytes unchanged.
"""
import argparse,hashlib,shutil,re
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-indexed-persistent-state'
sha=lambda b:hashlib.sha256(b).hexdigest()
PINS={'index.blood':'03bd886fa98b73596cbf5b398593c277228a54179edbec5829adca436298ca38','disk.blood':'3a9974b639977a30863d433c01934f600f0084881aed866242aeda3d4704ff60','package.blood':'7dbdbba6f73f6cb57d3d6895728176ae0aec3beb26b25fe66f03b89a8fc40f2b'}
def rep(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
def copy(src,dst,names):
    dst.mkdir();
    for f in names:shutil.copyfile(src/f,dst/f)
def stage(root):
    assert all((root/x).is_dir()for x in ('continuous','header','body','txcodec','blockbody','context','utxo','commitment'))
    for k,v in PINS.items():assert sha((OLD/k).read_bytes())==v
    # Existing actual independent indexed implementation (same namespace
    # used by old binder and restore_index; full engine uses its own namespace).
    x=P/'historical-indexed-state-replay'
    copy(x,root/'disk-index-legacy',('package.blood','index.blood','replay.blood','archive_roster.blood'))
    for src,dst,files in [('storage-codec','disk-key',('key.blood',)),('storage-value','disk-value',('value.blood',)),('utxo-persistence','disk-persist',('codec.blood','fs.blood')),('storage-journal','disk-journal',('journal.blood','disk.blood'))]:copy(P/src,root/dst,('package.blood',*files))
    d=root/'archive-full-disk';d.mkdir()
    for k in PINS:shutil.copyfile(OLD/k,d/k)
    p=d/'package.blood';s=p.read_text();s=rep(s,'deps:[','deps:[Dep{name:"kaspa_archive_continuous_pruning_full"},Dep{name:"kaspa_archive_full_type_state",caps:[.Fs]},');p.write_text(s)
    p=d/'index.blood';s=p.read_text()
    s=rep(s,'priv fn make(old:Option<Witness>,current:Option<Active>,next:Witness)->Result<Plan,Error>{','priv fn make(old:Option<Witness>,current:Option<Active>,next:Witness,full:Option<kaspa.full_archive_evidence.Transition>)->Result<Plan,Error>{')
    a='''if !((w.row==4994&&next.row==4996)||(w.row==4996&&next.row==4994)||(w.row==4996&&next.row==5000)||(w.row==5000&&next.row==4996)){return .Err(.Authority)}'''
    b='''if full is .Some(t){
            if !full_relation(t,w,next){return .Err(.Authority)}
        }else if !((w.row==4994&&next.row==4996)||(w.row==4996&&next.row==4994)||(w.row==4996&&next.row==5000)||(w.row==5000&&next.row==4996)){return .Err(.Authority)}'''
    s=rep(s,a,b);s=rep(s,'}else if old.is_some(){return .Err(.Authority)}','}else if old.is_some()||full.is_some(){return .Err(.Authority)}')
    s=rep(s,'make(.None,.None,w)','make(.None,.None,w,.None)');s=rep(s,'make(.Some(old.clone()),.Some(a.clone()),next)','make(.Some(old.clone()),.Some(a.clone()),next,.None)');p.write_text(s)
    shutil.copyfile(H/'adapter.blood',d/'full_adapter.blood')
    # Add members to workspace without reordering or rewriting prior manifests.
    w=root/'workspace.blood';s=w.read_text();extra=',"disk-index-legacy","disk-key","disk-value","disk-persist","disk-journal","archive-full-disk"';s=rep(s,'],toolchain:',extra+'],toolchain:');w.write_text(s)
    print('Exact prior indexed persistence files pinned; same native WAL state engine now additionally requires sealed full-path token for new archive-only transitions.',flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('workspace',type=Path);o=a.parse_args();stage(o.workspace)
