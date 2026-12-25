#!/usr/bin/env python3
"""Independent canonical plan review vectors for arbitrary bounded grouping
of the historical linked signature pair. No calls to Blood in the oracle."""
from pathlib import Path
import argparse, hashlib, json, re, struct, subprocess, sys, zlib
HERE=Path(__file__).resolve().parent
UP=HERE.parent/'node-state-replay-service'
subprocess.run([sys.executable,str(UP/'generate.py'),'--check'],check=True)
# Reuse independently implemented public witness / canonical image encoders,
# not actual Blood service output. Execute only definitions, no writes.
env={'__file__':str(UP/'generate.py'),'__name__':'plan_fixture_reference'}
prefix=(UP/'generate.py').read_text().split("\nrequest=b'BRSREQ001'")[0]
exec(compile(prefix,str(UP/'generate.py'),'exec'),env)
q=env['q'];cp=env['cp'];roots=env['roots'];source=env['source'];step=env['step'];snapshot=env['snapshot'];status=env['status'];dig=env['digest'];fn=env['fn_array']
manifest=env['mf']
initial=env['initial'];first=fn('first_marker_bytes');second=fn('second_marker_bytes');both=fn('both_marker_bytes')
md=[bytes(32),bytes.fromhex(manifest['chain_receipts']['first']['digest']),bytes.fromhex(manifest['chain_receipts']['second']['digest'])]
m_both=bytes.fromhex(manifest['chain_receipts']['both']['digest'])
s0=snapshot(0,0,initial);s1=snapshot(1,1,first);s2=snapshot(2,2,second);s3=snapshot(1,3,first)
s_both=snapshot(2,1,both)
z0=status(0,0,initial,s0,md[0]);z1=status(1,1,first,s1,md[1]);z2=status(2,2,second,s2,md[2]);z3=status(1,3,first,s3,md[1])
z_both=status(2,1,both,s_both,m_both)
def req(pre,idx,rev,steps):
    return b'BRSREQ001'+q(len(pre))+pre+q(rev)+cp[idx]+roots[idx]+md[idx]+q(len(steps))+b''.join(step(i) for i in steps)+q(len(steps))+b''.join(cp[i+1]+source[i] for i in steps)
r1=req(s0,0,0,[0]);r2=req(s1,1,1,[1]);rb=req(s0,0,0,[0,1])
d1=dig(b'BloodReplayIntentV1',r1);d2=dig(b'BloodReplayIntentV1',r2);db=dig(b'BloodReplayIntentV1',rb)
def parse_image(raw):
    assert raw[:9]==b'KBP10DB!\x01' and zlib.crc32(raw[:-4])==int.from_bytes(raw[-4:],'little')
    n=struct.unpack_from('<I',raw,17)[0];p=21;out={}
    for _ in range(n):
        k,v=struct.unpack_from('<HI',raw,p);p+=6
        key=raw[p:p+k];value=raw[p+k:p+k+v];p+=k+v
        out[key]=value
    assert p==len(raw)-4
    return out
def rowbytes(key,value):
    return struct.pack('<HI',len(key),len(value))+key+value
def frame(before,after,steps,maybe_reverse=False):
    old=parse_image(before);new=parse_image(after)
    remove_keys=[k for k in sorted(old) if k[0]==27 and old[k]!=new.get(k)]
    add_keys=[k for k in sorted(new) if k[0]==27 and new[k]!=old.get(k)]
    # Existing source adapter removes changed UTXOs first in key order,
    # then changed old metadata in retained witness order. In these fixtures
    # metadata old changed suffix has same order as sorted keys.
    remove_keys +=[k for k in sorted(old) if k[0]!=27 and old[k]!=new.get(k)]
    if maybe_reverse:
        add_keys += [k for k in sorted(new) if k[0]!=27 and new[k]!=old.get(k)]
    else:
        # Actual forward adapter appends each newly observed checkpoint pair
        # in source order, then top/marker. Verify complete changed-key set.
        add_keys += [k for i in steps for k in (b'\x14'+q(i+1),b'\x15'+cp[i+1])]
        add_keys += [b'\x16',b'\x1c\x01']
    assert set(add_keys)=={k for k in new if new[k]!=old.get(k)}
    assert set(remove_keys)=={k for k in old if old[k]!=new.get(k)}
    rows=b''.join(rowbytes(k,old[k]) for k in remove_keys)+b''.join(rowbytes(k,new[k]) for k in add_keys)
    rev0=struct.unpack_from('<Q',before,9)[0];rev1=struct.unpack_from('<Q',after,9)[0]
    body=struct.pack('<QQIIHHI',rev0,rev1,zlib.crc32(before[:-4]),zlib.crc32(after[:-4]),len(remove_keys),len(add_keys),len(after))+rows+after
    head=b'FRM1'+struct.pack('<I',len(body))
    raw=head+struct.pack('<I',zlib.crc32(head))+body
    raw+=struct.pack('<I',zlib.crc32(raw))
    return bytes(x for b in raw for x in [0xa0|(b>>4),0xa0|(b&15)])
def review(op,intent,before,after,new_steps,z_before,z_after):
    f=frame(before,after,new_steps,op==1)
    fd=dig(b'BloodReplayPlanFrameV1',f)
    raw=b'BRPLAN01\x01'+bytes([op])+intent+fd+q(len(z_before))+z_before+q(len(z_after))+z_after
    return fd,raw,dig(b'BloodReplayPlanReviewV1',raw)
vectors=dict(s0=s0,s1=s1,s2=s2,s3=s3,sb=s_both,z0=z0,z1=z1,z2=z2,z3=z3,zb=z_both,r1=r1,r2=r2,rb=rb,d1=d1,d2=d2,db=db)
for name,args in [
    ('first',(0,d1,s0,s1,[0],z0,z1)),
    ('second',(0,d2,s1,s2,[1],z1,z2)),
    ('inverse',(1,d2,s2,s3,[],z2,z3)),
    ('both',(0,db,s0,s_both,[0,1],z0,z_both)),
]:
    fd,raw,rd=review(*args)
    vectors[name+'_frame_digest']=fd;vectors[name+'_review']=raw;vectors[name+'_digest']=rd
text=(UP/'fixture_tests.blood').read_text().replace('namespace kaspa.node_replay_service','namespace kaspa.node_state_plan')
# Original fixture functions provide rows_0, roots, prior marker digests.
for name,raw in vectors.items():text+='\nfn v_'+name+'()->Vec<u8>{['+','.join(map(str,raw))+']}\n'
meta=json.dumps(dict(source_sha256=manifest['source_sha256'],
    vectors={k:dict(length=len(v),sha256=hashlib.sha256(v).hexdigest(),digest=v.hex() if len(v)==32 else None) for k,v in vectors.items()}),indent=2)+'\n'
p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');args=p.parse_args()
for name,data in [('fixture_tests.blood',text),('fixture-manifest.json',meta)]:
    path=HERE/name
    if args.check:
        if path.read_text()!=data:raise SystemExit('fixture drift '+name)
    else:path.write_text(data)
print('independent separate/combined request, journal frame digests, review bytes and inverse vectors verified')
