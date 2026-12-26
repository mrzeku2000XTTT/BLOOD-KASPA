#!/usr/bin/env python3
"""Actual live-created archived high-state read-only local query oracle."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,struct,subprocess,sys,time
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
le=lambda n,k:int(n).to_bytes(k,'little')
def load(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
def tree(prefix):
    out={}
    for f in prefix.parent.glob(prefix.name+'-*'):
        assert f.is_file() and not f.is_symlink();out[f.name[len(prefix.name)+1:]]=f.read_bytes()
    return out
def hb(b):return hashlib.sha256(b).digest()
def query_tape(proof,state,qs):
    b=b'KBAQR001'+bytes.fromhex(proof)+bytes.fromhex(state)+le(len(qs),2)
    return b+b''.join(q for q in qs)
def lookup(id,index):return b'\x02'+bytes.fromhex(id)+le(index,4)
def page(offset,limit):return b'\x03'+le(offset,4)+le(limit,2)
def physical_key(a):return bytes.fromhex(a['transactionId'])+le(a['index'],max(1,(a['index'].bit_length()+7)//8))
def native_row(a):return dict(transactionId=a['id'],index=a['index'],amountSompi=a['value'],scriptVersion=a['version'],script=a['script'],daaScore=a['daa'],coinbase=a['coinbase'],covenantId=a.get('covenant_id'))
def row_preimage(r):
    b=bytes.fromhex(r['script'])
    return bytes.fromhex(r['transactionId'])+struct.pack('<IQQBHQ',r['index'],r['daaScore'],r['amountSompi'],r['coinbase'],r['scriptVersion'],len(b))+b+(bytes.fromhex(r['covenantId']) if r['covenantId'] else b'')
def main():
    ap=argparse.ArgumentParser()
    for n in ('exe','live-capture','live-receipt','proof-prefix','state-prefix','source','plan','local','out'):ap.add_argument('--'+n,type=Path,required=True)
    ap.add_argument('--outer-network-namespace',required=True);a=ap.parse_args()
    net=os.readlink('/proc/self/ns/net');interfaces=[x.split(':')[0].strip()for x in Path('/proc/net/dev').read_text().splitlines()[2:]]
    assert net!=a.outer_network_namespace and interfaces==['lo']
    exe,capture,receipt,p0,s0,source,plan,local,out=[getattr(a,n.replace('-','_')).resolve()for n in ('exe','live-capture','live-receipt','proof-prefix','state-prefix','source','plan','local','out')]
    assert not out.exists();out.mkdir(parents=True)
    # Exact actual live provenance and expected physical objects, using the
    # independent earlier cold checker. Pack the new actual raw capture only.
    z=load('prior_live_cold_input',P/'archive-live-state-cold-recovery/verify_cold.py')
    d,whole,proof,state,join,provenance=z.verify_input(capture,receipt)
    cold=json.loads((P/'archive-live-state-cold-recovery/VERIFICATION.json').read_text())
    assert cold['actual_live_capture_sha256']==sha(capture.read_bytes()) and cold['actual_live_transport_receipt_sha256']==sha(receipt.read_bytes())
    assert cold['exact_proof_hashes']=={n:sha(v)for n,v in sorted(proof.items())} and cold['exact_state_hashes']=={n:sha(v)for n,v in sorted(state.items())}
    assert tree(p0)==proof and tree(s0)==state
    inputs={str(v):sha(v.read_bytes())for v in (exe,capture,receipt,source,plan,local)}
    assert inputs[str(source)]==d['source_pin'] and inputs[str(plan)]==d['trust_plan_pin'] and inputs[str(local)]==d['local_pin']
    rawfile=out/'actual-live-combined.bin';rawfile.write_bytes(whole)
    wrong=out/'wrong-combined.bin';b=bytearray(whole);b[-1]^=1;wrong.write_bytes(b)
    # Exact typed accepted-past rows independently reconstructed earlier
    # directly from original public header/body source. Rebuild MuHash in
    # Python independently and compare original header root.
    sr=P/'historical-transaction-replay-later/source-receipt.json';raw=json.loads(sr.read_text())['Custom450']['steps']['320']
    rows=sorted([native_row(r)for r in raw['rows']],key=physical_key);total=len(rows)
    assert total==422==raw['row_count'] and len(set(physical_key(r)for r in rows))==total
    sd=load('prior_physical_state_oracle',P/'archive-ibd-durable-state/oracle.py')
    assert sd.muhash([row_preimage(r)for r in rows])==raw['root']==join['state']['verifiedDiskRoot']
    context=dict(identity=join['identity'],proofGeneration=join['proofGeneration'],stateGeneration=join['state']['digest'],row=320,revision=1,
                 blockId=join['state']['id'],root=join['state']['root'],sequence=join['state']['sequence'],totalRows=422,archivalOnly=True,
                 currentAdmissionAllowed=False,currentSpendabilityKnown=False)
    pg,sg=context['proofGeneration'],context['stateGeneration']
    status=dict(kind='status',**context,bodyReceipt=join['bodyReceipt'],wholePin=join['wholePin'],checkpointPin=join['state']['checkpointPin'])
    by_key={(r['transactionId'],r['index']):r for r in rows}
    duplicates=next((r,s)for r,s in zip(rows,rows[1:])if r['transactionId']==s['transactionId'])
    absent_id='ff'*32;assert all(r['transactionId']!=absent_id for r in rows)
    requests=[(rows[0]['transactionId'],rows[0]['index']),(rows[-1]['transactionId'],rows[-1]['index']),
              (rows[total//2]['transactionId'],rows[total//2]['index']),*((r['transactionId'],r['index'])for r in duplicates),
              (duplicates[0]['transactionId'],0xffffffff),(absent_id,0)]
    assert by_key.get(requests[-2])is None and by_key.get(requests[-1])is None
    qs=[b'\x01'];expected=[status]
    for id,index in requests:
        qs.append(lookup(id,index));expected.append(dict(kind='lookup',**context,requestedTransactionId=id,requestedIndex=index,entry=by_key.get((id,index))))
    pstart=len(qs)
    pages=[(0,128),(128,128),(256,128),(384,128),(422,1)]
    shard_boundary=next(i for i in range(1,total)if physical_key(rows[i])[0]>>4 !=physical_key(rows[i-1])[0]>>4)
    pages.append((shard_boundary-1,3))
    for off,lim in pages:
        qs.append(page(off,lim));r=rows[off:off+lim];end=off+len(r)
        expected.append(dict(kind='page',**context,offset=off,returned=len(r),nextOffset=None if end==total else end,entries=r))
    tape=query_tape(pg,sg,qs);request=out/'queries.bin';request.write_bytes(tape)
    def clone(name,pf,sf):
        folder=out/name;folder.mkdir();pp=folder/'proof';sp=folder/'state'
        for prefix,files in ((pp,pf),(sp,sf)):
            for n,b in files.items():(folder/(prefix.name+'-'+n)).write_bytes(b)
        return pp,sp
    pp,sp=clone('readonly-live-created-copy',proof,state)
    log=[];started=time.monotonic()
    def run(qfile=request,positive=False,error=None,code=2,pfx=pp,sfx=sp,wire=rawfile,flag='--archive-skip-pow-only',case=None):
        before=(tree(pfx),tree(sfx));t=time.monotonic()
        x=subprocess.run([str(exe),'query',str(pfx),str(sfx),str(source),str(plan),str(local),str(wire),sha(wire.read_bytes()),str(qfile),flag],
            stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=600)
        if positive:
            assert x.returncode==0 and not x.stderr,(x.returncode,x.stdout[:500],x.stderr)
            found=[json.loads(l)for l in x.stdout.splitlines()];assert found==expected,[(i,v.get('kind'),e.get('kind'))for i,(v,e)in enumerate(zip(found,expected))if v!=e][:5]
            q=dict(case=case,code=0,results=len(found),stdout_sha256=sha(x.stdout.encode()))
            (out/'actual-readonly-results.jsonl').write_text(x.stdout)
            allrows=[r for p in found[pstart:pstart+4]for r in p['entries']]
            assert allrows==rows and len(allrows)==422 and sd.muhash([row_preimage(r)for r in allrows])==raw['root']
            q['actual_paged_rows']=len(allrows);q['independent_paged_MuHash']=raw['root'];q['raw_sorted_rows_digest']=sha(b''.join(row_preimage(r)for r in allrows))
        else:
            assert x.returncode==code and not x.stdout and (error is None or x.stderr.strip()==error),(case,x.returncode,x.stdout[:400],x.stderr)
            q=dict(case=case,code=code,refusal=x.stderr.strip() or 'argument refusal')
        assert before==(tree(pfx),tree(sfx)),(case,'read-only caller mutated storage')
        q.update(proof_files_unchanged=len(before[0]),state_files_unchanged=len(before[1]),elapsed_seconds=round(time.monotonic()-t,3));log.append(q);print(q,flush=True)
    run(positive=True,case='one native read-only batch: status, seven outpoints, full422 pages and cross-shard boundary')
    # Independent cold replay of same validated actual snapshot, deterministic
    # byte-identical JSON is checked against all independent row expectations.
    run(positive=True,case='second cold native exact same query batch')
    def bad(name,b,error='Query'):
        f=out/(name+'.bin');f.write_bytes(b);run(qfile=f,error=error,case=name)
    bad('wrong-proof-generation',query_tape('11'*32,sg,[b'\x01']),'ProofGeneration')
    bad('wrong-state-generation',query_tape(pg,'22'*32,[b'\x01']),'StateGeneration')
    bad('page-out-of-bounds',query_tape(pg,sg,[b'\x01',page(423,1)]),'Page') # no partial status output
    bad('zero-page-size',query_tape(pg,sg,[page(0,0)]))
    bad('oversized-page',query_tape(pg,sg,[page(0,129)]))
    bad('aggregate-page-budget',query_tape(pg,sg,[page(0,128)]*9))
    bad('query-count-limit',query_tape(pg,sg,[b'\x01']*33))
    bad('query-truncated',tape[:-1])
    bad('query-trailing',tape+b'\x00')
    bad('query-unknown-tag',query_tape(pg,sg,[b'\x09']))
    run(wire=wrong,error='Whole',case='mutated actual live whole file refuses')
    run(flag='--current',code=3,case='current mode refusal')
    q,t=clone('corrupt-trusted',proof,state);f=q.parent/(q.name+'-stage-'+d['stage_digests'][1]);w=bytearray(f.read_bytes());w[-1]^=1;f.write_bytes(w)
    run(pfx=q,sfx=t,error='Bundle',case='corrupt trusted archive provenance prevents readonly query')
    q,t=clone('old-proof-pointer',proof,state);w=b'KBPABP01'+bytes.fromhex(d['expected_phase2_proof_digest'])
    (q.parent/(q.name+'-active')).write_bytes(w+hb(w))
    run(pfx=q,sfx=t,error='ProofGeneration',case='earlier complete-trusted-only proof pointer cannot expose high snapshot')
    q,t=clone('corrupt-state',proof,state);f=t.parent/(t.name+'-'+d['state_generations'][1]['objects'][0]);w=bytearray(f.read_bytes());w[-1]^=1;f.write_bytes(w)
    run(pfx=q,sfx=t,error='StateGeneration',case='corrupt physical UTXO shard prevents readonly query')
    assert (tree(pp),tree(sp))==(proof,state) and (tree(p0),tree(s0))==(proof,state)
    assert inputs=={str(v):sha(v.read_bytes())for v in (exe,capture,receipt,source,plan,local)} and rawfile.read_bytes()==whole
    assert os.readlink('/proc/self/ns/net')==net
    rec=dict(scope='actual same-running-native live-created original archive high-state read-only native local query service, not a current balance API',
      binary_sha256=inputs[str(exe)],actual_live_capture_sha256=inputs[str(capture)],actual_live_transport_receipt_sha256=inputs[str(receipt)],
      query_tape_sha256=sha(tape),actual_query_results_sha256=sha((out/'actual-readonly-results.jsonl').read_bytes()),
      source_state_receipt_sha256=sha(sr.read_bytes()),independent_prior_physical_oracle_sha256=sha((P/'archive-one-stream-checkpoint-recovery/oracle.json').read_bytes()),
      verifier_sha256=sha(Path(__file__).read_bytes()),actual_raw_whole_sha256=sha(whole),proof_generation=pg,state_generation=sg,actual_row=320,root=raw['root'],sequence=context['sequence'],
      actual_rows=422,query_results=len(expected),actual_lookup_requests=requests,actual_page_specs=pages,shard_crossing_offset=shard_boundary,
      proof_file_hashes={n:sha(v)for n,v in sorted(proof.items())},state_file_hashes={n:sha(v)for n,v in sorted(state.items())},
      cases=log,case_count=len(log),original_live_state_and_copy_unchanged=True,original_inputs_unchanged=True,
      offline_network_namespace_distinct=True,offline_interfaces=interfaces,archival_only=True,current_admission_allowed=False,current_spendability_known=False,elapsed_seconds=round(time.monotonic()-started,3))
    (out/'verification.json').write_text(json.dumps(rec,indent=2,sort_keys=True)+'\n')
    print('PASS actual read-only archive queries, all422 original disk rows',len(log),'fresh native subprocess checks',flush=True)
if __name__=='__main__':main()
