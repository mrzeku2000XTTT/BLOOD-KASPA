#!/usr/bin/env python3
"""Stage (only in an isolated working copy) the iterator and pinned watch selector patch."""
from pathlib import Path
import sys, hashlib, shutil
src=Path(__file__).resolve().parent
pkg=Path(sys.argv[1]).resolve()
ws=pkg.parent
def pin(n,w):
    b=(pkg/n).read_bytes()
    if hashlib.sha256(b).hexdigest()!=w: raise SystemExit(f'{n}: unexpected source')
    return b.decode()
sel=pin('selection.blood','82d3afe1f20db9872005c53751d22fcc9ae7c4f60bc9797cce1b9dea4e07b931')
manifest=pin('package.blood','a3861b65fbdc860595ab29c323c0da9d35766170c7dad365bfce80b505b15910')
# Only raw, externally supplied priority keys are exposed, never amounts or stash/stage records.
sel=sel[:sel.index('priv fn order_candidates(')]+'''priv fn candidate_intake(e:Eligible,p:Payment)->Result<kaspa.wallet_iterator.Intake,Error>{
    if p.priority.len()>p.max_inputs{return .Err(.SelectionLimit)}
    let preferred:Vec<kaspa.utxostate.Record>=[];let seen:std.BTreeMap<Vec<u8>,bool>=std.BTreeMap.new()
    let sorted=e.eligible.clone()
    if p.order==Order.LargestFirst{sorted.sort_by(desc)}
    for k in p.priority{
        let found=for r in sorted{
            if key(r)==.Some(k){
                let b=key_bytes(r)
                if seen.contains(b){return .Err(.DuplicatePriority)}
                seen.insert(move b,true);preferred.push(r.clone());break true
            }
        }else{false};if !found{return .Err(.IneligiblePriority)}
    }
    .Ok(kaspa.wallet_iterator.intake(sorted,preferred))
}
'''+sel[sel.index('pub fn select_unsigned('):]
old='for r in ordered{\n        if chosen.len()>=p.max_inputs{break}'
assert sel.count(old)==1
sel=sel.replace('let ordered=order_candidates(e,p)?','let ordered=candidate_intake(e,p)?').replace(old,'while chosen.len()<p.max_inputs{\n        let .Some(r)=kaspa.wallet_iterator.poll(mut ordered) else{break}')
m=manifest.replace('deps:[','deps:[Dep{name:"kaspa_wallet_sdk_iterator"},',1)
cfg=ws/'workspace.blood'
t=cfg.read_text()
assert t.count('"wallet-plan"')==1 and '"wallet-iterator"' not in t
shutil.copytree(src/'iterator',ws/'wallet-iterator')
(pkg/'selection.blood').write_text(sel)
(pkg/'package.blood').write_text(m)
cfg.write_text(t.replace('"wallet-plan"','"wallet-plan","wallet-iterator"',1))
