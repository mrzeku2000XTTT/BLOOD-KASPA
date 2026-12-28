"""Read-only evidence verification for BK004 review deadline and QA corrections. No test execution."""
from pathlib import Path
import argparse, hashlib, json, re, struct, collections
PKG=None
COPY=None
CONTRACT=None
PR143=None
PRIOR_BUILD=None
PRIOR_QA=None
def need(value,why):
 if not value: raise ValueError(why)
def sha(data):return hashlib.sha256(data).hexdigest()
def fd(path):return sha(path.read_bytes())
def canonical(value):return sha(json.dumps(value,sort_keys=True,separators=(',',':')).encode())
def js(path):return json.loads(path.read_bytes())
def parse(line,prefix):return dict(s.split('=',1) for s in line[len(prefix):].split(' PID ',1)[0].split())
def unique(lines,prefix):
 xs=[line for line in lines if line.startswith(prefix)]
 need(len(xs)==1,'expected one '+prefix)
 return xs[0]
def raw_events(lines):
 out=[]
 for l in lines:
  if l.startswith('EVENT '):
   _,d,x=l.split(' ',2)
   need(d in ('send','recv'),'bad observed event direction')
   out.append((d,bytes.fromhex(x)))
 return out
def triples(raw):return [(d,sha(x),len(x)) for d,x in raw]
FIELDS=('direction','field','request_id','response_id','wire_sha256','wire_bytes')
def proj(rows):return [{k:r[k] for k in FIELDS} for r in rows]
def expected():
 c=js(CONTRACT);need(c['status']=='PINNED_EXPECTATIONS_ONLY_NO_NEW_RUNTIME','expected-only contract')
 p=PKG/'EXPECTED-REFERENCE.json';need(fd(p)==c['source_ref_sha256'],'published expected reference drift')
 f=PKG/'FIXTURE-RECOVERY.json';need(fd(f)==c['fixture_ref_sha256'],'published fixture digest drift')
 r=js(p);ex=r['positive_expected']; prior=r['prior_provider_expected'];ev=proj(ex['events'])
 need(len(ev)==146 and canonical(ev)==c['archive_reference']['event_projection_canonical_sha256'],'expected event projection')
 t=[(e['direction'],e['wire_sha256'],e['wire_bytes']) for e in ev]
 state={**{'proof-'+k:v for k,v in prior['proof_files'].items()},**{'state-'+k:v for k,v in prior['state_files'].items()}}
 need(canonical(state)==c['archive_reference']['physical_file_map_sha256'] and len(state)==43,'expected 43 file map')
 return ex,prior,ev,t,state
def fixture_check(build):
 manifest=js(PKG/'FIXTURE-RECOVERY.json')['fixtureInputs'];ret={}
 for n,v in manifest.items():
  path=build/('plans' if n=='local-prefix.bin' else 'inputs')/n
  need(path.is_file() and path.stat().st_size==v['bytes'] and fd(path)==v['sha256'],'actual input pin '+n)
  ret[n]=fd(path)
 return ret
def state_check(run,state):
 p=run/'durable';files={f.name:fd(f) for f in p.iterdir() if f.is_file()}
 need(len(list(p.iterdir()))==43 and files==state,'actual 43 physical retained files')
 return canonical(files)
def upstream_check(run,prior):
 prod=(run/'producer/stdout').read_text().splitlines()
 log=(run/'consumer/stdout').read_text().splitlines()
 need((run/'producer/stderr').read_bytes()==b'' and (run/'consumer/stderr').read_bytes()==b'','unexpected provider or producer stderr')
 actual=raw_events(log)
 packed=b'KBAWHSM1'+struct.pack('<I',len(actual))+b''.join(bytes([d=='recv'])+struct.pack('<I',len(r))+r for d,r in actual)
 need(len(actual)==459 and sha(packed)==prior['upstream_peer_pack_sha256'],'actual producer/consumer original pack mismatch')
 want=[b for d,b in actual if d=='send']
 got=[bytes.fromhex(x.split(' ',3)[3]) for x in prod if x.startswith('ACTUAL REQUEST ')]
 need(want==got,'independent consumer/producer request observations')
 return {'actual_upstream_events':len(actual),'upstream_pack_sha256':sha(packed)}
