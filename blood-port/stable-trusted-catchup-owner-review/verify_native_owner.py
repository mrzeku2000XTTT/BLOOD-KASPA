#!/usr/bin/env python3
"""Reexecute two exact source-bound native binaries against retained phase3.
No creation/modification of any owner files. Private probe frame input is
derived from prior public actual field51 data, never a route0 wire observation."""
import argparse,json,hashlib,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
for n in ('exe','probe','owner-prefix','source','plan','actual','proto-dir','protobuf-site','private-work','out'):p.add_argument('--'+n,required=True,type=Path)
a=p.parse_args();sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
v=json.loads((H/'VERIFICATION.json').read_text());oracle=json.loads((H/'EXPECTED-READONLY-ORACLE.json').read_text())
assert sha(a.exe)==v['cli_binary_sha256'] and sha(a.probe)==v['probe_binary_sha256']
prefix=a.owner_prefix.resolve();src=a.source.resolve();plan=a.plan.resolve();exe=a.exe.resolve();probe=a.probe.resolve()
assert sha(a.actual)==oracle['actual_prior_capture_sha256']
assert sha(src)==v['archive_source_pin'] and sha(plan)==v['trust_plan_pin']
def snapshot():
 files={p.name:sha(p)for p in prefix.parent.glob(prefix.name+'-*') if p.is_file() and not p.is_symlink()}
 assert len(files)==8
 return {'owner':files,'source':sha(src),'plan':sha(plan)}
before=snapshot()
actual=(prefix.parent/(prefix.name+'-active')).read_bytes()
assert actual[:8]==b'KBPABP01' and len(actual)==72
g=actual[8:40].hex();assert g==v['active_generation']
sys.path[:0]=[str(a.proto_dir),str(a.protobuf_site)]
import messages_pb2 as ms,google.protobuf
assert google.protobuf.__version__=='5.29.5'
capture=json.loads(a.actual.read_bytes());rows={e['field51_sha256']:e for e in oracle['original_full_rows']}
by={}
for e in capture['events']:
 if e['wire_sha256'] not in rows:continue
 x=ms.KaspadMessage.FromString(bytes.fromhex(e['wire_hex']))
 z=ms.KaspadMessage();z.blockBody.transactions.extend(x.blockWithTrustedDataV4.block.transactions)
 raw=z.SerializeToString(deterministic=True);r=rows[e['wire_sha256']]
 assert hashlib.sha256(raw).hexdigest()==r['pinned_route_zero_body_sha256'];by[r['row']]=raw
o=[by[i]for i in oracle['ordered_catchup_rows']]
z=ms.KaspadMessage.FromString(o[0]);z.response_id=77;o.append(z.SerializeToString(deterministic=True))
assert not a.private_work.exists();a.private_work.mkdir(parents=True)
frames=a.private_work/'private-probe-frames.bin';frames.write_bytes(b'KBTREV01'+bytes([8])+b''.join(len(e).to_bytes(4,'little')+e for e in o))
assert sha(frames)==v['private_reconstructed_probe_frames_sha256']
sp,pp=sha(src),sha(plan)
def args(mode='trusted-restore-review',ppath=prefix,asp=sp,app=pp,gen=g,flag='--archive-skip-pow-only'):
 return [str(exe),mode,str(ppath),str(src),asp,str(plan),app,gen,flag]
r=subprocess.run(args(),capture_output=True,text=True,timeout=180)
if r.returncode!=0 or r.stderr:raise RuntimeError((r.returncode,r.stderr))
out=json.loads(r.stdout)
want={'scope':'archival trusted-restore request review only','generation':g,'count':7,'listPin':oracle['expected_list_pin'],'requestPin':oracle['expected_request_pin'],'durablePendingListAuthority':False,'actualTrustedTasks':False,'markerClearAllowed':False,'transportAllowed':False,'currentAllowed':False}
assert out==want
cases=[{'label':'actual prior phase3 owner exact read-only CLI','exit':0,'result':out}]
neg=[
 ('stale authentic phase2 expected generation',args(gen='952a5473b206f353e5d9788c0981719c63c311e83bf037805fa04259d14645e0'),2),
 ('zero generation',args(gen='00'*32),2),('wrong generation',args(gen='01'*32),2),
 ('malformed generation',args(gen='000'),3),('wrong source pin',args(asp='00'*32),2),
 ('wrong plan pin',args(app='00'*32),2),('missing prefix',args(ppath=a.private_work/'nonexistent-proof'),2),
 ('current flag refusal',args(flag='--current'),3),('extra arguments',args()+['x'],3)
]
for label,cmd,code in neg:
 r=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
 assert r.returncode==code and not r.stdout.strip(),(label,r.returncode)
 cases.append({'label':label,'exit':r.returncode,'no_stdout':True})
 print('PASS',label,flush=True)
q=subprocess.run(args(mode='status',gen='-'),capture_output=True,text=True,timeout=180)
assert q.returncode==0 and not q.stderr
status=json.loads(q.stdout);assert status['digest']==g and status['phase']==3
assert hashlib.sha256(json.dumps(status,sort_keys=True,separators=(',',':')).encode()).hexdigest()==v['prior_original_status_canonical_json_sha256']
cases.append({'label':'original status prior exact expected generation','exit':0,'digest':g})
r=subprocess.run([str(probe),str(prefix),str(src),sp,str(plan),pp,g,str(frames.resolve()),'--archive-skip-pow-only'],capture_output=True,text=True,timeout=600)
assert r.returncode==0 and not r.stderr,(r.returncode,r.stderr)
j=json.loads(r.stdout)
assert j==v['native_probe_result']
cases.append({'label':'actual read-only owner wrapper exact native probe','exit':0,'result':j})
assert before==snapshot()
out={'source':'existing original archival evidence only','cli_sha256':sha(exe),'probe_sha256':sha(probe),'private_reconstructed_frames_sha256':sha(frames),'cases':cases,'owner_and_input_pin_snapshot':before,'owner_files':8,'inputs':2,'exact_unchanged':True,'no_mutation':True,'public_network':False}
assert not a.out.exists();a.out.write_text(json.dumps(out,indent=2)+'\n')
print('PASS 12 native subprocesses; all 8 actual owner files and 2 source inputs unchanged',flush=True)
