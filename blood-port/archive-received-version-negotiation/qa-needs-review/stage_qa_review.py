"""Source-only versioned PR138 QA review overlay on exact corrected BK003 stage."""
import argparse, hashlib, json, shutil
from pathlib import Path
H=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):
    fs=[f for f in p.rglob('*') if f.is_file()]
    assert all(not f.is_symlink() for f in fs)
    return {f.relative_to(p).as_posix():sha(f) for f in fs}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline-qa',type=Path,required=True)
    p.add_argument('--original-package',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True,help='new disposable QA stage path')
    a=p.parse_args();base=a.baseline_qa.resolve(strict=True);orig=a.original_package.resolve(strict=True);out=a.out.resolve()
    assert not out.exists() and base not in out.parents and out not in base.parents and orig not in out.parents and out not in orig.parents
    ledger=orig/'QA-CANDIDATE-SHA256.json';old=json.loads(ledger.read_text())
    assert sha(ledger)=='0e651396042b07d7d623bd013a057f2732d4e49669b46796f3ec709856ed8088'
    assert len(old)==391 and rows(base)==old
    target='dynamic-receiver/negative_entry.blood'
    source=H/'negative_entry-qa-review-v2.blood'
    assert sha(orig/'negative_entry.blood')==old[target]=='3e5aad23ed1370b730dcb88b7aee17e0ca62a2741a4518412883e1ec4d6e4930'
    assert sha(source)=='3d58e7e316e52b39fa6fb88dcfd73ffbb7d93e5f02cf18822fd9cf4b44e5c01e'
    def correct(raw):
        replacements=[(b',std.sys.Stdio,std.sys.Process} fails ',b',std.sys.Stdio} fails '),
                      (b'try{receipt(mut ch,mode)?}catch{_=>false}',b'try{receipt(mut ch,mode)?}catch{_=>{std.sys.Stdio.eprintln("negative handshake fixture exchange failed");false}}'),
                      (b'try{run(n,mode)?}catch{_=>1}',b'try{run(n,mode)?}catch{_=>{std.sys.Stdio.eprintln("negative handshake fixture startup failed");1}}')]
        for x,y in replacements:
            assert raw.count(x)==1
            raw=raw.replace(x,y)
        return raw
    assert correct((base/target).read_bytes())==source.read_bytes()
    shutil.copytree(base,out)
    shutil.copyfile(source,out/target)
    expected=H/'QA-REVIEW-CANDIDATE-SHA256.json'
    assert sha(expected)=='0c374a4ac33a0a46a74526202f2a9b273ce2ed87d867c4c1c84af0a4f0f7178f'
    actual=rows(out)
    assert actual==json.loads(expected.read_text()) and {k for k in old if old[k]!=actual[k]}=={target}
    assert rows(base)==old
    print(json.dumps({'source_only':True,'count':len(actual),'changed_paths':[target],'prior_source_unchanged':True,'new_qa_ledger_sha256':sha(expected)},indent=2))
if __name__=='__main__':main()