def healthy_check(dir,ex,event_triples,held):
 stdout=(dir/'stdout').read_text().splitlines()
 need((dir/'stderr').read_bytes()==b'','healthy requester stderr')
 need(triples(raw_events(stdout))==event_triples,'actual healthy requester ordered 146 event bytes')
 r=unique(stdout,'DYNAMIC HANDSHAKE protocol=')
 need('localArchiveOnly=true' in r,'local archive handshake')
 role=parse(r,'DYNAMIC HANDSHAKE ')
 reader=int(role['reader']);version=int(role['protocol'])
 need(reader in [17,18] and version in [10,11],'unexpected reader version identity')
 need(bool(re.fullmatch(r'DYNAMIC HANDSHAKE '+str(version)+r' matched_pong=true PID \d+',unique(stdout,'DYNAMIC HANDSHAKE '+str(version)+' '))),'actual matched Pong')
 prefix=parse(unique(stdout,'LOCAL PREFIX '),'LOCAL PREFIX ')
 need(prefix['source']==ex['local_prefix_source_sha256'] and prefix['archivalOnly']=='true' and prefix['currentAdmission']=='false' and int(prefix['count'])==ex['local_prefix_rows'],'exact local source marker')
 need(fd(dir/'local-prefix.bin')==ex['local_prefix_source_sha256'],'local input source digest')
 loc=parse(unique(stdout,'DYNAMIC LOCATOR '),'DYNAMIC LOCATOR ')
 need(loc=={'source':ex['locator']['source_pin'],'restarts':'0','zooms':'4','currentAuthority':'false','transmitHeadersAllowed':'false'},'healthy exact locator marker')
 acquired=parse(unique(stdout,'DYNAMIC ACQUIRED '),'DYNAMIC ACQUIRED ')
 need(acquired=={**{k:str(v) for k,v in ex['acquisition'].items()},'currentAdmission':'false','archiveStateApplied':'false'},'healthy exact candidate/acquisition')
 if held:
  waiting=unique(stdout,'BK004 HEALTHY BARRIER ');release=unique(stdout,'BK004 HEALTHY RELEASED ')
  need(parse(waiting,'BK004 HEALTHY BARRIER ')=={'reader':str(reader),'waiting':'true'} and parse(release,'BK004 HEALTHY RELEASED ')=={'reader':str(reader)},'held barrier marker')
  first_event=next(i for i,l in enumerate(stdout) if l.startswith('EVENT '))
  need(stdout.index(r)<stdout.index(waiting)<stdout.index(release)<first_event,'real barrier before archive request')
  need((dir/'BK004-RELEASE').read_bytes()==b'A','exact local one-byte release marker')
 else:
  need(not any(l.startswith('BK004 HEALTHY') for l in stdout),'fresh reconnect must not use barrier')
 return {'reader':reader,'version':version,'held':held,'frames':146,'requests':26,'responses':120,'stdout_sha256':fd(dir/'stdout'),'local_prefix_sha256':fd(dir/'local-prefix.bin')}
def provider_markers(run,old=False):
 lines=(run/'consumer/stdout').read_text().splitlines()
 accept={};ready={};closed={};refused={};faults={};deadlines={};traffic=collections.defaultdict(list);active=set();peak=0
 def put(d,k,v):
  need(k not in d,'duplicate observed provider marker')
  d[k]=v
 pid=None
 for i,line in enumerate(lines):
  if (m:=re.fullmatch(r'ARCHIVE PEER READER READY 127\.0\.0\.1 \d+ PID (\d+) rows=\d+ root=[0-9a-f]+ proof=[0-9a-f]+ state=[0-9a-f]+ depth=[0-9a-f]+ archivalOnly=true currentAdmission=false',line)):
   need(pid is None,'multiple source-qualified providers');pid=int(m[1]);continue
  if (m:=re.fullmatch(r'ARCHIVE PEER TRANSPORT ACCEPT (\d+) active=(1|2)',line)):
   k,n=map(int,m.groups());put(accept,k,i);active.add(k)
   need(len(active)==n,'observed active count not equal actual marker');peak=max(peak,n)
  elif (m:=re.fullmatch(r'ARCHIVE PEER SESSION READY (\d+) reader=(17|18) protocol=(10|11)',line)):
   k,r,p=map(int,m.groups());need(k in active,'ready on closed slot');put(ready,k,{'at':i,'reader':r,'version':p})
  elif (m:=re.fullmatch(r'ARCHIVE PEER READER REFUSED (\d+) archivalFrames=0',line)):
   k=int(m[1]);need(k in active,'refusal on closed slot');active.remove(k);put(refused,k,i)
  elif (m:=re.fullmatch(r'ARCHIVE PEER SLOT DEADLINE (\d+) ageNs=(\d+)',line)):
   k,age=map(int,m.groups());need(k in active and age>=90000000000,'actual slot expiry age');put(deadlines,k,{'at':i,'age_ns':age})
  elif (m:=re.fullmatch(r'ARCHIVE PEER READER INTERRUPTED (\d+) reason=([a-z-]+) pong=(true|false) idle=(true|false) requests=(\d+) queuedResponses=(\d+)(?: elapsedNs=(\d+))?',line)):
   k,reason,pong,idle,requests,responses,elapsed=m.groups();k=int(k);need(k in active,'interruption on closed slot');active.remove(k)
   put(faults,k,{'at':i,'reason':reason,'pong':pong=='true','idle':idle=='true','requests':int(requests),'queued_responses':int(responses),'elapsed_ns':int(elapsed) if elapsed else None})
  elif (m:=re.fullmatch(r'ARCHIVE PEER READER CONNECTION (\d+) CLOSED PID (\d+) pong=true rejected=false idle=true requests=(\d+) responses=(\d+) reader=(17|18)',line)):
   k,p,nq,ns,r=map(int,m.groups());need(p==pid and k in active,'foreign or inactive terminal');active.remove(k);put(closed,k,{'at':i,'requests':nq,'responses':ns,'reader':r})
  elif (m:=re.fullmatch(r'READ (REQUEST|RESPONSE) (\d+) (\d+) ([0-9a-f]+)',line)):
   side,k,index,x=m.groups();k,index=int(k),int(index);seq=traffic[k,side]
   need(index==len(seq) and k in active,'provider archive index/order mismatch')
   seq.append(('send' if side=='REQUEST' else 'recv',sha(bytes.fromhex(x)),len(bytes.fromhex(x))))
 need(pid is not None and f'ARCHIVE PEER READER CLOSED PID {pid} archivalOnly=true currentAdmission=false' in lines,'provider terminal scope')
 need(set(accept)==set(range(13)) and len(accept)==13 and not active and peak==2,'13 actual finite accepted slots with max2 and no slot leaked')
 need(len(closed)==6 and len(refused)==(7 if old else 4) and len(faults)==(0 if old else 3) and set(closed)|set(refused)|set(faults)==set(accept),'wrong positive/fault/refusal summary')
 need(set(ready)==set(closed)|set(faults),'all and only authorized slots reached Pong')
 if old:need(not deadlines,'prior regression should not time out')
 else:need(len(deadlines)==1 and next(iter(deadlines)) in faults and faults[next(iter(deadlines))]['reason']=='timeout' and deadlines[next(iter(deadlines))]['at']<faults[next(iter(deadlines))]['at'],'server observed dedicated timeout deadline before fault terminal')
 need(all(not traffic.get((k,s)) for k in set(refused)|set(faults) for s in ('REQUEST','RESPONSE')),'failed slot appeared in full archive traffic')
 return {'pid':pid,'accept':accept,'ready':ready,'closed':closed,'refused':refused,'faults':faults,'deadlines':deadlines,'traffic':traffic,'peak':peak,'lines':lines}
