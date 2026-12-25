#!/usr/bin/env python3
"""Pinned Rusty Kaspa v2.3.0 PSKB serde layout + independent Python
signature-preimage comparison for unsigned PUBLIC original archive drafts.
No private fixture, keys, signing, network or live-wallet integration."""
from pathlib import Path
import hashlib,struct,json,sys,argparse,copy,runpy
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def read(p,want=None):
    b=p.read_bytes()
    if want:assert sha(b)==want,p
    return b
def file(obj):return 'PSKB'+json.dumps(obj,separators=(',',':'),ensure_ascii=True).encode().hex()
def write(p,t,check):
    if check:assert p.read_text()==t,p
    else:p.write_text(t)
q=lambda n:struct.pack('<Q',n);d=lambda n:struct.pack('<I',n);w=lambda n:struct.pack('<H',n)
z=bytes(32)
def h(a):return hashlib.blake2b(a,digest_size=32,key=b'TransactionSigningHash').digest()
def op(i):return bytes.fromhex(i['previousOutpoint']['transactionId'])+d(i['previousOutpoint']['index'])
def spk(s):
    b=bytes.fromhex(s);return w(int.from_bytes(b[:2],'big'))+q(len(b)-2)+b[2:]
def preimage(packet,j):
    ins=packet['inputs'];outs=packet['outputs'];i=ins[j];u=i['utxoEntry']
    return (w(0)+h(b''.join(op(x)for x in ins))+h(b''.join(q(x['sequence'])for x in ins))+
            h(bytes(x['sigOpCount']for x in ins))+op(i)+spk(u['scriptPublicKey'])+q(u['amount'])+q(i['sequence'])+
            bytes([i['sigOpCount']])+h(b''.join(q(o['amount'])+spk(o['scriptPublicKey'])for o in outs))+
            q(0)+bytes(20)+q(0)+z+b'\x01')
