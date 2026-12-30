#!/usr/bin/env python3
"""Source-only public FullIndex scan/epoch overlay verifier.
Reads explicit local pinned repository/source references; no fetch, mount,
compiler, project/Rust execution, archive data, credentials or native process.
"""
if not __debug__: raise SystemExit("Assertions/verification must be enabled; no source credit")
from pathlib import Path, PurePosixPath
import argparse, ast, hashlib, json, os, re, runpy, stat
H=Path(__file__).resolve().parent
MAX_FILE=16*1024*1024
MAX_TOTAL=64*1024*1024
HASHES={
 'BASE-VM':'ed594b52899d8150b1462218d4949924415bbc6d8dc141bc96598f2a2c04459a',
 'BASE-NATIVE':'8b5d2869345a11caf1c87f50072685afcb5b41d7aa0b1cfac2ac044fe7dbc20e',
 'EPOCH-VM':'4a1b137366c11e610a8987889acae8737e7861d9797b68241fcd5dcc68bd62d8',
 'EPOCH-NATIVE':'e8b050bf8f878776e7eb7e8976a3a7bd7c012c3713cf621bed51fc4bdcf82883',
 'RPC-VM':'dd8ee5a3658101a2dc39defa97f132eb9260a9e04e8122cd43ab9507b58a8eaa',
 'RPC-NATIVE':'b519fe1d9f3f5ab2993a4deab679cdcd3ea5eb6cfa22f7f21fb5ac52a3da7cc9'}
def require(ok,reason):
    if not ok: raise ValueError(reason)
def sha(b):return hashlib.sha256(b).hexdigest()
def gitblob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def relpath(name):
    p=PurePosixPath(name)
    require(not p.is_absolute() and str(p)==name and name not in ('','.'),
            'noncanonical source relative path')
    require(all(re.fullmatch(r'[A-Za-z0-9._-]+',x)and x not in ('.','..') for x in p.parts),
            'unsafe source relative path')
    return p.parts
def local_root(p):
    q=Path(os.path.abspath(p))
    require(q.resolve(strict=True)==q and stat.S_ISDIR(q.lstat().st_mode),'ordinary non-symlink local root required')
    return q
def read_regular(root,name,digest=None):
    cur=root
    parts=relpath(name)
    for part in parts[:-1]:
        cur=cur/part
        require(stat.S_ISDIR(cur.lstat().st_mode),'non-directory/symlink source parent')
    cur=cur/parts[-1];st=cur.lstat()
    require(stat.S_ISREG(st.st_mode)and st.st_size<=MAX_FILE,'regular bounded source required')
    fd=os.open(cur,os.O_RDONLY|getattr(os,'O_BINARY',0)|getattr(os,'O_NOFOLLOW',0))
    # Stable explicit local source tree only; no hostile ancestor race claims.
    def stamp(t):return (t.st_dev,t.st_ino,t.st_size,t.st_mtime_ns,t.st_ctime_ns,stat.S_IFMT(t.st_mode))
    with os.fdopen(fd,'rb')as f:
        require(stamp(os.fstat(f.fileno()))==stamp(st),'source replaced before read')
        raw=f.read(MAX_FILE+1)
        require(stamp(os.fstat(f.fileno()))==stamp(st),'source changed while reading')
    require(len(raw)==st.st_size and len(raw)<=MAX_FILE and stamp(cur.lstat())==stamp(st),'source length/identity changed while reading')
    if digest is not None:require(sha(raw)==digest,'source hash mismatch: '+name)
    return raw
def wire(rows):return ''.join(f'{h}  {n}\n'for n,h in sorted(rows.items())).encode()
def parse(raw,canonical=True):
    rows={}
    for line in raw.decode('ascii').splitlines():
        h,n=line.split('  ',1);relpath(n)
        require(re.fullmatch(r'[0-9a-f]{64}',h)and n not in rows,'malformed/duplicate ledger')
        rows[n]=h
    if canonical:require(wire(rows)==raw,'noncanonical ledger order')
    return rows
def package_integrity():
    raw=read_regular(H,'PACKAGE-SHA256.txt')
    rows=parse(raw)
    allowed=set(rows)|{'PACKAGE-SHA256.txt'}
    dirs=set()
    for n in allowed:
        parts=relpath(n)
        for j in range(1,len(parts)):dirs.add('/'.join(parts[:j]))
    seen=set()
    def walk(folder,prefix=''):
        for x in sorted(folder.iterdir()):
            n=prefix+x.name;st=x.lstat()
            if stat.S_ISDIR(st.st_mode):
                require(n in dirs,'unexpected source packet directory')
                walk(x,n+'/')
            else:
                require(n in allowed and stat.S_ISREG(st.st_mode),'unexpected/nonregular source packet file')
                seen.add(n)
    walk(H)
    require(seen==allowed,'incomplete packet')
    for n,h in rows.items():read_regular(H,n,h)
    return sha(raw)
