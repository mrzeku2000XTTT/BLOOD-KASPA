"""Run exact proposed verifier bytes with prior source-pinned schema correction."""
import hashlib,sys,os,pathlib as P,importlib.util,types,ast
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
fix,original,patched,rust=map(P.Path,sys.argv[1:5])
argv=sys.argv[5:]
assert os.getpid()==1 and len(argv)==5
assert os.readlink('/proc/self/ns/net')!=argv[-2]
assert sha(fix)=='229983683e42ffb69cdd1d4b800f12ffbac41f24acae2f15cc43fdac38fbf63d'
assert sha(original)=='4ee067602fa07753ffae7f4f9e335a47aeeffd583204506f067ef26eb5cf2065'
assert sha(patched)=='a21efc01fdf9bb6a67c54b5f3fb797a4a4f8930365483f99ac9e025d30375263'
spec=importlib.util.spec_from_file_location('pinned_schema_fix',fix)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
dual_expected=m.sources(original,rust)
# Keep original verifier repository-relative helper and schema resolution.
# Execute only independently SHA-verified patched Python bytes.
code=compile(patched.read_bytes(),str(original),'exec')
mod=types.ModuleType('configured_patched_verifier')
mod.__file__=str(original);sys.modules[mod.__name__]=mod
exec(code,mod.__dict__)
original_load=mod.load
def pinned_load(name,path):
    if name=='dual':
        assert P.Path(path).resolve()==dual_expected
        m.pin(dual_expected,m.DUAL_SHA)
        d=original_load(name,path)
        d.ROOT=rust
        return d
    return original_load(name,path)
mod.load=pinned_load
sys.argv=[str(original),*argv]
mod.main()
