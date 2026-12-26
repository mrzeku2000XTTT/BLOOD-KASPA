#!/usr/bin/env python3
"""External compilation cannot invoke private CLI production intake helpers;
old compact View/Plan and private publication boundary remain sealed."""
from pathlib import Path
import json,os,subprocess,shutil,sys
H=Path(__file__).resolve().parent;root=Path(sys.argv[1]);w=root/'workspace.blood';before=w.read_text();members=json.loads(before.split('members: ',1)[1].split(', toolchain:',1)[0]);d=root/'compact-cli-attack';d.mkdir()
try:
 w.write_text('Workspace { members: '+json.dumps(members+['compact-cli-attack'])+', toolchain: "0.0.22" }\n')
 (d/'package.blood').write_text('Package{name:"kaspa_compact_cli_privacy",src:".",caps:[.Fs,.Env,.Stdio],deps:[Dep{name:"kaspa_tn10_native_acquisition_node",caps:[.Fs,.Env,.Stdio]},Dep{name:"kaspa_tn10_compacted_evidence_store",caps:[.Fs]}]}\n')
 for helper,arguments,params in [
   ('compact_seed','x,pin,prefix,old,d','x:kaspa.tn10_native_acquisition.RuntimeSource,pin:Vec<u8>,prefix:str,old:str,d:Vec<u8>'),
   ('compact_apply','x,pin,prefix,a','x:kaspa.tn10_native_acquisition.RuntimeSource,pin:Vec<u8>,prefix:str,a:kaspa.tn10_native_acquisition.Action')]:
  (d/'probe.blood').write_text('namespace kaspa.compact_cli_privacy\n'+'pub fn attempt('+params+')->Result<kaspa.compact_evidence.View,kaspa.tn10_native_acquisition.CompactError> needs {std.sys.Fs}{kaspa.tn10_native_acquisition.'+helper+'('+arguments+')}\n')
  r=subprocess.run([os.environ.get('BLOOD','blood'),'check','compact-cli-attack'],cwd=root,capture_output=True,text=True,timeout=240);s=r.stdout+r.stderr
  assert r.returncode!=0 and 'unbound_name: kaspa.tn10_native_acquisition.'+helper in s,(helper,r.returncode,s)
  print('PASS external private production helper refusal',helper,s.strip(),flush=True)
finally:
 w.write_text(before);shutil.rmtree(d)
subprocess.run([sys.executable,str(H.parent/'tn10-compacted-evidence-store/privacy.py'),str(root)],check=True,timeout=720)
