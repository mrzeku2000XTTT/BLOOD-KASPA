#!/usr/bin/env python3
"""Fresh native cold-read local RPC over authenticated copies of actual
previous high/inverse generations. No remote replay, peer or writer."""
from pathlib import Path
import argparse,json,hashlib,os,re,runpy,shutil,struct,subprocess,sys
D=Path(__file__).resolve().parent;P=D.parent;sys.dont_write_bytecode=True
sys.path.insert(0,str(P/'archive-sparse-mixed-admission'));m=runpy.run_path(str(P/'archive-sparse-mixed-admission/physical_oracle.py'),run_name='physical_high')
c=runpy.run_path(str(P/'archive-scope7-cold-inverse/cold_oracle.py'),run_name='physical_inverse')
h=runpy.run_path(str(P/'archive-live-state-rpc-loopback/verify_live.py'),run_name='prior_isolation');iso=h['iso'];wait_line=h['wait_line'];stop=h['stop']
qr=runpy.run_path(str(D/'rpc_oracle.py'),run_name='independent_cold_rpc');sha=lambda x:hashlib.sha256(x).hexdigest()
def pref(p):
 return {f.name[len(p.name)+1:]:f.read_bytes()for f in sorted(p.parent.glob(p.name+'-*'))if f.is_file()}
def listeners(ports):
 want={f'0100007F:{p:04X}'for p in ports};got={x.split()[1]for x in Path('/proc/net/tcp').read_text().splitlines()[1:]if len(x.split())>3 and x.split()[3]=='0A'}
 assert got==want and not any(len(x.split())>3 and x.split()[3]=='0A'for x in Path('/proc/net/tcp6').read_text().splitlines()[1:]),(got,want)
def copy_p(prefix,d):
 for n,b in d.items():
  f=prefix.parent/(prefix.name+'-'+n);f.write_bytes(b);f.chmod(0o444)
