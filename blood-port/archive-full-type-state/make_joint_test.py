from pathlib import Path
import json
H=Path(__file__).resolve().parent
o=json.load(open(H/'oracle.json'));r=json.load(open(H.parent/'archive-continuous-pruning-full/source-receipt.json'))
trans={(x['left'],x['right']):x for x in o['transitions']}
s='''namespace kaspa.full_archive_joint
fn bytes(a:[u8])->Vec<u8>{let v:Vec<u8>=[];v.push_bytes(a);v}
fn unhex(a:[u8])->Vec<u8>{let v:Vec<u8>=[];for j in 0..a.len()/2{let x=a[2*j];let y=a[2*j+1];let h=if x<=57{x-48}else{x-87};let l=if y<=57{y-48}else{y-87};v.push((h<<4)|l)};v}
fn put64(mut a:Vec<u8>,n:u64){for i in 0..8{a.push(((n>>(8*i))&255).to_u8())}}
fn sha(a:[u8])->Vec<u8>{bytes(std.crypto.sha256(a))}
fn exact_state(p:kaspa.archive_full.Proof,a:kaspa.archive_indexed_disk.FullActive,row:u64)->bool{
    let rep=kaspa.archive_indexed_disk.full_report(a)
    let .Some(s)=kaspa.archive_full.state_receipt(p,row) else{return false}
    let .Some(rows)=kaspa.archive_full.state_rows(p,row) else{return false}
    let .Ok(restored)=kaspa.archive_indexed_disk.full_restore_rows(a) else{return false}
    if rows.len()!=restored.len()||rows.len()!=rep.state.count||rep.state.row!=row||rep.state.id!=s.id||rep.state.root!=s.root||rep.state.sequence!=s.sequence||
        rep.state.digest!=s.digest||rep.marker.row!=row||rep.marker.root!=s.root||rep.marker.sequence!=s.sequence||
        rep.source!=kaspa.archive_full.source(p)||!rep.archive_only||rep.current_admission_allowed||rep.live_adoption_allowed{return false}
    let wire:Vec<u8>=[];put64(mut wire,rows.len())
    for i in 0..rows.len(){
        let .Some(v)=kaspa.utxocommitment.utxo_bytes(rows[i]) else{return false}
        let .Some(w)=kaspa.utxocommitment.utxo_bytes(restored[i]) else{return false}
        if v!=w{return false};put64(mut wire,w.len());wire.push_bytes(w)
    }
    sha(wire)==s.digest
}
fn verified_transition(t:kaspa.full_archive_evidence.Transition,from:u64,to:u64)->bool{
    let a=kaspa.full_archive_evidence.transition_report(t)
    if a.from!=from||a.to!=to||!a.skip_pow||a.live_adoption_allowed{return false}
'''
for a,b in [(4456,4654),(4654,4853),(4853,5000),(5000,4853),(4853,4654),(4654,4456),(4456,5000)]:
 x=trans[(a,b)];s+=f'''    if from=={a}&&to=={b}{{return a.common=={x['common']}&&a.removed=={x['removed']}&&a.added=={x['added']}&&a.pin==unhex(b"{x['pin']}")}}
'''
s+='''    false
}
test "native single exact full archive replay then durable historical reorg, restart and all22 pruning evidence"{
 provide {std.sys.Host}{
    let dir=std.test.TempDir.new()?
    defer std.test.TempDir.close_quiet(move dir)
    let dst=dir.join("archive-full")?
    let evidence_path=dir.join("archival-evidence")?
    let bad_path=dir.join("bad-archival-evidence")?
    let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else{assert false;return}
    let .Ok(p)=kaspa.archive_full.replay(seed,fixture()) else{assert false;return}
    let .Ok(e)=kaspa.full_archive_evidence.open(p) else{assert false;return}
    let wire=kaspa.full_archive_evidence.serialize(e);let er=kaspa.full_archive_evidence.report(e)
'''
s+=f'''
    let pin=unhex(b"{o['wire_pin']}")
    assert sha(wire)==pin&&er.pin==pin&&wire.len()==7528&&er.rows==5001&&er.pointers.len()==22&&er.retained.len()==46
    assert er.final_state.count==6820&&er.final_state.root==unhex(b"{r['states']['5000']['root']}")&&er.final_state.sequence==unhex(b"{r['frames'][-1]['sequence']}")
    assert er.skip_pow&&!er.live_adoption_allowed&&!er.pointers[0].point_state_available&&er.pointers[21].point==4403
    assert kaspa.full_archive_evidence.request_live(e) is .Err(.Scope)
    assert kaspa.full_archive_evidence.publish_receipt(evidence_path,e,pin) is .Ok
    assert kaspa.full_archive_evidence.publish_receipt(evidence_path,e,pin) is .Ok
    let .Ok(receipt)=kaspa.full_archive_evidence.reopen_receipt(evidence_path,p,pin) else{{assert false;return}}
    assert kaspa.full_archive_evidence.serialize(receipt)==wire
    let corrupt=wire.clone();corrupt[20]^=1
    std.sys.Fs.write(bad_path,corrupt)?
    assert kaspa.full_archive_evidence.reopen_receipt(bad_path,p,pin) is .Err(.Corrupt)
    assert kaspa.full_archive_evidence.publish_receipt(bad_path,e,pin) is .Err(.Existing)
'''
s+='''
    let .Ok(w0)=kaspa.archive_indexed_disk.bind_full(p,4456) else{assert false;return}
    let .Ok(w1)=kaspa.archive_indexed_disk.bind_full(p,4654) else{assert false;return}
    let .Ok(w2)=kaspa.archive_indexed_disk.bind_full(p,4853) else{assert false;return}
    let .Ok(w3)=kaspa.archive_indexed_disk.bind_full(p,5000) else{assert false;return}
    assert kaspa.archive_indexed_disk.bind_full(p,4999) is .Err(.Authority)
    let ws=[w0.clone(),w1.clone(),w2.clone(),w3.clone()]
    let route=[0u64,1,2,3,2,1,0,3]
    let rows=[4456u64,4654,4853,5000]
    let .Ok(active)=kaspa.archive_indexed_disk.initialize_full(dst,w0) else{assert false;return}
    assert exact_state(p,active,4456)
    let genesis=kaspa.archive_indexed_disk.full_report(active)
    assert genesis.marker.revision==0
    let .Ok(retry)=kaspa.archive_indexed_disk.initialize_full(dst,w0) else{assert false;return}
    assert kaspa.archive_indexed_disk.full_report(retry).generation==genesis.generation
    let generations:Vec<Vec<u8>>=[genesis.generation.clone()]
    let old_plan:Option<kaspa.archive_indexed_disk.FullPlan>=.None
    for i in 1..route.len(){
        let a=route[i-1];let b=route[i];let from=rows[a];let to=rows[b]
        let .Some(t)=kaspa.full_archive_evidence.prove_transition(p,from,to) else{assert false;return}
        assert verified_transition(t,from,to)
        let .Ok(cold)=kaspa.archive_indexed_disk.reopen_full(dst,ws[a]) else{assert false;return}
        let old=kaspa.archive_indexed_disk.full_report(cold)
        assert old.generation==kaspa.archive_indexed_disk.full_report(active).generation
        assert kaspa.archive_indexed_disk.prepare_full(t,ws[a],cold,ws[a]) is .Err(.Authority)
        let .Ok(plan)=kaspa.archive_indexed_disk.prepare_full(t,ws[a],cold,ws[b]) else{assert false;return}
        assert kaspa.archive_indexed_disk.full_plan_changed(plan)>0&&kaspa.archive_indexed_disk.full_plan_bytes(plan)>3136
        if i==1{old_plan=.Some(plan.clone())}
        let .Ok(next)=kaspa.archive_indexed_disk.commit_full(dst,plan) else{assert false;return}
        let now=kaspa.archive_indexed_disk.full_report(next)
        assert now.marker.revision==i&&now.marker.previous==old.generation&&now.generation==kaspa.archive_indexed_disk.full_plan_digest(plan)
        let .Ok(again)=kaspa.archive_indexed_disk.commit_full(dst,plan) else{assert false;return}
        assert kaspa.archive_indexed_disk.full_report(again).generation==now.generation
        let .Ok(coldnext)=kaspa.archive_indexed_disk.reopen_full(dst,ws[b]) else{assert false;return}
        assert exact_state(p,coldnext,to)
        assert kaspa.archive_indexed_disk.reopen_full(dst,ws[a]) is .Err(.Identity)
        let .Ok(oldgen)=kaspa.archive_indexed_disk.reopen_full_generation(dst,old.generation,ws[a]) else{assert false;return}
        assert kaspa.archive_indexed_disk.full_report(oldgen).generation==old.generation
        generations.push(now.generation.clone())
        active=move next
    }
    let .Some(stale)=old_plan else{assert false;return}
    assert kaspa.archive_indexed_disk.commit_full(dst,stale) is .Err(.Stale)
    let .Ok(final)=kaspa.archive_indexed_disk.reopen_full(dst,w3) else{assert false;return}
    assert exact_state(p,final,5000)&&kaspa.archive_indexed_disk.full_report(final).marker.revision==7
    let .Ok(first_final)=kaspa.archive_indexed_disk.reopen_full_generation(dst,generations[3],w3) else{assert false;return}
    assert exact_state(p,first_final,5000)&&kaspa.archive_indexed_disk.full_report(first_final).marker.revision==3
    let .Ok(initial)=kaspa.archive_indexed_disk.reopen_full_generation(dst,generations[0],w0) else{assert false;return}
    assert exact_state(p,initial,4456)
    let .Ok(final_evidence)=kaspa.full_archive_evidence.reopen_receipt(evidence_path,p,pin) else{assert false;return}
    assert kaspa.full_archive_evidence.report(final_evidence).final_state.root==kaspa.archive_indexed_disk.full_report(final).state.root
 }
}
'''
Path(H/'native_tests.blood').write_text(s)