def fault_check(dir,mode):
 stdout=(dir/'stdout').read_text().splitlines()
 need((dir/'stderr').read_bytes()==b'','fault driver stderr')
 a=parse(unique(stdout,'BK004 FAULT READY '),'BK004 FAULT READY ')
 need(a['mode']==mode and a['pong']=='true' and int(a['reader']) in (17,18) and int(a['protocol']) in (10,11),'fault authorized Pong')
 b=parse(unique(stdout,'BK004 FAULT CLOSED '),'BK004 FAULT CLOSED ')
 need(b=={'mode':mode,'localOnly':'true'},'fault actual local exit')
 if mode=='post-pong-refused':
  action=parse(unique(stdout,'BK004 FAULT ACTION '),'BK004 FAULT ACTION ')
  obs=parse(unique(stdout,'BK004 FAULT OBSERVED '),'BK004 FAULT OBSERVED ')
  need(action=={'mode':mode,'sent':'1','invalidEnvelope':'true'} and obs=={'mode':mode,'grpcInvalidArgument':'true','archiveResponses':'0'},'actual malformed post-Pong payload + peer status')
  need((dir/'BK004-RELEASE').read_bytes()==b'A','fault release marker')
 elif mode=='dropped':
  action=parse(unique(stdout,'BK004 FAULT ACTION '),'BK004 FAULT ACTION ')
  need(action=={'mode':mode,'sent':'1','exactLocatorReply':'1','noHalfClose':'true'},'actual negotiated connection drop without half-close')
  need((dir/'BK004-RELEASE').read_bytes()==b'A','fault release marker')
  obs={}
 elif mode=='slot-timeout':
  obs=parse(unique(stdout,'BK004 FAULT OBSERVED '),'BK004 FAULT OBSERVED ')
  need(obs['mode']==mode and obs['peerTransportError']=='true' and obs['archiveResponses']=='0' and 80000000000<=int(obs['elapsedNs'])<130000000000,'actual peer timeout, not local client DeadlineExceeded')
  action={}
 else:raise ValueError('unknown configured fault')
 need(not raw_events(stdout),'fault driver unexpected archive event')
 return {'reader':int(a['reader']),'version':int(a['protocol']),'mode':mode,'stdout_sha256':fd(dir/'stdout'),'action':action,'observation':obs}
