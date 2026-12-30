#!/usr/bin/env python3
"""Opt-in BK003 local native QA using pinned PR119 actual archival peer harness.
No alternate peer implementation, public sockets, fixture substitution or authority.
Exact current candidate source/build identity must be independently established.
"""
from pathlib import Path
import hashlib, json, re, sys
import argparse, shutil, subprocess
HERE=Path(__file__).resolve().parent
def sha(raw):return hashlib.sha256(raw).hexdigest()
def hfile(path):return sha(path.read_bytes())
def main():
    # Preserve original same-running verified provider setup, state oracle and
    # namespace checks. Only replace downstream independent-reader cases.
    p=argparse.ArgumentParser(add_help=False)
    p.add_argument('--fixture-source',type=Path,required=True)
    p.add_argument('--negative',type=Path,required=True)
    o,rest=p.parse_known_args()
    root=o.fixture_source.resolve(strict=True)
    dynamic=root/'blood-port/archive-live-dynamic-receiver'
    original=root/'blood-port/archive-live-on-demand-peer/verify_live.py'
    assert hfile(original)=='4cb121ef160b0d049230d1623ae4f6a0d7823ea996abfdc542d09e24fd243489'
    assert hfile(dynamic/'verify_live.py')=='e17a3fb405a743ce92cff69a2a8dabbb0c211bb8075d7dbe13d4ab9c4bf718a8'
    assert hfile(dynamic/'FIXTURES.json')=='21fa33b9491441eed01d374dc5b3c28c1d92f02b6f8f5188cc67a7c7e044a72c'
    assert o.negative.resolve(strict=True).is_file()
    expected=json.loads((root/'blood-port/archive-ordinary-native-peer/PEER-SOURCE-RECEIPT.json').read_text())['fixtureInputs']
    # Parse inputs ourselves but leave the pinned original parser unchanged.
    f=argparse.ArgumentParser(add_help=False)
    f.add_argument('--inputs',type=Path,required=True);f.add_argument('--plans',type=Path,required=True)
    x,_=f.parse_known_args(rest)
    for n,z in expected.items():
      q=(x.inputs if n.startswith('input-vtk/')else x.plans)/Path(n).name
      raw=q.read_bytes();assert len(raw)==z['bytes'] and sha(raw)==z['sha256'],n
    s=original.read_text()
    def replace(a,b):
      nonlocal s
      assert s.count(a)==1
      s=s.replace(a,b)
    replace(";j=json.loads((D/'FIXTURES.json').read_text());assert j['prior_actual_capture_sha256']==sha((L/'ACTUAL-LIVE-SMT-STATE-IBD.json').read_bytes())",";j=json.loads((D/'FIXTURES.json').read_text());assert j['local_count']==211")
    a=s.index('  result=[];all_actual=[]');b=s.index('  assert c.wait(timeout=45)',a)
    s=s[:a]+'''  result,all_actual,overlap_verified=qa_cases(dict(globals(),**locals()))
'''+s[b:]
    replace("assert result[0]['actual_header_rows']==121 and result[0]['actual_blocks']==4 and all(x['actual_responses']==0 for x in result[1:])","assert len(result)==13 and sum(x['candidate_only']for x in result)==6 and sum(x['refused_before_archive']for x in result)==7 and overlap_verified")
    replace("scope='Actual isolated native on-demand read from same-running verified original archive state; no current or public peer'","scope='Actual isolated native received-Version selection and concurrent read-only archive exchange; no live/current authority'")
    replace("cases=all_actual,current_admission=False","cases=all_actual,overlapping_readers=overlap_verified,current_admission=False")
    replace("cases=result,proof_hashes=ph","cases=result,overlapping_readers=overlap_verified,negative_binary_sha256=sha(negative_binary.read_bytes()),proof_hashes=ph")
    g={'__name__':'negotiation_archive_harness','__file__':str(dynamic/'verify_live.py'),
       'qa_cases':qa_cases,'negative_binary':o.negative.resolve(strict=True)}
    global negative_binary
    negative_binary=o.negative.resolve(strict=True)
    sys.argv=[str(dynamic/'verify_live.py'),*rest]
    exec(compile(s,str(original),'exec'),g)
    g['main']()

