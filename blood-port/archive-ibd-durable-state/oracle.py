#!/usr/bin/env python3
"""Independent exact source/wire/disk oracle; no Blood output used.

Original public Rusty Kaspa v2.3.0 Custom450 archive, independent point206
coinbase state and original row320 typed receipt. Standard-library MuHash and
prior physical KBBSH001/KBBREDO1/KBP10DB!/KBPWAL01 formats. Archival only.
"""
import argparse, gzip, hashlib, json, pathlib, runpy, struct, sys, zlib

H = pathlib.Path(__file__).resolve().parent
P = H.parent
A = P.parent / 'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
SHA_ARCHIVE = 'b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
def sha(b): return hashlib.sha256(b).hexdigest()
def h(b): return hashlib.sha256(b).digest()
def le(n, size=8): return n.to_bytes(size, 'little')
hx = bytes.fromhex
def crc(x): return le(zlib.crc32(x) & 0xffffffff, 4)
def seal(x): return x + crc(x)

# Exact MuHash3072 field and ChaCha20 expansion as pinned crypto/muhash/src/lib.rs.
# This independent arithmetic is also covered by original upstream test vectors
# in utxo-commitment/generate_fixtures.py; check known empty digest here.
FIELD = (1 << 3072) - 1103717
MOD = (1 << 32) - 1
def rot(a, n): return ((a << n) | (a >> (32 - n))) & MOD
def chacha(key, counter):
    orig = list(struct.unpack('<4I', b'expand 32-byte k')) + list(struct.unpack('<8I', key)) + [counter & MOD,counter >> 32,0,0]
    x = orig.copy()
    def q(a,b,c,d):
        x[a]=(x[a]+x[b])&MOD; x[d]=rot(x[d]^x[a],16)
        x[c]=(x[c]+x[d])&MOD; x[b]=rot(x[b]^x[c],12)
        x[a]=(x[a]+x[b])&MOD; x[d]=rot(x[d]^x[a],8)
        x[c]=(x[c]+x[d])&MOD; x[b]=rot(x[b]^x[c],7)
    for _ in range(10):
        q(0,4,8,12);q(1,5,9,13);q(2,6,10,14);q(3,7,11,15)
        q(0,5,10,15);q(1,6,11,12);q(2,7,8,13);q(3,4,9,14)
    return struct.pack('<16I', *((a+b)&MOD for a,b in zip(x,orig)))
def domain(key, data): return hashlib.blake2b(data,key=key,digest_size=32).digest()
def muhash(rows):
    m=1
    for row in rows:
        key=domain(b'MuHashElement',row)
        element=int.from_bytes(b''.join(chacha(key,n) for n in range(6)),'little') % FIELD
        m=m*element % FIELD
    return domain(b'MuHashFinalize',le(m,384)).hex()
def header_fields(wire):
    off=10
    for _ in range(int.from_bytes(wire[2:10],'little')):
        n=int.from_bytes(wire[off:off+8],'little'); off+=8+32*n
    return domain(b'BlockHash',wire).hex(),wire[off+64:off+96].hex(),wire[off+32:off+64].hex()
def canonical_row(a):
    script=hx(a['script'])
    assert a.get('covenant') is None and a.get('covenant_id') is None
    return hx(a['id'])+struct.pack('<IQQBHQ',a['index'],a['daa'],a['value'],a['coinbase'],a['version'],len(script))+script
