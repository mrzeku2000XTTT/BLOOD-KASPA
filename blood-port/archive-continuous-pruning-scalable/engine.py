#!/usr/bin/env python3
"""Deterministic exact pinned shared engine staging, with bounded retention.

The native consensus math and transaction rules are unchanged; all source
namespaces and resource/retention modifications are explicit here. Pruning
is derived from the already checked GHOSTDAG rather than double reconstruction.
"""
from pathlib import Path
import hashlib,sys
H=Path(__file__).resolve().parent;P=H.parent/'archive-continuous-pruning-advance'
PINS={'package.blood': '118179f1f4ec4a5fdfbc2ba1631bbc3470cd6fa31615924f001a3edf6b381a9a', 'continuous.blood': 'bfbfd668b3dc983b2dc12b0a226f166dd544be082c1d11bf989b0b2c859c4c9e', 'context.blood': '4847f6cbde068e238eeca78be5ead1310ea12e83936f381a890a04165ba30c03', 'indexed.blood': '4fbf101c6bab8d09358b2d68561a6f938a296a01bb2aaf4741b8e56489dcbb90', 'transactions.blood': '16b0bede4d3df129bb16ccbbf913f4708c824ccc8b39f0a84d7f803f068462e4', 'coloring.blood': '4f6083a2f110623fbd8d7bc2d074a5bcd28105db66c5df437acda57f028240de', 'windows.blood': 'ea532af0c0475e7c373aba028ecf24ef569ecae01d55121a7be39dd7d74bdd00'}
SEQUENCE_PIN='1da706ed14332ba989e736ba80e2151df1b945cdcc560eb6384b059730342ba2'
N=2054
def replace(t,a,b):
    assert t.count(a)>=1,('missing exact source marker',a)
    return t.replace(a,b)
def transformed():
    output={}
    for f,want in PINS.items():
        raw=(P/f).read_bytes();assert hashlib.sha256(raw).hexdigest()==want,(f,'prerequisite source mismatch')
        t=raw.decode().replace('kaspa_archive_continuous_pruning_advance','kaspa_archive_continuous_pruning_scalable').replace('kaspa.archive_advance','kaspa.archive_scalable').replace('kaspa.advance_','kaspa.scalable_')
        if f=='coloring.blood':
            t=replace(t,'MAX_VERTICES:u64=658',f'MAX_VERTICES:u64={N+1}')
            # Any later direct parent could become selected; conservatively
            # retain its exact computed coloring context until last direct use.
            t=replace(t,'let contexts:Vec<Context>=[Context{members:[],anticone:[]}]','let contexts:Vec<Context>=[Context{members:[],anticone:[]}]\n    let last_use=Vec.filled(n,0u64)\n    for row in 1..n{for k in offsets[row]..offsets[row+1]{last_use[edges[k]]=row}}')
            t=replace(t,'contexts.push(move ctx)','if last_use[row]>row{contexts.push(move ctx)}else{contexts.push(Context{members:[],anticone:[]})}\n        for k in first..last{let parent=edges[k];if last_use[parent]==row{contexts[parent]=Context{members:[],anticone:[]}}}')
        if f=='windows.blood':t=replace(t,'m.len()>658',f'm.len()>{N+1}')
        if f=='context.blood':
            t=replace(t,'source.len()>657',f'source.len()>{N}')
            t=replace(t,'source:[SourceBlock],authority:kaspa.archive_pruning.Authority','source:[SourceBlock]')
            t=replace(t,'||kaspa.archive_pruning.count(authority)<source.len()+1','')
            t=replace(t,'let known=archive_hashes()','let known=archive_hashes()\n    let .Some(expected)=expected_source_pin(source.len()) else{return .Err(.Unsupported)}\n    let pin=source_pin(seed,source)\n    if pin!=expected{return .Err(.WrongIdentity)}')
            t=replace(t,'pub struct Archive {priv rows:Vec<ContextRow>,priv windows:kaspa.scalable_windows.WindowState}', 'pub struct Archive {priv rows:Vec<ContextRow>,priv windows:kaspa.scalable_windows.WindowState,priv pruning:Vec<PruneRow>,priv pin:Vec<u8>}')
            t=replace(t,'let levels:Vec<u64>=[254]','let levels:Vec<u64>=[254]\n    let pruning:Vec<PruneRow>=[PruneRow{row:0,id:ids[0].clone(),selected:65535,score:0,sample:0,point:0}]')
            t=replace(t,'let .Some(actual)=kaspa.archive_pruning.at(authority,row) else{return .Err(.WrongPruning)}\n        let .Some(point)=kaspa.archive_pruning.at(authority,actual.point) else{return .Err(.WrongPruning)}\n        if ids[row]!=actual.id||h.pruning_point!=point.id {return .Err(.WrongPruning)}','let (sample,point)=sample_and_point(pruning,sp,h.blue_score)\n        if h.pruning_point!=ids[point]{return .Err(.WrongPruning)}\n        pruning.push(PruneRow{row:row,id:ids[row].clone(),selected:sp,score:h.blue_score,sample:sample,point:point})')
            t=replace(t,'Archive{rows:move out,windows:move win}','Archive{rows:move out,windows:move win,pruning:move pruning,pin:move pin}')
        if f=='continuous.blood':
            # Keep exact shared code for body validation, reward and sequence
            # commitment calculations, replace only retention/entry/result tail.
            t=t[:t.index('pub fn replay(')]
            t=replace(t,'priv branches:Vec<kaspa.active_sequence.Branch>,priv spend641:Option<kaspa.scalable_transactions.Spend>,priv child645:Option<kaspa.scalable_transactions.ChildProof>', 'priv retained:Vec<u64>,priv peak_states:u64,priv peak_branches:u64')
            t=replace(t,'branches:Vec<kaspa.active_sequence.Branch>,\n c:', 'branches:Vec<Option<kaspa.active_sequence.Branch>>,markers:Vec<kaspa.active_sequence.Marker>,\n c:')
            t=replace(t,'c.shortcut_row>=branches.len()', 'c.shortcut_row>=markers.len()')
            t=replace(t,'let p=branches[sp];let s=kaspa.active_sequence.tip(p)','let .Some(p)=branches[sp] else{return .None};let s=kaspa.active_sequence.tip(p)')
            t=replace(t,'let shortcut=kaspa.active_sequence.tip(branches[c.shortcut_row])','let shortcut=markers[c.shortcut_row]')
        output[f]=t
    return output
def digests():return {f:hashlib.sha256(t.encode()).hexdigest()for f,t in transformed().items()}
def sequence():
    raw=(H.parent/'active-sequence-state/state.blood').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==SEQUENCE_PIN
    return replace(raw.decode(),'MAX_CHAIN:u64=1024','MAX_CHAIN:u64=2048')
if __name__=='__main__':
    assert len(sys.argv)==3
    d=Path(sys.argv[1]);seq=Path(sys.argv[2]);assert d.is_dir() and seq.is_dir()
    out=transformed()
    for f,t in out.items():
        target=d/f
        if target.exists():assert target.read_text()==t,(f,'refuse overwrite')
        else:target.write_text(t)
    target=seq/'state.blood';t=sequence()
    if target.exists():assert target.read_text()==t,'refuse overwrite sequence'
    else:target.write_text(t)