def ledgers(name):
    path=f'rpc-v2/PROPOSED-{name[4:]}-SHA256.txt' if name.startswith('RPC-') else f'ledgers/{name}-SHA256.txt'
    raw=read_regular(H,path,HASHES[name])
    return parse(raw,canonical=not name.startswith('BASE-'))
def pinned_inputs(node,rust):
    pins=json.loads(read_regular(H,'SOURCE-PINS.json'))
    data={}
    for v in pins['node_sources']:
        n=v['path'];b=read_regular(node,n,v['sha256'])
        require(gitblob(b)==v['git_blob'],'public Git blob mismatch: '+n);data[n]=b
    refs=json.loads(read_regular(H,'compatibility/ORIGINAL-SOURCE-PINS.json'))
    require(refs['rust_ref']==pins['rust_reference_commit']=='2607c4629fe3eddad4e957247c6955358fc96e04','reference identity mismatch')
    for n,v in refs['source_spans'].items():
        b=read_regular(rust,n,v['sha256']);require(gitblob(b)==v['git_blob'],'original reference Git blob mismatch: '+n)
    return data
def once(raw,old,new):
    require(raw.count(old)==1,'exact source transform mismatch')
    return raw.replace(old,new,1)
def original_workspace(data,mode):
    run=data['blood-port/archive-full-type-state/run_tests.sh'].decode()
    starts=re.findall(r"^printf '(Workspace .*?)' > \"\$scratch/workspace.blood\"$",run,re.M)
    require(len(starts)==1,'canonical workspace literal missing')
    ws=starts[0].replace('\\n','\n').encode()
    ws=once(ws,b'],toolchain:',b',"disk-index-legacy","disk-key","disk-value","disk-persist","disk-journal","archive-full-disk"],toolchain:')
    ws=once(ws,b'],toolchain:',b',"joint"],toolchain:')
    ws=once(ws,b'],toolchain:',b',"address","full-address"],toolchain:')
    if mode=='VM':ws=once(ws,b',"joint"',b'')
    return ws
def epoch_expected(data):
    f=json.loads(data['blood-port/archive-full-address-index/fixture-manifest.json'])
    lines=['namespace kaspa.full_archive_joint','priv struct ExpectedEpochCursor{address:str,daa:u64,id:Vec<u8>,index:u32}','priv fn expected_epoch_cursor(row:u64,at:u64)->Option<ExpectedEpochCursor>{']
    count=0
    for r in f['states']:
        for pos,p in enumerate(r['pages']):
            t=p['next_token']
            if t is None:continue
            b=bytes.fromhex(t)
            require(len(b)==153 and b[:4]==b'KBI1'and sha(b[:121])==b[121:].hex(),'public cursor digest mismatch')
            require(int.from_bytes(b[4:12],'little')==r['row']and b[12:44].hex()==r['root'],'public cursor root/row mismatch')
            addresses=[f['absent'],f['watch']]
            q=b'KBINDEXQUERY1'+p['from_daa'].to_bytes(8,'little')+p['to_daa'].to_bytes(8,'little')+bytes([len(addresses)])
            for a in addresses:q+=bytes([len(a)])+a.encode()
            require(b[44:76]==hashlib.sha256(q).digest() and b[76]==1,'public cursor query/slot mismatch')
            daa=int.from_bytes(b[77:85],'little');id=b[85:117].hex();index=int.from_bytes(b[117:121],'little')
            require(p['from_daa']<=daa<=p['to_daa'],'public cursor range mismatch')
            if pos in (0,2):
                n=r['pages'][pos+1];first=n['entries'][0]
                require(n['input_token']==t and (first['address'],first['blockDaaScore'],first['txid'],first['index'])==(f['watch'],daa,id,index),'public first-unreturned mismatch')
            lines.append(f' if row=={r["row"]}&&at=={pos}{{return .Some(ExpectedEpochCursor{{address:watch_address(),daa:{daa},id:unhex(b"{id}"),index:{index}}})}}')
            count+=1
    require(count==16,'public archive fixture cursor count mismatch')
    return '\n'.join(lines+[' .None','}','']).encode()
