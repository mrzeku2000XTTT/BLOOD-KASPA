#!/usr/bin/env python3
"""Independent expected typed record fields and layout predictions, not real Rust bincode or a writer."""
from pathlib import Path
import hashlib,json,sys,struct,gzip,itertools
H=Path(__file__).resolve().parent
ROOT,BRIDGE,STORE,ARCH,RUST=map(Path,sys.argv[1:])
sha=lambda x:hashlib.sha256(x).hexdigest()
hx=bytes.fromhex
le=lambda n,w=8:int(n).to_bytes(w,'little')
for l in (H/'RUST-SHA256.txt').read_text().splitlines():
 z,n=l.split('  ');assert sha((RUST/n).read_bytes())==z,n
G=json.loads((BRIDGE/'frozen-proposal/EXPECTED-GD-ROW.json').read_text());J=json.loads((BRIDGE/'frozen-proposal/EXPECTED-JOIN.json').read_text());N=json.loads((BRIDGE/'NATIVE-REVIEW.json').read_text())
assert {k for k in ('actual_status','actual_write','current_admission','physical_commit_available') if N[k]}==set()
assert N['pins']=={'gd':J['gd_row_pin'],'depth':J['depth_row_pin'],'join':J['join_pin']} or all(z in N['pins'].values() for z in (J['gd_row_pin'],J['depth_row_pin'],J['join_pin']))
actual=json.loads((STORE/'VERIFY.json').read_text())
assert actual['row211']==G['id'] and actual['all_original_store_and_source_bytes_unchanged']
r=ROOT/'blood-port/archive-context-windows/source-receipt.json'
assert sha(r.read_bytes())=='f9a979ba652f1972ac7eb6bea7d4c3c2e31a3d79c073c3f14b96fef8165ec1c4'
C=json.loads(r.read_text());P=C['frames'][210];assert P['row']==211 and P['id']==G['id']and P['bits']==G['bits']
assert P['header_parent_levels']==len(G['expanded_parents'])==7
raw_src=ROOT/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
assert sha(raw_src.read_bytes())==C['source_sha256']
with gzip.open(raw_src,'rt') as f: cfg=json.loads(next(f))
assert cfg['max_block_level']==254 and cfg['skip_proof_of_work']==True and cfg['blockrate']['ghostdag_k']==20
powb=int.from_bytes(hx(P['evaluated_pow_le']),'little')
assert powb.bit_length()==256 and P['pow_meets_target']==False
level=max(254-powb.bit_length(),0);assert level==P['block_level']==0
# Independently compare original target compact decode; this is not mining.
exp=G['bits']>>24;m=G['bits']&0x7fffff
tgt=m<<(8*(exp-3)) if exp>=3 else m>>(8*(3-exp))
assert powb>tgt
a=ARCH.read_bytes();assert sha(a)=='6433399f4bb735394818ce02a6cd92453231846e7685a72791a26cb9398abf25'
i=16
for j in range(212):
 bid=a[i:i+32];n=int.from_bytes(a[i+32:i+40],'little');pre=a[i+40:i+40+n];i+=40+n
 assert hashlib.blake2b(pre,key=b'BlockHash',digest_size=32).digest()==bid
assert bid.hex()==G['id'] and len(pre)==G['preimage_bytes'] and sha(pre)==G['preimage_digest']
off=10;levels=[]
for _ in range(int.from_bytes(pre[2:10],'little')):
 n=int.from_bytes(pre[off:off+8],'little');off+=8;levels.append([pre[off+32*j:off+32*j+32] for j in range(n)]);off+=32*n
assert levels==[[hx(i)for i in lev] for lev in G['expanded_parents']]
roots=[pre[off+32*j:off+32*j+32]for j in range(3)];off+=96
timestamp,bits,nonce,daa,score,wlen=struct.unpack_from('<QIQQQQ',pre,off);off+=44
wb=pre[off:off+wlen].rjust(24,b'\0');work=wb[::-1];off+=wlen
pruning=pre[off:];assert len(pruning)==32 and pruning.hex()==G['declared_pruning']
assert (daa,timestamp,bits,score)==tuple(actual['actual_compact_fields'][k]for k in ('daa','timestamp','bits','score'))
assert wb.hex()==G['work_be']
# Rust CompressedParents cumulative run-length encoding, not per-run length.
runs=[];cum=0
for parents,grp in itertools.groupby(levels,key=lambda x:x):
 count=len(list(grp));cum+=count;runs.append((cum,parents))
