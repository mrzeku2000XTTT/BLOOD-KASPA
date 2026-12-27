#!/usr/bin/env python3
"""SOURCE-ONLY test-harness include-path correction, not an executed test.
For a future separately authorized exact native combined daemon run, preserve
existing configured verifier + all assertions, rebind only its dynamically
loaded dual helper's ROOT used for stock independent protobuf decoding.
Neither source daemon nor existing verifier files are mutated. No alternate
network, no compilation/fixture generation or automatic retry.
"""
import sys,hashlib,importlib.util,subprocess as S,os,pathlib as P,ast
CONFIG_SHA='4ee067602fa07753ffae7f4f9e335a47aeeffd583204506f067ef26eb5cf2065'
DUAL_SHA='6dc2211dbcca04e2b3b5b9f66c3f845ff5ed5e08041d94061ac765f7386842d4'
RUST_COMMIT='2607c4629fe3eddad4e957247c6955358fc96e04'
SCHEMA={ 'messages.proto':'d94b75a4b67e7d087353869b94b79a48b503716a54be3edfc6707d344651a31e',
         'rpc.proto':'0527905aee91dd1f65615e2ab1147794d8f1a73f38f0989fafe23618a75dec06' }
def pin(p,h):
 b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==h,p;return b
def sources(verify,rust):
 pin(verify,CONFIG_SHA)
 dual=verify.parent.parent/'node-genesis-dual-service/verify_live.py'
 b=pin(dual,DUAL_SHA);tree=ast.parse(b)
 loads=[x for x in ast.walk(tree) if isinstance(x,ast.Name) and x.id=='ROOT' and isinstance(x.ctx,ast.Load)]
 assert len(loads)==1 # one existing include path in independent peer decode
 assert b"f'-I{ROOT}/rpc/grpc/core/proto'" in b
 assert S.check_output(['git','-C',str(rust),'rev-parse','HEAD']).decode().strip()==RUST_COMMIT
 for name,h in SCHEMA.items():pin(rust/'rpc/grpc/core/proto'/name,h)
 return dual.resolve()
def run(verify,rust,argv):
 assert os.getpid()==1 and len(argv)==5
 assert os.readlink('/proc/self/ns/net')!=argv[-2]
 dual_expected=sources(verify,rust)
 spec=importlib.util.spec_from_file_location('configured_pinned_verifier',verify)
 mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
 original_load=mod.load
 def pinned_load(name,path):
  if name=='dual':
   assert P.Path(path).resolve()==dual_expected
   pin(dual_expected,DUAL_SHA)
   m=original_load(name,path)
   # ONLY declaration rebind on private verifier instance. Existing decode,
   # exact wire checks, peers, lifecycle assertions and all paths stay intact.
   m.ROOT=rust
   return m
  return original_load(name,path)
 mod.load=pinned_load
 sys.argv=[str(verify),*argv]
 mod.main()
if __name__=='__main__':
 if len(sys.argv)==4 and sys.argv[1]=='--check-source':
  sources(P.Path(sys.argv[2]).resolve(),P.Path(sys.argv[3]).resolve());print('Verified original configured and dual fixture source SHA, one ROOT include use and exact pinned official schemas; no listener started')
 else:
  # verifier path, pinned Rust checkout, exact exe, local fixture root,
  # installed stock protoc, original outer netns, fresh receipt path.
  assert len(sys.argv)==8
  run(P.Path(sys.argv[1]).resolve(),P.Path(sys.argv[2]).resolve(),sys.argv[3:])