def native_previous_transform(data,new,base):
    # Independently replay only the literal pre-existing public assembler's
    # three source substitutions, never execute its staging/main function.
    seed=data['blood-port/archive-full-type-state/native_tests.blood']
    asm=ast.parse(data['blood-port/archive-full-address-index/stage.py'].decode())
    changes=[]
    for node in ast.walk(asm):
        if isinstance(node,ast.Assign)and isinstance(node.value,ast.Call)and isinstance(node.value.func,ast.Name)and node.value.func.id=='once' and 41<=node.lineno<=67:
            a,b=map(ast.literal_eval,node.value.args[1:])
            changes.append((node.lineno,a.encode(),b.encode()))
    require(len(changes)==3,'canonical native test transform count')
    prior=seed
    for _,a,b in sorted(changes):prior=once(prior,a,b)
    require(sha(prior)==base['joint/native_tests.blood'],'canonical native test source drift')
    require(prior.count(b'assert exact_index(')==6,'prior historical test call count')
    expected=prior.replace(b'assert exact_index(',b'assert exact_index(p,')
    line=b'        assert kaspa.archive_address_index.full_page(read,[absent_address(),watch_address()],0,std.u64.MAX,3,.Some(cursor_prev)) is .Err(.Cursor)\n'
    expected=once(expected,line,line+line.replace(b'full_page',b'full_scan_page'))
    line=b'    assert first_token(final_index)==first_token(earlier)\n'
    expected=once(expected,line,line+b'    assert exact_epoch_same_root_refusal(earlier,final_index)\n')
    require(new['joint/native_tests.blood']==expected,'prior native test modifications not exact additive calls')
    old=data['blood-port/archive-full-address-index/query_tests.blood']
    require(sha(old)==base['joint/query_tests.blood'],'prior exact query source drift')
    q=new['joint/query_tests.blood']
    # Remove exactly the reviewed addition-formula helper and extra checks
    # to prove every original query assertion remains byte-identical.
    a=q.index(b'// Test-only independent Rust SDK addition-formula')
    b=q.index(b'priv fn exact_index(',a)
    q=q[:a]+q[b:]
    q=once(q,b'priv fn exact_index(p:kaspa.archive_full.Proof,i:',b'priv fn exact_index(i:')
    a=q.index(b'    // Exact sealed display read.')
    b=q.index(b'    let .Ok(empty)=',a)
    q=q[:a]+q[b:]
    for line in (b'    if !exact_scan_empty(i,e,generation){return false}\n',b'        if !exact_scan_page(i,e,a,generation){return false}\n',b'    if !exact_epoch_all(i,e,revision,active,generation){return false}\n'):
        q=once(q,line,b'')
    require(q==old,'prior query controls not byte-identical')
    return prior,old

def epoch_plan(data,mode):
    require(mode in ('VM','NATIVE'),'mode')
    base=ledgers('BASE-'+mode);target=ledgers('EPOCH-'+mode)
    orig_name=f'blood-port/archive-full-address-index/STAGED-{mode}-SHA256.txt'
    require(read_regular(H,f'ledgers/BASE-{mode}-SHA256.txt',HASHES['BASE-'+mode])==data[orig_name] and parse(data[orig_name],canonical=False)==base,'canonical base source ledger differs')
    ws=original_workspace(data,mode);pkg=data['blood-port/archive-full-address-index/package.blood']
    require(sha(ws)==base['workspace.blood']and sha(pkg)==base['full-address/package.blood'],'original workspace/package mismatch')
    new={'workspace.blood':once(ws,b'],toolchain:',b',"maturity","reducer"],toolchain:'),
         'full-address/package.blood':once(pkg,b'deps:[',b'deps:[Dep{name:"kaspa_wallet_maturity_core"},Dep{name:"kaspa_wallet_notification_reducer"},')}
    old_wallet=data['blood-port/wallet-readonly-context/wallet.blood'].decode()
    new['maturity/package.blood']=b'Package{name:"kaspa_wallet_maturity_core",src:".",caps:[]}\n'
    new['maturity/maturity.blood']=(old_wallet[:old_wallet.index('pub fn prefix(')]+old_wallet[old_wallet.index('// Compare age rather than adding'):old_wallet.index('pub struct WatchScript')]).encode()
    for n in ('package.blood','reducer.blood','tests.blood'):
        new['reducer/'+n]=data['blood-port/wallet-notification-reducer/reducer/'+n]
    for n in ('scan.blood','scan_tests.blood'):
        new['reducer/'+n]=data['blood-port/wallet-scan-consistency/reducer-overlay/'+n]
    require(base['utxo/state.blood']==sha(data['blood-port/utxo-state/state.blood']) and base['utxo/package.blood']==sha(data['blood-port/utxo-state/package.blood']),'shared typed UTXO source mismatch')
    # Package overlay is explicit allowlist, not an arbitrary directory copy.
    for n in ('display.blood','scan_page.blood','scan_page_tests.blood','scan_epoch.blood','scan_epoch_tests.blood'):
        path='full-address/'+n;new[path]=read_regular(H,'overlay/'+path)
    if mode=='VM':new['full-address/display_vm_tests.blood']=read_regular(H,'vm-only/full-address/display_vm_tests.blood')
    else:
        for n in ('query_tests.blood','native_tests.blood','scan_page_oracle.blood','scan_epoch_oracle.blood'):
            path='joint/'+n;new[path]=read_regular(H,'native-only/'+path)
        new['joint/epoch_expected.blood']=epoch_expected(data)
        native_previous_transform(data,new,base)
    hashes={k:sha(v)for k,v in new.items()}
    expected_changes={'workspace.blood','full-address/package.blood'}|({'joint/query_tests.blood','joint/native_tests.blood'}if mode=='NATIVE'else set())
    require(set(new)&set(base)==expected_changes,'unexpected modified canonical source')
    require(base|hashes==target,'consolidated stage hash mismatch')
    require(len(base)==(126 if mode=='VM'else 130)and len(target)==(139 if mode=='VM'else 145),'stage counts')
    return base,target,new
