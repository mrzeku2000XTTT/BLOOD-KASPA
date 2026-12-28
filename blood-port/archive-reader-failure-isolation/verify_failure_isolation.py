#!/usr/bin/env python3
"""Opt-in isolated BK004 integration with original frozen archive harness.
Actual native fixture clients, original producer and provider baseline; no public peers.
Raw wire/event captures are local QA inputs. Share --summary only after independent review.
"""
import argparse, hashlib, json, re, shutil, subprocess, sys, time
from pathlib import Path
def sha(raw): return hashlib.sha256(raw).hexdigest()
def hfile(path): return sha(path.read_bytes())
def main():
    p=argparse.ArgumentParser(add_help=False)
    for name in ("fixture-source","negative","fault","reconnect-requester","summary"):
      p.add_argument("--"+name,type=Path,required=True)
    o,rest=p.parse_known_args()
    root=o.fixture_source.resolve(strict=True)
    dynamic=root/'blood-port/archive-live-dynamic-receiver'
    original=root/'blood-port/archive-live-on-demand-peer/verify_live.py'
    assert hfile(original)=='4cb121ef160b0d049230d1623ae4f6a0d7823ea996abfdc542d09e24fd243489'
    assert hfile(dynamic/'verify_live.py')=='e17a3fb405a743ce92cff69a2a8dabbb0c211bb8075d7dbe13d4ab9c4bf718a8'
    assert hfile(dynamic/'FIXTURES.json')=='21fa33b9491441eed01d374dc5b3c28c1d92f02b6f8f5188cc67a7c7e044a72c'
    neg=o.negative.resolve(strict=True)
    fault=o.fault.resolve(strict=True)
    reconnect=o.reconnect_requester.resolve(strict=True)
    assert neg.is_file() and fault.is_file() and reconnect.is_file()
    assert hfile(neg)=='112c18c607111c3e4d72a801c97a012256339da4c183a326407a158749ac8ef3'
    assert hfile(reconnect)=='13b41b9e775fd23c4366f2a1fd1988445477808557cfd562f4b0e837e434c45b'
    expected=json.loads((root/'blood-port/archive-ordinary-native-peer/PEER-SOURCE-RECEIPT.json').read_text())['fixtureInputs']
    parse=argparse.ArgumentParser(add_help=False)
    for name in ("inputs","plans","receipt","capture","requester"):
      parse.add_argument("--"+name,type=Path,required=True)
    x,_=parse.parse_known_args(rest)
    for n,z in expected.items():
      q=(x.inputs if n.startswith('input-vtk/')else x.plans)/Path(n).name
      raw=q.read_bytes();assert len(raw)==z['bytes'] and sha(raw)==z['sha256'],n
    assert not o.summary.exists() and not x.receipt.exists() and not x.capture.exists()
    s=original.read_text()
    def replace(a,b):
      nonlocal s
      assert s.count(a)==1
      s=s.replace(a,b)
    replace(";j=json.loads((D/'FIXTURES.json').read_text());assert j['prior_actual_capture_sha256']==sha((L/'ACTUAL-LIVE-SMT-STATE-IBD.json').read_bytes())",";j=json.loads((D/'FIXTURES.json').read_text());assert j['local_count']==211")
    a=s.index('  result=[];all_actual=[]');b=s.index('  assert c.wait(timeout=45)',a)
    s=s[:a]+"  result,all_actual,proof_out=qa_cases(dict(globals(),**locals()))\n"+s[b:]
    replace("assert result[0]['actual_header_rows']==121 and result[0]['actual_blocks']==4 and all(x['actual_responses']==0 for x in result[1:])","assert len(result)==13 and proof_out['successful_readers']==6 and proof_out['fault_readers']==3 and proof_out['pre_pong_refusals']==4 and proof_out['full_archive_frames']==876")
    replace("scope='Actual isolated native on-demand read from same-running verified original archive state; no current or public peer'","scope='Actual isolated native failure isolation, real monotonic slot expiry and reconnect with frozen archive; no current or public peer'")
    replace("cases=all_actual,current_admission=False","cases=all_actual,failure_isolation=proof_out,current_admission=False")
    replace("cases=result,proof_hashes=ph","cases=result,failure_isolation=proof_out,proof_hashes=ph")
    g={'__name__':'bk004_failure_archive_harness','__file__':str(dynamic/'verify_live.py'),
       'qa_cases':qa_cases,'negative_binary':neg,'fault_binary':fault,'reconnect_binary':reconnect}
    sys.argv=[str(dynamic/'verify_live.py'),*rest]
    exec(compile(s,str(original),'exec'),g)
    g['main']()
    receipt=json.loads(x.receipt.read_text());capture=json.loads(x.capture.read_text())
    assert receipt['proof_hashes'] and receipt['state_hashes']
    # No raw captures, PIDs, absolute paths or environment content in shareable summary.
    aggregate=receipt['failure_isolation']
    assert aggregate==capture['failure_isolation']
    summary=dict(scope=receipt['scope'],source_fixture_sha256=hfile(dynamic/'FIXTURES.json'),
      original_archive_459_frame_digest=receipt['original_actual_peer_pack_sha256'],
      local_authority=False,current_admission=False,public_network=False,
      provider_binary_sha256=receipt['reader_binary_sha256'],held_requester_binary_sha256=hfile(x.requester),
      original_reconnect_binary_sha256=hfile(reconnect),fault_binary_sha256=hfile(fault),old_negative_binary_sha256=hfile(neg),
      verified_proof_hashes_sha256=sha(json.dumps(receipt['proof_hashes'],sort_keys=True,separators=(',',':')).encode()),
      verified_state_hashes_sha256=sha(json.dumps(receipt['state_hashes'],sort_keys=True,separators=(',',':')).encode()),
      raw_local_capture_sha256=hfile(x.capture),raw_local_receipt_sha256=hfile(x.receipt),
      proof_files_unchanged=receipt['proof_files_unchanged'],state_files_unchanged=receipt['state_files_unchanged'],
      actual_upstream_events=receipt['actual_upstream_events'],**aggregate)
    o.summary.write_text(json.dumps(summary,indent=2)+'\n')
    print("BK004 exact six full acquisitions / three isolated failures / four pre-Pong refusals",flush=True)

