"""Only source composition/hash; no compiler, native test, fixture, socket or authority."""
from pathlib import Path
import ast,difflib,hashlib,json,re
H=Path(__file__).resolve().parent;W=H.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
BASE='2b6501d23f4540f5f3ed2e6e47d2515734879ec900943fe275e174f2add857ab'
IDLE='c4be53773542eef90f8d24625d653e8768dacf98f1d6a614ecac32f5928a1f46'
DAA='38fa77375ddd04838fba647f9938d986eb2f6f848df16ecf5eeef8480fa597ee'
TIMING='0d3d3ed692cb51ec88508bb7f709d4ac61188f272945e8a1261039530519376e'
TIMING_NATIVE='a39a7f9dea2857287999f5b7673b11e06065bb144a95d879fc437eeb067afb81'
EMPTY='5163bad86cb09d10facc0e91049884f260ab72023bd832f4768b8a58b25954c4'
MAIN='c10a46487cdd4acc78c96793dc18ffba61b12823'
def pin(p,h):
    assert p.is_file() and not p.is_symlink(),p
    b=p.read_bytes();assert sha(b)==h,p;return b
def ledger(raw):
    rows=[x.split('  ',1)for x in raw.decode().splitlines()]
    assert len(rows)==len({n for h,n in rows})
    assert all(not Path(n).is_absolute() and '..' not in Path(n).parts for h,n in rows)
    return {n:h for h,n in rows}
def serialize(d):return ''.join(f'{h}  {n}\n'for n,h in sorted(d.items())).encode()
def verify_pkg(p,h):
    r=ledger(pin(p/'PACKAGE-SHA256.txt',h))
    for n,z in r.items():pin(p/n,z)
    return r
def diff(a,b,n):
    return ''.join(difflib.unified_diff(a.decode().splitlines(True),b.decode().splitlines(True),'a/'+n,'b/'+n)).encode()