def build_check(build):
 doc=js(build/'NATIVE-BUILD-VERIFICATION.json')
 need(doc['source_unchanged_after_build'] is True and doc['compiler_bundle_sha256']=='f2189452575967f00d754e8a9c67dc6a915f9d8e8110b65514dcf52547e20b7b','fresh native exact compiler')
 logs=doc['fresh_build_receipt']
 for op in logs:
  need(op['rc']==0 and fd(build/'logs'/(op['name']+'.txt'))==op['log_sha256'],'fresh build log mismatch')
 prior_build=PRIOR_BUILD
 prior_qa=PRIOR_QA
 need(doc['prior_build_receipt_sha256']==fd(prior_build) and doc['separate_v2_qa_receipt_sha256']==fd(prior_qa),'prior unchanged source-test receipt and independently fresh QA receipt identity')
 old_ops={x['name']:x for x in js(prior_build)['fresh_build_receipt']}
 prior_qa_ops={x['name']:x for x in js(prior_qa)['operations']}
 for op in logs:
  n=op['name']
  if op['role'] in ('component','receiver') and not n.endswith('-build'):
   need('not rerun' in op['evidence'] and op['log_sha256']==old_ops[n]['log_sha256'],'unchanged tests distinguished from fresh tests')
  elif op['role']=='qa' and n in prior_qa_ops:
   need('separate stage' in op['evidence'] and op['log_sha256']==prior_qa_ops[n]['raw_log_sha256'],'QA checked/linted exact equal separate source stage')
  else: need('evidence' not in op,'actual fresh operation cannot claim reused evidence')
 need((build/'logs/provider-lint.txt').read_bytes()==b'ok: 0 lint findings\n','provider full lint')
 need((build/'logs/qa-lint.txt').read_bytes()==(build/'logs/requester-lint.txt').read_bytes(),'QA exactly inherited graph advice')
 d=js(build/'APPROVED-DELTA.json')
 need(fd(build/'APPROVED-DELTA.json')==doc['approved_delta_sha256'],'approved exact delta ledger')
 expected_changed={'peer':{'smt-live-client/peer_service.blood'},'receiver':set(),'qa':{'dynamic-receiver/fault_entry.blood','dynamic-receiver/negative_entry.blood'},'component':set()}
 old_paths={role:PR143/(role+'-candidate.json') for role in ('peer','receiver','qa','component')}
 need(set(doc['source_ledgers'])==set(old_paths) and set(d)<=set(old_paths),'source-stage roster')
 for role,v in doc['source_ledgers'].items():
  m=build/(role+'-candidate.json'); map=js(m)
  need(fd(m)==v['sha256'] and len(map)==v['files'],'stage candidate ledger')
  actual={f.relative_to(build/'source'/role).as_posix():fd(f) for f in (build/'source'/role).rglob('*') if f.is_file()}
  baseline=js(old_paths[role])
  delta=d.get(role,{})
  need(set(delta)==expected_changed[role],'exact three review-correction source paths')
  need(actual==map==dict(baseline,**delta),'actual post-build complete source ledger and corrected published baseline')
 for name,v in doc['binaries'].items():
  p=build/'bin'/name
  need(fd(p)==v['sha256'] and p.stat().st_size==v['bytes'],'actual fresh binary '+name)
 return {'build_receipt_sha256':fd(build/'NATIVE-BUILD-VERIFICATION.json'),'source_ledgers':doc['source_ledgers'],'binaries':doc['binaries'],'prior_unchanged_source_test_receipt_sha256':fd(prior_build),'separate_fresh_qa_check_lint_receipt_sha256':fd(prior_qa),'unchanged_component_requester_test_results_not_rerun':True,'new_provider_check_lint_vm_native_and_all_five_native_binaries_fresh':True}
def paired_check(markers,ex,event_triples,run,pairs):
 """Require observed marker and independent reader-output equality for actual mapped pairs.
 pairs: rows with fault_mode, fault_connection/dir, healthy_connection/dir, reconnect_connection/dir.
 """
 done=markers['closed'];ready=markers['ready'];accept=markers['accept'];faults=markers['faults'];deadlines=markers['deadlines'];traffic=markers['traffic']
 need(len(pairs)==3 and {p['fault_mode'] for p in pairs}=={'post-pong-refused','dropped','slot-timeout'},'exact required modes')
 checked=set(); result=[]
 for p in pairs:
  f,g,r=(p[k] for k in ('fault_connection','healthy_connection','reconnect_connection'))
  mode=p['fault_mode']; need(not checked.intersection({f,g,r}) and len({f,g,r})==3,'duplicate pair slot')
  checked.update({f,g,r})
  fv=fault_check(run/p['fault_dir'],mode)
  gv=healthy_check(run/p['healthy_dir'],ex,event_triples,True)
  rv=healthy_check(run/p['reconnect_dir'],ex,event_triples,False)
  ff=faults[f]
  need(f in ready and g in ready and r in ready and g in done and r in done,'actual pair terminals')
  expect={'post-pong-refused':('post-pong-refused',1,0),'dropped':('dropped',1,1),'slot-timeout':('timeout',0,0)}[mode]
  need((ff['reason'],ff['requests'],ff['queued_responses'])==expect and ff['pong'] and ff['idle'],'exact failed slot reason and counts')
  need(ready[f]['at']<ff['at'] and ready[g]['at']<ff['at']<done[g]['at']<accept[r]<ready[r]['at']<done[r]['at'],'simultaneous healthy/fault terminal then fresh reconnect')
  need(ready[f]['reader']!=ready[g]['reader'],'pair must use distinct configured readers')
  for k,val in [(f,fv),(g,gv),(r,rv)]:
   need((ready[k]['reader'],ready[k]['version'])==(val['reader'],val['version']),'native requester/fault marker identity')
  for k,val in [(g,gv),(r,rv)]:
   need(done[k]['reader']==val['reader'] and done[k]['requests']==26 and done[k]['responses']==120,'native successful terminal identity')
   need(traffic[k,'REQUEST']==[x for x in event_triples if x[0]=='send'] and traffic[k,'RESPONSE']==[x for x in event_triples if x[0]=='recv'],'actual provider exact ordered archives per good slot')
  if mode=='slot-timeout':
   dt=deadlines[f];need(ready[f]['at']<dt['at'] and ready[g]['at']<dt['at']<ff['at'] and dt['age_ns']>=90000000000,'observed server monotonic slot timeout while other reader active')
   expiry=dt['age_ns']
  else:
   need(f not in deadlines,'non-timeout slot deadline unexpected');expiry=None
  result.append({'mode':mode,'failed_slot':f,'healthy_slot':g,'reconnect_slot':r,'actual_server_terminal':{k:v for k,v in ff.items() if k!='at'},'fault_driver':fv,'healthy_read':gv,'fresh_reconnect':rv,'actual_overlapping_ready_and_fault_then_good_close':True,'actual_provider_deadline_age_ns':expiry,'failed_partial_archive_frames':2 if mode=='dropped' else 0,'failed_malformed_attempts':1 if mode=='post-pong-refused' else 0})
 need(checked==set(ready),'every authorized session bound to pair and reconnect')
 return result
