#!/usr/bin/env python3
"""Add the two frozen source layers and a joint diagnostic to an existing disposable native stage."""
import hashlib,importlib.util,json,shutil,sys,re
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def replace(p,a,b):
 s=p.read_text();assert s.count(a)==1,(p,a);p.write_text(s.replace(a,b))
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
PINS={
 'next-tn10-commit-integration/gate.blood':'a08d18ec67be2ec99a15bc8e9efb9df7f4d0ba5ab10512858c42c765b6e18d01',
 'next-tn10-commit-integration/command.blood':'a2f5dd31ec3132ca35105de4c6996f4faab47a289a0f0e1312a54c67d33dd2db',
 'next-tn10-commit-integration/package.blood':'320cf3bbbaccbc0a5db05b9f41f5553d5d9f8650ee405b20e1d7f65006135d37',
 'next-tn10-commit-integration/tests.blood':'4dc69898a9bcdddc82074b2cc70ffd419ae391c52c885ec9f04601babf538069',
 'next-tn10-commit-integration/stage.py':'cacd03c82216b0209fceaef6ce4f84ffea3f6d2e82b521a29a03b3f0189fa003',
 'next-tn10-tx-context-integration/roster.blood':'0f6652c1db00c507df1237f6532cf2c3eecf738437194fec4f2cf4732a320784',
 'next-tn10-tx-context-integration/sealed.blood':'6d9c4cdfcf022db0aafd39d55d31f0bf12a9f8acb2811e20746759575113cb8e',
 'next-tn10-tx-context-integration/package.blood':'9a929daf051f90218953805116327e49fe5544eff9ac80e761c34b4f8bcc5d38',
 'next-tn10-tx-context-integration/stage.py':'7c5265d37c1fff0e5583b99eae26f5f62f083deb01a136f5ae1aadd132a250be'}
def install(ws):
 for name,pin in PINS.items():assert sha(P/name)==pin,name
 commit=P/'next-tn10-commit-integration'
 for ln in (commit/'SOURCE-SHA256.txt').read_text().splitlines():
  pin,name=ln.split('  ');assert sha(P/name)==pin,name
 ac=ws/'native-acquire'
 # Reuse the original frozen transaction roster staging hook.
 tx=load('tx_context_overlay',P/'next-tn10-tx-context-integration/stage.py')
 tx.extend(ws)
 # Install only source/dependency layer of the original commit stage. Avoid
 # constructing its detached fixture plan in the native runtime path.
 mods={'accepted-state':'accepted-tx-state','revision-replay':'storage-revision-replay',
       'journal-state':'journal-state-replay','committed-replay':'committed-utxo-replay','blockstate':'block-state-commitment'}
 for alias,name in mods.items():
  dst=ws/alias;dst.mkdir()
  for f in sorted((P/name).glob('*.blood')):
   if f.name in ('tests.blood','fixtures.blood','host_tests.blood') or f.name.endswith('_tests.blood'):continue
   shutil.copyfile(f,dst/f.name)
  if alias=='accepted-state':
   p=dst/'package.blood';p.write_text(p.read_text().replace('blood_kaspa_tx_hash_lab','kaspa_txcodec'))
 gate=ws/'commit-gate';gate.mkdir()
 for name in ('package.blood','gate.blood'):shutil.copyfile(commit/name,gate/name)
 shutil.copyfile(commit/'command.blood',ac/'commit_prepare.blood')
 shutil.copyfile(H/'combined.blood',ac/'tx_commit_review.blood')
 # Workspace syntax remains compatible with the earlier tx staging hook.
 manifest=ws/'workspace.blood';s=manifest.read_text()
 m=re.search(r'members:\s*(\[.*?\])\s*,\s*toolchain:',s)
 members=json.loads(m[1]);members+=list(mods)+['commit-gate']
 manifest.write_text('Workspace { members: '+json.dumps(sorted(set(members)))+', toolchain: "0.0.22" }\n')
 replace(ac/'package.blood','deps:[','deps:[Dep{name:"kaspa_tn10_commit_integration",caps:[.Fs]},')
 replace(ac/'bridge.blood',' if cmd==.Some("tx-context")',' if cmd==.Some("tx-commit-review"){return tx_commit_command()}\n if cmd==.Some("commit-prepare"){return commit_prepare_command()}\n if cmd==.Some("tx-context")')
if __name__=='__main__':sys.dont_write_bytecode=True;install(Path(sys.argv[1]).resolve())
