#!/usr/bin/env python3
"""Exact 116-file prior archive IBD durable stage, then typed retained gate.
No actual remote input/fixture bytes are embedded; shared namespace dedup is
only previous verified identical source or manifest dependency adaptation."""
from pathlib import Path
import importlib.util,hashlib,shutil,sys,json,argparse
H=Path(__file__).resolve().parent;P=H.parent
sys.dont_write_bytecode=True
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def exact(p,d):assert sha(p)==d,(p,sha(p));return p
def load(name,p):
 spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def ledger(root):
 return ''.join(f'{sha(x)}  {x.relative_to(root)}\n' for x in sorted(root.rglob('*.blood')) if '.blood' not in x.relative_to(root).parts)
def workspace(root):
 ms=sorted(x.name for x in root.iterdir()if x.is_dir() and (x/'package.blood').exists())
 (root/'workspace.blood').write_text('Workspace {members: '+json.dumps(ms)+',toolchain:"0.0.22"}\n')
def copy(root,src,dst,files):
 dest=root/dst;dest.mkdir(exist_ok=True)
 for n in files:
  a=P/src/n;b=dest/n
  if b.exists():assert a.read_bytes()==b.read_bytes(),(a,b)
  else:shutil.copyfile(a,b)
def base(root):
 old=P/'archive-ibd-durable-state';exact(old/'SOURCE-SHA256.txt','ccea11c1ffb88bc3453c8bce30faaf5e5761af9820a664f0849260ebf02a3998')
 for line in (old/'SOURCE-SHA256.txt').read_text().splitlines():
  d,n=line.split('  ');exact(old/n,d)
 m=load('previous_durable_stage',old/'stage.py');m.overlay(root)
 # Original verified trusted wire and independent retained math.
 copy(root,'pruning-trusted-data-transport','trusted',['package.blood','wire.blood','session.blood'])
 s=root/'scaled';s.mkdir()
 for pkg,n,d in [
  ('scalable-pruning-proof-context','context.blood','6cf53a389bfcdc191abd29260bd95497347b11d78da8689fa4b4a6063764158e'),
  ('scalable-pruning-proof-context','apply.blood','73bcbf772d6981992e781701ee3002b29a70363d44100b987dc523f736919913'),
  ('scalable-pruning-proof-context','coloring.blood','935754914b47713b25c3bcc37b37d3bb7cab563e50a2e59db4b161d8bc2304b8'),
  ('archive-pruning-proof-descriptor-builder','builder.blood','5ab1e7f84cf5f34153407b4e03c91e604e8dfd46eaad1ddec73fdc4851b5a218'),
  ('trusted-pruning-window-cover','cover.blood','71eca7d1d4ac8bb03862e23cf10476a9951d5a0a3bc1a984f196c8c7e4ef84cd'),
  ('archive-retained-header-context','retained.blood','9a3d42cfceac1b4371fc5546a4c554c7a77f852ecfc7ed327dd99bc8444e5936'),
  ('archive-observed-trusted-retained-context','observed.blood','176ecd2a35cca42f72def846a137e287757dbf2a3e304283336bfce71ce343c8')]:
  shutil.copyfile(exact(P/pkg/n,d),s/n)
 # Existing windows namespace already present byte-identically in actual
 # body replay; depend on that verified package instead of duplicate copy.
 assert (root/'windows/windows.blood').read_bytes()==(P/'archive-context-windows/windows.blood').read_bytes()
 (s/'package.blood').write_text('Package{name:"kaspa_scalable_pruning_proof_context",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_public_pow_validation"},Dep{name:"kaspa_block_work"},Dep{name:"kaspa_peer_header_transport"},Dep{name:"kaspa_pruning_trusted_data_transport"},Dep{name:"kaspa_peer_message_stream"},Dep{name:"kaspa_archive_context_windows"}]}\n')
 link=root/'retained-ibd-link';link.mkdir()
 shutil.copyfile(exact(P/'archive-retained-header-context/ibd_bridge.blood.source','881e9ee39ead41fd8adb3b6be72ceaa121b0efaf64f78a55d71de76ce4bb77be'),link/'bridge.blood')
 (link/'package.blood').write_text('Package{name:"kaspa_archive_retained_ibd_link",src:".",caps:[],deps:[Dep{name:"kaspa_scalable_pruning_proof_context"},Dep{name:"kaspa_archive_ibd_proof_backed_replay"}]}\n')
 workspace(root)
 print('Exact archive body/UTXO journal + actual observed retained context gate; no raw response fixtures embedded.',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);a=p.parse_args();a.stage.mkdir(parents=True,exist_ok=True);base(a.stage)