def old_regression(build,run,actual_file,raw_file):
 """Previously published seven pre-Pong negatives + six positives rerun unchanged under BK004."""
 ex,prior,events,event_triples,state=expected(); markers=provider_markers(run,True)
 up=upstream_check(run,prior); phys=state_check(run,state)
 actual=js(actual_file); cap=js(raw_file)
 need(actual['historical_only'] and not actual['current_admission'] and not actual['public_network'] and not actual['current_state_write'] and not cap['current_admission'],'old regression authority')
 need(fd(raw_file)==actual['actual_on_demand_capture_sha256'],'old actual capture hash')
 need(actual['native_receiver_state_reader_pid']==markers['pid'] and actual['actual_upstream_events']==459 and actual['actual_upstream_producer_requests_match'] and actual['original_actual_peer_pack_sha256']==prior['upstream_peer_pack_sha256'],'old provider receipt')
 need(actual['proof_hashes']==prior['proof_files'] and actual['state_hashes']==prior['state_files'] and actual['proof_files_unchanged']==8 and actual['state_files_unchanged']==35,'old aggregate state map')
 iso=actual['isolation'];need(iso['outer_namespace']!=iso['inner_namespace'] and iso['interfaces']==iso['ipv6_interfaces']==['lo'] and iso['bind_verified'] and iso['reverified_after_children'],'old run isolation')
 oldrows={r['case']:r for r in js(PKG/'ACTUAL-DIGEST-ONLY.json')['cases']};rows={r['case']:r for r in actual['cases']};raw={r['case']:r for r in cap['cases']}
 need(set(rows)==set(raw)==set(oldrows) and len(rows)==len(raw)==13,'old roster')
 need({x['provider_index'] for x in rows.values()}==set(markers['accept']) and len({x['local_pid'] for x in rows.values()})==13,'old distinct actual native requesters')
 for role,key in [('producer','producer_binary_sha256'),('server','reader_binary_sha256'),('requester','requester_binary_sha256'),('negative','negative_binary_sha256')]:
  need(fd(build/'bin'/role)==actual[key],'exact freshly built old-regression binary '+role)
 result=[]
 for label,row in rows.items():
  baseline=oldrows[label];rawrow=raw[label]
  need({k:v for k,v in rawrow.items() if k!='events'}==row,'old raw aggregate mismatch')
  need(all(row[k]==baseline[k] for k in ('reader_protocol','reader_identity','candidate_only','refused_before_archive','archive_frames','proof_files_unchanged','state_files_unchanged')),'old changed case outcome')
  need((row['proof_files_unchanged'],row['state_files_unchanged'])==(8,35),'old per-connection retained files')
  k=row['provider_index'];d=run/('bk003-'+label)
  if row['candidate_only']:
   obs=healthy_check(d,ex,event_triples,False)
   need(k in markers['ready'] and k in markers['closed'] and (obs['reader'],obs['version'])==(markers['ready'][k]['reader'],markers['ready'][k]['version']),'old native actual slot identity')
   need(markers['accept'][k]<markers['ready'][k]['at']<markers['closed'][k]['at'],'old actual successful terminal order')
   need(proj(rawrow['events'])==events and triples([(e['direction'],bytes.fromhex(e['wire_hex'])) for e in rawrow['events']])==event_triples,'old actual capture equal published archive')
   need(markers['traffic'][k,'REQUEST']==[x for x in event_triples if x[0]=='send'] and markers['traffic'][k,'RESPONSE']==[x for x in event_triples if x[0]=='recv'],'old provider exact traffic')
  else:
   need(k in markers['refused'] and (d/'stdout').read_text().splitlines()==[f'NEGATIVE VERSION REFUSED mode={label} code=3 archivalFrames=0'] and not (d/'stderr').read_bytes() and rawrow['events']==[],'old actual pre-Pong refusal')
   obs={'frames':0,'stdout_sha256':fd(d/'stdout')}
  result.append({'case':label,'connection':k,'positive':row['candidate_only'],'frames':obs['frames'],'stdout_sha256':obs['stdout_sha256']})
 a,b=[rows[k]['provider_index'] for k in ('pair-v11-r17','pair-v10-r18')]
 need(max(markers['ready'][a]['at'],markers['ready'][b]['at'])<min(markers['closed'][a]['at'],markers['closed'][b]['at']) and actual['overlapping_readers'],'old overlap while both READY')
 need(sum(row['frames'] for row in result)==876,'old exact aggregate frame total')
 return {'result':'PASS','scope':'new independent observation of original 13-case regression under corrected provider and freshly built QA negative; old published receipt unchanged','positive_cases':6,'negative_cases':7,'frames':876,'actual_accepts':13,'maximum_active':2,'distinct_ready_overlap':True,'actual_receipt_sha256':fd(actual_file),'local_raw_capture_sha256':fd(raw_file),'consumer_log_sha256':fd(run/'consumer/stdout'),'producer_log_sha256':fd(run/'producer/stdout'),'physical_file_map_sha256':phys,'proof_files':8,'state_files':35,'historical_only':True,'public_network':False,'current_admission':False,'current_state_write':False,'score_change':0,'cases':result,**up}