def qa_cases(ctx):
    j=ctx['j'];o=ctx['o'];c=ctx['c'];cl=ctx['cl'];iso=ctx['iso'];port=ctx['port'];check=ctx['check'];observed_event=ctx['observed_event']
    negative=ctx['negative_binary'];faultbin=ctx['fault_binary'];reconnectbin=ctx['reconnect_binary']
    exact_disk=ctx['exact_disk'];pp,proof,ph,sp,state,sh=(ctx[k]for k in ('pp','proof','ph','sp','state','sh'))
    qlocal=o.plans/'local-prefix.bin';assert hfile(qlocal)==j['source_sha']
    events=j['cases'][0]['events'];assert len(events)==146 and sum(x['count']for x in events if x['field']==41)==112
    assert sum(x['direction']=='send'for x in events)==26 and sum(x['direction']=='recv'for x in events)==120
    assert events[0]['wire_hex']=='aa0300' and events[1]['wire_sha256']=='bdd8b50e3b61ee4beace8f98cf754b236b7759663868a1ef0c1ff2c2253f71e1'
    result=[];all_actual=[];pids=set();children=[];proofs=[];good_count=0
    def log():return cl.read_text().splitlines()
    def check_disk():
      assert exact_disk(pp,proof)==ph and exact_disk(sp,state)==sh
      check()
    def marker(pat,secs=30):
      end=time.monotonic()+secs
      rx=re.compile(pat)
      while time.monotonic()<end:
        check()
        lines=log();hits=[(i,m)for i,line in enumerate(lines)if (m:=rx.fullmatch(line))]
        if hits:
          assert len(hits)==1,(pat,len(hits))
          return hits[0]
        if c.poll() is not None:raise RuntimeError('provider closed before expected marker: '+pat)
        time.sleep(.05)
      raise TimeoutError(pat)
    def wait_child_text(case,pat,secs=20):
      end=time.monotonic()+secs
      rg=re.compile(pat)
      while time.monotonic()<end:
        check()
        if any(rg.fullmatch(l) for l in case['out'].read_text().splitlines()):return
        if case['proc'].poll()is not None:raise RuntimeError('fixture child terminated before expected marker '+case['tag'])
        if c.poll()is not None:raise RuntimeError('provider closed before fixture child marker '+case['tag'])
        time.sleep(.05)
      raise TimeoutError(case['tag']+' '+pat)
    def launch(tag,kind,version=None,reader=None):
      home=o.run_root/('bk004-'+tag);env=iso.isolated_env(home)
      assert not (home/'BK004-RELEASE').exists()
      if kind in ('held','reconnect'):
        shutil.copyfile(qlocal,home/'local-prefix.bin')
        executable=o.requester if kind=='held' else reconnectbin
        cmd=[str(executable),str(port),str(home/'local-prefix.bin'),'full-held'if kind=='held'else'full',str(version),str(reader)]
      elif kind=='fault':cmd=[str(faultbin),str(port),tag]
      else:cmd=[str(negative),str(port),tag]
      out=home/'stdout';err=home/'stderr'
      with out.open('wb')as x,err.open('wb')as y:
        proc=subprocess.Popen(cmd,cwd=home,env=env,stdin=subprocess.DEVNULL,stdout=x,stderr=y,start_new_session=True)
      assert proc.pid not in pids and proc.pid!=c.pid;pids.add(proc.pid)
      case=dict(tag=tag,kind=kind,version=version,reader=reader,home=home,proc=proc,out=out,err=err)
      children.append(case);return case
    def release(case):
      h=case['home']/'BK004-RELEASE';assert not h.exists()
      with h.open('xb')as f:f.write(b'A')
    def complete(case,secs=50):
      p=case['proc'];assert p.wait(timeout=secs)==0 and case['err'].read_bytes()==b'',case['tag']
      return case['out'].read_text().splitlines()
    def row(case,k,events_local):
      rr=dict(case=case['tag'],kind=case['kind'],reader_protocol=case['version'],reader_identity=case['reader'],
              provider_index=k,archive_frames=len(events_local),proof_files_unchanged=len(ph),state_files_unchanged=len(sh))
      result.append(rr);all_actual.append(dict(**rr,local_pid=case['proc'].pid,events=events_local))
      return rr
    def ready(case,k,active):
      accept_i,_=marker(rf'ARCHIVE PEER TRANSPORT ACCEPT {k} active={active}')
      ready_i,_=marker(rf'ARCHIVE PEER SESSION READY {k} reader={case["reader"]} protocol={case["version"]}')
      assert accept_i<ready_i;return accept_i,ready_i
    def no_terminal(k):
      return not any(l.startswith(f'ARCHIVE PEER READER CONNECTION {k} CLOSED ')or l.startswith(f'ARCHIVE PEER READER INTERRUPTED {k} ')or l.startswith(f'ARCHIVE PEER READER REFUSED {k} ')for l in log())
    def finish_good(case,k):
      nonlocal good_count
      lines=complete(case,80)
      p=case['proc'];r=case['reader'];v=case['version'];held=case['kind']=='held'
      locline=f'LOCAL PREFIX count=212 point={j["expected"]["point"]} tip={j["local_tip"]} root={j["local_root"]} sequence={j["local_sequence"]} source={j["source_sha"]} archivalOnly=true currentAdmission=false'
      assert locline in lines
      assert f'DYNAMIC HANDSHAKE {v} matched_pong=true PID {p.pid}'in lines and f'DYNAMIC HANDSHAKE protocol={v} localArchiveOnly=true reader={r}'in lines
      assert 'DYNAMIC LOCATOR source=83636b0db121544619ef5e60d92dcb76717f57e6f52ed217cff08db4a58d0285 restarts=0 zooms=4 currentAuthority=false transmitHeadersAllowed=false'in lines
      z=j['expected'];tokens=' '.join(f'{key}={z[key]}'for key in ('point','known','high','scoreAnchor','zoom','scoreHashes','headers','localEcho','missing','bodies','transactions','batches','graph','body'))
      assert f'DYNAMIC ACQUIRED {tokens} currentAdmission=false archiveStateApplied=false PID {p.pid}'in lines
      # Barrier markers exist only in the held test adapter, never preserved native original reconnect.
      gates=[x for x in lines if x.startswith('BK004 HEALTHY ')]
      assert gates==([f'BK004 HEALTHY BARRIER reader={r} waiting=true',f'BK004 HEALTHY RELEASED reader={r}']if held else [])
      if held:assert lines.index(gates[0])<lines.index(gates[1])<next(i for i,x in enumerate(lines)if x.startswith('EVENT '))
      actual=[observed_event(l)[0]for l in lines if l.startswith('EVENT ')]
      assert len(actual)==len(events) and all(all(e[z]==v for z,v in ref.items()if z!='count')for e,ref in zip(actual,events))
      assert hfile(case['home']/'local-prefix.bin')==j['source_sha']
      closed_i,_=marker(rf'ARCHIVE PEER READER CONNECTION {k} CLOSED PID {c.pid} pong=true rejected=false idle=true requests=26 responses=120 reader={r}')
      prov=log();req=[e['wire_hex']for e in actual if e['direction']=='send'];res=[e['wire_hex']for e in actual if e['direction']=='recv']
      sr=[];ss=[]
      for l in prov:
        if l.startswith(f'READ REQUEST {k} '):_,_,_,i,raw=l.split(' ',4);assert int(i)==len(sr);sr.append(raw)
        if l.startswith(f'READ RESPONSE {k} '):_,_,_,i,raw=l.split(' ',4);assert int(i)==len(ss);ss.append(raw)
      assert sr==req and ss==res and f'ARCHIVE PEER PROTOCOL {k} {v} accepted=true'in prov
      assert not any(l.startswith(f'ARCHIVE PEER READER INTERRUPTED {k} ')for l in prov)
      rr=row(case,k,actual);rr["exact_producer_consumer_archive_match"]=True
      all_actual[-1].update(rr)
      good_count+=1;check_disk()
      return closed_i,sha(json.dumps([{x:e[x]for x in ('direction','field','request_id','response_id','wire_sha256','wire_bytes')}for e in actual],sort_keys=True,separators=(',',':')).encode())
    def finish_negative(tag,index):
      q=launch(tag,'negative')
      ls=complete(q,25);assert ls==[f'NEGATIVE VERSION REFUSED mode={tag} code=3 archivalFrames=0']
      marker(rf'ARCHIVE PEER TRANSPORT ACCEPT {index} active=1')
      marker(rf'ARCHIVE PEER READER REFUSED {index} archivalFrames=0')
      p=log();assert not any(l.startswith((f'ARCHIVE PEER SESSION READY {index} ',f'READ REQUEST {index} ',f'READ RESPONSE {index} ',f'ARCHIVE PEER PROTOCOL {index} ',f'ARCHIVE PEER READER CONNECTION {index} CLOSED ',f'ARCHIVE PEER READER INTERRUPTED {index} '))for l in p)
      row(q,index,[]);check_disk()
    def one_pair(mode,k,fr,fv,gr,gv,reason,requests,responses):
      q=launch(mode,'fault',fv,fr);accept_q,ready_q=ready(q,k,1)
      accepted_seen=time.monotonic()
      wait_child_text(q,rf'BK004 FAULT READY mode={mode} reader={fr} protocol={fv} pong=true')
      if mode=='slot-timeout':
        # Real 90s production-lab slot cap, healthy starts well before expired slot, giving
        # both its existing 60s call and 45s fixture gate ample unmodified deadline budget.
        hold=time.monotonic()+65
        while time.monotonic()<hold:
          check()
          assert c.poll()is None and q['proc'].poll()is None and no_terminal(k)
          time.sleep(.1)
      good=launch(mode+'-sibling','held',gv,gr);accept_g,ready_g=ready(good,k+1,2)
      wait_child_text(good,rf'BK004 HEALTHY BARRIER reader={gr} waiting=true')
      assert q['proc'].poll()is None and good['proc'].poll()is None and no_terminal(k) and no_terminal(k+1)
      assert not any(l.startswith('EVENT ')for l in good['out'].read_text().splitlines())
      assert accept_q<ready_q<accept_g<ready_g
      if mode!='slot-timeout':release(q)
      age=None;elapsed=None
      if mode=='slot-timeout':
        di,dm=marker(rf'ARCHIVE PEER SLOT DEADLINE {k} ageNs=(\d+)',40)
        age=int(dm[1]);assert age>=90000000000 and di>ready_g
        elapsed=int((time.monotonic()-accepted_seen)*1_000_000_000)
        # Parent sampling lag does not substitute for provider-owned measured timer.
        assert elapsed>=80000000000
      interrupted_i,_=marker(rf'ARCHIVE PEER READER INTERRUPTED {k} reason={reason} pong=true idle=true requests={requests} queuedResponses={responses}',30)
      assert interrupted_i>ready_g and (mode!='slot-timeout' or di<interrupted_i)
      fl=complete(q,8)
      if mode=='post-pong-refused':
        expected=[f'BK004 FAULT READY mode={mode} reader={fr} protocol={fv} pong=true',
                  'BK004 FAULT ACTION mode=post-pong-refused sent=1 invalidEnvelope=true',
                  'BK004 FAULT OBSERVED mode=post-pong-refused grpcInvalidArgument=true archiveResponses=0',
                  f'BK004 FAULT CLOSED mode={mode} localOnly=true']
        assert fl==expected
      elif mode=='dropped':
        assert fl==[f'BK004 FAULT READY mode={mode} reader={fr} protocol={fv} pong=true',
                    'BK004 FAULT ACTION mode=dropped sent=1 exactLocatorReply=1 noHalfClose=true',
                    f'BK004 FAULT CLOSED mode={mode} localOnly=true']
      else:
        assert len(fl)==3 and fl[0]==f'BK004 FAULT READY mode={mode} reader={fr} protocol={fv} pong=true' and fl[-1]==f'BK004 FAULT CLOSED mode={mode} localOnly=true'
        mo=re.fullmatch(r'BK004 FAULT OBSERVED mode=slot-timeout peerTransportError=true archiveResponses=0 elapsedNs=(\d+)',fl[1]);assert mo and int(mo[1])>=80000000000
      assert no_terminal(k+1) and c.poll()is None and good['proc'].poll()is None
      assert not any(l.startswith('EVENT ')for l in good['out'].read_text().splitlines()) # still gated
      pr=log();assert not any(l.startswith((f'ARCHIVE PEER READER CONNECTION {k} CLOSED ',f'ARCHIVE PEER PROTOCOL {k} ',f'ARCHIVE PEER READER REFUSED {k} '))for l in pr)
      # No unverified alleged delivery. Drop native client checks the exact original public
      # locator pair before closing; provider counts its one request/queued response.
      # If provider emits raw fault evidence, it must match the independently selected pair.
      partial=events[:2]if mode=='dropped'else []
      faultreq=[l.split(' ',4)[4]for l in pr if l.startswith(f'READ REQUEST {k} ')]
      faultres=[l.split(' ',4)[4]for l in pr if l.startswith(f'READ RESPONSE {k} ')]
      if mode=='dropped':
        assert faultreq in ([],[events[0]['wire_hex']]) and faultres in ([],[events[1]['wire_hex']])
      else:assert not faultres
      rr=row(q,k,[]) # partial is separate, never counted as an acquisition
      rr.update(failure_reason=reason,provider_requests=requests,provider_queued_responses=responses,
                actual_partial_archive_frames=len(partial),partial_locator_verified=bool(partial))
      all_actual[-1].update(rr)
      check_disk()
      release(good)
      closed_i,digest=finish_good(good,k+1);assert ready_q<ready_g<interrupted_i<closed_i
      fresh=launch(mode+'-reconnect','reconnect',fv,fr)
      _,fresh_ready=ready(fresh,k+2,1)
      fresh_closed,fresh_digest=finish_good(fresh,k+2);assert closed_i<fresh_ready<fresh_closed and digest==fresh_digest
      check_disk()
      p=dict(failure_case=mode,interrupted_provider_index=k,sibling_provider_index=k+1,reconnect_provider_index=k+2,
             fault_terminal_reason=reason,provider_requests=requests,provider_queued_responses=responses,
             actual_partial_archive_frames=len(partial),partial_locator_verified=bool(partial),
             both_ready_before_failure=True,sibling_held_until_failure=True,sibling_archive_frames=146,
             reconnect_archive_frames=146,sibling_and_reconnect_digest=digest,
             provider_deadline_age_ns=age,runner_observed_after_ready_ns=elapsed,
             exact_state_unchanged=True,same_provider=True)
      if partial:p['partial_locator_request_sha256']=events[0]['wire_sha256'];p['partial_locator_reply_sha256']=events[1]['wire_sha256']
      proofs.append(p)
      print('BK004 fault isolated',mode,'sibling and untouched reconnect both 146 exact frames',flush=True)
    try:
      for i,t in enumerate(('p0','p9','p12','wrong-network')):finish_negative(t,i)
      one_pair('post-pong-refused',4,17,11,18,10,'post-pong-refused',1,0)
      one_pair('dropped',7,18,10,17,11,'dropped',1,1)
      one_pair('slot-timeout',10,17,11,18,10,'timeout',0,0)
      lines=log()
      accepts=[(int(m[1]),int(m[2]))for l in lines if(m:=re.fullmatch(r'ARCHIVE PEER TRANSPORT ACCEPT (\d+) active=(1|2)',l))]
      assert len(accepts)==13 and [i for i,a in accepts]==list(range(13)) and max(a for i,a in accepts)==2
      assert len(result)==13 and [r['provider_index']for r in result]==list(range(13)) and good_count==6
      assert sum(r['archive_frames']for r in result)==876
      check_disk()
      return result,all_actual,dict(successful_readers=6,fault_readers=3,pre_pong_refusals=4,full_archive_frames=876,
                   verified_partial_archive_frames=2,accepted_connections=13,max_active_connections=2,
                   unchanged_archival_files=43,original_native_reconnect=True,all_pairs=proofs)
    finally:
      for entry in children:
        q=entry['proc']
        if q.poll()is None:q.kill();q.wait(timeout=5)
if __name__=='__main__':
    main()
