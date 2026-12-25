#!/usr/bin/env python3
"""Actual separate native official Rust reference and Blood wire client. Only lo."""
import argparse, json, os, socket, subprocess, sys, time
from pathlib import Path
import verify_pruning as vp

def independent(protoc,oracle,frames,protocol,mode):
    tx,merkle,g,commit,ts,bits,nonce=oracle.genesis_sources();ht=oracle.header_text(merkle,commit,ts,bits,nonce);q=oracle.quote
    def canonical(raw):
        return subprocess.check_output([protoc,f'-I{vp.SCHEMA}','--decode=protowire.KaspadMessage','messages.proto'],input=raw)
    def expect(t):
        raw=subprocess.check_output([protoc,f'-I{vp.SCHEMA}','--encode=protowire.KaspadMessage','messages.proto'],input=t.encode('ascii'))
        return canonical(raw)
    results=[]
    if mode=='normal':
        expected=[(54,f'ibdChainBlockLocator {{blockLocatorHashes {{bytes:{q(g)}}}}}'),(43,'DoneHeaders {}')]
        if protocol==11:
            expected += [(64,f'pruningPointProofChunk {{chunk {{{ht}}} level:{v}}} response_id:71') for v in range(250,-1,-1)]
            expected += [(65,'pruningPointProofChunksEnd {} response_id:71')]
        expected += [(25,'pruningPointUtxoSetChunk {}'),(34,'donePruningPointUtxoSetChunks {}'),(27,'unexpectedPruningPoint {}'),(27,'unexpectedPruningPoint {}')]
        assert len(frames)==len(expected),(len(frames),len(expected))
        for (field,raw),(f,t) in zip(frames,expected):
            assert field==f and canonical(raw)==expect(t),(field,f,canonical(raw)[:150])
            # Record actual exact bytes observed, plus independent semantic match.
            results.append({'field':field,'wire_sha256':vp.sha(raw),'wire_hex':raw.hex(),'protoc_semantic_match':True})
    else:
        for field,raw in frames:
            decoded=canonical(raw)
            if mode=='trusted-genesis' and field==47:
                assert decoded==expect(f'pruningPoints {{headers {{{ht}}}}} response_id:73')
            else:assert field==22 and b'reject {' in decoded,(field,decoded)
            results.append({'field':field,'wire_sha256':vp.sha(raw),'wire_hex':raw.hex(),'protoc_decoded':decoded.decode()})
    return results

