#!/usr/bin/env python3
"""Static join check using only the prior genuine archived receipt and exact staged vectors.
No network, no Blood compiler, no store mutations, no raw output."""
from pathlib import Path
import argparse,hashlib,json,re,sys
sys.dont_write_bytecode=True
p=argparse.ArgumentParser()
for n in ('actual','prior-receipt','prior-manifest','codec-stage','proto-python','protobuf-site'):p.add_argument('--'+n,required=True,type=Path)
p.add_argument('--out',type=Path);a=p.parse_args()
sys.path[:0]=[str(a.proto_python),str(a.protobuf_site)]
import messages_pb2 as ms,google.protobuf
assert google.protobuf.__version__=='5.29.5'
sha=lambda b:hashlib.sha256(b).hexdigest()
j=json.loads(a.actual.read_text());q=json.loads(a.prior_receipt.read_text())
assert sha(a.actual.read_bytes())=='67438b50d44892e614fa4be9e4dbf049041e890e49cc915f377f6c1df66aa1a5'
assert sha(a.prior_receipt.read_bytes())=='c98cbfea4e20a5bcc26e2a558c007d4e2ab3d9a78ef1af5219c9269fff85742b'
assert sha(a.prior_manifest.read_bytes())=='e5a156aa104c2c6dd6e73997b5497e733b36a65c86a799a090d284aee0d4805e'
vf=a.codec_stage/'catchup/vectors.blood'
assert sha(vf.read_bytes())=='c24e0cfb0076535f15bce264388ace9063c65f41b1303cec19806d86dab448c8'
assert len(j['events'])==317 and j['one_native_bidi_stream'] and not j['current_admission']
prior={x['row']:x for x in q['cases'][0]['responses']}
lines=vf.read_text().splitlines()
x=next(s for s in lines if s.startswith('priv fn original_header'))
headers={int(row):bytes(json.loads(v)) for row,v in re.findall(r'(\d+)=>(\[[\d, ]+\])',x)}
assert sorted(headers)==sorted(list(prior)+[602])
actual=[];e51=0
for e in j['events']:
 if e['field']!=51:continue
 e51+=1;raw=bytes.fromhex(e['wire_hex']);assert sha(raw)==e['wire_sha256']
 m=ms.KaspadMessage.FromString(raw)
 assert e['direction']=='recv' and m.response_id==m.request_id==0
 x=m.blockWithTrustedDataV4;assert not x.daaWindowIndices and not x.ghostdagDataIndices
 if not x.block.transactions:continue
 header=x.block.header.SerializeToString(deterministic=True)
 matching=[i for i,b in headers.items()if b==header];assert len(matching)==1,matching
 i=matching[0];z=ms.KaspadMessage();z.blockBody.transactions.extend(x.block.transactions)
 h=sha(z.SerializeToString(deterministic=True));assert h==prior[i]['body57_route0_sha256']
 actual.append(dict(row=i,header_wire_sha256=sha(header),field51_sha256=e['wire_sha256'],header_id=prior[i]['block_hash'],transactions=len(x.block.transactions),pinned_route_zero_body_sha256=h))
assert e51==50 and [x['row']for x in actual]==q['prior_observed_trusted_full_order']
roster=q['cases'][0]['missing_trusted_order'];c=q['cases'][0]
# Independently reconstruct the immutable list domain from exact source pins
# and ordered receipt records, with the tip ID already in the pinned vectors.
pin=bytes.fromhex(sha(a.prior_manifest.read_bytes()));ids={z['row']:bytes.fromhex(z['block_hash'])for z in c['responses']}
v=next(s for s in lines if s.startswith('if point==206&&tip==657'))
tip=re.search(r'tip_id:(\[[\d, ]+\])',v).group(1)
image=b'KBTRLS01'+pin+(206).to_bytes(8,'little')+(657).to_bytes(8,'little')+ids[206]+bytes(json.loads(tip))+(7).to_bytes(8,'little')
for z in c['responses']:
 image+=z['row'].to_bytes(8,'little')+b''.join(bytes.fromhex(z[f])for f in ('block_hash','canonical_header_sha256','body_merkle_root','body57_route0_sha256'))
assert sha(image)==bytes(json.loads(re.search(r'list_pin:(\[[\d, ]+\])',v).group(1))).hex()
out=dict(actual_prior_capture_sha256=sha(a.actual.read_bytes()),original_prior_capture_event_count=317,prior_actual_field51_full_and_tail_count=e51,original_full_rows=actual,ordered_catchup_rows=roster,expected_list_pin=sha(image),expected_request_pin=c['request58_route0_sha256'],actual_new_peer_calls=0,body57_bytes_reconstructed_only=True,body_missing_anticone_durable_status_observed=False)
if a.out:
 assert not a.out.exists();a.out.write_text(json.dumps(out,indent=2)+'\n')
else:print(json.dumps(out,indent=2))
print('Exact prior field51 source bridge: 50 entries, seven headers/bodies; ordered list',sha(image),'request',c['request58_route0_sha256'],file=sys.stderr)
