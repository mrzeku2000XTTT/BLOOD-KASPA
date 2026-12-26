#!/usr/bin/env python3
"""Exact prior archive transaction codec and gRPC; bounded local scheduler only."""
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;R=P/'archive-transaction-relay-loopback';sys.dont_write_bytecode=True
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
PIN={
 R/'STAGED-SHA256.txt':'1d1a345f070598e0143c40eca4b7221c725e0aebe5a795e5c07e84f89749404c',
 R/'SOURCE-SHA256.txt':'bbc74c615ec946d380a8eb824f2548140b3df65a7c8089b3ac02dab73294f002',
 R/'stage.py':'48a97ba6a7b3d4e0abab9ec70987cad849f2b61a181f0c6fa12c1c22b246cbdf',
 R/'fixture-receipt.json':'204adc4f649283d595ddffd65f7d53356ba156cfe340ddaf89fa6e420a18b231',
 R/'relay.blood':'537e64c74cdfdc24fc1d5f6fd2b810a71cf52399e6aa2fc92ff43454264ed14b',
 R/'relay_fixture.blood':'88abd0c93a028b796599139d7a70c6e33c2bc02ce73c52cf7a88b37874c6d506',
 U/'protocol/flows/src/flow_context.rs':'bfdaada34e076cd84f1176516720efa058d0c8ec766a803277ce806cfa41dd6b',
 U/'protocol/flows/src/v10/txrelay/flow.rs':'60a586d1d8ea964b61c0a04b98f70b71a02ab74fd2a9cfbd939232895224d3ce',
 U/'protocol/flows/src/flowcontext/transactions.rs':'b98b13501054ef84b9d006739d8342a61facb6226316ac1ccff3658cfe69c71e',
 P/'peer-rust-reference-loopback/isolation.py':'7e42261c62ceb410fa3be62a36c287272d7e2800713c859f29ba43b52b98a66c',
 U/'protocol/p2p/proto/messages.proto':'d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3',
 U/'protocol/p2p/proto/p2p.proto':'6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4',
 U/'protocol/p2p/src/convert/tx.rs':'5be9aad0fae8df0702cc72425834ee189c5fadb15a3e460d033bb4e459f4423a',
 U/'protocol/p2p/src/common.rs':'d3624c8823f3d08bc2e584e9473154ebda327b9ff401a470bde92e106043c9a6'}
def sources(write=False):
 for p,h in PIN.items():assert sha(p)==h,(p,sha(p))
 for l in (R/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=l.split('  ');assert sha(R/n)==h,n
 s=''.join(f'{h}  {p.relative_to(U)}\n'for p,h in sorted(PIN.items()));f=D/'SOURCE-SHA256.txt'
 if write:f.write_text(s)
 else:assert f.read_text()==s
def stage(root,write=False):
 sources(write);root.mkdir(parents=True)
 base=runpy.run_path(str(R/'stage.py'),run_name='original_relay_codec')['stage'](root);assert base==(R/'STAGED-SHA256.txt').read_text()
 m=root/'mempool';assert sha(m/'relay.blood')==PIN[R/'relay.blood'] and sha(m/'relay_fixture.blood')==PIN[R/'relay_fixture.blood']
 # Only scratch overlay. Do not run prior large archival replay/contextual
 # mempool tests or old ready-pool listener. Exact original codec unchanged.
 for n in ('checkpoint_tests.blood','lifecycle_tests.blood'):(m/n).unlink()
 for a,b in (('scheduler.blood','scheduler.blood'),('scheduler_tests.blood','scheduler_tests.blood'),('transport.blood','main.blood')):shutil.copyfile(D/a,m/b)
 for n in ('scheduler.blood','main.blood'):
  s=(m/n).read_text()
  for x in ('observe_archive_mem(','open_archive_mem(','initialize(','write_durable(','broadcast_transactions','validate_and_insert','sign_transaction'):assert x not in s,(n,x)
 text=''.join(f'{sha(f)}  {f.relative_to(root)}\n'for f in sorted(root.rglob('*'))if f.is_file());f=D/'STAGED-SHA256.txt'
 if write:f.write_text(text)
 else:assert f.read_text()==text
 print(len(text.splitlines()),'exact prior original tx codec/transport plus bounded scheduler sources')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();stage(o.stage,o.write_pins)