RPC_MANIFEST='772614726f26d99a5ea761164157d472733ed3882257f11da35fa11a55860939'
def rpc_layer(node,rust):
    # The separately reviewed sanitized layer and its manifest are exact
    # bundled source. Check every listed file before importing its pure
    # source projection; no old development source scripts are included.
    layer=H/'rpc-v2'
    entries=parse(read_regular(layer,'PACKAGE-SHA256.txt',RPC_MANIFEST))
    for n,h in entries.items():read_regular(layer,n,h)
    env=runpy.run_path(str(layer/'verify_rpc_v2.py'))
    fixture,summary=env['verify_public_pins'](layer,node,rust,RPC_MANIFEST)
    return layer,env,fixture,summary
def rpc_static(node,rust,mode,prior):
    layer,env,fixture,pins=rpc_layer(node,rust)
    overlay=env['source_overlay'](layer,mode,fixture,RPC_MANIFEST)
    changed={'joint/query_tests.blood','joint/native_tests.blood'} if mode=='NATIVE' else set()
    require(set(overlay)&set(prior)==changed,'unexpected archival wire source overlap')
    expected=ledgers('RPC-'+mode)
    require(prior|{n:sha(b)for n,b in overlay.items()}==expected,'exact optional RPC candidate digest composition differs')
    require(all(expected[n]==h for n,h in prior.items()if n.endswith('package.blood')or n=='workspace.blood'),'RPC manifest changed')
    return expected,pins
def rpc_apply(node,rust,mode,base,prior):
    expected,pins=rpc_static(node,rust,mode,prior)
    layer,env,fixture,_=rpc_layer(node,rust)
    out=env['apply_rpc_v2'](base,mode,layer,fixture,RPC_MANIFEST)
    require({n:sha(b)for n,b in out.items()}==expected,'complete RPC stage bytes differ')
    return out,expected
def verify(node,rust):
    package=package_integrity();data=pinned_inputs(node,rust)
    results={}
    for mode in ('VM','NATIVE'):
        base,target,new=epoch_plan(data,mode)
        rpc,pins=rpc_static(node,rust,mode,target)
        results[mode]={'base':len(base),'epoch':len(target),'epoch_ledger':sha(wire(target)),
            'added':len(set(new)-set(base)),'changed':len(set(new)&set(base)),
            'optional_rpc':len(rpc),'optional_rpc_ledger':sha(wire(rpc))}
    return {'status':'PASS_SOURCE_ONLY_BASE_LEDGER_AND_OVERLAY_COMPOSITION','package_manifest':package,'stages':results,
            'rpc_public_source_pins':pins,
            'actual_base_stage_content_verified':False,'actual_compiler':False,'actual_runtime':False,'current_authority':False}
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--node-source',required=True);p.add_argument('--rust-source',required=True)
    a=p.parse_args()
    print(json.dumps(verify(local_root(a.node_source),local_root(a.rust_source)),indent=2,sort_keys=True))
