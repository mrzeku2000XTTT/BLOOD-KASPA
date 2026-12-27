"""Stage a bounded functional integration on pinned bytes; do not mutate any prior source."""
from pathlib import Path
import argparse, hashlib, json, shutil

HERE = Path(__file__).resolve().parent
def pin(path, digest):
    source = path.read_bytes()
    if hashlib.sha256(source).hexdigest() != digest:
        raise ValueError(f"unexpected source for {path.name}")
    return source.decode()
def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError("expected exactly one replacement")
    return source.replace(old, new)
def stage(root, dest, include_native=False):
    if dest.exists() and any(dest.iterdir()):
        raise ValueError("use an empty destination")
    dest.mkdir(parents=True, exist_ok=True)
    for line in (HERE/'UPSTREAM-SHA256.txt').read_text().splitlines():
        digest, name=line.split('  ',1)
        pin(root/name,digest)
    mapping={"cov":("covenant-context","package covenant"),"v1":("script-v1-context","package v1_context"),
       "context":("transaction-context-validation","package contextual"),"isolation":("transaction-validation","package validation"),
       "mass":("storage-mass","package mass"),"digest":("script-crypto","package hash_ops sighash"),
       "verification":("signature-verification","package verify"),"sigcontext":("script-signature-context","package context"),
       "script":("script-validation","package script")}
    for target,(package,files) in mapping.items():
        out=dest/target;out.mkdir()
        for name in files.split():
            shutil.copyfile(root/package/(name+'.blood'),out/(name+'.blood'))
    out=dest/'exec';out.mkdir()
    package=root/'general-script-execution'
    for name in ('package.blood','public_program_tests.blood'):
        shutil.copyfile(package/name,out/name)
    if include_native:
        shutil.copyfile(package/'native-full-tests.blood.native',out/'native-full-tests.blood')
    original=pin(package/'general.blood','46604bdb2d86a38a4868a7de4497eae3d9aaad603ff2de35d1309c0731a6e9cf')
    updated=once(original,'ChainAccessorUnavailable,ZkUnsupported,V0CovenantUnsupported,UnknownOpcode(u8)',
                 'ChainAccessorUnavailable,ZkUnsupported,V0CovenantUnsupported,UnknownOpcode(u8),ElementTooBig(u64,u64)')
    updated=once(updated,'    if end-start>script_limit(){return .Err(.LabLimit)}\n    if end>a.len(){return .Err(.OutOfBoundsSubstring(start,end,a.len()))}', '''    // Pinned Rust txscript::opcodes::substring checks rule errors before copying.
    // The local allocation ceiling is a separate condition, never a consensus error.
    let span=end-start
    let max_element:u64=1000000
    if span>max_element{return .Err(.ElementTooBig(span,max_element))}
    if end>a.len(){return .Err(.OutOfBoundsSubstring(start,end,a.len()))}
    if span>script_limit(){return .Err(.LabLimit)}''')
    (out/'general.blood').write_text(updated)
    test=pin(package/'basic_tests.blood','d9d2b23b7abc070a4466114ae87ffa15ac361ee0a406cf8c77a70992de547c6b')
    # Both indicate PUSH_SIZE in upstream script_tests.json. The three new tests
    # check the richer typed distinction without weakening the existing fixture.
    (out/'basic_tests.blood').write_text(once(test,'.LabLimit=>label=="PUSH_SIZE"', '.LabLimit|.ElementTooBig(_,_)=>label=="PUSH_SIZE"'))
    shutil.copyfile(HERE/'substring_ordering_tests.blood',out/'substring_ordering_tests.blood')
    (dest/'workspace.blood').write_text('Workspace {members:'+json.dumps(['exec',*mapping])+',toolchain:"0.0.22"}\n')
if __name__ == '__main__':
    p=argparse.ArgumentParser();p.add_argument('destination',type=Path);p.add_argument('--blood-port',type=Path,default=HERE.parent);p.add_argument('--include-native',action='store_true')
    a=p.parse_args();stage(a.blood_port,a.destination,a.include_native)
