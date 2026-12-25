"""Source exact stage; new diagnostic isolated from unified/public transport."""
import argparse, hashlib, importlib.util, json, shutil, sys
from pathlib import Path
D=Path(__file__).resolve().parent;P=D.parent/'next-tn10-proof-client-integration';C=D.parent/'next-tn10-trusted-inbound-framing'
sha=lambda b:hashlib.sha256(b).hexdigest()
def verify(d,pin=None):
 if pin:assert sha((d/'SHA256SUMS').read_bytes())==pin
 for line in (d/'SHA256SUMS').read_text().splitlines():
    digest,name=line.split('  ');assert sha((d/name).read_bytes())==digest,name
def stage(src,w):
 verify(P);verify(C,'4dacdd10a51a1d576d7de52102634c45ced15075c371d968a8fa73bb1d245d1f')
 spec=importlib.util.spec_from_file_location('proofstage',P/'stage.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 m.stage(src,w)
 # Existing stage includes previous known-genesis proof frames for one
 # negative case, verified byte-for-byte. Replace the prior test CLI/server.
 for name in ['client_budgeted.blood','fixture_server.blood','entry.blood']:(w/'app'/name).unlink()
 for name in ['trusted_reference.blood','fixture_client.blood','fixture_server.blood','fixture_vectors.blood','entry.blood']:shutil.copyfile(D/name,w/'app'/name)
 (w/'pruning-trusted-data-transport/session.blood').unlink()
 cap=w/'trusted-capture';cap.mkdir()
 for name in ['capture.blood','package.blood']:shutil.copyfile(C/name,cap/name)
 linked=w/'app/package.blood';txt=linked.read_text();x='Dep{name:"kaspa_pruning_trusted_data_transport"}]'
 assert txt.count(x)==1;linked.write_text(txt.replace(x,'Dep{name:"kaspa_pruning_trusted_data_transport"},Dep{name:"kaspa_tn10_trusted_inbound_framing"}]'))
 wr=w/'workspace.blood';txt=wr.read_text();assert txt.count(', toolchain:')==1;txt=txt.replace('], toolchain:',',"trusted-capture"], toolchain:');wr.write_text(txt)
 pins=''.join(f'{sha(f.read_bytes())}  {f.relative_to(w)}\n' for f in sorted(w.rglob('*')) if f.is_file())
 (D/'STAGED-SHA256.txt').write_text(pins)
 print(len(pins.splitlines()),'exact staged source files')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('work',type=Path);a=p.parse_args();sys.dont_write_bytecode=True;stage(a.source,a.work)