assert [k for k,_ in runs]==[1,3,4,5,7]
vec=lambda v:le(len(v))+b''.join(v)
hdr=bid+pre[:2]+le(len(runs))+b''.join(le(cum,1)+vec(pars)for cum,pars in runs)+b''.join(roots)+struct.pack('<QIQQ',timestamp,bits,nonce,daa)+work+le(score)+pruning+le(level,1)
# Independent decode of our layout prediction and canonical hash reconstruction.
p=42;decoded=[];prev=0
for c,_ in runs:
 n=hdr[p];p+=1;cnt=int.from_bytes(hdr[p:p+8],'little');p+=8;parents=[hdr[p+i*32:p+(i+1)*32]for i in range(cnt)];p+=cnt*32
 assert n>prev and n==c;decoded.extend([parents]*(n-prev));prev=n
assert decoded==levels
roots2=hdr[p:p+96];p+=96
ts2,bi2,no2,da2=struct.unpack_from('<QIQQ',hdr,p);p+=28
wb2=hdr[p:p+24][::-1];p+=24;s2=int.from_bytes(hdr[p:p+8],'little');p+=8;pr2=hdr[p:p+32];p+=32;lv2=hdr[p];p+=1
assert p==len(hdr)and (ts2,bi2,no2,da2,s2,pr2,lv2)==(timestamp,bits,nonce,daa,score,pruning,level)
trim=wb2.lstrip(b'\0')
re=hdr[32:34]+le(len(decoded))+b''.join(vec(v)for v in decoded)+roots2+struct.pack('<QIQQQ',ts2,bi2,no2,da2,s2)+le(len(trim))+trim+pr2
assert re==pre and hashlib.blake2b(re,key=b'BlockHash',digest_size=32).digest()==bid
ch=struct.pack('<QQIQ',daa,timestamp,bits,score)
cg=le(score)+work+hx(G['selected'])
blues=[hx(z)for z in G['blues']];reds=[hx(z)for z in G['reds']];sparse=sorted([(hx(z['id']),z['size'])for z in G['sparse']])
assert set(sparse)==set([(hx(z['id']),z['size'])for z in G['sparse']]) and len({k for k,v in sparse})==len(sparse)==4
assert any(k not in blues for k,v in sparse) and all(0<=v<=20 for k,v in sparse)
norm=lambda entries:b'KBH211G1'+cg+vec(blues)+vec(reds)+le(len(entries))+b''.join(k+le(v,2)for k,v in entries)
ng=norm(sparse)
assert len({sha(norm(p))for p in itertools.permutations(sparse)})==24
assert len({sha(norm(sorted(p)))for p in itertools.permutations(sparse)})==1
print(json.dumps(dict(scope='independent layout prediction, original bincode not executed, storage authority false',id=bid.hex(),join_pin=J['join_pin'],original_header_key='20'+bid.hex(),compact_header_key='09'+bid.hex(),original_full_ghost_key='0500'+bid.hex(),compact_ghost_key='0600'+bid.hex(),parent_run_ends=[k for k,p in runs],header_roots=[b.hex()for b in roots],nonce=nonce,timestamp=timestamp,version=int.from_bytes(pre[:2],'little'),block_level=level,evaluated_pow_le_prior=P['evaluated_pow_le'],pow_meets_target=False,predicted_header_layout_sha=sha(hdr),predicted_header_layout_length=len(hdr),compact_header_layout_sha=sha(ch),compact_ghost_layout_sha=sha(cg),normalized_ghost_pin=sha(ng),normalized_ghost_length=len(ng),normalized_sparse_order=[dict(id=k.hex(),size=v)for k,v in sparse],sparse_map_orderings_tested=24,canonical_header_roundtrip_predicted=True,original_serializer_verified=False,native_preview_executed=False,actual_status=False,actual_write=False,current_admission=False),sort_keys=True,indent=2))