def main():
 a=argparse.ArgumentParser()
 for n in ('reader','prior-run','prior-receipt','supplement','run-root','receipt','capture'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--outer-namespace',required=True);o=a.parse_args();assert os.getpid()==1
 im,check=iso.activate(o.outer_namespace);listeners([])
 # This previously measured result describes both high and inverse. Verify
 # exact actual disk bytes from independent original row/map codecs again,
 # never create substitute cold record bytes or derive them from raw source.
 old=json.loads(o.prior_receipt.read_text());z=old['cold_inverse'];b=old['mixed_archive_joint']['binding'];assert z['same_scope7_identity']==b['mixed_identity']and z['no_redial']and z['original_high_untouched']and z['source_receipts_untouched']and z['events']==158
 oldpin=z['old_sparse'];freshpin=z['fresh_receipt'];rp=b['route_pin'];p=o.prior_run/'peer-full';src=o.prior_run/'isolated-cold-copy';high=p/'joint';low=src/'joint'
 ohi,ho=m['build'](oldpin,rp);aall,ao,vi=c['physical_all'](oldpin,rp)
 assert aall['generations'][:2]==ohi['generations']and aall['binding']==b and ohi['binding']==b
 old_bytes=pref(p/'record');fresh_bytes=pref(p/'coldproof');oh=pref(high);ol=pref(low)
 assert len(old_bytes)==len(fresh_bytes)==2 and sha(old_bytes['sparse-object-'+oldpin])==oldpin and sha(fresh_bytes['cold-object-'+freshpin])==freshpin
 assert fresh_bytes['cold-active']==c['pointer'](freshpin);assert m['verify_physical'](high,ohi,ho)['file_count']==108 and vi(low,aall,ao)['file_count']==156
 local=(p/'local-prefix.bin').read_bytes();comp=o.supplement.read_bytes();fx=json.loads((P/'archive-dynamic-admission/FIXTURES.json').read_text());assert sha(comp)==fx['supplement_sha256'] and sha(local)==json.loads((P/'archive-sparse-peer-restart/ORACLE.json').read_text())['source_sha']
 base=o.run_root/'authorized-copy';base.mkdir();(base/'local.bin').write_bytes(local);(base/'row319.bin').write_bytes(comp)
 for f in ('local.bin','row319.bin'):(base/f).chmod(0o444)
 copy_p(base/'old',old_bytes);copy_p(base/'fresh',fresh_bytes);copy_p(base/'high',oh);copy_p(base/'inverse',ol)
 def unchanged():
  assert pref(base/'old')==old_bytes and pref(base/'fresh')==fresh_bytes and pref(base/'high')==oh and pref(base/'inverse')==ol and (base/'local.bin').read_bytes()==local and (base/'row319.bin').read_bytes()==comp
  assert pref(high)==oh and pref(low)==ol and pref(p/'record')==old_bytes and pref(p/'coldproof')==fresh_bytes
  check()
 def cmd(which,pin,action='rpc',fp=freshpin):
  return [str(o.reader),action,str(base/'local.bin'),str(base/'old'),oldpin,str(base/'fresh'),fp,str(base/'row319.bin'),str(base/which),pin,'--archive-skip-pow-read-only-copy']
 def ready_json(j):return {k:v for k,v in j.items()if k not in ('stateObjects','stateDiffCounts','mapPages','changedMapObjects','changedMapSlots','selectedPath','selectedIDs')}
 pids=[];records=[];raw=[];negative=[]
 for rev,which in ((1,'high'),(2,'inverse')):
  j=aall['generations'][rev];folder=o.run_root/('rpc-'+which);env=iso.isolated_env(folder);out=folder/'stdout';err=folder/'stderr'
  args=cmd(which,j['jointGeneration']);q=subprocess.Popen(args,cwd=folder,env=env,stdin=subprocess.DEVNULL,stdout=out.open('wb'),stderr=err.open('wb'),start_new_session=True)
  try:
   match=wait_line(q,out,r'COLD MIXED RPC READY 127\.0\.0\.1 (\d+) PID (\d+) REV (\d+) ROW (\d+) ROOT ([0-9a-f]{64}) JOINT ([0-9a-f]{64}) STATE ([0-9a-f]{64}) PATH (\S+) archiveScope=7 archivalOnly=true currentAdmission=false',check,180)
   port=int(match[1]);assert int(match[2])==q.pid and int(match[3])==rev and int(match[4])==j['row'] and match[5]==j['root']and match[6]==j['jointGeneration']and match[7]==j['stateGeneration'] and match[8].endswith(j['jointGeneration'])
   listeners([port]);before=out.read_text().splitlines();assert q.pid not in pids;pids.append(q.pid)
   assert f'COLD MIXED SOURCE old={oldpin} fresh={freshpin} events=158 receipt={b["source_receipt"]} identity={b["mixed_identity"]} originalIdentity={b["original_identity"]} recorded=11 newRecorded=97 allLive=false noRedial=true currentAdmission=false PID {q.pid}'in before
   assert [json.loads(x[len('COLD MIXED STATE '):])for x in before if x.startswith('COLD MIXED STATE ')]==[ready_json(j)]
   cases,stats,ds=qr['build'](aall,freshpin,rev);got=[]
   for n,(name,req,code,ans,path)in enumerate(cases,1):
    inp=folder/(name+'.req');headers=folder/(name+'.hdr');rsp=folder/(name+'.out');inp.write_bytes(b''.join(b'\0'+struct.pack('>I',len(x))+x for x in req))
    t=subprocess.Popen(['/usr/bin/curl','--silent','--show-error','--http2-prior-knowledge','--noproxy','*','--max-time','60','--request','POST','--header','content-type: application/grpc','--header','te: trailers','--data-binary','@'+str(inp),'--dump-header',str(headers),'--output',str(rsp),f'http://127.0.0.1:{port}'+path],cwd=folder,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:u,v=t.communicate(timeout=65);assert t.returncode==0 and not u and not v,(name,t.returncode,u,v)
    finally:stop(t)
    ht=headers.read_bytes();assert ht.startswith(b'HTTP/2 200')and re.search(rb'(?im)^grpc-status:\s*'+str(code).encode()+rb'\r?$',ht),(which,name,ht)
    w=rsp.read_bytes();i=0;reply=[]
    while i<len(w):
     assert w[i]==0 and i+5<=len(w);sz=int.from_bytes(w[i+1:i+5],'big');assert sz<=524288 and i+5+sz<=len(w);reply.append(w[i+5:i+5+sz]);i+=5+sz
    assert reply==ans,(which,name,len(reply),len(ans),[(sha(x),sha(y))for x,y in zip(reply,ans)if x!=y])
    txt=[qr['check_custom']('Response',x)if '/ReadStats_'in path else qr['roundtrip']('KaspadResponse',x)for x in reply]
    assert t.pid!=q.pid;unchanged();wait_line(q,out,rf'COLD MIXED RPC CONNECTION {n} CLOSED PID {q.pid}',check,60)
    r=dict(case=name,source_pid=q.pid,client_pid=t.pid,grpc_status=code,path=path,requests=len(req),responses=len(ans),exact_independent_protobuf=True,request_sha256=sha(inp.read_bytes()),response_sha256=sha(w),all_source_and_copy_files_unchanged=True)
    got.append(r);raw.append(dict(r,actual_requests=[x.hex()for x in req],actual_responses=[x.hex()for x in reply],decodes=txt));print('native cold scope7',which,name,code,len(reply),'exact',flush=True)
   assert q.wait(timeout=60)==0 and err.read_bytes()==b''and f'COLD MIXED RPC CLOSED PID {q.pid} archivalOnly=true currentAdmission=false'in out.read_text().splitlines()
   listeners([]);unchanged();records.append(dict(revision=rev,row=j['row'],source_pid=q.pid,stats=stats,selected_transition=ds,queries=got,physical_status=ready_json(j),joint_files=len(oh if rev==1 else ol),no_redial=True,current_admission=False))
  finally:stop(q)
 # No listener or mutation on stale pointer or old writer action or wrong
 # independently pinned fresh record. This executable has no writer API.
 for label,args,rc,reason in (
  ('stale-high-pointer',cmd('high',aall['generations'][2]['jointGeneration']),2,'COLD REFUSED stale joint pointer'),
  ('stale-inverse-pointer',cmd('inverse',aall['generations'][1]['jointGeneration']),2,'COLD REFUSED stale joint pointer'),
  ('wrong-fresh-pin',cmd('high',aall['generations'][1]['jointGeneration'],fp='ff'*32),2,'COLD REFUSED fresh receipt'),
  ('inverse-writer-action',cmd('high',aall['generations'][1]['jointGeneration'],action='inverse'),3,None)):
  home=o.run_root/label;env=iso.isolated_env(home);t=subprocess.run(args,cwd=home,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120);assert t.returncode==rc and t.stderr==b''and b'COLD MIXED RPC READY'not in t.stdout and (reason is None or reason.encode()in t.stdout),(label,t.returncode,t.stdout,t.stderr)
  listeners([]);unchanged();negative.append(dict(case=label,rc=rc,native_listener_opened=False,all_source_and_copy_files_unchanged=True))
 assert len(records)==2 and sum(len(x['queries'])for x in records)==12 and sum(r['responses']for x in records for r in x['queries'])==16
 d=dict(scope='Fresh process cold scope7 read-only official-format historical RPC on authenticated high/inverse copies; no acquired or current authority',isolation=im,prior_cold_receipt_sha256=sha(o.prior_receipt.read_bytes()),native_reader_sha256=sha(o.reader.read_bytes()),old_record=oldpin,fresh_record=freshpin,source_receipt=b['source_receipt'],mixed_identity=b['mixed_identity'],original_identity=b['original_identity'],statuses=records,preflight_negative_cases=negative,actual_connections=12,exact_responses=16,zero_reply_refusal_streams=6,read_only=True,redials=0,old_fresh_records_unchanged=True,original_high_inverse_untouched=True,copy_high_inverse_unchanged=True,public_network=False,current_admission=False,current_virtual_authority=False,active_current_state_write=False)
 o.capture.write_text(json.dumps(dict(d,actual_rpc=raw),indent=2)+'\n');d['publication_evidence']=dict(source_only=True,raw_capture_withheld=True,withheld_capture_sha256=sha(o.capture.read_bytes()),withheld_capture_size_bytes=o.capture.stat().st_size,opaque_capture_distributed=False)
 o.receipt.write_text(json.dumps(d,indent=2)+'\n');print('native cold high/inverse exact 12 RPC connections and 4 preflight refusals; 108/156 state files unchanged',flush=True)
if __name__=='__main__':main()