def physical(row):
    assert len(row)>=63
    tx=row[:32];ix,daa,amt,coin,vers,ln=struct.unpack('<IQQBHQ',row[32:63]);script=row[63:]
    assert len(script)==ln and coin in (0,1)
    key=b'\x1b'+tx+le(ix,max(1,(ix.bit_length()+7)//8))
    val=struct.pack('<QHQ',amt,vers,ln)+script+struct.pack('<QB',daa,coin)+b'\0'
    return tx[0]>>4,key,val
def emit(rows):
    return b''.join(le(len(k),2)+le(len(v),4)+k+v for k,v in sorted(rows.items()))
def image(rows,rev):
    return seal(b'KBP10DB!'+b'\x01'+le(rev)+le(len(rows),4)+emit(rows))
def redo(old,new,rev):
    a=image(old,max(0,rev-1)); b=image(new,rev)
    wal=seal(b'KBPWAL01'+le(max(0,rev-1))+crc(a[:-4]))
    rem={k:v for k,v in old.items() if new.get(k)!=v}
    add={k:v for k,v in new.items() if old.get(k)!=v}
    if rev:
        payload=le(rev-1)+le(rev)+crc(a[:-4])+crc(b[:-4])+le(len(rem),2)+le(len(add),2)+le(len(b),4)+emit(rem)+emit(add)+b
        frame=seal(seal(b'FRM1'+le(len(payload),4))+payload)
        wal+=bytes(y for x in frame for y in (0xa0|(x>>4),0xa0|(x&15)))
    return b'KBBREDO1'+le(len(a),4)+le(len(wal),4)+a+wal, b, len(rem),len(add)
def state_inputs():
    assert sha(A.read_bytes())==SHA_ARCHIVE
    assert muhash([])=='544eb3142c000f0ad2c76ac41f4222abbababed830eeafee4b6dc56b52d5cac0'
    # Independently derive exact point206 canonical rows from original blocks
    # and prior public coinbase acceptance ledger; reuse generator in --check
    # mode (no output file mutation).
    gen=P/'archive-pruning-body-authority/generate.py'
    args=sys.argv;sys.argv=[str(gen),'--check']
    try: prior=runpy.run_path(str(gen))
    finally: sys.argv=args
    low=prior['rows']
    high_receipt=P/'historical-transaction-replay-later/source-receipt.json'
    high0=json.loads(high_receipt.read_text())['Custom450']['steps']['320']
    high=[canonical_row(r) for r in high0['rows']]
    trace=P/'archive-context-windows/source-receipt.json'
    ctx=json.loads(trace.read_text())['source_rows']
    base_receipt=P/'archive-ibd-proof-backed-replay/VERIFICATION.json'
    proof=json.loads(base_receipt.read_text())['report']
    with gzip.open(A,'rt') as f:
        config=json.loads(next(f)); blocks=[json.loads(next(f)) for _ in range(321)]
    assert config['skip_proof_of_work']
    states={}
    for row,raw,want in [(206,low,'low'),(320,high,'high')]:
        rawheader=hx(ctx[row-1]['header_preimage'])
        ident,root,seq=header_fields(rawheader)
        b=blocks[row]['header']
        assert ident==b['hash']==proof[want+'Id'] and root==b['utxoCommitment']==proof[want+'Root'] and seq==b['acceptedIdMerkleRoot']==proof[want+'Sequence']
        assert len(raw)==proof[want+'Count'] and muhash(raw)==root
        d=[{}for _ in range(16)]
        for r in raw:
            i,k,v=physical(r); assert k not in d[i];d[i][k]=v
        states[row]=dict(id=ident,root=root,sequence=seq,count=len(raw),checkpointPin=proof['lowSnapshotPin' if row==206 else 'highCheckpointPin'], groups=d,
            canonical_sorted_digest=sha(b''.join(le(len(r))+r for r in sorted(raw))))
    assert high0['header']==states[320]['id'] and high0['row_count']==states[320]['count'] and high0['root']==states[320]['root']
    files=[gen,P/'archive-pruning-body-authority/source-receipt.json',high_receipt,trace,base_receipt,P/'archive-sharded-state/generate.py',P/'archive-sharded-state/shards.blood',P/'archive-sharded-state/disk.blood']
    return states,proof,{str(x.relative_to(P)):sha(x.read_bytes())for x in files}
def build():
    states,proof,sources=state_inputs()
    prev=bytes(32);old=None;reports=[];all_objects={}
    for rev,row in enumerate((206,320,206)):
        state=states[row];g=state['groups'];entries=[];images=[];sizes=[];changes=[];objects=[]
        for i,group in enumerate(g):
            prior=group if old is None else old[i]
            obj,b,rem,add=redo(prior,group,rev)
            digest=sha(obj);name='shard-'+digest
            entries.append(le(len(group),2)+hx(digest)+le(len(obj),4))
            images.append(sha(b));sizes.append(len(obj));changes.append([rem,add]);objects.append(name)
            assert name not in all_objects or all_objects[name]==obj;all_objects[name]=obj
        raw=b'KBBSH001'+le(rev)+b'\x03'+le(row)+hx(state['id'])+hx(state['root'])+hx(state['sequence'])+le(state['count'])+prev+b''.join(entries)
        manifest=raw+h(raw);assert len(manifest)==801
        digest=sha(manifest);all_objects['manifest-'+digest]=manifest
        reports.append(dict(revision=rev,row=row,archiveScope=3,id=state['id'],root=state['root'],sequence=state['sequence'],count=state['count'],
            checkpointPin=state['checkpointPin'],proofReceipt=proof['receipt'],previous=prev.hex(),digest=digest,verifiedDiskRoot=state['root'],canonicalRows=state['count'],
            imageDigests=images,archivalOnly=True,currentAdmissionAllowed=False,activeCurrentStateWriteAllowed=False,
            shardCounts=list(map(len,g)),canonicalSortedDigest=state['canonical_sorted_digest'],objects=objects,objectBytes=sizes,diffCounts=changes))
        prev=h(manifest);old=g
    return dict(scope='actual original Custom450 archive 206→320→206 only; no current admission',archive_sha256=SHA_ARCHIVE,
        source_sha256=sources,actual_proof_receipt=proof['receipt'],source_pin=proof['sourcePin'],local_pin=proof['localPin'],transcript_pin=proof['transcriptPin'],
        events=proof['applicationEvents'],received_rows=proof['receivedRows'],generations=reports,immutable_objects={n:sha(v) for n,v in sorted(all_objects.items())}),all_objects
def main():
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args();d,_=build()
    out=json.dumps(d,indent=2,sort_keys=True)+'\n';rp=H/'oracle.json'
    if a.check: assert rp.read_text()==out
    else:rp.write_text(out)
    print('Independent exact archive IBD checkpoint oracle:',[(r['row'],r['count'],r['digest'])for r in d['generations']])
if __name__=='__main__':main()