def qa_cases(ctx):
    """Case matrix. Every expected archive frame derives from exact main fixture,
    and source-state files stay identical. Session IDs are accepted-provider IDs,
    not guessed by caller ordering when concurrency changes acceptance order.
    """
    j=ctx['j']; o=ctx['o']; c=ctx['c']; cl=ctx['cl']; iso=ctx['iso']; port=ctx['port']; check=ctx['check']; observed_event=ctx['observed_event']
    exact_disk=ctx['exact_disk']
    pp,proof,ph,sp,state,sh=(ctx[k] for k in ('pp','proof','ph','sp','state','sh'))
    qlocal=o.plans/'local-prefix.bin';assert hfile(qlocal)==j['source_sha']
    events=j['cases'][0]['events']
    assert len(events)==146 and sum(x['count'] for x in events if x['field']==41)==112
    assert len([x for x in events if x['field']==42])==5 and len([x for x in events if x['field']==43])==1
    result=[];all_actual=[];offset=0
    def launch(tag,version=None,reader=None):
      home=o.run_root/('bk003-'+tag);env=iso.isolated_env(home)
      if version is not None:
        shutil.copyfile(qlocal,home/'local-prefix.bin')
        cmd=[str(o.requester),str(port),str(home/'local-prefix.bin'),'full',str(version),str(reader)]
      else:cmd=[str(negative_binary),str(port),tag]
      out=home/'stdout';err=home/'stderr'
      with out.open('wb')as x,err.open('wb')as y:
        proc=subprocess.Popen(cmd,cwd=home,env=env,stdin=subprocess.DEVNULL,stdout=x,stderr=y,start_new_session=True)
      return (tag,version,reader,home,proc,out,err)
    def finish(case):
      tag,version,reader,home,proc,out,err=case
      try:assert proc.wait(timeout=130)==0 and err.read_bytes()==b'',tag
      finally:
        if proc.poll() is None:proc.kill();proc.wait(timeout=5)
      lines=out.read_text().splitlines()
      row=dict(case=tag,reader_protocol=version,reader_identity=reader,local_pid=proc.pid,
               candidate_only=version is not None,refused_before_archive=version is None)
      actual=[]
      if version is None:
        assert lines==[f'NEGATIVE VERSION REFUSED mode={tag} code=3 archivalFrames=0'],tag
      else:
        locline=f'LOCAL PREFIX count=212 point={j["expected"]["point"]} tip={j["local_tip"]} root={j["local_root"]} sequence={j["local_sequence"]} source={j["source_sha"]} archivalOnly=true currentAdmission=false'
        assert locline in lines
        assert f'DYNAMIC HANDSHAKE {version} matched_pong=true PID {proc.pid}' in lines
        assert f'DYNAMIC HANDSHAKE protocol={version} localArchiveOnly=true reader={reader}' in lines
        assert 'DYNAMIC LOCATOR source=83636b0db121544619ef5e60d92dcb76717f57e6f52ed217cff08db4a58d0285 restarts=0 zooms=4 currentAuthority=false transmitHeadersAllowed=false' in lines
        z=j['expected']; tokens=' '.join(f'{key}={z[key]}'for key in ('point','known','high','scoreAnchor','zoom','scoreHashes','headers','localEcho','missing','bodies','transactions','batches','graph','body'))
        assert f'DYNAMIC ACQUIRED {tokens} currentAdmission=false archiveStateApplied=false PID {proc.pid}' in lines
        actual=[observed_event(line)[0] for line in lines if line.startswith('EVENT ')]
        assert len(actual)==len(events) and all(all(e[z]==v for z,v in ref.items()if z!='count')for e,ref in zip(actual,events)),tag
        assert hfile(home/'local-prefix.bin')==j['source_sha']
      return row,actual
    # First protocol order is 11 then 10; repeat reader identities across sessions
    # to cover clean reconnect; final mixed protocol/identity pair overlaps.
    groups=[[('p0',None,None)],[('p9',None,None)],[('p12',None,None)],[('wrong-network',None,None)],
      [('reverse-v11',11,17)],[('reverse-v10',10,17)],[('wrong-id',None,None)],
      [('reader18-v10',10,18)],[('reader18-v11',11,18)],[('wrong-agent',None,None)],[('duplicate',None,None)],
      [('pair-v11-r17',11,17),('pair-v10-r18',10,18)]]
    for group in groups:
      batch=[launch(*r)for r in group]
      try:
        observed=[finish(r)for r in batch]
      finally:
        for *_,proc,out,err in batch:
          if proc.poll() is None:proc.kill();proc.wait(timeout=5)
      # Require explicit indexed provider receipts against the frozen provider.
      ids=list(range(offset,offset+len(group)))
      for index in ids:
        import time
        end=time.monotonic()+60
        while time.monotonic()<end:
          check()
          lines=cl.read_text().splitlines()
          if any(l.startswith(f'ARCHIVE PEER READER CONNECTION {index} CLOSED ') or l.startswith(f'ARCHIVE PEER READER REFUSED {index} ')for l in lines):break
          if c.poll() is not None:raise RuntimeError('provider closed before expected receipt')
          time.sleep(.1)
        else:raise TimeoutError(f'peer receipt {index}')
      unused=set(ids)
      for (row,actual) in observed:
        tag=row['case'];version=row['reader_protocol']
        if version is None:
          index=next(k for k in unused if f'ARCHIVE PEER READER REFUSED {k} archivalFrames=0' in lines)
          assert not any(l.startswith(f'READ REQUEST {index} ') or l.startswith(f'READ RESPONSE {index} ')for l in lines)
        else:
          index=next(k for k in unused if f'ARCHIVE PEER PROTOCOL {k} {version} accepted=true' in lines and f'ARCHIVE PEER SESSION READY {k} reader={row["reader_identity"]} protocol={version}' in lines)
          req=[e['wire_hex']for e in actual if e['direction']=='send'];res=[e['wire_hex']for e in actual if e['direction']=='recv']
          sr=[];ss=[]
          for l in lines:
            if l.startswith(f'READ REQUEST {index} '):
              _,_,_,i,v=l.split(' ',4);assert int(i)==len(sr);sr.append(v)
            if l.startswith(f'READ RESPONSE {index} '):
              _,_,_,i,v=l.split(' ',4);assert int(i)==len(ss);ss.append(v)
          assert sr==req and ss==res
          assert any(re.fullmatch(rf'ARCHIVE PEER READER CONNECTION {index} CLOSED PID {c.pid} pong=true rejected=false idle=true requests={len(req)} responses={len(res)} reader={row["reader_identity"]}',l)for l in lines)
        unused.remove(index);row.update(provider_index=index,archive_frames=len(actual),
              proof_files_unchanged=len(ph),state_files_unchanged=len(sh))
        result.append(row);all_actual.append(dict(**row,events=actual))
      assert not unused
      assert exact_disk(pp,proof)==ph and exact_disk(sp,state)==sh;check()
      offset+=len(group)
      print('BK003 checked', [_row['case']for _row,_actual in observed],flush=True)
    # Requires genuine same-provider session overlap: both distinct IDs negotiated
    # successfully before either reader closed, not just two client processes.
    # Final marker regex is pinned before run; false or absent marker refuses.
    lines=cl.read_text().splitlines()
    ready=[i for i,l in enumerate(lines)if re.fullmatch(r'ARCHIVE PEER SESSION READY (11|12) reader=(17|18) protocol=(10|11)',l)]
    closed=[i for i,l in enumerate(lines)if re.fullmatch(r'ARCHIVE PEER READER CONNECTION (11|12) CLOSED .*',l)]
    assert len(ready)==len(closed)==2 and max(ready)<min(closed)
    active=[int(m[2])for l in lines if (m:=re.fullmatch(r'ARCHIVE PEER TRANSPORT ACCEPT (\d+) active=(1|2)',l))]
    assert len(active)==13 and max(active)==2
    return result,all_actual,True

if __name__=='__main__':
    main()
