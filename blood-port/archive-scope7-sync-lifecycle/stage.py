#!/usr/bin/env python3
"""Exact previous no-network provenance stage + tiny pure lifecycle source.
Test fixtures are generated only from inspectable prior actual reports."""
from pathlib import Path
import argparse,hashlib,json,shutil
D=Path(__file__).resolve().parent;P=D.parent;A=P/'archive-scope7-provenance-api';C=P/'archive-scope7-cold-inverse';R=P/'tn10-unified-state-readiness';F=P/'archive-dynamic-admission/FIXTURES.json'
sha=lambda b:hashlib.sha256(b).hexdigest()
def fsha(p):return sha(p.read_bytes())
def ledger(root):return ''.join(f'{fsha(f)}  {f.relative_to(root)}\n'for f in sorted(root.rglob('*'))if f.is_file())
PINS={A/'PACKAGE-SHA256.txt':'0a1d96a3eed71f681091daa69a5a5d499e6a4c16254026a8a517fd16c49f6e9d',A/'STAGED-SHA256.txt':'9d4e8df30ec00ef4a83a44199212eb0ce0defae55c470cc8d45349a7799ec350',A/'VERIFICATION.json':'2b2afb70e849e6d296db743daafb1db1d6aeb47ea8a20006d00bdfb87a08de4b',C/'VERIFICATION.json':'64ed3c0e904e9b8758f3e08bce8e25e10de56582c51e668c3dae7bd61c4f25d1',R/'READINESS-VERIFICATION.json':'eb60136683d936bd87b3588fa0137ba77cabb8743463a7d8274dcb7a00883735',F:'0d51443ba0eaa2a32331ad4dfaccafa26c15dbc2318a16d0c45d2e3a37f43507'}
def sources(write=False):
 for f,h in PINS.items():assert fsha(f)==h,(f,fsha(f))
 text=''.join(f'{h}  {f.relative_to(P.parent)}\n'for f,h in sorted(PINS.items()));d=D/'SOURCE-SHA256.txt'
 if write:d.write_text(text)
 else:assert d.read_text()==text
def fixtures():
 raw=(R/'READINESS-VERIFICATION.json').read_bytes();assert len(raw)==26704
 # Prior verification is a textual recorded diagnostic, not raw observed
 # peer traffic. Render only a transient in-stage unit fixture.
 assert raw.isascii()
 s='namespace kaspa.archive_dynamic\npriv fn recorded_lifecycle_fixture()->Vec<u8>{let out:Vec<u8>=[];'
 for i in range(0,len(raw),512):s+='out.push_bytes(b'+json.dumps(raw[i:i+512].decode())+');'
 s+='move out}\n'
 a=json.loads(F.read_text());p=json.loads((A/'VERIFICATION.json').read_text());z=json.loads((C/'VERIFICATION.json').read_text());b=z['mixed_archive_joint']['binding'];q=z['cold_inverse'];cr=next(x['report']['current']for x in json.loads(raw)['reports']if x['profile']==32)
 def fixture(r,prov):
  vals=dict(point=a['point']['id'],block=r['id'],root=r['root'],sequence=r['sequence'],checkpoint=r['checkpointPin'],path=r['pathPin'],active=r['jointGeneration'],state=r['digest'],joint_previous=r['jointPrevious'],old=q['old_sparse'],fresh=q['fresh_receipt'],identity=b['mixed_identity'],original_identity=b['original_identity'],source_receipt=b['source_receipt'],route=b['route_pin'],local=a['local_prefix_pin'],complement=a['supplement_sha256'],graph=a['graph_pin'],body=a['body_pin'],provenance=prov)
  fields={**vals,'scope':7,'revision':r['revision'],'row':r['row'],'utxos':r['count'],'height':r['highest'],'old_observations':61,'fresh_observations':158,'old_recorded_bodies':11,'newly_recorded_bodies':97,'full_original_context':True,'archival_only':True,'original_skip_pow':True,'all_live_receive':False,'no_redial':True,'public_network':False,'trusted_pruning_adopted':False,'current_admission':False,'active_current_write':False}
  def lang(x):return 'arc_hex(b"'+x+'")'if isinstance(x,str)else 'true'if x is True else 'false'if x is False else str(x)
  wire='Scope7Report{origin:.RecordedMixedArchive,'+','.join(f'{k}:{lang(v)}'for k,v in fields.items())+'}'
  pin=sha(b'KBDSLIF1'+b''.join(bytes.fromhex(x)for x in (prov,b['mixed_identity'],r['jointGeneration'],r['root'],PINS[R/'READINESS-VERIFICATION.json'],cr['reviewPin'],cr['sourcePin'],cr['generation'],cr['target'],cr['declaredPruningPoint']))+r['revision'].to_bytes(8,'little')+r['row'].to_bytes(8,'little'))
  return wire,pin
 high,hp=fixture(z['mixed_archive_joint']['high'],p['high_provenance']);inv,ip=fixture(q['active_low'],p['inverse_provenance'])
 s+='priv fn recorded_high_report()->Scope7Report{'+high+'}\npriv fn recorded_inverse_report()->Scope7Report{'+inv+'}\n'
 s+='priv fn lifecycle_high_pin()->Vec<u8>{arc_hex(b"'+hp+'")}\npriv fn lifecycle_inverse_pin()->Vec<u8>{arc_hex(b"'+ip+'")}\n'
 return s,dict(high=hp,inverse=ip,archive_high_provenance=p['high_provenance'],archive_inverse_provenance=p['inverse_provenance'],current_receipt=PINS[R/'READINESS-VERIFICATION.json'],current_review=cr['reviewPin'],current_generation=cr['generation'],current_source=cr['sourcePin'],current_target=cr['target'],reason=cr['fullWindowRefusal'],pruning_reason=cr['pruningHistoryRefusal'],persistence_reason=cr['persistenceRefusal'])
def stage(base,root,write=False):
 sources(write);assert ledger(base)==(A/'STAGED-SHA256.txt').read_text()
 shutil.copytree(base,root);r=root/'dynamic-receiver'
 # Library-only overlay: no new CLI entry, no duplicate native command.
 (r/'cold_entry.blood').unlink()
 f=r/'package.blood';m=f.read_text();needle='entry:"kaspa.archive_dynamic.main",';assert m.count(needle)==1;f.write_text(m.replace(needle,''))
 for n in ('lifecycle.blood','lifecycle_tests.blood'):shutil.copyfile(D/n,r/n)
 s,meta=fixtures();(r/'lifecycle_fixture.blood').write_text(s)
 t=ledger(root);f=D/'STAGED-SHA256.txt';m=D/'FIXTURES.json';j=json.dumps(meta,indent=2)+'\n'
 if write:f.write_text(t);m.write_text(j)
 else:assert f.read_text()==t and m.read_text()==j
 print(len(t.splitlines()),'exact staged files; pure recorded lifecycle adapter and transient test fixture')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--base',type=Path,required=True);a.add_argument('--stage',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();stage(o.base,o.stage,o.write_pins)
