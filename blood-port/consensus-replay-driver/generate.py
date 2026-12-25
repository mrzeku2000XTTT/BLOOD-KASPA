"""Independent pinned public signature + exact Python MuHash/receipt oracle.
No keys, signing, network, or previous generated files altered.
"""
import argparse,copy,hashlib,json,runpy,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
def arr(v):return '['+','.join(map(str,v))+']'
def q(n):return struct.pack('<Q',n)
def generate():
    orig=runpy.run_path(str(HERE.parent/'consensus-replay-orchestrator'/'generate.py'),run_name='prior_wire')
    body=runpy.run_path(str(HERE.parent/'block-body-validation'/'generate.py'),run_name='body_ref')
    txctx=runpy.run_path(str(HERE.parent/'transaction-context-validation'/'generate_vectors.py'),run_name='tx_ref')
    # Read only pure independent arithmetic oracle definitions. Do not run
    # its later fixture generation/writes in the older module.
    p=HERE.parent/'utxo-commitment'/'generate_fixtures.py'
    pure=p.read_text().split('rust=RUST.read_text()',1)[0]
    scope={'__file__':str(p),'__name__':'muhash_read_only_oracle'}
    exec(compile(pure,str(p),'exec'),scope)
    root=scope['finalize']
    assert root()==bytes.fromhex('544eb3142c000f0ad2c76ac41f4222abbababed830eeafee4b6dc56b52d5cac0')
    t,witness,bad=txctx['public'].upstream_tx_fixture()
    mass=txctx['mass'](t)
    tx=body['tx'](inputs=[dict(previousOutpoint=dict(transactionId=t['id'].hex(),index=t['index']),
        signatureScript=witness.hex(),sigOpCount=1,sequence=t['sequence'],computeBudget=0)],
        outputs=[dict(value=v,scriptPublicKey=(bytes(2)+s).hex(),covenant=None) for v,s in t['out']],
        payload='',storage=mass,lock=t['lock'])
    wire=orig['wire'](tx);tid=body['txid'](tx);full=body['blake'](body['full'](tx),b'TransactionHash')
    fee=t['value']-sum(v for v,s in t['out']);compute,transient,storage=body['mass'](tx)
    assert (fee,compute,transient,storage)==(10000,2036,1264,144)
    def row(id,index,amount,daa,script):return dict(id=id,index=index,amount=amount,daa=daa,script=script)
    old=row(t['id'],t['index'],t['value'],32022768,t['script'])
    untouched=row(bytes([99])*32,0,900000,500,b'\x51')
    rows_before=[old,untouched]
    outputs=[row(tid,i,v,32023768,s) for i,(v,s) in enumerate(t['out'])]
    rows_after=outputs+[untouched]
    def bytes_row(r):return r['id']+struct.pack('<IQQBHQ',r['index'],r['daa'],r['amount'],False,0,len(r['script']))+r['script']
    before=root([bytes_row(r) for r in rows_before])
    after=root([bytes_row(r) for r in rows_after])
    assert root([bytes_row(r) for r in rows_before+outputs],[bytes_row(old)])==after
    wrong=dict(old,script=bad['script'])
    wrong_before=root([bytes_row(wrong),bytes_row(untouched)])
    assert wrong_before!=before
    source=bytes([9])*32;median=500000000000;pov=32023768
    refs=q(0)+q(1)+tid+full+q(fee)+q(storage)+q(compute)+q(transient)
    def section(rows):
        ordered=sorted(rows,key=lambda r:(r['id'],r['index']))
        return q(len(ordered))+b''.join(q(len(bytes_row(r)))+bytes_row(r) for r in ordered)
    receipt=(b'BRDRIVER01'+before+after+q(pov)+q(1)+source+q(pov)+q(median)+q(1)+refs
        +q(fee)+q(storage)+q(compute)+q(transient)+section(rows_before)+section(rows_after))
    receipt_hash=hashlib.blake2b(receipt,key=b'BloodReplayReceiptV1',digest_size=32).digest()
    unsupported=copy.deepcopy(tx);unsupported['version']=1
    unsupported['inputs'][0]['sigOpCount']=0;unsupported['inputs'][0]['computeBudget']=1
    other_wire=orig['wire'](unsupported)
    other_id=body['txid'](unsupported);other_full=body['blake'](body['full'](unsupported),b'TransactionHash')
    assert other_id!=tid
    def code_row(r):
        return f'kaspa.utxostate.Record {{tx_id:{arr(r["id"])},index:{r["index"]},amount:{r["amount"]},script_version:0,script:{arr(r["script"])},daa_score:{r["daa"]},coinbase:false,covenant_id:.None}}'
    text=['// Generated offline: original upstream public witness, synthetic UTXO/context roots.', 'namespace kaspa.replay_driver',
        f'fn signed_wire()->Vec<u8> {{{arr(wire)}}}',
        f'fn signed_ref()->AcceptedRef {{AcceptedRef {{source:0,ordinal:1,id:{arr(tid)},full_hash:{arr(full)}}}}}',
        f'fn other_wire()->Vec<u8> {{{arr(other_wire)}}}',
        f'fn other_ref()->AcceptedRef {{AcceptedRef {{source:1,ordinal:1,id:{arr(other_id)},full_hash:{arr(other_full)}}}}}',
        f'fn original_row()->kaspa.utxostate.Record {{{code_row(old)}}}',
        f'fn wrong_row()->kaspa.utxostate.Record {{{code_row(wrong)}}}',
        f'fn untouched()->kaspa.utxostate.Record {{{code_row(untouched)}}}',
        f'fn expected_outputs()->Vec<kaspa.utxostate.Record> {{[{",".join(code_row(o) for o in outputs)}]}}',
        f'fn root_before()->Vec<u8> {{{arr(before)}}}',
        f'fn root_after()->Vec<u8> {{{arr(after)}}}',
        f'fn root_wrong_key()->Vec<u8> {{{arr(wrong_before)}}}',
        f'fn expected_receipt()->Vec<u8> {{{arr(receipt)}}}',
        f'fn expected_digest()->Vec<u8> {{{arr(receipt_hash)}}}']
    report=dict(source='pinned upstream check_signature_test original witness with synthetic later context, independent root/prestate; no actual source block',
        before_root=before.hex(),after_root=after.hex(),wrong_key_before_root=wrong_before.hex(),
        ordered_id=tid.hex(),full_hash=full.hex(),local_receipt_digest=receipt_hash.hex(),receipt_bytes=len(receipt),
        fee=fee,storage=storage,compute=compute,transient=transient,
        before_rows=[bytes_row(r).hex() for r in rows_before],after_rows=[bytes_row(r).hex() for r in rows_after])
    return '\n\n'.join(text)+'\n',json.dumps(report,indent=2)+'\n'
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');args=p.parse_args()
    for name,data in zip(['fixture_tests.blood','fixture-manifest.json'],generate()):
        path=HERE/name
        if args.check:
            if path.read_text()!=data:raise SystemExit('fixture drift: '+name)
        else:path.write_text(data)
    print('ok: independent signed-reference before/after MuHash, wrong-key prestate, and deterministic receipt digest')
