#!/usr/bin/env python3
"""Exact pinned public wallet SDK script/address/default maturity vectors.
No private wallet, keys, mutable state or network."""
from pathlib import Path
import hashlib,json,sys,gzip,copy
HERE=Path(__file__).resolve().parent;P=HERE.parent;ROOT=P.parent
def sha(b):return hashlib.sha256(b).hexdigest()
def loadcheck(path,want):
    data=path.read_bytes();assert sha(data)==want;return json.loads(data)
def hx(b):return f'hex_bytes("{b.hex()}")'
def save(name,data):
    f=HERE/name
    if '--check'in sys.argv:assert f.read_text()==data,name
    else:f.write_text(data)
    print(name,sha(data.encode()),flush=True)
def addr(prefix,v,p):
    alphabet='qpzry9x8gf2tvdw0s3jn54khce6mua7l'
    bits=''.join(f'{x:08b}'for x in bytes([v])+p)
    bits+='0'*((-len(bits))%5);digits=[int(bits[i:i+5],2)for i in range(0,len(bits),5)]
    c=1
    for d in [ord(x)&31 for x in prefix]+[0]+digits+[0]*8:
        top=c>>35;c=((c&0x07ffffffff)<<5)^d
        for j,g in enumerate([0x98f2bc8e61,0x79b76d99e2,0xf33e5fb3c4,0xae2eabe2a8,0x1e4f43e470]):
            if top>>j&1:c^=g
    c^=1
    return prefix+':'+''.join(alphabet[x]for x in digits+[c>>i&31 for i in range(35,-1,-5)])
def script(v,p):
    if v==0:return bytes([32])+p+b'\xac'
    if v==1:return bytes([33])+p+b'\xab'
    assert v==8;return bytes([0xaa,32])+p+b'\x87'
def balances(rows,daa,coin_stasis,coin_mat,user_mat):
    d=dict(mature=0,pending=0,outgoing=0,mature_utxo_count=0,pending_utxo_count=0,stasis_utxo_count=0,stasis_amount_diagnostic=0)
    for r in rows:
        if r['coinbase'] and r['daa']+coin_stasis>daa:
            d['stasis_utxo_count']+=1;d['stasis_amount_diagnostic']+=r['value']
        elif r['daa']+(coin_mat if r['coinbase']else user_mat)>daa:
            d['pending_utxo_count']+=1;d['pending']+=r['value']
        else:d['mature_utxo_count']+=1;d['mature']+=r['value']
    return d