def fault_regression(build,run,actual_file,raw_file,summary_file):
 ex,prior,events,event_triples,state=expected(); markers=provider_markers(run)
 up=upstream_check(run,prior); phys=state_check(run,state)
 actual=js(actual_file); cap=js(raw_file); summary=js(summary_file)
 agg=actual['failure_isolation']
 need(agg==cap['failure_isolation'],'aggregate differs from raw observation')
 need(fd(raw_file)==actual['actual_on_demand_capture_sha256'] and summary['raw_local_capture_sha256']==fd(raw_file) and summary['raw_local_receipt_sha256']==fd(actual_file),'new actual/capture hash binding')
 need(actual['historical_only'] and not actual['current_admission'] and not actual['public_network'] and not actual['current_state_write'] and not cap['current_admission'],'new run authority')
 need(summary['historicalOnly'] if 'historicalOnly' in summary else not summary['local_authority'],'summary boundary')
 need(not any(summary.get(k,False) for k in ('local_authority','current_admission','public_network')),'summary boundary')
 need(actual['native_receiver_state_reader_pid']==markers['pid'] and actual['actual_upstream_events']==459 and actual['actual_upstream_producer_requests_match'] and actual['original_actual_peer_pack_sha256']==prior['upstream_peer_pack_sha256'],'provider aggregate identity')
 need(actual['proof_hashes']==prior['proof_files'] and actual['state_hashes']==prior['state_files'] and actual['proof_files_unchanged']==8 and actual['state_files_unchanged']==35,'original exact state maps')
 ast=actual['archival_state']; adepth=actual['contextual_depth']; av=actual['archive_virtual']
 need(ast['verifiedArchiveOnly'] and not any(ast[k] for k in ('gdConsensusStatusIssued','currentAdmissionAllowed','activeCurrentStateWriteAllowed')) and not adepth['actualValidStatus'] and not adepth['currentAdmissionAllowed'] and not av['actualRuntimeVirtualStatus'] and not av['currentAdmissionAllowed'],'unchanged historical-only authority')
 need((ast['proofGeneration'],ast['state']['digest'],ast['state']['root'],adepth['rangeDepthPin'])==(prior['proof_generation'],prior['state_generation'],prior['state_root'],prior['depth_pin']),'actual historical generation pins')
 iso=actual['isolation'];need(iso['outer_namespace']!=iso['inner_namespace'] and iso['interfaces']==iso['ipv6_interfaces']==['lo'] and len(iso['ipv4_routes'].strip().splitlines())==1 and iso['bind_verified'] and iso['reverified_after_children'] and iso['pid_namespace_init']==1,'new local namespace isolation')
 want={'successful_readers':6,'fault_readers':3,'pre_pong_refusals':4,'full_archive_frames':876,'verified_partial_archive_frames':2,'accepted_connections':13,'max_active_connections':2,'unchanged_archival_files':43,'original_native_reconnect':True}
 need(all(agg[k]==v and summary[k]==v for k,v in want.items()),'aggregate expected bounded outcomes')
 need(summary['all_pairs']==agg['all_pairs'],'summary pair evidence mismatch')
 bs=build_check(build)
 for role,key in [('producer','producer_binary_sha256'),('server','reader_binary_sha256'),('requester','requester_binary_sha256')]:
  need(fd(build/'bin'/role)==actual[key],'actual fresh binary receipt '+role)
 need(summary['provider_binary_sha256']==fd(build/'bin/server') and summary['held_requester_binary_sha256']==fd(build/'bin/requester') and summary['fault_binary_sha256']==fd(build/'bin/fault') and summary['old_negative_binary_sha256']==fd(COPY/'native/bin/negative')=='112c18c607111c3e4d72a801c97a012256339da4c183a326407a158749ac8ef3','actual summary binary keys')
 reconnect=COPY/'native/bin/requester'
 need(fd(reconnect)==summary['original_reconnect_binary_sha256']=='13b41b9e775fd23c4366f2a1fd1988445477808557cfd562f4b0e837e434c45b','fixed original reconnect binary')
 # Independently bind the actual dropped driver's literal compare against the exact first locator pair.
 source=build/'source/qa/dynamic-receiver/fault_entry.blood';s=source.read_text()
 mat=re.search(r'priv fn first_locator_response\(\)->Vec<u8>\{\[([\d,]+)\]\}',s)
 need(mat is not None,'missing exact public reference locator response')
 first_reply=bytes(int(v) for v in mat[1].split(','));first_req=bytes([170,3,0])
 need(triples([('send',first_req),('recv',first_reply)])==event_triples[:2] and 'if recv(mut ch,rx)?!=first_locator_response(){return false}' in s,'actual native fault source partial locator exact check')
 cases={r['case']:r for r in actual['cases']}; captured={r['case']:r for r in cap['cases']}
 need(set(cases)==set(captured) and len(cases)==len(actual['cases'])==len(cap['cases'])==13 and {r['provider_index'] for r in cases.values()}==set(markers['accept']),'actual 13 native cases bound to observed accepts')
 pids={q['local_pid'] for q in captured.values()}
 need(len(pids)==13 and markers['pid'] not in pids and actual['upstream_producer_pid'] not in pids and actual['upstream_producer_pid']!=markers['pid'],'distinct requester/fault processes and producer')
 for label,row in cases.items():
  cr=captured[label]
  need(all(row[k]==v for k,v in cr.items() if k not in ('events','local_pid')),'actual raw/common aggregate metadata mismatch')
  need(row['proof_files_unchanged']==8 and row['state_files_unchanged']==35,'per-terminal hash result')
  if row['kind'] in ('held','reconnect'):
   need(row['archive_frames']==146 and row['exact_producer_consumer_archive_match'] and proj(cr['events'])==events and triples([(e['direction'],bytes.fromhex(e['wire_hex'])) for e in cr['events']])==event_triples,'actual healthy capture exactly published 146 events')
  else:
   need(row['archive_frames']==0 and not cr['events'],'interrupted/prePong not full-session credit')
 # Four negative authentic pre-archive refusal terminals.
 negatives=[]
 for label in ('p0','p9','p12','wrong-network'):
  q=cases[label];k=q['provider_index'];d=run/('bk004-'+label)
  need(q['kind']=='negative' and k in markers['refused'] and not (d/'stderr').read_bytes() and (d/'stdout').read_text().splitlines()==[f'NEGATIVE VERSION REFUSED mode={label} code=3 archivalFrames=0'],'native pre-Pong negative actual refusal')
  negatives.append({'case':label,'connection':k,'stdout_sha256':fd(d/'stdout'),'frames':0})
 # Bind proof rows by observed labels, not by assuming the accept index selected protocol.
 pairs=[]
 for p in agg['all_pairs']:
  mode=p['failure_case']; labels=[mode,mode+'-sibling',mode+'-reconnect']
  a,g,r=(cases[x] for x in labels)
  need(a['kind']=='fault' and g['kind']=='held' and r['kind']=='reconnect','actual pair case roles')
  need((a['provider_index'],g['provider_index'],r['provider_index'])==(p['interrupted_provider_index'],p['sibling_provider_index'],p['reconnect_provider_index']),'actual pair receipt/accept indices')
  need(p['sibling_and_reconnect_digest']==canonical(events) and p['both_ready_before_failure'] and p['sibling_held_until_failure'] and p['exact_state_unchanged'] and p['same_provider'],'actual per pair receipt')
  need(p['sibling_archive_frames']==p['reconnect_archive_frames']==146,'actual pair good totals')
  expected_partial=2 if mode=='dropped' else 0
  need(p['actual_partial_archive_frames']==a['actual_partial_archive_frames']==expected_partial and p['partial_locator_verified']==a['partial_locator_verified']==bool(expected_partial),'actual pair partial distinct credit')
  if expected_partial:need(p['partial_locator_request_sha256']==events[0]['wire_sha256'] and p['partial_locator_reply_sha256']==events[1]['wire_sha256'],'actual dropped partial exact source locator digest')
  if mode=='slot-timeout':need(p['provider_deadline_age_ns']==markers['deadlines'][a['provider_index']]['age_ns'] and p['runner_observed_after_ready_ns']>=80000000000,'actual timeout measured runner/provider marker')
  pairs.append({'fault_mode':mode,'fault_connection':a['provider_index'],'healthy_connection':g['provider_index'],'reconnect_connection':r['provider_index'],'fault_dir':'bk004-'+labels[0],'healthy_dir':'bk004-'+labels[1],'reconnect_dir':'bk004-'+labels[2]})
 pa=paired_check(markers,ex,event_triples,run,pairs)
 need(sum(q['healthy_read']['frames']+q['fresh_reconnect']['frames'] for q in pa)==876,'all healthy acquisitions total')
 need(sum(q['failed_partial_archive_frames'] for q in pa)==2 and sum(q['failed_malformed_attempts'] for q in pa)==1,'failed partial/malformed separate')
 # Independent comparison of every copied actual input file, same bytes from original run.
 old=COPY/'run';names={'archive.bin','headers.bin','metadata.bin','local-complement.bin','plan.bin','prior-proof-state.bin','producer-bodies.bin','producer-smt.bin','producer-trusted.bin','producer-utxo.bin'}
 oldcopies={p.relative_to(old).as_posix():fd(p) for p in old.rglob('*') if p.is_file() and p.name in names}
 copies={p.relative_to(run).as_posix():fd(p) for p in run.rglob('*') if p.is_file() and p.name in names}
 need(copies==oldcopies and len(copies)==14,'new run copied actual input bytes match old corrected run')
 need(len(fixture_check(build))==11,'all 11 build fixture pins')
 for role in ('peer','receiver','qa','component'):need((build/(role+'-candidate.json')).is_file(),'source closure')
 return {'result':'PASS','scope':'new independent observation of corrected BK004 deadline/QA per-slot archived failure lifecycle, separate from frozen 26-socket proof; read-only log/capture hashes, no raw payload, process IDs or private paths','actual_sha256':fd(actual_file),'local_raw_capture_sha256':fd(raw_file),'summary_sha256':fd(summary_file),'consumer_log_sha256':fd(run/'consumer/stdout'),'producer_log_sha256':fd(run/'producer/stdout'),'source_head_before_review_correction':'b4aaf078275dfabf15c2f73488aa367cb83cc0d4','fault_driver_source_sha256':fd(source),'fresh_original_reconnect_bytes_sha256':fd(reconnect),'physical_state_map_sha256':phys,'original_14_copied_fixture_files_exact':True,'eleven_source_fixture_inputs_exact':True,'proof_files':8,'state_files':35,'actual_full_reader_frames':876,'actual_full_request_frames':156,'actual_full_response_frames':720,'verified_partial_frames_separate':2,'malformed_attempts_separate':1,'actual_successes':6,'actual_faults':3,'actual_pre_pong_refusals':4,'actual_accepts':13,'maximum_active':2,'historical_only':True,'public_network':False,'current_state_write':False,'current_admission':False,'score_change':0,'global_final_success_deadline_postcheck_source_present':True,'hard_wall_clock_deadline_not_proved':True,'actual_distinct_pair_overlap_and_fresh_reconnect':True,'actual_h2_setup_refusal_not_tested':True,'old_reference_projection_digest':canonical(events),'pairs':pa,'pre_pong_refusals':negatives,**up,**bs}

