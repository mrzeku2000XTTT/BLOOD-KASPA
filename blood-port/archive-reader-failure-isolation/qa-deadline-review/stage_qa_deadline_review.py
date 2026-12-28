"""Source-only exact QA and final service deadline overlay on the original BK004 stage."""
import argparse, hashlib, json, shutil, subprocess
from pathlib import Path
H=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):
    fs=[f for f in p.rglob('*') if f.is_file()]
    assert all(not f.is_symlink() for f in fs)
    return {f.relative_to(p).as_posix():sha(f) for f in fs}
def corrected_fault(raw):
    replacements=[(b',std.sys.Stdio,std.sys.Process} fails ',b',std.sys.Stdio} fails '),
                  (b'try{exercise(mut ch,mode,protocol,reader)?}catch{_=>false}',b'try{exercise(mut ch,mode,protocol,reader)?}catch{_=>{std.sys.Stdio.eprintln("archive fault fixture exchange failed");false}}'),
                  (b'try{run(n,mode)?}catch{_=>1}',b'try{run(n,mode)?}catch{_=>{std.sys.Stdio.eprintln("archive fault fixture startup failed");1}}')]
    for x,y in replacements:
        assert raw.count(x)==1
        raw=raw.replace(x,y)
    return raw
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline-source',type=Path,required=True,help='original exact BK004 stage source root')
    p.add_argument('--original-package',type=Path,required=True,help='original PR143 package')
    p.add_argument('--negative-review',type=Path,required=True,help='versioned PR138 V2 QA source')
    p.add_argument('--out',type=Path,required=True,help='new disposable source root')
    a=p.parse_args();base=a.baseline_source.resolve(strict=True);orig=a.original_package.resolve(strict=True);out=a.out.resolve()
    assert not out.exists() and base not in out.parents and out not in base.parents and orig not in out.parents and out not in orig.parents
    roles={'component':15,'peer':386,'receiver':390,'qa':392}
    old={}
    for role,n in roles.items():
        ledger=orig/(role+'-candidate.json')
        old[role]=json.loads(ledger.read_text())
        assert len(old[role])==n and rows(base/role)==old[role],role
    neg='dynamic-receiver/negative_entry.blood';fault='dynamic-receiver/fault_entry.blood';peer='smt-live-client/peer_service.blood'
    assert old['qa'][neg]=='3e5aad23ed1370b730dcb88b7aee17e0ca62a2741a4518412883e1ec4d6e4930'
    assert old['qa'][fault]=='d5a8feafc2660979445d0c5db094373f823b505731f6e373cd3eab0147ca16fc'
    assert old['peer'][peer]=='f64ee66ab26a6105f424caa9263374ca7af4b74e1637410602c6222a07b8855d'
    assert sha(a.negative_review)=='3d58e7e316e52b39fa6fb88dcfd73ffbb7d93e5f02cf18822fd9cf4b44e5c01e'
    template=orig/'fault_entry.blood.template';corrected_template=H/'fault_entry-qa-review-v2.blood.template'
    assert sha(template)=='355ae44321f76ba0a9459939ca64b3d1c1a3c95e9949f597af23ec1c0306ff11'
    assert sha(corrected_template)=='2b712db70a4972ea027cd1368735569b54ec52ce7dd59f0495d772e18adeb0e0'
    assert corrected_fault(template.read_bytes())==corrected_template.read_bytes()
    patch=H/'provider-final-deadline.patch'
    assert sha(patch)=='67378023d68b0546363cac2ca03d5ced03765857044d626570c1db6e2405302f'
    out.mkdir()
    for role in roles:shutil.copytree(base/role,out/role)
    subprocess.run(['patch','-p1','--batch','--fuzz=0','--forward','-i',str(patch)],cwd=out/'peer',check=True)
    shutil.copyfile(a.negative_review,out/'qa'/neg)
    # Derive the corrected raw fixture driver only from the exact original
    # materialized local stage. Never put these literals in the review package.
    raw=corrected_fault((base/'qa'/fault).read_bytes())
    (out/'qa'/fault).write_bytes(raw)
    assert sha(out/'qa'/fault)=='24a821824bfcb90aa10356044a31fa4b3d41227011e447c82117118e4d523c08'
    assert sha(out/'peer'/peer)=='6a45d24e21d05bc840c5b267037d787dcd53a8571f6dbf80ebb3a73d415abcac'
    expect={'peer':('PEER-DEADLINE-CANDIDATE-SHA256.json','010d2d8a4024e84cd163e8efadf40492bd72c1637a44739f1c1b9311c416eb7a',{peer}),
            'qa':('QA-REVIEW-CANDIDATE-SHA256.json','bf3d993ab2201b76a63c34fcad1153d346cb4891e2e4384351dd5fc321963407',{neg,fault})}
    for role in roles:
        actual=rows(out/role)
        if role in expect:
            name,digest,delta=expect[role]
            ledger=H/name
            assert sha(ledger)==digest and actual==json.loads(ledger.read_text())
            assert {k for k in old[role] if old[role][k]!=actual[k]}==delta
        else:assert actual==old[role]
        assert rows(base/role)==old[role]
    print(json.dumps({'source_only':True,'staged_counts':roles,'changed_paths':{'peer':[peer],'qa':[neg,fault]},'original_source_unchanged':True},indent=2))
if __name__=='__main__':main()
