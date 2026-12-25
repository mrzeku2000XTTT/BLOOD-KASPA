#!/usr/bin/env python3
"""External package compiler refusal: no private view manufacture/read or
private publication bypass. Test actual production package scope, no writes."""
import json,os,shutil,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent;w=Path(sys.argv[1]);p=w/'workspace.blood';old=p.read_text();members=json.loads(old.split('members: ',1)[1].split(', toolchain:',1)[0]);attack=w/'compact-attack';attack.mkdir();fixture='.Env' in (w/'compact/package.blood').read_text()
caps='[.Fs,.Env,.Stdio]'if fixture else '[.Fs]'
try:
 p.write_text('Workspace { members: '+json.dumps(members+['compact-attack'])+', toolchain: "0.0.22" }\n')
 (attack/'package.blood').write_text('Package{name:"kaspa_compact_privacy",src:".",caps:'+caps+',deps:[Dep{name:"kaspa_tn10_compacted_evidence_store",caps:'+caps+'},Dep{name:"kaspa_tn10_sync_progress_store",caps:[.Fs]}]}\n')
 for name,expect in [('privacy-probe.blood.external','privacy_violation'),('privacy-field.blood.external','sealed_field_read'),('privacy-helper.blood.external','unbound_name')]:
  shutil.copyfile(H/name,attack/'probe.blood');r=subprocess.run([os.environ.get('BLOOD','blood'),'check','compact-attack'],cwd=w,capture_output=True,text=True,timeout=240);s=r.stdout+r.stderr
  assert r.returncode!=0 and expect in s,(name,r.returncode,s)
  print('PASS external compiler refusal',name,s.strip(),flush=True)
finally:
 p.write_text(old);shutil.rmtree(attack)
