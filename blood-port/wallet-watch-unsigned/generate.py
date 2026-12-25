#!/usr/bin/env python3
"""Independent pinned SDK formulas and original archive watch selection
oracle. Public archive fixtures only; no signing or network."""
from pathlib import Path
import json,hashlib,struct,sys,runpy,argparse,copy,gzip
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent; P=H.parent;ROOT=P.parent
def sha(b):return hashlib.sha256(b).hexdigest()
def arr(b):return '['+','.join(map(str,b))+']'
def read(path,want=None):
    b=path.read_bytes()
    if want:assert sha(b)==want,path
    return b
def dump(path,data,check):
    if check:assert path.read_text()==data,path
    else:path.write_text(data)
def token(network,addrs):
    a=sorted(addrs);r=b'KBWATCH1'+bytes([network,len(a)])+b''.join(bytes([len(s)])+s.encode('ascii')for s in a)
    return (r+hashlib.sha256(r).digest()).hex()
wallet=runpy.run_path(str(P/'wallet-readonly-context/generate_vectors.py'),run_name='wallet_ref')
tx=runpy.run_path(str(P/'historical-transaction-acceptance/generate_vectors.py'),run_name='archive_ref')
body=tx['body']
def mass(amounts,outs,c):
    p=lambda x:1
    ho=sum(c//v for v in outs)
    if len(outs)==1 or len(amounts)==1 or (len(amounts)==2 and len(outs)==2):
        hi=sum(c//v for v in amounts)
    else:hi=len(amounts)*(c//max(1,sum(amounts)//len(amounts)))
    return max(0,ho-hi)
def estimate(amounts,outs,spk):
    size=94+118*len(amounts)+sum(18+n for n in spk)
    comp=size+10*sum(2+n for n in spk)+1000*len(amounts);tr=4*size
    fee=max(comp,(tr+1)//2)*100
    return dict(estimated_size=size,compute=comp,transient=tr,min_relay_fee=fee,archive_storage=mass(amounts,outs,10000),sdk_storage=mass(amounts,outs,10**12))
def main():
    a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');a.add_argument('--emit',type=Path);a.add_argument('--wallet-stage',type=Path);o=a.parse_args()
    refs={x:sha(read(ROOT/x))for x in ['wallet/core/src/utxo/iterator.rs','wallet/core/src/utxo/context.rs','wallet/core/src/tx/generator/generator.rs',
        'wallet/core/src/tx/generator/settings.rs','wallet/core/src/tx/generator/test.rs','wallet/core/src/tx/mass.rs',
        'consensus/core/src/tx/script_public_key.rs','consensus/core/src/mass/mod.rs','consensus/core/src/config/params.rs','consensus/core/src/constants.rs']}
    hist=json.loads(read(P/'historical-indexed-state-replay/source-receipt.json','67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53'))
    sdk=json.loads(read(P/'wallet/fixtures/sdk-v2.3.0-addresses.json','c21300a52d54b5297a347c090067fe9f03b3f066589ef217088329d9326cfdce'))
    archive_cli=json.loads(read(P/'wallet-readonly-cli/fixture-manifest.json','935566eaf4f34b56b3e017b1e16253bab4defc95c60a992843288141b236a625'))
    watch=archive_cli['archive'][0]['address']; dest=next(x for x in sdk if x['prefix']=='kaspadev' and x['version']==0 and x['payloadHex']!='00'*32)
    recipient=dest['address'];recipient_script=wallet['script'](0,bytes.fromhex(dest['payloadHex']));zero=archive_cli['archive'][0]['absent_address']
    source_script=bytes.fromhex(hist['actual_children']['5000']['rows'][0]['script']);assert wallet['addr']('kaspadev',0,source_script[1:-1])==watch
    assert recipient!=watch and zero!=watch
    def key(r):return (r['id'],r['index'])
    def makesel(row,order,amount,fee,priority,max_inputs=128):
        a=hist['actual_children'][str(row)];daa=a['pov'];rs=a['rows']
        eligible=[r for r in rs if r['version']==0 and bytes.fromhex(r['script'])==source_script and
             daa-r['daa'] >= (200 if r['coinbase']else 10)]
        assert all(r['value']>0 for r in eligible)
        sorted_rows=sorted(eligible,key=lambda r:((r['value']if order=='smallest'else -r['value']),*key(r)))
        pri=[next(r for r in eligible if key(r)==k)for k in priority]
        sorted_rows=pri+[r for r in sorted_rows if key(r)not in set(priority)]
        chosen=[];total=0
        for r in sorted_rows[:max_inputs]:
            chosen.append(r);total+=r['value']
            if total<amount+fee or len(chosen)<len(pri):continue
            change=total-amount-fee
            if 0<change<60300:continue
            outs=[amount]+([change]if change else [])
            est=estimate([x['value']for x in chosen],outs,[34]*len(outs))
            if est['compute']>500000 or est['transient']>1000000 or est['archive_storage']>500000 or est['sdk_storage']>500000 or fee<est['min_relay_fee']:continue
            t=dict(version=0,inputs=[dict(previousOutpoint=dict(transactionId=x['id'],index=x['index']),signatureScript='',sequence=0,sigOpCount=1,computeBudget=0)for x in chosen],
                outputs=[dict(value=amount,scriptPublicKey='0000'+recipient_script.hex(),covenant=None)]+([dict(value=change,scriptPublicKey='0000'+source_script.hex(),covenant=None)]if change else []),
                lockTime=0,subnetworkId='00'*20,gas=0,payload='',storageMass=est['archive_storage'])
            return dict(row=row,root=a['root'],block=a['header'],order=order,amount=amount,fee=fee,change=change,total=total,max_inputs=max_inputs,
             priority=[f'{k}:{i}'for k,i in priority],eligible_count=len(eligible),eligible_total=sum(x['value']for x in eligible),wallet_mature=archive_cli['archive'][0 if row==4996 else 1]['balance']['mature'],
             chosen=[dict(id=x['id'],index=x['index'],value=x['value'],daa=x['daa'],coinbase=x['coinbase'])for x in chosen],estimate=est,
             unsigned_hex=body['full'](t).hex(),id=body['txid'](t).hex(),full_hash=body['blake'](body['full'](t),b'TransactionHash').hex())
        raise AssertionError('no candidate')
    vectors=[makesel(4996,'largest',70_000_000_000,1_000_000,[]),makesel(5000,'largest',70_000_000_000,1_000_000,[])]
    # Genuine exact priority row picked from late archive, deliberately not
    # the first of the largest-first order. Select with this record first.
    a=hist['actual_children']['5000'];eligible=[r for r in a['rows']if a['pov']-r['daa']>=(200 if r['coinbase']else 10) and r['value']>=1_000_000]
    eligible=sorted(eligible,key=lambda r:(r['value'],*key(r)))
    pick=eligible[len(eligible)//2]
    vectors.append(makesel(5000,'largest',70_000_000_000,1_000_000,[key(pick)]))
    # A true bounded SDK order witness: small amount (smallest first). If
    # tiny archival dust rows consume too many inputs, report no feasible
    # prefix rather than pretending whole SDK compound generation.
    try:vectors.append(makesel(5000,'smallest',100_000,15_000_000,[]))
    except AssertionError:pass
    assert vectors[0]['chosen'][0]['coinbase'] or len(vectors[0]['chosen'])>=2
    # Formula port exact pinned SDK generator's storage-mass invariant.
    a0=estimate([10**9],[500_000_000,499_796_400],[34,34])
    a1=estimate([10**9],[100_000_000,899_796_400],[34,34])
    assert a0['min_relay_fee']==a1['min_relay_fee']==203600 and a1['sdk_storage']>a0['sdk_storage']
    asc=sorted([r for r in a['rows']if a['pov']-r['daa']>=(200 if r['coinbase']else 10)],key=lambda r:(r['value'],r['id'],r['index']))
    assert sum(r['value']for r in asc[:128])==220092
    manifest=dict(smallest_default=dict(row=5000,bounded_128_total=sum(r['value']for r in asc[:128]),first=[dict(id=r['id'],index=r['index'],value=r['value'])for r in asc[:3]]),reference_sha256=refs,original_archive_receipt_sha256=sha(read(P/'historical-indexed-state-replay/source-receipt.json')),
       sdk_fixture_sha256=sha(read(P/'wallet/fixtures/sdk-v2.3.0-addresses.json')),wallet_cli_manifest_sha256=sha(read(P/'wallet-readonly-cli/fixture-manifest.json')),
       watch=watch,absent=zero,recipient=recipient,token=token(4,[watch]),multiwatch_token=token(4,[watch,zero]),
       sdk_mass_invariance=dict(balanced=a0,unbalanced=a1),vectors=vectors)
    dump(H/'fixture-manifest.json',json.dumps(manifest,indent=2)+'\n',o.check)
    if o.emit:
        assert o.wallet_stage
        # Prior generated private fixtures and exact entry helpers only.
        for n in ['archive_fixture.blood','current_fixture.blood']:
            s=(o.wallet_stage/n).read_text().replace('namespace kaspa.wallet_cli','namespace kaspa.wallet_plan',1)
            (o.emit/n).write_text(s)
        prior=read(P/'wallet-readonly-cli/entry.blood','09068f8dba248d41f455b671b8ea022d5b53fc1c927e464bbb0c67b43f5ad716').decode()
        text=prior[prior.index('priv struct ArchiveFixture'):prior.index('priv fn open_current')]+prior[prior.index('priv fn archive_fixture'):prior.index('priv fn open_archive')]
        # Helpers used Result<...,Error> where respective enum variants
        # are .Config; retain exact calls, map config errors locally.
        text=text.replace('.Err(.Config)','.Err(.UnsupportedArchive)').replace('.Err(.WrongArchiveRow)','.Err(.UnsupportedArchive)')
        (o.emit/'prior_fixture_helpers.blood').write_text('namespace kaspa.wallet_plan\n'+text)
    print('Independent SDK mass invariance, exact watch-token vectors and real rooted archival coin selection',len(vectors),flush=True)
if __name__=='__main__':main()
