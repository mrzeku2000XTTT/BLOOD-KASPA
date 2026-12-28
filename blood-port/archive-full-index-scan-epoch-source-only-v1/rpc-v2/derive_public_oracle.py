"""Portable exact fixture projection of source58's already frozen generator.

No archive dump, compiler, tool execution, network or file writes. Only the
pinned public archive metadata JSON creates static original schema vectors.
"""
import hashlib,json

def derive_public_oracle(fixture: bytes):
    if not __debug__:
        raise ValueError("assertion-enabled Python required")
    if hashlib.sha256(fixture).hexdigest()!='1f26447f7326e25ec18ff5cac14c5325609139bf140b5b815450170f1ac5d706':
        raise ValueError("unexpected public archive fixture manifest")
    j=json.loads(fixture);MAX=(1<<64)-1
    result={}
    def emit(path,data):
        assert path not in result
        result[path]=data.encode('utf-8')
    def u(x):
        assert 0<=x<=MAX
        b=bytearray()
        while x>=128:b.append((x&127)|128);x>>=7
        b.append(x)
        return bytes(b)
    def v(n,x,optional=False):
        return u(n*8)+u(x) if optional or x else b''
    def m(n,x):return u(n*8+2)+u(len(x))+x
    def s(n,x,optional=False):return m(n,x.encode()) if optional or x else b''
    def point(tx,index):return s(1,tx)+v(2,index)
    def cursor(c):
        return s(1,c['address'],True)+v(2,c['daa'])+m(3,point(c['txid'],c['index']))
    def before(token,addresses):
        if token is None:return None
        b=bytes.fromhex(token)
        assert len(b)==153 and b[:4]==b'KBI1' and hashlib.sha256(b[:121]).digest()==b[121:] and b[76]<len(addresses)
        return {'address':addresses[b[76]],'daa':int.from_bytes(b[77:85],'little'),'txid':b[85:117].hex(),'index':int.from_bytes(b[117:121],'little')}
    def row(x):
        spk=v(1,x['scriptVersion'])+s(2,x['scriptPublicKey'])
        utxo=v(1,int(x['amountSompi']))+m(2,spk)+v(3,x['blockDaaScore'])+v(4,int(x['isCoinbase']))
        if x['covenantId'] is not None:utxo+=s(6,x['covenantId'])
        return s(1,x['address'])+m(2,point(x['txid'],x['index']))+m(3,utxo)
    def req(id,addresses,lo,hi,limit,cur=None,explicit_range=False):
        a=b''.join(s(1,x) for x in addresses)
        if lo!=0 or explicit_range:a+=v(2,lo,True)
        if hi!=MAX or explicit_range:a+=v(3,hi,True)
        if cur is not None:a+=m(4,cursor(cur))
        if limit is not None:a+=v(8,limit,True)
        return v(101,id)+m(1120,a)
    def reply(id,rows,next_):
        return v(101,id)+m(1121,b''.join(m(1,row(x)) for x in rows)+(m(2,cursor(next_)) if next_ is not None else b''))
    cases=[]
    watch=[j['absent'],j['watch']]
    for x in j['states']:
        for k,p in enumerate(x['pages']):
            id=[0,MAX,x['row'],17][k]
            lo=int(p['from_daa']);hi=int(p['to_daa']);lim=int(p['limit'])
            c=before(p['input_token'],watch);n=before(p['next_token'],watch)
            if c:assert (c['address'],c['daa'],c['txid'],c['index'])==tuple(p['entries'][0][k] for k in ['address','blockDaaScore','txid','index'])
            cases.append(dict(row=x['row'],at=k,name=p['name'],request=req(id,watch,lo,hi,lim,c,k==1).hex(),reply=reply(id,p['entries'],n).hex(),input_cursor=c,next_cursor=n,rows=len(p['entries'])))
        cases.append(dict(row=x['row'],at=4,name='absent address',request=req(0,[j['absent']],0,MAX,3).hex(),reply=reply(0,[],None).hex(),input_cursor=None,next_cursor=None,rows=0))
    assert len(cases)==20
    # Pure canonical optional/zero/covenant encoding. These are synthetic typed
    # values, not proof records, and never call the public session issuer.
    synthetic=[dict(address='',txid='00'*32,index=0,amountSompi='0',blockDaaScore=0,isCoinbase=False,scriptVersion=0,scriptPublicKey='',covenantId=None),
     dict(address=j['watch'],txid='ab'*32,index=4294967295,amountSompi=str(MAX),blockDaaScore=MAX,isCoinbase=True,scriptVersion=65535,scriptPublicKey='abcd',covenantId='01'*32)]
    c=cases[0]['next_cursor'];assert c
    syn_reply=reply(MAX,synthetic,c).hex()
    a=s(1,j['watch']);limit=v(8,3,True)
    def env(body,id=0):return v(101,id)+m(1120,body)
    bad=[
    ('no method',v(101,1),'Malformed'),('wrong method',m(1052,a),'Unsupported'),
    ('two methods',env(a+limit)+m(1052,a),'Malformed'),('duplicate id',v(101,1)+v(101,2)+env(a+limit),'Malformed'),
    ('unknown body',env(a+limit+v(7,1)),'Malformed'),('wrong body wire',env(a+v(8,0,True)+m(8,b'')),'Malformed'),
    ('duplicate limit',env(a+limit+limit),'Malformed'),('nonminimal tag',b'\x82\x80\x00\x00','Malformed'),
    ('truncated length',env(a+limit)[:-1],'Malformed'),('no limit',env(a),'Bounds'),
    ('zero limit',env(a+v(8,0,True)),'Bounds'),('129 limit',env(a+v(8,129)),'Bounds'),
    ('empty address list',env(limit),'Bounds'),('33 unique slots cap',env(a*33+limit),'DuplicateAddress'),
    ('inverted range',env(a+v(2,12)+v(3,11)+limit),'Bounds'),('duplicate address',env(a+a+limit),'DuplicateAddress'),
    ('wrong network',env(s(1,j['watch'].replace('kaspadev','kaspa'))+limit),'InvalidAddress'),
    ('bad utf8',env(m(1,b'\xff')+limit),'Malformed'),
    ('missing cursor address',env(a+m(4,v(2,c['daa'])+m(3,point(c['txid'],c['index'])))+limit),'Cursor'),
    ('missing cursor outpoint',env(a+m(4,s(1,c['address'])+v(2,c['daa']))+limit),'Cursor'),
    ('cursor duplicate nested id',env(a+m(4,s(1,c['address'])+m(3,s(1,c['txid'])+s(1,c['txid'])))+limit),'Malformed'),
    ('cursor uppercase txid',env(a+m(4,s(1,c['address'])+m(3,point(c['txid'].upper(),c['index'])))+limit),'Cursor'),
    ('cursor oversized output index',env(a+m(4,s(1,c['address'])+m(3,point(c['txid'],4294967296)))+limit),'Cursor')]
    # Label 33 duplicate honestly; separate shape uses unique valid native
    # addresses in future independent test (source cap is checked before push).
    bad[13]=('33 repeated addresses refuses duplicate first',bad[13][1],bad[13][2])
    neg=[dict(name=n,request=b.hex(),error=e) for n,b,e in bad]
    # Real same-generation session mismatch requests are independent of local cursor
    # serialization. Mutate one field at a time, preserving syntactic validity.
    second=cases[1]
    wrong_c=dict(c);wrong_c['index']=(c['index']+1)%2**32
    wrong_daa=dict(c);wrong_daa['daa']+=1
    negative_session={
     'missing_echo':req(17,watch,0,MAX,5).hex(),
     'wrong_echo':req(17,watch,0,MAX,5,wrong_c).hex(),
     'wrong_daa':req(17,watch,0,MAX,5,wrong_daa).hex(),
     'wrong_order':req(17,watch[::-1],0,MAX,5,c).hex(),
     'wrong_range':req(17,watch,0,MAX-1,5,c).hex(),
     'fresh_with_echo':second['request']}
    doc=dict(scope='SOURCE-ONLY independent protobuf projection; not executed original protoc',fixture_sha256=hashlib.sha256(fixture).hexdigest(),cases=cases,pure_synthetic=dict(rows=synthetic,cursor=c,reply=syn_reply),decoder_refusals=neg,session_refusals=negative_session)
    emit('WIRE-ORACLE.json',json.dumps(doc,indent=2)+'\n')
    t=['namespace kaspa.archive_full_joint', 'priv struct WireCase{request:Vec<u8>,reply:Vec<u8>}','priv fn archive_wire_case(row:u64,at:u64)->Option<WireCase>{']
    # Actual joint namespace obtained from independent pinned source, not guessed.
    joint='namespace kaspa.full_archive_joint'
    t[0]=joint
    for q in cases:t.append(f'    if row=={q["row"]}&&at=={q["at"]}{{return .Some(WireCase{{request:unhex(b"{q["request"]}"),reply:unhex(b"{q["reply"]}")}})}}')
    t+=['    .None','}']
    for name,h in negative_session.items():t.append(f'priv fn archive_wire_{name}()->Vec<u8>{{unhex(b"{h}")}}')
    emit('native-only/joint/archive_v2_expected.blood','\n'.join(t)+'\n')
    # Test source deliberately keeps expected strings as independent literals.
    u_=['namespace kaspa.archive_address_index','priv fn archive_v2_unhex(s:str)->Vec<u8>{let .Some(b)=unhex(s,s.len()/2) else{return []};move b}',
        'test "vm archive v2 decoder strict wire controls" {']
    for n in neg:u_.append(f'    // {n["name"]}\n    assert archive_v2_decode(archive_v2_unhex("{n["request"]}")) is .Err(.{n["error"]})')
    first=cases[0]['request'];second=cases[1]['request']
    u_ += [f'    let .Ok(a)=archive_v2_decode(archive_v2_unhex("{first}")) else{{assert false;return}}',
           '    assert a.id==0&&a.from==0&&a.to==std.u64.MAX&&a.limit==3&&a.addresses.len()==2&&a.cursor.is_none()',
           f'    let .Ok(b)=archive_v2_decode(archive_v2_unhex("{second}")) else{{assert false;return}}',
           '    assert b.id==std.u64.MAX&&b.from==0&&b.to==std.u64.MAX&&b.limit==5&&b.cursor.is_some()',
           '    assert archive_v2_decode(Vec.filled(4097,0u8)) is .Err(.Malformed)',
           '    let many:Vec<u8>=[];for j in 0..33{',
           '        let .Some(a)=kaspa.address.encode("kaspadev",0,Vec.filled(32,j.to_u8())) else{assert false;return}',
           '        archive_v2_text(mut many,1,a)',
           '    };archive_v2_num(mut many,8,1);let packet:Vec<u8>=[];message(mut packet,1120,many)',
           '    assert packet.len()<=MAX_ARCHIVE_REQUEST&&archive_v2_decode(packet) is .Err(.Bounds)','}',
           'test "vm archive v2 protobuf nested optional max and covenant" {',
           '    let rows=[ScanEpochRpcRow{address:.None,outpoint:ScanEpochRpcOutpoint{transaction_id:[0u8;32],index:0},',
           '        utxo_entry:ScanEpochRpcUtxo{amount:0,script_public_key:ScanEpochRpcScript{version:0,script:[]},block_daa_score:0,is_coinbase:false,covenant_id:.None}},',
           f'        ScanEpochRpcRow{{address:.Some("{j["watch"]}"),outpoint:ScanEpochRpcOutpoint{{transaction_id:[171u8;32],index:4294967295u32}},',
           '        utxo_entry:ScanEpochRpcUtxo{amount:std.u64.MAX,script_public_key:ScanEpochRpcScript{version:65535u16,script:[171u8,205u8]},block_daa_score:std.u64.MAX,is_coinbase:true,covenant_id:.Some(Vec.filled(32,1u8))}}]',
           f'    let .Ok(req)=archive_v2_decode(archive_v2_unhex("{second}")) else{{assert false;return}}',
           '    let .Ok(out)=archive_v2_encode(std.u64.MAX,rows,req.cursor) else{assert false;return}',
           f'    assert out==archive_v2_unhex("{syn_reply}")',
           '    let .Ok(empty)=archive_v2_encode(0,[],.None) else{assert false;return}',
           f'    assert empty==archive_v2_unhex("{reply(0,[],None).hex()}")','}',
           'test "vm archive v2 encapsulation bound and no partial append" {',
           '    let x:Vec<u8>=Vec.filled(65534,0u8);assert archive_v2_append(mut x,1,[]) is .Ok(());assert x.len()==65536',
           '    assert archive_v2_append(mut x,1,[]) is .Err(.TooLarge);assert x.len()==65536',
           '    let y:Vec<u8>=Vec.filled(65533,0u8);assert archive_v2_append(mut y,1,[1u8,2u8]) is .Err(.TooLarge);assert y.len()==65533',
           '    let large=ScanEpochRpcRow{address:.None,outpoint:ScanEpochRpcOutpoint{transaction_id:[0u8;32],index:0},',
           '        utxo_entry:ScanEpochRpcUtxo{amount:1,script_public_key:ScanEpochRpcScript{version:0,script:Vec.filled(8192,1u8)},block_daa_score:0,is_coinbase:false,covenant_id:.None}}',
           '    assert archive_v2_encode(0,[large.clone(),large.clone(),large.clone(),large.clone(),large],.None) is .Err(.TooLarge)',
           '}']
    emit('overlay/full-address/archive_v2_wire_tests.blood','\n'.join(u_)+'\n')
    return result
