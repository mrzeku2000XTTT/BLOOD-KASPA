#!/usr/bin/env python3
"""Prepare only a fresh exact source overlay; never run a compiler or node.

Input is the complete previously verified 475-file configured daemon stage and
the pinned original configured verifier (not the Git repo checkout). Output is
new stage + patched verifier in a fresh absent directory. No private fixture
or runtime files are required or copied.
"""
import argparse,hashlib,json,pathlib as P
H=P.Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def pin(p,h):
    assert p.is_file() and not p.is_symlink(),str(p)
    b=p.read_bytes();assert sha(b)==h,str(p);return b
def ledger(raw):
    rows=[l.split('  ',1)for l in raw.decode().splitlines()]
    assert len(rows)==len({n for h,n in rows})
    return {n:h for h,n in rows}
def prepare(prior,old_verify,out):
    old=ledger(pin(H/'BASE-STAGE-SHA256.txt','2b6501d23f4540f5f3ed2e6e47d2515734879ec900943fe275e174f2add857ab'))
    new=ledger(pin(H/'FINAL-STAGE-SHA256.txt','c4be53773542eef90f8d24625d653e8768dacf98f1d6a614ecac32f5928a1f46'))
    assert old.keys()==new.keys() and len(old)==475
    changed={n for n in old if old[n]!=new[n]}
    assert changed=={'dual/entry.blood','dual/state.blood','dual/configured_binding.blood','dual/state_tests.blood'}
    assert prior.is_dir() and not prior.is_symlink() and not out.exists()
    prior=prior.resolve();out=out.resolve()
    assert prior!=out and prior not in out.parents and out not in prior.parents
    for n,h in old.items():pin(prior/n,h)
    for n in changed:pin(H/'overlay'/n,new[n])
    pin(old_verify,'4ee067602fa07753ffae7f4f9e335a47aeeffd583204506f067ef26eb5cf2065')
    verifier=pin(H/'overlay/verify.py','a21efc01fdf9bb6a67c54b5f3fb797a4a4f8930365483f99ac9e025d30375263')
    out.mkdir();ws=out/'ws';ws.mkdir()
    total=0
    for n,h in old.items():
        b=pin(H/'overlay'/n,new[n]) if n in changed else pin(prior/n,h)
        p=ws/n;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb')as f:f.write(b)
        total+=len(b)
    compiled={str(p.relative_to(ws)):sha(p.read_bytes())for p in ws.rglob('*')if p.is_file()}
    assert compiled==new and total==9175165
    with (out/'verify.py').open('xb')as f:f.write(verifier)
    assert all(sha((prior/n).read_bytes())==h for n,h in old.items())
    print('Staged exact 475 source files; 471 unchanged, 4 changed; no compiler or runtime.')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--prior-stage',type=P.Path,required=True);a.add_argument('--original-verifier',type=P.Path,required=True);a.add_argument('--new-output',type=P.Path,required=True);x=a.parse_args()
    prepare(x.prior_stage,x.original_verifier,x.new_output)