def replay(before,patch,digest=None):
    a=before.decode().splitlines(True);body=patch.decode().splitlines(True)
    i=off=0;out=[]
    while i<len(body):
        m=re.fullmatch(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@\n',body[i]);assert m
        idx,nold,nidx,nnew=int(m[1])-1,int(m[2]or 1),int(m[3])-1,int(m[4]or 1);i+=1
        assert off<=idx<=len(a)
        out+=a[off:idx];assert len(out)==nidx;off=idx;used=added=0
        while i<len(body) and not body[i].startswith('@@ '):
            op,s=body[i][0],body[i][1:];assert op in ' +-'
            if op in ' -':assert a[off]==s;off+=1;used+=1
            if op in ' +':out.append(s);added+=1
            i+=1
        assert (used,added)==(nold,nnew)
    b=''.join(out+a[off:]).encode()
    if digest is not None:assert sha(b)==digest
    return b
def patches(raw):
    out={}
    for part in re.split(r'(?m)(?=^--- a/)',raw.decode())[1:]:
        lines=part.splitlines(True);n=lines[0][6:].strip()
        assert n not in out and lines[1]=='+++ b/'+n+'\n'
        out[n]=''.join(lines[2:]).encode()
    return out
def replace(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b,1)
def compose(W):
    P=W/'node-configured-idle-rpc-verified29/package'
    D=W/'grok-pr139-configured-native-verified37/package'
    T=W/'node-configured-idle-timing-source30'
    C=W/'node-configured-idle-timing-runtime31-plan'
    E=W/'configured-idle-rpc-empty-payload-source31'
    S=W/'configured-rpc-check-dec27-0725/ws'
    packs={
      str(P.relative_to(W)):'88053e26e4f403ce1691a89c8e579fec9ca66a815108051af9219e8c78ff17c2',
      str(D.relative_to(W)):'867bcfbb23f7294ffaa1a7c70ce40b8243e7cdb1caf3988118f6bb0abb63b023',
      str(T.relative_to(W)):'d3369f35d6f02a9eaea9f7057f9309a1b74459416bf8d341bde36c88973345c5',
      str(C.relative_to(W)):'950767ca3cdfd3fb16fa4410b4370794d04a4d1e09054e78401930068dd2fb25',
      str(E.relative_to(W)):'b6241031a9e13c263ecb42c88802afff2df7147ead3b16bf723627bccf0fd049'}
    for p,h in packs.items():verify_pkg(W/p,h)
    old=ledger(pin(P/'BASE-STAGE-SHA256.txt',BASE))
    idle=ledger(pin(P/'FINAL-STAGE-SHA256.txt',IDLE))
    daa=ledger(pin(D/'SUCCESSOR-STAGE-SHA256.txt',DAA))
    time=ledger(pin(T/'PROPOSED-PURE-SHA256.txt',TIMING))
    time_native=ledger(pin(T/'PROPOSED-NATIVE-SHA256.txt',TIMING_NATIVE))
    assert old.keys()==idle.keys()==daa.keys()==time.keys() and len(old)==475
    idle_paths={n for n in old if old[n]!=idle[n]}
    assert idle_paths=={'dual/entry.blood','dual/configured_binding.blood','dual/state.blood','dual/state_tests.blood'}
    daa_paths={n for n in daa if idle[n]!=daa[n]}
    assert daa_paths=={'rpc-lab/package.blood','rpc-lab/protocol.blood'}
    time_patch=patches((T/'PROPOSED-STAGE.diff').read_bytes())
    empty_patch=patches((E/'PROPOSED-STAGE.diff').read_bytes())
    assert set(time_patch)=={'dual/entry.blood','dual/state_tests.blood'}
    assert set(empty_patch)=={'dual/state.blood','dual/state_tests.blood'}
    assert not daa_paths&(set(time_patch)|set(empty_patch))
    assert set(time_patch)&set(empty_patch)=={'dual/state_tests.blood'}
    parent={};time_data={};empty_data={};new={}
    for n,z in old.items():
        b=pin(S/n,z)
        if n in idle_paths:b=pin(P/'overlay'/n,idle[n])
        t=replay(b,time_patch[n],time[n]) if n in time_patch else b
        e=replay(b,empty_patch[n]) if n in empty_patch else b
        if n in empty_patch:assert e==pin(E/'overlay'/n,sha(e))
        time_data[n]=t;empty_data[n]=e
        if n in daa_paths:b=pin(D/'overlay'/n,daa[n])
        assert sha(b)==daa[n];parent[n]=b
        if n in time_patch and n in empty_patch:
            # Two independent test-only append hunks from the exact common parent.
            # Keep both in fixed order: existing 6, timing boundary, empty RPC.
            assert t.startswith(b) and e.startswith(b)
            assert t[len(b):].count(b'\ntest "')==1
            assert e[len(b):].count(b'\ntest "')==1
            new[n]=t+e[len(b):]
        elif n in time_patch:new[n]=t
        elif n in empty_patch:new[n]=e
        else:new[n]=b
    assert {n:sha(b)for n,b in time_data.items()}==time
    assert sha(serialize({n:sha(b)for n,b in empty_data.items()}))==EMPTY
    assert sum(map(len,parent.values()))==9178497
    n='dual/timing_native_tests.blood'
    nt=pin(T/'timing_native_tests.blood',time_native[n])
    assert {k:sha(v)for k,v in time_data.items()}|{n:sha(nt)}==time_native
    assert sum(len(re.findall(rb'(?m)^test "',v)) for n,v in new.items() if n.startswith('dual/') and n.endswith('.blood'))==8
    changes={n for n in new if new[n]!=parent[n]}
    assert changes=={'dual/entry.blood','dual/state.blood','dual/state_tests.blood'}
    assert len(new)==475
    pure={n:sha(v)for n,v in new.items()}
    native=pure|{'dual/timing_native_tests.blood':sha(nt)}
    # Exact source-supplied verifier -> timing -> cleanup -> new missing-method cases.
    v=pin(P/'overlay/verify.py','a21efc01fdf9bb6a67c54b5f3fb797a4a4f8930365483f99ac9e025d30375263')
    v1=replay(v,patches((T/'PROPOSED-VERIFIER.diff').read_bytes())['verify.py'],'b6ea2f8350041578a5dc673e3a819965dff7b9d6f24b5789d76f0e6914d134b2')
    v2=replay(v1,patches((C/'CLEANUP-VERIFIER.diff').read_bytes())['verify.py'],'dacde54b16c74e0d1c4df9b813f24148bf02c0a11eae771524f8b37bb262d663')
    vc=v2.decode()
    vc=replace(vc,' def exchange(version,requested,recover=False,client_version=None,prepeer=None):', ''' # Only outer request ids; no actual RPC payload/method field.
 missing_envelopes={'missing-id-nonzero':'a80601','missing-id-zero':'a80600'}
 def exchange(version,requested,recover=False,client_version=None,prepeer=None,active_missing=None):
  assert active_missing is None or (active_missing in missing_envelopes and prepeer is None)
  assert prepeer is None or prepeer in ('probe','deny') or prepeer in missing_envelopes''')
    vc=replace(vc,'''    else:
     assert prepeer=='deny'
     block=next(x for x in wire['rpc'] if x['name']=='genesis_header')
     _,idle,_=dual.query(env,home,rp,'prepeer-denied',[block['request']],12)
     assert idle==[]''','''    elif prepeer=='deny':
     block=next(x for x in wire['rpc'] if x['name']=='genesis_header')
     _,idle,_=dual.query(env,home,rp,'prepeer-denied',[block['request']],12)
     assert idle==[]
    else:
     # Exact malformed status3, no framed message. This terminal RPC
     # consumes the existing idle slot; only one active slot remains.
     _,idle,_=dual.query(env,home,rp,'prepeer-'+prepeer,[missing_envelopes[prepeer]],3)
     assert idle==[]''')
    vc=replace(vc,'''   _,reply,digest=dual.query(env,home,rp,'active-'+version,[x['request']for x in wire['rpc']]+[wire['peer_query']],0);assert reply[:-1]==[bytes.fromhex(x['response'])for x in wire['rpc']];active=dual.inspect_peer(protoc,reply[-1],'native',int(client_version))''','''   if active_missing is None:
    _,reply,digest=dual.query(env,home,rp,'active-'+version,[x['request']for x in wire['rpc']]+[wire['peer_query']],0);assert reply[:-1]==[bytes.fromhex(x['response'])for x in wire['rpc']];active=dual.inspect_peer(protoc,reply[-1],'native',int(client_version))
    fixed_replies=len(wire['rpc']);peer_decoded=active['decoded_with_independent_protoc']
   else:
    # Peer-first, already matched Pong. This terminal malformed active
    # request consumes slot 1. The ordinary post-peer empty roster is slot 2.
    _,reply,digest=dual.query(env,home,rp,'active-'+version+'-'+active_missing,[missing_envelopes[active_missing]],3)
    assert reply==[]
    fixed_replies=0;peer_decoded=False''')
    vc=replace(vc,'''pong=True,exact_rpc_replies=len(wire['rpc']),rpc_sha256=digest,post_empty_sha256=postdigest,peer_decoded=active['decoded_with_independent_protoc'],clean_shutdown=True)''','''pong=True,exact_rpc_replies=fixed_replies,rpc_sha256=digest,post_empty_sha256=postdigest,peer_decoded=peer_decoded,clean_shutdown=True)''')
    vc=replace(vc,''' assert idle_ok['post_empty_sha256'] is None and idle_deny['post_empty_sha256'] is None
 final=status();''',''' assert idle_ok['post_empty_sha256'] is None and idle_deny['post_empty_sha256'] is None
 # Full explicit-zero/nonzero matrix in both protocol versions and phases.
 # Every malformed terminal request gets its own service; never retry on
 # that stream or open a third RPC connection.
 missing_rows=[]
 for version in ('10','11'):
  for label,payload in missing_envelopes.items():
   pre=exchange(version,(0,0),prepeer=label)
   assert pre['pong'] and pre['peer_decoded'] and pre['exact_rpc_replies']==13 and pre['post_empty_sha256'] is None and pre['clean_shutdown']
   missing_rows.append(dict(protocol=version,phase='prepeer',label=label,payload=payload,grpc_status=3,response_messages=0,pong=True,subsequent_fixed_replies=13,active_roster_decoded=True,post_empty_verified=False,rpc_slots_used=2,third_rpc_opened=False,clean_shutdown=True))
   active=exchange(version,(0,0),active_missing=label)
   assert active['pong'] and not active['peer_decoded'] and active['exact_rpc_replies']==0 and active['post_empty_sha256'] is not None and active['clean_shutdown']
   missing_rows.append(dict(protocol=version,phase='active',label=label,payload=payload,grpc_status=3,response_messages=0,pong=True,subsequent_fixed_replies=0,active_roster_decoded=False,post_empty_verified=True,rpc_slots_used=2,third_rpc_opened=False,clean_shutdown=True))
 assert len(missing_rows)==8
 final=status();''')
    # The new matrix reuses the old two-child exchange. Make its cleanup
    # unconditional too; unchanged normal successful protocol behavior.
    vc=replace(vc,'  finally:probe.terminate(peer);probe.terminate(s)\n # Strictly local bounded reads:', '''  finally:
   try:probe.terminate(peer)
   finally:probe.terminate(s)
 # Strictly local bounded reads:''')
    vc=replace(vc,"dict(timing_cases=[slow,late],prepeer_groups=","dict(timing_cases=[slow,late],missing_method_cases=missing_rows,prepeer_groups=")
    vc=replace(vc,"exact independent RPC replies, 2 new cooperative timing refusals',flush=True)","exact independent RPC replies, 2 new cooperative timing refusals, 8 missing-method refusals',flush=True)")
    vv=vc.encode();ast.parse(vv)
    wrapper=pin(C/'verify_timing_pinned_listener.py','470809a18b4ab6418f2609ec7152887fec617563499049964fa66e480fb28f3b').decode()
    wrapper=replace(wrapper,"assert sha(patched)=='dacde54b16c74e0d1c4df9b813f24148bf02c0a11eae771524f8b37bb262d663'",f"assert sha(patched)=='{sha(vv)}'")
    ast.parse(wrapper)
    out=dict(status='SOURCE_ONLY_ALL_NEW_GATES_UNRUN',main=MAIN,input_packages=packs,
      historical_base_ledger_sha256=BASE,idle_ledger_sha256=IDLE,daa_ledger_sha256=DAA,
      timing_pure_ledger_sha256=TIMING,timing_native_ledger_sha256=TIMING_NATIVE,missing_method_ledger_sha256=EMPTY,
      source_files_pure=len(pure),source_files_native=len(native),source_bytes_pure=sum(map(len,new.values())),
      source_bytes_native=sum(map(len,new.values()))+len(nt),pure_ledger_sha256=sha(serialize(pure)),native_ledger_sha256=sha(serialize(native)),
      unchanged_vs_verified_daa=len(parent)-len(changes),overlap_resolution='one shared append-only test path; retain both byte-exact suffixes, timing then missing method',
      changed_paths={n:{'before':daa[n],'after':pure[n]}for n in sorted(changes)},added_native_path={n:sha(nt)},
      corrected_timing_verifier_sha256=sha(v2),composed_verifier_sha256=sha(vv),composed_wrapper_sha256=sha(wrapper.encode()),
      proposed_vm_tests=8,proposed_native_tests=9,compiler_executed=False,public_network=False,actual_socket_tests=0,
      current_admission=False,hard_wall_deadline_claim=False)
    return out,parent,new,nt,v2,vv,wrapper.encode()
def main():
    out,parent,new,nt,v2,vv,wrapper=compose(W)
    # Only new packet paths, never the canonical repository or prior receipts.
    overlay=H/'overlay';overlay.mkdir(exist_ok=True)
    p=out['changed_paths']
    for n in p:
        f=overlay/n;f.parent.mkdir(exist_ok=True,parents=True);f.write_bytes(new[n])
    (overlay/'dual/timing_native_tests.blood').write_bytes(nt)
    d=b''.join(diff(parent[n],new[n],n)for n in sorted(p))
    for n,hunk in patches(d).items():assert replay(parent[n],hunk)==new[n]
    (H/'COMPOSED-STAGE.diff').write_bytes(d)
    (H/'COMPOSED-PURE-SHA256.txt').write_bytes(serialize({n:sha(v)for n,v in new.items()}))
    (H/'COMPOSED-NATIVE-SHA256.txt').write_bytes(serialize({n:sha(v)for n,v in new.items()}|{'dual/timing_native_tests.blood':sha(nt)}))
    (H/'MISSING-VERIFIER.diff').write_bytes(diff(v2,vv,'verify.py'))
    (overlay/'verify.py').write_bytes(vv)
    (H/'verify_composed_pinned_listener.py').write_bytes(wrapper)
    (H/'COMPOSITION.json').write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps(out,indent=2))
if __name__=='__main__':main()