def main():
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--stage',type=Path);p.add_argument('--source-stage',type=Path);a=p.parse_args()
    m=json.loads(read(P/'wallet-watch-unsigned/fixture-manifest.json','e4b6942636a1b97c7dd27a3ade8f81e7d386e49de6e961fc3887f07a098ab7bf'))
    hist=json.loads(read(P/'historical-indexed-state-replay/source-receipt.json','67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53'))
    rpc=runpy.run_path(str(P/'rpc-transaction-admission/generate_vectors.py'),run_name='file_oracle');parse=rpc['tn']['parse']
    refs={x:sha(read(R/x))for x in ['wallet/pskt/src/pskt.rs','wallet/pskt/src/bundle.rs','wallet/pskt/src/global.rs','wallet/pskt/src/input.rs','wallet/pskt/src/output.rs',
          'consensus/core/src/tx.rs','consensus/core/src/utxo/utxo_entry.rs','consensus/core/src/tx/script_public_key.rs','consensus/core/src/hashing/sighash.rs','consensus/core/src/hashing/sighash_type.rs',
          'crypto/hashes/src/lib.rs','utils/src/serde_bytes_fixed_ref/ser.rs','utils/src/serde_bytes_optional.rs']}
    vectors=[]
    for i,v in enumerate(m['vectors']):
        raw=bytes.fromhex(v['unsigned_hex']);tx=parse(raw)
        assert tx['version']==0 and tx['lockTime']==0 and tx['subnetworkId']=='00'*20 and tx['gas']==0 and not tx['payload']
        rows={(x['id'],x['index']):x for x in hist['actual_children'][str(v['row'])]['rows']}
        inputs=[];outputs=[]
        for item in tx['inputs']:
            po=item['previousOutpoint'];r=rows[po['transactionId'],po['index']]
            assert item['sequence']==0 and item['sigOpCount']==1 and not item['signatureScript']
            assert r['version']==0 and len(bytes.fromhex(r['script']))==34
            inputs.append(dict(utxoEntry=dict(amount=r['value'],scriptPublicKey='0000'+r['script'],blockDaaScore=r['daa'],isCoinbase=r['coinbase'],covenantId=None),
               previousOutpoint=po,sequence=0,minTime=None,partialSigs={},sighashType=1,redeemScript=None,sigOpCount=1,bip32Derivations={},finalScriptSig=None,proprietaries={}))
        for o in tx['outputs']:
            outputs.append(dict(amount=o['value'],scriptPublicKey=o['scriptPublicKey'],redeemScript=None,bip32Derivations={},covenant=None,proprietaries={}))
        inner=dict(global_=dict(version=1,txVersion=0,fallbackLockTime=None,inputsModifiable=False,outputsModifiable=False,inputCount=len(inputs),outputCount=len(outputs),xpubs={},id=v['id'],proprietaries={},payload=None),inputs=inputs,outputs=outputs)
        psk={'global':inner['global_'],'inputs':inputs,'outputs':outputs}
        pre=[preimage(psk,j)for j in range(len(inputs))]
        vectors.append(dict(case=i,row=v['row'],root=v['root'],block=v['block'],id=v['id'],full_hash=v['full_hash'],unsigned_hex=v['unsigned_hex'],
            input_total=v['total'],amount=v['amount'],fee=v['fee'],change=v['change'],packet=file([psk]),
            preimages=[dict(index=j,preimageHex=b.hex(),digestHex=h(b).hex())for j,b in enumerate(pre)]))
    # Upstream `serde_json` field order, strict unsupported maps/defaults.
    psk=json.loads(bytes.fromhex(vectors[0]['packet'][4:]))[0]
    negatives={}
    for k,edit in {
       'modifiable':lambda x:x['global'].__setitem__('inputsModifiable',True),
       'extra_field':lambda x:x['global'].__setitem__('unknown',19),
       'partial':lambda x:x['inputs'][0].__setitem__('partialSigs',{'untrusted':'00'}),
       'final':lambda x:x['inputs'][0].__setitem__('finalScriptSig','00'),
       'none_mode':lambda x:x['inputs'][0].__setitem__('sighashType',2),
       'v1_tx':lambda x:x['global'].__setitem__('txVersion',1),
       'wrong_count':lambda x:x['global'].__setitem__('inputCount',3),
       'no_utxo':lambda x:x['inputs'][0].__setitem__('utxoEntry',None),
       'none_sequence':lambda x:x['inputs'][0].__setitem__('sequence',None),
       'covenant':lambda x:x['outputs'][0].__setitem__('covenant',{'authorizingInput':0,'covenantId':'00'*32}),
       'null_id':lambda x:x['global'].__setitem__('id',None),
       'number_overflow':lambda x:x['inputs'][0]['utxoEntry'].__setitem__('amount',2**64),
    }.items():
        z=copy.deepcopy(psk);edit(z);negatives[k]=file([z])
    negatives['multiple']=file([psk,psk]);negatives['uppercase']=vectors[0]['packet'][:4]+vectors[0]['packet'][4:].upper()
    # Mutated claims are syntactically valid and must fail rooted review.
    review_negatives={}
    for k,edit in {
       'claim_amount':lambda x:x['inputs'][0]['utxoEntry'].__setitem__('amount',x['inputs'][0]['utxoEntry']['amount']+1),
       'claim_daa':lambda x:x['inputs'][0]['utxoEntry'].__setitem__('blockDaaScore',x['inputs'][0]['utxoEntry']['blockDaaScore']+1),
       'claim_cb':lambda x:x['inputs'][0]['utxoEntry'].__setitem__('isCoinbase',not x['inputs'][0]['utxoEntry']['isCoinbase']),
       'claim_script':lambda x:x['inputs'][0]['utxoEntry'].__setitem__('scriptPublicKey','000020'+'00'*32+'ac'),
       'missing_outpoint':lambda x:x['inputs'][0]['previousOutpoint'].__setitem__('transactionId','00'*32),
       'duplicate_input':lambda x:x['inputs'].__setitem__(1,copy.deepcopy(x['inputs'][0])),
       'wrong_id':lambda x:x['global'].__setitem__('id','00'*32),
       'recipient_changed':lambda x:x['outputs'][0].__setitem__('amount',x['outputs'][0]['amount']+1),
       'fee_changed':lambda x:x['outputs'][1].__setitem__('amount',x['outputs'][1]['amount']+1),
    }.items():
        z=copy.deepcopy(psk);edit(z);review_negatives[k]=file([z])
    result=dict(reference_sha256=refs,watch_plan_manifest_sha256=sha(read(P/'wallet-watch-unsigned/fixture-manifest.json')),
       archive_receipt_sha256=sha(read(P/'historical-indexed-state-replay/source-receipt.json')),
       watch=m['watch'],token=m['token'],recipient=m['recipient'],absent=m['absent'],vectors=vectors)
    write(H/'fixture-manifest.json',json.dumps(result,indent=2)+'\n',a.check)
    # Frozen compact source, exact complete PSKB and per-input preimages.
    lines=['namespace kaspa.wallet_file','test "vm exact canonical PSKB transport and explicit unsupported fields" {']
    for v in vectors:
        lines += [f'    let .Ok(p)=decode_pskb(std.bytes.of_str("{v["packet"]}")) else{{assert false;return}}',
                  f'    assert encode_pskb(p)=="{v["packet"]}" && input_count(p)==2 && output_count(p)==2',
                  f'    assert hex(packet_id(p))=="{v["id"]}"']
    for k,n in negatives.items():lines += [f'    assert decode_pskb(std.bytes.of_str("{n}")) is .Err']
    lines += ['    assert decode_pskb(b"PSKB00") is .Err','}']
    for v in vectors:
        lines += [f'test "native actual archive unsigned export-import-review {v["case"]}" {{',
            f'    let .Ok(f)=archive_fixture({v["row"]}) else{{assert false;return}}',
            '    let .Ok(s)=kaspa.utxo_availability.from_archive(f.bound) else{assert false;return}',
            f'    let .Ok(w)=kaspa.wallet_plan.from_token("{m["token"]}") else{{assert false;return}}',
            f'    let e=Expected{{recipient:"{m["recipient"]}",change_address:"{m["watch"]}",amount:{v["amount"]},fee:{v["fee"]},fee_ceiling:{v["fee"]}}}',
            f'    let .Some(raw)=unhex(std.bytes.of_str("{v["unsigned_hex"]}"),65536) else{{assert false;return}}',
            '    let .Ok(d)=kaspa.rpc_transaction_admission.from_canonical(raw) else{assert false;return}',
            '    let .Ok(r)=review_export(d,f.bound,s,w,e) else{assert false;return}',
            f'    assert encode_pskb(reviewed_packet(r))=="{v["packet"]}"',
            f'    let .Ok(p)=decode_pskb(std.bytes.of_str("{v["packet"]}")) else{{assert false;return}}',
            '    let .Ok(t)=review_packet(p,f.bound,s,w,e) else{assert false;return}',
            '    assert reviewed_json(t)==reviewed_json(r)',
            '    assert kaspa.rpc_transaction_admission.canonical(reviewed_draft(t))==raw',
            '    let k=reviewed_preimages(t);assert k.len()==2']
        for j,x in enumerate(v['preimages']):
            lines += [f'    assert k[{j}].index=={j} && hex(k[{j}].preimage)=="{x["preimageHex"]}" && hex(k[{j}].digest)=="{x["digestHex"]}"']
        if v['case']==0:
            for k,raw_pskb in review_negatives.items():
                lines += [f'    let .Ok(bad)=decode_pskb(std.bytes.of_str("{raw_pskb}")) else{{assert false;return}}',
                          '    assert review_packet(bad,f.bound,s,w,e) is .Err']
            lines += ['    let exp=e.clone();exp.fee_ceiling=1;assert review_packet(p,f.bound,s,w,exp) is .Err(.ReviewPolicy)',
              '    let exp=e.clone();exp.fee+=1;exp.fee_ceiling+=1;assert review_packet(p,f.bound,s,w,exp) is .Err(.Fee)',
              '    let exp=e.clone();exp.amount+=1;assert review_packet(p,f.bound,s,w,exp) is .Err(.ReviewPolicy)',
              '    let .Ok(other)=archive_fixture(5000) else{assert false;return}',
              '    let .Ok(os)=kaspa.utxo_availability.from_archive(other.bound) else{assert false;return}',
              '    assert review_packet(p,f.bound,os,w,e) is .Err(.WrongAnchor)']
        lines+=['}']
    write(H/'tests.blood','\n'.join(lines)+'\n',a.check)
    if a.stage:
        assert a.source_stage
        af=(a.source_stage/'archive_fixture.blood').read_text().replace('namespace kaspa.wallet_cli','namespace kaspa.wallet_file',1)
        (a.stage/'archive_fixture.blood').write_text(af)
        prior=read(P/'wallet-readonly-cli/entry.blood','09068f8dba248d41f455b671b8ea022d5b53fc1c927e464bbb0c67b43f5ad716').decode()
        watch=read(P/'wallet-watch-unsigned/entry.blood','6074221f964813755df0852d2491b3c19577975800a662932be8420c6fac7897').decode()
        text=prior[prior.index('priv struct ArchiveFixture'):prior.index('priv fn configured')]+prior[prior.index('priv fn archive_fixture'):prior.index('priv fn open_archive')]+watch[watch.index('priv struct ArchiveInput'):watch.index('priv fn current_refusal')]
        text=text.replace('.Err(.Config)','.Err(.WrongAnchor)').replace('.Err(.WrongArchiveRow)','.Err(.WrongAnchor)').replace('.Err(.UnsupportedArchive)','.Err(.WrongAnchor)')
        (a.stage/'archive_helpers.blood').write_text('namespace kaspa.wallet_file\n'+text)
    print('Exact independently serialized public unsigned PSKB and SIGHASH_ALL preimage vectors',len(vectors),sum(len(x['preimages'])for x in vectors))
if __name__=='__main__':main()