def run_case(ref,iso,oracle,a,protocol,mode,check):
    home=a.run_root/f'case-v{protocol}-{mode}';env=iso.isolated_env(home)
    with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    flags=['--testnet','--netsuffix=10','--outpeers=0','--maxinpeers=1','--nodnsseed','--disable-upnp','--nogrpc',f'--listen=127.0.0.1:{port}','--appdir',str(home/'data'),'--nologfiles','--async-threads=2','--ram-scale=0.1','--loglevel=debug']
    check();node=None;client=None;stdout=b'';stderr=b'';rc=None;stop_rc=None;ready=False;failure=None;before=time.monotonic();elapsed=0
    logfile=home/'reference.log'
    with logfile.open('wb') as log:
        try:
            node=subprocess.Popen([str(a.reference_bin),*flags],env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            end=time.monotonic()+20
            while time.monotonic()<end:
                check()
                if node.poll() is not None:raise RuntimeError('reference exited before ready')
                if logfile.stat().st_size>ref.MAX_LOG:raise RuntimeError('reference log cap')
                if ref.listening_port(port):ready=True;break
                time.sleep(.1)
            if not ready:raise RuntimeError('reference readiness timeout')
            check();before=time.monotonic()
            client=subprocess.Popen([str(a.client_bin),str(port),str(protocol),mode],env=env,cwd=home,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
            stdout,stderr=client.communicate(timeout=70);elapsed=time.monotonic()-before;rc=client.returncode
            assert node.pid!=client.pid and len(stdout)+len(stderr)<1024*1024
            if rc!=0 or stderr:raise RuntimeError(f'client exit {rc}; {stderr.decode(errors="replace")}')
            check();assert ref.listening_port(port)
            time.sleep(.25)
        except (AssertionError,RuntimeError,subprocess.TimeoutExpired) as e:failure=str(e)
        finally:
            if client is not None and client.poll() is None:ref.stop(client)
            if node is not None:stop_rc=ref.stop(node)
            check()
    lines=logfile.read_text(errors='replace').splitlines();text=stdout.decode(errors='replace');parts=text.splitlines()
    required=['Registered' if False else 'Registering p2p flows for peer',f'for protocol version {protocol}']
    flags_ok=any(all(x in l for x in required) for l in lines) and any(f'P2P Server starting on: 127.0.0.1:{port}' in l for l in lines) and any('Kaspad has stopped' in l for l in lines) and any('got ping request with nonce 271' in l for l in lines)
    marker=f'LOCAL WIRE REVIEW COMPLETE {protocol} {mode} current_admission=false'
    denial={'smt-genesis':'cannot export SMT metadata: pruning point is genesis','trusted-genesis':'local pruning point is genesis','v10-proof':'pruning-proof IBD requires P2P protocol v11 or later'}
    matched=[];observed=[]
    try:
        assert failure is None and stop_rc==0 and ready and flags_ok and marker in parts and f'HANDSHAKE PASS protocol={protocol} pong=271' in parts
        frames=[]
        for line in parts:
            if line.startswith('FRAME '):_,field,raw=line.split(' ',2);frames.append((int(field),bytes.fromhex(raw)))
        if mode=='normal':
            assert any('Received RequestHeaders:' in l for l in lines)
            assert 'WRONG POINT UTXO=refused SMT=refused' in parts
            assert any('UTXO COMPLETE count=0 root=' in l and 'import=false' in l for l in parts)
            if protocol==11:
                assert 'PROOF COMPLETE levels=251 refs=251 unique=1 import=false' in parts
                assert any('Built headers proof with overall 251 headers (1 unique)' in l for l in lines)
                assert any('Sent pruning point proof' in l for l in lines)
            assert any('Retrieved 0 UTXOs for pruning point' in l for l in lines)
            matched=[l for l in lines if any(s in l for s in ['Received RequestHeaders:','Built headers proof with overall','Sent pruning point proof','Retrieved 0 UTXOs for pruning point','Finished sending UTXOs for pruning point'])]
        else:
            # Only exact Rust flow error plus actual handshake + no accepted
            # state is proof; an unrelated timeout cannot satisfy this gate.
            matched=[l for l in lines if denial[mode] in l]
            assert matched and elapsed<20,(mode,elapsed,matched)
            assert any('REFERENCE ' in l for l in parts) or any(f==22 for f,_ in frames)
        observed=independent(a.protoc,oracle,frames,protocol,mode)
    except (AssertionError,ValueError,subprocess.CalledProcessError) as e:
        failure=failure or f'wire/reference oracle validation failed: {e}'
    row={'protocol':protocol,'mode':mode,'port':port,'node_pid':node.pid if node else None,'client_pid':client.pid if client else None,'node_rc':stop_rc,'client_rc':rc,'elapsed_sec':round(elapsed,3),'independent_reference_witnesses':matched,'actual_frames':observed,'client_markers':[l for l in parts if not l.startswith('FRAME ')], 'no_current_admission':True,'error':failure,'passed':failure is None}
    if failure: print('FAILED',mode,protocol,failure,'client-tail',parts[-10:],'reference-tail', '\n'.join(lines[-28:]),file=sys.stderr,flush=True)
    else: print(f'actual independent Rust v{protocol} {mode}: {len(observed)} exact application frames; reference witness verified',flush=True)
    return row

def main():
    p=argparse.ArgumentParser()
    for k in ['reference-bin','client-bin','run-root','receipt']:p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--outer-namespace',required=True);p.add_argument('--protoc',required=True);a=p.parse_args()
    iso,ref,oracle=vp.pinned(False)
    assert os.getpid()==1 and a.reference_bin.stat().st_size==ref.BIN_SIZE and ref.h(a.reference_bin)==ref.BIN_SHA
    isolation,check=iso.activate(a.outer_namespace)
    try:os.sched_setaffinity(0,set(sorted(os.sched_getaffinity(0))[:2]))
    except (OSError,AttributeError):pass
    receipt={'scope':'actual separate checksum-pinned official reference native h2c genesis pruning proof/UTXO, no live/public peers or acceptance; no real non-genesis SMT/trusted data', 'isolation':isolation,'reference':ref.ref_metadata(a.reference_bin,a.run_root/'metadata-home'),'rust_archive_sha256':ref.ZIP_SHA,'rust_binary_sha256':ref.BIN_SHA,'client_native_sha256':ref.h(a.client_bin),'client_native_bytes':a.client_bin.stat().st_size,'cases':[]}
    for protocol,mode in [(11,'normal'),(10,'normal'),(11,'smt-genesis'),(11,'trusted-genesis'),(10,'v10-proof')]:
        receipt['cases'].append(run_case(ref,iso,oracle,a,protocol,mode,check))
    capture=json.loads((vp.D/'ACTUAL-GENESIS-PROOF.json').read_text())
    c=receipt['cases'][0];expected=capture['frames']
    assert c['passed'] and [x for x in c['actual_frames'] if x['field'] in (64,65,25,34)]==expected,'actual configured genesis capture must remain byte-identical'
    receipt['actual_genesis_capture_sha256']=vp.sha((vp.D/'ACTUAL-GENESIS-PROOF.json').read_bytes())
    receipt['configured_genesis_capture_reproduced_byte_identical']=True
    refused=json.loads((vp.D/'ACTUAL-GENESIS-REFUSALS.json').read_text())
    for expected in refused['cases']:
        c=next(v for v in receipt['cases'] if v['protocol']==expected['protocol'] and v['mode']==expected['mode'])
        assert c['passed'] and c['actual_frames']==expected['actual_frames'] and any(expected['exact_reference_reason'] in l for l in c['independent_reference_witnesses']),'actual official reference refusal capture mismatch'
    receipt['actual_genesis_refusals_sha256']=vp.sha((vp.D/'ACTUAL-GENESIS-REFUSALS.json').read_bytes())
    receipt['configured_genesis_refusals_reproduced_byte_identical']=True
    check();receipt['isolation']['pid_namespace_init']=os.getpid();receipt['isolation']['reverified_after_all_children']=True
    receipt.update(actual_public_network=False,active_utxo_import=False,current_admission=False,state_synchronized=False)
    a.receipt.write_text(json.dumps(receipt,indent=2)+'\n')
    return 0 if all(r['passed'] for r in receipt['cases']) else 1
if __name__=='__main__':raise SystemExit(main())