def main():
 a=argparse.ArgumentParser(description=__doc__)
 a.add_argument('--build',required=True,type=Path)
 a.add_argument('--run',required=True,type=Path)
 a.add_argument('--actual',required=True,type=Path)
 a.add_argument('--capture',required=True,type=Path)
 a.add_argument('--summary',type=Path)
 a.add_argument('--old',action='store_true')
 a.add_argument('--prior-package',type=Path,required=True)
 a.add_argument('--corrected-reference-root',type=Path,required=True)
 a.add_argument('--old-child-package',type=Path,required=True)
 a.add_argument('--prior-build-receipt',type=Path,required=True)
 a.add_argument('--qa-receipt',type=Path,required=True)
 q=a.parse_args()
 global PKG,COPY,PR143,CONTRACT,PRIOR_BUILD,PRIOR_QA
 PKG=q.prior_package.resolve(strict=True)
 COPY=q.corrected_reference_root.resolve(strict=True)
 PR143=q.old_child_package.resolve(strict=True)
 CONTRACT=PR143/'EXPECTED-CONTRACT.json'
 PRIOR_BUILD=q.prior_build_receipt.resolve(strict=True)
 PRIOR_QA=q.qa_receipt.resolve(strict=True)
 if q.old:
  result=old_regression(q.build,q.run,q.actual,q.capture)
  result['native_build_receipt']=build_check(q.build)
 else:result=fault_regression(q.build,q.run,q.actual,q.capture,q.summary)
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
