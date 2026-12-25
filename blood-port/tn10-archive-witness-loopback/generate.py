#!/usr/bin/env python3
"""Exact original public fixture data, byte-equality projections, no generated history.
Only server fixture package receives complete archived BlockMessage response bytes.
Client fixtures contain canonical header pool, local seed body8, expected hashes.
"""
import argparse,gzip,hashlib,json,subprocess,sys,tempfile,re
from pathlib import Path
D=Path(__file__).resolve().parent;P=D.parent;ROOT=P.parent;ST=P/'tn10-native-catalog-extension';B=P/'tn10-header-bundle-context';SCHEMA=ROOT/'protocol/p2p/proto'
sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest()
hx=bytes.fromhex
order=[(7,400),(6,402),(4,403),(5,404),(3,405),(1,406),(2,407),(0,411)]
def quote(b):return '"'+''.join('\\%03o'%v for v in b)+'"'
def arr(b):return str(list(b))
def fn(name,b):return f'priv fn {name}()->Vec<u8> {{unhex(b"{b.hex()}")}}\n'
def unhex():return 'priv fn unhex(s:[u8])->Vec<u8>{let a:Vec<u8>=[];for i in 0..s.len()/2{let x=s[2*i];let y=s[2*i+1];a.push(((if x<=57{x-48}else{x-87})<<4)|(if y<=57{y-48}else{y-87}))};move a}\n'
def main():
    a=argparse.ArgumentParser();a.add_argument('--protoc',required=True);a.add_argument('--write-manifest',action='store_true');a.add_argument('--stage',type=Path,required=True);x=a.parse_args();d=x.stage
    m=json.loads((ST/'fixture-manifest.json').read_text());assert len(m['generations'])==16 and m['pools'][-1]['rows']==list(range(9))
    cap=json.load(gzip.open(B/'public-header-bundle.json.gz','rt'));v=json.loads((P/'cli-replay/public-tn10-same-block/vectors.json').read_text());raw=json.loads((P/'cli-replay/public-tn10-same-block/source.json').read_text())['blocks']
    assert len(cap['rows'])==251 and all(v[i]['hash']==cap['rows'][i]['id'] for i in range(9))
    # Stage original generator's exact publicly pinned data in temp, not any
    # executable. Original generator independently computes canonical hashes.
    with tempfile.TemporaryDirectory(prefix='archive-data-') as tmp:
        f=Path(tmp);subprocess.run([sys.executable,str(ST/'generate.py'),'--check','--emit',str(f),'--source',str(f)],check=True,timeout=180)
        generated=(f/'extended_oracle.blood').read_text();meta=[];server=[];common=[]
        common.append('namespace kaspa.archive_witness\n'+unhex())
        for i,p in enumerate(m['pools']):
            for name in (f'pool{i}',f'pool{i}_pin'):
                line=next(l for l in generated.splitlines() if l.startswith('priv fn '+name+'('));common.append(line+'\n')
        common.append('pub fn rows(k:u64)->Vec<kaspa.tn10_bundle.Input>{match k {'+', '.join(f'{i}=>pool{i}()' for i in range(6))+', _=>[]}}\n')
        common.append('pub fn pin(k:u64)->Vec<u8>{match k {'+', '.join(f'{i}=>pool{i}_pin()' for i in range(6))+', _=>[]}}\n')
        common.append('pub struct Meta {row:u64,route:u32,id:Vec<u8>,request:Vec<u8>,response_sha:Vec<u8>,response_bytes:u64,transactions:u64}\n')
        server.append('namespace kaspa.archive_witness_server\n'+unhex())
        def pack(txt):return subprocess.check_output([x.protoc,f'-I{SCHEMA}','--encode=protowire.KaspadMessage','messages.proto'],input=txt.encode('ascii'))
        for i,(orig,route) in enumerate(order):
            ident=hx(v[orig]['hash']);body=(f/f'reply{orig}.wire').read_bytes();r=m['files'][f'reply{orig}.wire'];assert len(body)==r['bytes'] and sha(body)==r['sha256'] and 0<len(body)<=16384
            req=pack(f'requestRelayBlocks {{hashes {{bytes:{quote(ident)}}}}} request_id:{route}')
            meta.append(dict(index=i,row=orig,route=route,id=ident.hex(),request=req.hex(),request_sha256=sha(req),response_sha256=sha(body),response_bytes=len(body),transactions=len(raw[orig]['transactions'])))
            server.append(fn(f'wire_{i}',body))
        server.append('priv fn response(i:u64)->Vec<u8>{match i {'+', '.join(f'{i}=>wire_{i}()' for i in range(8))+', _=>[]}}\n')
        common.append('pub fn metadata()->Vec<Meta>{['+', '.join('Meta {row:'+str(m0['row'])+',route:'+str(m0['route'])+',id:unhex(b"'+m0['id']+'"),request:unhex(b"'+m0['request']+'"),response_sha:unhex(b"'+m0['response_sha256']+'"),response_bytes:'+str(m0['response_bytes'])+',transactions:'+str(m0['transactions'])+'}' for m0 in meta)+']}\n')
        # Initial known target body is local explicit public seed, not a routed reply.
        b=(f/'body8.bin').read_bytes();assert sha(b)==m['files']['body8.bin']['sha256'] and b[:8]==b'KBNBODY1';n=int.from_bytes(b[8:10],'little');at=10;tx=[]
        for _ in range(n):
            z=int.from_bytes(b[at:at+4],'little');at+=4;tx.append(b[at:at+z]);at+=z
        assert at==len(b) and [t.hex() for t in tx]==v[8]['tx_preimages']
        client=['namespace kaspa.archive_witness_client\n'+unhex(),'priv fn seed_body()->Vec<Vec<u8>>{['+', '.join('unhex(b"'+a.hex()+'")' for a in tx)+']}\n']
        g=m['generations'];client.append('struct Expected {generation:Vec<u8>,catalog:Vec<u8>,checkpoint:Vec<u8>,source:Vec<u8>,source_count:u64,staged:u64,high:u32,bodies:u64}\n')
        client.append('priv fn expected()->Vec<Expected>{['+', '.join('Expected {generation:unhex(b"'+a['generation']+'"),catalog:unhex(b"'+a['catalog']+'"),checkpoint:unhex(b"'+a['checkpoint_pin']+'"),source:unhex(b"'+a['source_pin']+'"),source_count:'+str(a['source_count'])+',staged:'+str(a['staged'])+',high:'+str(a['high_water'])+',bodies:'+str(a['isolated_bodies'])+'}' for a in g)+']}\n')
        rootpin=json.loads((P/'full-window-history-authority/source-receipt.json').read_text())['tn10_genesis_proof_pin'];client.append(fn('configured_genesis_proof_pin',hx(rootpin)))
        # Hard separation: client compilation inputs have no response bodies.
        c=''.join(client);shared=''.join(common);sv=''.join(server)
        for i,_ in order:assert (f/f'reply{i}.wire').read_bytes().hex() not in c+shared
        for file,text in [('common/public_roster.blood',shared),('server/response_fixtures.blood',sv),('client/seed_expected.blood',c)]:
            (d/file).write_text(text)
        out=dict(scope='actual original archived historical full bodies reconstructed from public pinned data; exact transport test witnesses, never live history or accepted state',reference_header_pool_pin=m['pools'][-1]['pin'],source_pools=m['pools'],request_response_pairs=meta,replay_ms=1798150300000,
            local_target_id=v[8]['hash'],local_target_body_sha256=m['files']['body8.bin']['sha256'],configured_genesis_proof_pin=rootpin,expected_generations=g,storage_fixture_manifest_sha256=sha((ST/'fixture-manifest.json').read_bytes()),client_no_reply_wire_fixtures=True)
    data=json.dumps(out,indent=2)+'\n';target=D/'FIXTURES.json'
    if x.write_manifest:target.write_text(data)
    else:assert target.read_text()==data
    print('8 exact archive full body wires + independent field10 requests, 6 source pools / 16 original evidence generations; reply bytes staged ONLY in server package',flush=True)
if __name__=='__main__':main()
