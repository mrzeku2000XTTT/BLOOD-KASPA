#!/usr/bin/env python3
"""Future root-authorized offline run only, unchanged capped runner."""
import pathlib,sys,argparse
sys.dont_write_bytecode=True
from prepare_probe_fixed import OLD,HERE,verify_plan
sys.path.insert(0,str(OLD))
import run_offline
# Exact corrected baseline map and first positive probe only.
run_offline.verify_plan=verify_plan
run_offline.HERE=HERE
if __name__=='__main__':
    w=pathlib.Path(sys.argv[1]).resolve();cap=pathlib.Path(sys.argv[2]);outer=sys.argv[3];phase=sys.argv[4];seconds=int(sys.argv[5])
    assert phase in ('check','vm','native','all')
    run_offline.run(argparse.Namespace(
      port=w/'node-wave6-63a056f/blood-port',prior=w/'future-tn10-pure-capture-guard-03/package',
      blood=w/'blood-toolchain-resume/release/blood',clang=w/'blood-toolchain-resume/debian/stage/usr/lib/llvm-19/bin/clang',
      clang_lib_dir=w/'blood-toolchain-resume/debian/stage/usr/lib/x86_64-linux-gnu',
      clang_sysbin=w/'blood-toolchain-resume/debian/stage/usr/bin',
      run_dir=cap/'run',shared_root=w,outer_netns=outer,execute_offline_tests=True,
      phase=phase,limit_mib=220,max_seconds=seconds))