def bal(d):return 'Balance{'+','.join(f'{k}:{v}'for k,v in d.items())+'}'
def main():
    refs={x:sha((ROOT/x).read_bytes())for x in ['wallet/core/src/utxo/settings.rs','wallet/core/src/utxo/reference.rs',
        'wallet/core/src/utxo/context.rs','wallet/core/src/utxo/balance.rs','wallet/core/src/utils.rs','crypto/txscript/src/standard.rs']}
    path=P/'wallet/fixtures/sdk-v2.3.0-addresses.json'
    sdk=json.loads(path.read_bytes())
    assert all(addr(r['prefix'],r['version'],bytes.fromhex(r['payloadHex']))==r['address']for r in sdk)
    networks={'kaspa':'Mainnet','kaspatest':'Testnet10','kaspasim':'Simnet','kaspadev':'Devnet'}
    code=['namespace kaspa.wallet_readonly','priv fn hex_bytes(s:str)->Vec<u8>{let b:Vec<u8>=[];for i in 0..s.len()/2{let a=s.byte(i*2);let c=s.byte(i*2+1);b.push((if a>=97{a-87}else{a-48})*16+(if c>=97{c-87}else{c-48}))};move b}']
    for j,r in enumerate(sdk):
        raw=script(r['version'],bytes.fromhex(r['payloadHex']));v=networks[r['prefix']]
        code.append(f'''test "pinned SDK public address script case {j}" {{
    let .Ok(s)=script_for_address(.{v},"{r['address']}") else{{assert false;return}}
    assert s.version==0 && s.script=={hx(raw)}
    assert address_for_script(.{v},0,s.script)==.Ok("{r['address']}")
    assert address_for_script(.{v},1,s.script)==.Err(.UnsupportedScript)
}}''')
    code.append('''test "pinned SDK defaults and mature pending stasis equality boundaries" {
    let p=parameters(.Testnet10)
    assert p==parameters(.Testnet12) && p==parameters(.Mainnet)
    assert p==Params{coinbase_maturity:1000,coinbase_stasis:500,user_maturity:100,additional_compound_mass:100}
    assert parameters(.Simnet).additional_compound_mass==0
    let d=parameters(.Devnet)
    assert d==Params{coinbase_maturity:100,coinbase_stasis:50,user_maturity:10,additional_compound_mass:0}
    assert maturity(p,599,100,true)==.Ok(.Stasis) && maturity(p,600,100,true)==.Ok(.Pending)
    assert maturity(p,1099,100,true)==.Ok(.Pending) && maturity(p,1100,100,true)==.Ok(.Confirmed)
    assert maturity(p,199,100,false)==.Ok(.Pending) && maturity(p,200,100,false)==.Ok(.Confirmed)
    assert maturity(d,149,100,true)==.Ok(.Stasis) && maturity(d,150,100,true)==.Ok(.Pending)
    assert maturity(d,199,100,true)==.Ok(.Pending) && maturity(d,200,100,true)==.Ok(.Confirmed)
    assert maturity(d,std.u64.MAX,std.u64.MAX-10,false)==.Ok(.Confirmed)
    assert maturity(d,1,2,true)==.Ok(.Stasis) && maturity(d,1,2,false)==.Ok(.Pending)
    assert checked_params(.Devnet,50,10)==.Err(.InvalidThresholds) && checked_params(.Devnet,100,0)==.Err(.InvalidThresholds)
    assert checked_params(.Devnet,201,5) is .Ok(_)
}''')
    cases=[('0',0),('1',100000000),('0.00000001',1),('1234.12345678',123412345678),
           ('+12.34',1234000000),(' 42. \n',4200000000),('184467440737.09551615',2**64-1)]
    bad=['','.1','-1','1e3','1,000','0.0.0','1.000000001','184467440737.09551616','184467440738','12x','+']
    code.append('test "exact integer amount parsing and precision policy" {\n    '+'\n    '.join(
        f'assert parse_sompi({json.dumps(v)},.Strict)==.Ok(ParsedAmount{{sompi:{n},truncated:false}})'for v,n in cases)+
        '\n    '+'\n    '.join(f'assert parse_sompi({json.dumps(v)},.Strict) is .Err(_)'for v in bad)+
        '\n    assert parse_sompi("1.23456789123",.SdkTruncate)==.Ok(ParsedAmount{sompi:123456789,truncated:true})\n}')
    code.append('''test "exact integer grouping formatting and currency suffixes, no float rounding" {
    let a=FormatOptions{group:true,trailing_zeroes:true};let b=FormatOptions{group:false,trailing_zeroes:false}
    assert format_sompi(0,a)==.Some("0.00000000") && format_sompi(0,b)==.Some("0")
    assert format_sompi(1,a)==.Some("0.00000001") && format_sompi(1,b)==.Some("0.00000001")
    assert format_sompi(123456789012345,a)==.Some("1,234,567.89012345")
    assert format_sompi(std.u64.MAX,b)==.Some("184467440737.09551615")
    assert format_currency(.Testnet10,120000000,b)==.Some("1.2 TKAS")
    assert format_currency(.Mainnet,100000000,a)==.Some("1.00000000 KAS")
    assert format_currency(.Devnet,0,b)==.Some("0 DKAS") && format_currency(.Simnet,0,b)==.Some("0 SKAS")
    assert delta(5,5)==Delta.NoChange && delta(5,6)==Delta.Increase && delta(5,4)==Delta.Decrease
    assert is_empty(zero())
}''')
    code.append(f'''test "invalid scripts addresses and network separation" {{
    assert script_for_address(.Devnet,"{sdk[0]['address']}") is .Err(.WrongNetwork)
    assert script_for_address(.Mainnet,"{sdk[0]['address'][:-1]}z") is .Err(.InvalidAddress)
    assert address_for_script(.Mainnet,0,[0x51])==.Err(.UnsupportedScript)
    assert address_for_script(.Mainnet,0,[32])==.Err(.UnsupportedScript)
}}''')
    code.append('''test "SDK display-only outgoing batch compound final and accepted exclusion" {
    let b=zero();b.mature=1000;b.pending=10000000;b.mature_utxo_count=4
    let rows=[
       OutgoingProjection{accepted:false,batch:true,payment:.Some(500),input_total:610,output_total:600,fees:10},
       OutgoingProjection{accepted:false,batch:false,payment:.None,input_total:710,output_total:700,fees:10},
       OutgoingProjection{accepted:false,batch:false,payment:.Some(300),input_total:500,output_total:490,fees:10},
       OutgoingProjection{accepted:true,batch:false,payment:.Some(999),input_total:1000,output_total:999,fees:1}]
    let .Ok(p)=project_outgoing(b,rows) else{assert false;return}
    assert p.consumed==1820 && p.outgoing_all==1630 && p.balance.mature==1190 && p.balance.outgoing==300
    assert p.balance.pending==10000000 && p.balance.mature_utxo_count==4 && !p.deficit && !p.live_balance_allowed
    let .Ok(deficit)=project_outgoing(zero(),[OutgoingProjection{accepted:false,batch:false,payment:.Some(20),input_total:5,output_total:0,fees:1}]) else{assert false;return}
    assert deficit.deficit && deficit.balance.mature==0
    assert format_balance(.Devnet,.None)==.Some("N/A DKAS")
    assert format_balance(.Mainnet,.Some(zero()))==.Some("0 KAS")
    let v=zero();v.mature=123400000000;v.pending=120000000
    assert format_balance(.Testnet10,.Some(v))==.Some("1,234 TKAS (1.2 TKAS pending)")
}''')
    ar=loadcheck(P/'historical-indexed-state-replay/source-receipt.json','67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53')
    archive=ROOT/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';assert sha(archive.read_bytes())=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
    with gzip.open(archive,'rt')as f:
        next(f)
        for i in range(689):block=json.loads(next(f))
    daa=block['header']['daaScore'];seed=ar['selected_seeds']['688'];rs=seed['rows'];assert all(r['daa']<=daa for r in rs)
    spks={r['script']for r in rs};assert len(spks)==1;spk=bytes.fromhex(next(iter(spks)));address=addr('kaspadev',0,spk[1:-1]);assert script(0,spk[1:-1])==spk
    missing=next(r['address']for r in sdk if r['prefix']=='kaspadev'and r['version']==0 and r['payloadHex']=='00'*32)
    expected=balances(rs,daa,50,100,10);alt=balances(rs,daa,50,201,5)
    assert expected['mature_utxo_count']+expected['pending_utxo_count']+expected['stasis_utxo_count']==len(rs)==1158
    assert expected['mature']+expected['pending']+expected['stasis_amount_diagnostic']==sum(r['value']for r in rs)
    # Prior exact verified public fixture source, not personal wallet data.
    prior=(P/'mempool-validation/native-full-tests.blood.native').read_bytes()
    assert sha(prior)=='fb287a23c881ee032f3555dad0891ae82562e836c3d09e1f835a02177d38da68'
    prior=prior.decode()
    native=['namespace kaspa.wallet_readonly',prior[prior.index('fn read_num'):prior.index('fn ab688')],prior[prior.index('fn ab688'):prior.index('fn ab687')],prior[prior.index('fn seed688'):prior.index('fn seed1984')]]
    native.append(f'''test "native actual public archived rooted watch address SDK default and override balances" {{
    let .Ok(b)=kaspa.historical_indexed.bind_source(.Custom450,ab688(),seed688()) else{{assert false;return}}
    let .Ok(s)=kaspa.utxo_availability.from_archive(b) else{{assert false;return}}
    let .Ok(v)=archive_snapshot(b,s,["{address}","{missing}"],.Devnet,parameters(.Devnet)) else{{assert false;return}}
    assert balance_total(v)=={bal(expected)}
    assert snapshot_row(v)==688 && snapshot_daa(v)=={daa} && snapshot_root(v)=={hx(bytes.fromhex(seed['root']))}
    assert !live_balance_allowed(v) && snapshot_network(v)==Network.Devnet
    let a=per_address(v);assert a.len()==2 && a[0].address=="{address}" && a[0].balance==balance_total(v) && a[1].balance==zero()
    let .Ok(p)=checked_params(.Devnet,201,5) else{{assert false;return}}
    let .Ok(w)=archive_snapshot(b,s,["{address}"],.Devnet,p) else{{assert false;return}}
    assert balance_total(w)=={bal(alt)} && snapshot_params(w)==p && !live_balance_allowed(w)
    assert archive_snapshot(b,s,["{address}","{address}"],.Devnet,parameters(.Devnet)) is .Err(.DuplicateAddress)
    assert archive_snapshot(b,s,["{address}"],.Testnet10,parameters(.Testnet10)) is .Err(.WrongNetwork)
    assert archive_snapshot(b,s,["{address}"],.Devnet,parameters(.Mainnet)) is .Err(.InvalidThresholds)
}}''')
    save('source-receipt.json',json.dumps(dict(reference_sha256=refs,sdk_address_vectors_sha256=sha(path.read_bytes()),address_vectors=len(sdk),archived_public_fixture=dict(row=688,root=seed['root'],daa=daa,matched_rows=len(rs),address=address,absent_address=missing,default_sdk_devnet=expected,override_devnet=alt)),indent=2)+'\n')
    save('wallet-tests.blood','\n\n'.join(code)+'\n')
    save('native-full-tests.blood.native','\n\n'.join(native)+'\n')
if __name__=='__main__':main()
