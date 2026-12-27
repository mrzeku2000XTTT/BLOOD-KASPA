#!/usr/bin/env python3
"""No build, network, DB or event. Regenerate exact shape vectors from the stock
pinned original protobuf schema + pinned public historical endpoint receipt.
Only the generated JSON and Blood expectation test (both tiny) are written
with --write; default verifies equality in this directory.
"""
from pathlib import Path
import argparse, hashlib, json, subprocess

HERE = Path(__file__).resolve().parent
RUST = '2607c4629fe3eddad4e957247c6955358fc96e04'
RECEIPT = 'f9a979ba652f1972ac7eb6bea7d4c3c2e31a3d79c073c3f14b96fef8165ec1c4'
MSG = 'd94b75a4b67e7d087353869b94b79a48b503716a54be3edfc6707d344651a31e'
RPC = '0527905aee91dd1f65615e2ab1147794d8f1a73f38f0989fafe23618a75dec06'

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def run(cmd, data=b''): return subprocess.run(cmd, input=data, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout

def generate(ns):
    proto = ns.rust / 'rpc/grpc/core/proto'
    assert sha(proto/'messages.proto')==MSG and sha(proto/'rpc.proto')==RPC
    assert sha(ns.archive_receipt)==RECEIPT
    assert run(['git','-C',str(ns.rust),'rev-parse','HEAD']).decode().strip()==RUST
    num=0
    def enc(kind, txt):
        nonlocal num
        pref=[str(ns.protoc), '-I'+str(proto)]
        method='protowire.Kaspad'+kind
        packed=run([*pref,'--encode='+method,'messages.proto'], txt.encode())
        decoded=run([*pref,'--decode='+method,'messages.proto'], packed)
        assert run([*pref,'--encode='+method,'messages.proto'], decoded)==packed
        num+=1
        return packed
    cases=[('block-default-start',1,'BlockAdded',True,False),
        ('block-stop',2,'BlockAdded',False,False),
        ('virtual-reduced-start',3,'VirtualChainChanged',True,False),
        ('virtual-all-start',4,'VirtualChainChanged',True,True),
        ('virtual-stop-false',5,'VirtualChainChanged',False,False),
        ('virtual-stop-true',6,'VirtualChainChanged',False,True),
        ('virtual-zero-id',0,'VirtualChainChanged',True,False)]
    controls=[]
    for name,id,topic,start,include in cases:
        pre=f'id: {id} ' if id else ''
        fields=('includeAcceptedTransactionIds: true ' if include else '')+('command: NOTIFY_STOP' if not start else '')
        req=enc('Request',pre+'notify'+topic+'Request { '+fields+' }')
        ack=enc('Response',pre+'notify'+topic+'Response {}')
        controls.append(dict(case=name,id=id,topic=topic,start=start,include_ids=include,request=req.hex(),expected_format_ack=ack.hex()))
    frames={f['row']:f for f in json.loads(ns.archive_receipt.read_bytes())['frames']}
    def ancestor_path(row):
        out=[]
        while row:
            assert row not in out and row in frames
            out.append(row); row=frames[row]['window']['selected']
        return out+[0]
    def output_event(removed,added):
        assert all(len(bytes.fromhex(h))==32 and h==h.lower() for h in removed+added)
        f=''.join(f'removedChainBlockHashes: "{h}" ' for h in removed)+''.join(f'addedChainBlockHashes: "{h}" ' for h in added)
        return enc('Response','virtualChainChangedNotification { '+f+' }')
    history=[]
    for old,new in [(220,222),(222,221),(221,222)]:
        a,b=ancestor_path(old),ancestor_path(new)
        common=next(row for row in a if row in b)
        remove=a[:a.index(common)]; add=list(reversed(b[:b.index(common)]))
        r=[frames[i]['id'] for i in remove]; v=[frames[i]['id'] for i in add]
        history.append(dict(old_row=old,new_row=new,removed_rows=remove,added_rows=add,removed_ids=r,added_ids=v,expected_format_notification=output_event(r,v).hex(),actual_native_event_emitted=False,actual_original_wire_observed=False))
    cap=output_event(['01'*32]*62,[])
    assert len(cap)==4096 and num==18
    out=dict(rust_reference=RUST,messages_proto_sha256=MSG,rpc_proto_sha256=RPC,source_archive_receipt_sha256=RECEIPT,
        controls=controls,historical_endpoint_analog_shapes=history,synthetic_cap_shape_bytes=len(cap),synthetic_cap_shape_messages=62,
        status='independent official schema request/ack/event shapes; never emitted live; source expectations only',blood_tests_run=False,wire_original_event_observed=False)
    expected=json.dumps(out,sort_keys=True,indent=2)+'\n'
    def arr(h): return str(list(bytes.fromhex(h)))
    def vec(hs):return '['+','.join(arr(h) for h in hs)+']'
    lines=['// Generated official protobuf shape vectors; SOURCE-ONLY uncompiled tests.', 'namespace kaspa.rpc_parity',
      'test "vm notification RPC official request and ack shape vectors"{']
    for c in controls:
        lines+=[' {',f'  let .Some(c)=notify_parse_control({arr(c["request"])}) else{{assert false;return}}',
            f'  assert c.id=={c["id"]}&&c.topic==.{c["topic"]}&&c.start=={str(c["start"]).lower()}&&c.include_ids=={str(c["include_ids"]).lower()}',
            '  let .Message(b)=notify_ack_shape(c) else{assert false;return}',f'  assert b=={arr(c["expected_format_ack"])}',' }']
    lines+=['}', 'test "vm private strict subscription control parser deliberately refuses unknown commands and ambiguous fields"{',
      f' let raw:Vec<u8>={arr(controls[1]["request"])}',' raw[raw.len()-1]=2',' assert notify_parse_control(raw).is_none()',
      ' // Unterminated varint, truncated nested length, duplicate command,\n // unknown nested field, bool value 2, duplicate include flag, wrong method.',
      ' assert notify_parse_control([168,6,1,250,62,1,128]).is_none()',
      ' assert notify_parse_control([168,6,1,250,62,2,168]).is_none()',
      ' assert notify_parse_control([168,6,1,250,62,6,168,6,0,168,6,1]).is_none()',
      ' assert notify_parse_control([168,6,1,250,62,2,8,1]).is_none()',
      ' assert notify_parse_control([168,6,1,242,63,2,8,2]).is_none()',
      ' assert notify_parse_control([168,6,1,242,63,4,8,0,8,1]).is_none()',
      ' assert notify_parse_control([168,6,1,202,62,0]).is_none()',
      '}', 'test "vm reduced archive transition expected official notification format only"{']
    for v in history:
        lines+=[' {',f'  let .Message(b)=notify_reduced_virtual_shape({vec(v["removed_ids"])},{vec(v["added_ids"])}) else{{assert false;return}}',
            f'  assert b=={arr(v["expected_format_notification"])}',' }']
    lines+=['}']
    return {'OFFICIAL-SHAPE-VECTORS.json':expected,'notify_wire_tests.blood':'\n'.join(lines)+'\n'}, num

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rust',type=Path,required=True); p.add_argument('--archive-receipt',type=Path,required=True)
    p.add_argument('--protoc',type=Path,default=Path('/usr/bin/vtkprotoc-pv5.13'))
    p.add_argument('--write',action='store_true'); ns=p.parse_args()
    data,num=generate(ns)
    for name,content in data.items():
        path=HERE/name
        if ns.write: path.write_text(content)
        else: assert path.read_text()==content,name
    print(f'{num} pinned official protobuf encode/decode/reencode shape comparisons PASS; 3 historical endpoint analog formats; 4096-byte cap; NO Blood compile or live event')
if __name__=='__main__': main()
