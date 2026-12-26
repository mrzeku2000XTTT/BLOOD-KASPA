#!/usr/bin/env python3
"""Exact previous live ingress and RPC, one shared structural/verbose writer."""
from pathlib import Path
import argparse,hashlib,json,runpy,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-relay-mempool-rpc';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def stage(root):
 assert sha(OLD/'SOURCE-SHA256.txt')=='33560e9aae27d2f24ca7f6e8c7fc355f6dc9c38fff78041241987c496aed4359'
 assert sha(OLD/'STAGED-SHA256.txt')=='6498ee2ce410dc70fa2d201d26ee98d73c7ca413bc29315fa80a31eb23df385e'
 for l in (OLD/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=l.split('  ');assert sha(OLD/n)==h,n
 assert runpy.run_path(str(OLD/'stage.py'),run_name='verbose_prior_rpc')['stage'](root)==(OLD/'STAGED-SHA256.txt').read_text()
 addr=P/'core-workspace/address';assert sha(addr/'package.blood')=='ef286b16ed7eafea7aaaa7647835c9cc98e502760aaa07a907c4428fc0ac3695'
 assert sha(addr/'address.blood')=='5220f39990d86a9534267469d9153c96c230b58088f790c5b3f219c9875be8d9'
 a=root/'address';a.mkdir()
 for n in ('package.blood','address.blood'):shutil.copyfile(addr/n,a/n)
 shutil.copyfile(H/'verbose_measure.blood',root/'mempool/verbose_measure.blood')
 r=root/'rpc-tx'
 for n in ('verbose.blood','verbose_tests.blood'):
  if (H/n).exists():shutil.copyfile(H/n,r/n)
 p=r/'package.blood';x=p.read_text();assert x.count('deps:[')==1
 x=x.replace('deps:[','test_caps:[.Fs,.Env],deps:[Dep{name:"kaspa_address"},Dep{name:"kaspa_archive_indexed_persistent_state",caps:[.Fs]},',1);p.write_text(x)
 p=r/'rpc.blood';x=p.read_text()
 old='pub fn encode_wire(d:Draft)->Result<Vec<u8>,Error>{\n    let t=d.tx;let out:Vec<u8>=[]'
 assert x.count(old)==1
 x=x.replace(old,'pub fn encode_wire(d:Draft)->Result<Vec<u8>,Error>{encode_rpc_wire_mode(d,.None)}\npriv fn encode_rpc_wire_mode(d:Draft,verbose:Option<u64>)->Result<Vec<u8>,Error>{\n    let t=d.tx;let out:Vec<u8>=[]')
 old='let v:Vec<u8>=[];number(mut v,1,o.value);message(mut v,2,s);message(mut out,3,v)'
 assert x.count(old)==1
 x=x.replace(old,'let v:Vec<u8>=[];number(mut v,1,o.value);message(mut v,2,s)\n        if verbose.is_some(){let o=verbose_output(o.script_version,o.script)?;if o is .Some(w){message(mut v,3,w)}}\n        message(mut out,3,v)')
 old='string_hex(mut out,8,t.payload);number(mut out,10,t.storage_mass)'
 assert x.count(old)==1
 x=x.replace(old,'string_hex(mut out,8,t.payload);if verbose is .Some(m){message(mut out,9,verbose_transaction(d,m))};number(mut out,10,t.storage_mass)')
 p.write_text(x)
 p=root/'rpc-node/queries.blood';x=p.read_text()
 old='number(mut a,7,r.ready);number(mut a,8,r.tracked);number(mut a,9,1)'
 assert x.count(old)==1;x=x.replace(old,'number(mut a,7,r.ready);number(mut a,8,r.tracked);number(mut a,10,1);message(mut a,11,b"devnet")')
 old='kaspa.rpc_transaction_admission.fixture_mempool_entry_wire(e)';assert x.count(old)==1;x=x.replace(old,'kaspa.rpc_transaction_admission.fixture_mempool_entry_verbose_wire(e)');p.write_text(x)
 p=root/'workspace.blood';members=json.loads(p.read_text().split('members:',1)[1].split(',toolchain:',1)[0]);members.append('address');p.write_text('Workspace {members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
 return ''.join(f'{sha(f)}  {f.relative_to(root)}\n'for f in sorted(root.rglob('*'))if f.is_file())
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();o.stage.mkdir(parents=True,exist_ok=True);v=stage(o.stage)
 if o.write_pins:(H/'STAGED-SHA256.txt').write_text(v)
 else:assert v==(H/'STAGED-SHA256.txt').read_text()
 print('exact staged source files',len(v.splitlines()),flush=True)
