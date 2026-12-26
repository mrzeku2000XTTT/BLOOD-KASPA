#!/usr/bin/env python3
"""Test-only raw physical lab, same private stable pointer helper as staged
real typed chain_activate, no change to frozen source checkout or authority."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-full-type-state';C=P/'archive-full-selected-chain-map';O=P/'archive-full-selected-chain-regression-oracle'
sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
def one(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def stage(root,record=False):
    for line in (H/'SOURCE-SHA256.txt').read_text().splitlines():
        pin,rel=line.split('  ');assert sha(P/rel)==pin,rel
    run=OLD/'run_tests.sh';assert sha(run)=='0b1ac767fa6ecef5acd00aa9b0c123d2a750928d74c515aa1989dd1d44c06a80'
    assert sha(C/'chain.blood')=='e46dc55c7b2f0ac0969d3d7dc3b9da4e41fce6308c41fd55d480d08de3d77a5c'
    script=run.read_text();prefix=script[:script.index('export BLOOD_OFFLINE=')];prefix=prefix[prefix.index('mkdir -p "$scratch/"'):]
    subprocess.run(['bash','-euo','pipefail','-c',prefix],env=os.environ|{'ENGINE':'privacy','here':str(OLD),'scratch':str(root)},check=True)
    subprocess.run([sys.executable,str(C/'stage.py'),str(root)],check=True)
    d=root/'archive-full-disk';m=d/'package.blood';s=m.read_text()
    s=one(s,'src:".",caps:[.Fs]','src:".",entry:"kaspa.archive_indexed_disk.main",caps:[.Fs,.Env,.Stdio]')
    s=one(s,'deps:[','deps:[Dep{name:"kaspa_archive_selected_oracle"},')
    m.write_text(s)
    q=root/'chain-oracle';q.mkdir();shutil.copyfile(O/'package.blood',q/'package.blood');shutil.copyfile(O/'expected.blood',q/'expected.blood')
    w=root/'workspace.blood';w.write_text(one(w.read_text(),'],toolchain:',',"chain-oracle"],toolchain:'))
    # Exact semantic prior real chain_activate retains actual chain_stage
    # and chain_load gates before the *same* private stable pointer write.
    # Test-only raw lab calls helper after verifying physical oracle bytes.
    f=d/'chain.blood';s=f.read_text()
    old=' let .Some(f)=pointer(dir) else{return .Err(.Path)}\n if (try std.sys.Fs.write_durable(f,p.bytes.clone(),std.os.SyncMode.Stable)) is .Err{return .Err(.CommitUnknown)}'
    new=' chain_publish_pointer(dir,p.bytes)?'
    s=one(s,old,new)
    helper='''priv fn chain_publish_pointer(dir:str,bytes:[u8])->Result<(),Error> needs {std.sys.Fs}{
 let .Some(f)=pointer(dir) else{return .Err(.Path)}
 if (try std.sys.Fs.write_durable(f,cp(bytes),std.os.SyncMode.Stable)) is .Err{return .Err(.CommitUnknown)}
 .Ok(())
}
'''
    s=one(s,'priv fn chain_activate(',helper+'priv fn chain_activate(')
    f.write_text(s);shutil.copyfile(H/'lab.blood',d/'raw_physical_lab.blood')
    manifest=''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*.blood'))if '.blood' not in p.relative_to(root).parts)
    if record:(H/'STAGED-SHA256.txt').write_text(manifest)
    else:assert (H/'STAGED-SHA256.txt').read_text()==manifest
    print('raw physical lab exact staged source files',len(manifest.splitlines()),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--record',action='store_true');a=p.parse_args();a.stage.mkdir(parents=True);stage(a.stage.resolve(),a.record)
