#!/usr/bin/env python3
"""Stage 24-row evidence-only producer for the actual unified native node consumer.
No body reply fixtures are written into the consumer package.
"""
import argparse,hashlib,json,os,re,subprocess,sys,tempfile
from pathlib import Path
D=Path(__file__).resolve().parent;P=D.parent;B=P/'tn10-archive-witness-loopback';A=P/'tn10-public-capture24-adapter';G=P/'peer-grpc-transport';DUAL=P/'node-genesis-dual-service'
sha=lambda b:hashlib.sha256(b).hexdigest()
file_sha=lambda p:sha(p.read_bytes())
order=[(17,806),(19,807),(21,808),(9,804),(11,805)]
sys.dont_write_bytecode=True

def provenance(write=False):
    inputs=[B/'server/server.blood',B/'server/package.blood',B/'common/protocol.blood',B/'common/package.blood',A/'generate.py',A/'fixture-manifest.json',A/'verification.log',A/'producer_wire_tests.blood',P/'tn10-header-bundle-context/public-header-bundle.json.gz',P/'tn10-header-bundle-context/source-receipt.json',G/'pkg/grpc/server.blood',DUAL/'grpc-handler-accessors.blood',DUAL/'VERIFICATION.json',P.parent/'protocol/p2p/proto/p2p.proto',P.parent/'protocol/p2p/proto/messages.proto']
    s=''.join(f'{file_sha(f)}  {os.path.relpath(f,D)}\n' for f in sorted(inputs));p=D/'SOURCE-SHA256.txt'
    if write:p.write_text(s)
    else:assert p.read_text()==s
    return len(inputs)

def unhex():return 'priv fn unhex(s:[u8])->Vec<u8>{let a:Vec<u8>=[];for i in 0..s.len()/2{let x=s[2*i];let y=s[2*i+1];a.push(((if x<=57{x-48}else{x-87})<<4)|(if y<=57{y-48}else{y-87}))};move a}\n'
def hx(b):return 'unhex(b"'+b.hex()+'")'
def roster(raw,m):
    assert raw[:8]==b'KBNACQ01' and int.from_bytes(raw[8:10],'little')==2;at=10;pools=[]
    for v in m['pools']:
        pin=raw[at:at+32];clock=int.from_bytes(raw[at+32:at+40],'little');n=int.from_bytes(raw[at+40:at+42],'little');at+=42;rows=[]
        assert pin.hex()==v['pin'] and clock==m['clock_ms'] and n==len(v['rows'])
        for _ in range(n):
            id=raw[at:at+32];k=int.from_bytes(raw[at+32:at+36],'little');at+=36;pre=raw[at:at+k];at+=k
            assert len(id)==32 and len(pre)==k and 0<k<=16384 and hashlib.blake2b(pre,key=b'BlockHash',digest_size=32).digest()==id
            rows.append((id,pre))
        pin2=sha(b'KBTN1001'+n.to_bytes(8,'little')+b''.join(id+len(pre).to_bytes(8,'little')+pre for id,pre in rows));assert pin2==pin.hex()
        pools.append((pin,rows))
    assert at==len(raw);return pools

def prepare(root,write=False):
    n=provenance(write);m=json.loads((A/'fixture-manifest.json').read_text())
    assert [(r['row'],r['route']) for r in m['pairs']]==order and m['pools'][-1]['rows']==list(range(24)) and m['reference_pin']==m['pools'][-1]['pin']
    with tempfile.TemporaryDirectory(prefix='witness24-split-') as t:
        p=Path(t);subprocess.run([sys.executable,str(A/'generate.py'),'--check','--split',str(p)],check=True,timeout=240)
        producer=p/'producer';consumer=p/'consumer'
        assert sorted(x.name for x in producer.iterdir())==sorted(m['producer_files']+['manifest.json'])
        assert sorted(x.name for x in consumer.iterdir())==sorted(m['consumer_files']+['manifest.json'])
        assert (producer/'manifest.json').read_bytes()==(consumer/'manifest.json').read_bytes()==(A/'fixture-manifest.json').read_bytes()
        for name,r in m['files'].items():
            f=producer/name if name in m['producer_files'] else consumer/name;data=f.read_bytes();assert len(data)==r['bytes'] and sha(data)==r['sha256']
        pools=roster((consumer/'expanded24.roster').read_bytes(),m)
        full= pools[1][1];pin=pools[1][0]
        names=('witness24-common','witness24-server');common=root/names[0];serv=root/names[1];common.mkdir();serv.mkdir()
        # These common metadata and proof headers never contain full responses.
        source='namespace kaspa.archive_witness24\n'+unhex()
        source+='pub fn rows(k:u64)->Vec<kaspa.tn10_bundle.Input>{if k!=5{return []};['+','.join('kaspa.tn10_bundle.Input{id:'+hx(id)+',preimage:'+hx(pre)+'}' for id,pre in full)+']}\n'
        source+='pub fn pin(k:u64)->Vec<u8>{if k==5{'+hx(pin)+'}else{[]}}\n'
        source+='pub struct Meta {row:u64,route:u32,id:Vec<u8>,request:Vec<u8>,response_sha:Vec<u8>,response_bytes:u64,transactions:u64}\n'
        metadata=[];server='namespace kaspa.archive_witness24_server\n'+unhex()
        raw_replies=[]
        for i,((orig,route),e) in enumerate(zip(order,m['pairs'])):
            id=bytes.fromhex(e['id']);req=(consumer/f'request{orig}.wire').read_bytes();wire=(producer/f'reply{orig}.wire').read_bytes();assert full[orig][0]==id and sha(req)==e['request_sha256'] and sha(wire)==e['response_sha256'] and len(wire)==e['response_bytes']<=16384
            t=len(e['full_hashes']);metadata.append('Meta {row:'+str(orig)+',route:'+str(route)+',id:'+hx(id)+',request:'+hx(req)+',response_sha:'+hx(bytes.fromhex(e['response_sha256']))+',response_bytes:'+str(len(wire))+',transactions:'+str(t)+'}')
            server+=f'priv fn wire_{i}()->Vec<u8>{{{hx(wire)}}}\n';raw_replies.append(wire)
        source+='pub fn metadata()->Vec<Meta>{['+','.join(metadata)+']}\n'
        server+='priv fn response(i:u64)->Vec<u8>{match i {'+', '.join(f'{i}=>wire_{i}()' for i in range(5))+', _=>[]}}\n'
        assert all(w.hex() not in source for w in raw_replies)
        (common/'public_roster.blood').write_text(source);(serv/'response_fixtures.blood').write_text(server)
        src=(B/'common/protocol.blood').read_text();assert src.count('pub const COUNT:u64=8')==1
        src=src.replace('namespace kaspa.archive_witness\n','namespace kaspa.archive_witness24\n').replace('pub const COUNT:u64=8','pub const COUNT:u64=5')
        (common/'protocol.blood').write_text(src)
        (common/'package.blood').write_text((B/'common/package.blood').read_text().replace('kaspa_archive_witness_common','kaspa_archive_witness24_common'))
        s=(B/'server/server.blood').read_text();assert s.count('rows.len()!=9')==1 and s.count('(m!="full" && m!="reject")')==1
        s=s.replace('namespace kaspa.archive_witness_server','namespace kaspa.archive_witness24_server').replace('kaspa.archive_witness.','kaspa.archive_witness24.').replace('rows.len()!=9','rows.len()!=24').replace('(m!="full" && m!="reject")','(m!="all" && m!="reject")')
        (serv/'server.blood').write_text(s)
        (serv/'package.blood').write_text((B/'server/package.blood').read_text().replace('kaspa_archive_witness_server','kaspa_archive_witness24_server').replace('kaspa.archive_witness_server.main','kaspa.archive_witness24_server.main').replace('kaspa_archive_witness_common','kaspa_archive_witness24_common'))
        files=sorted(f for name in names for f in (root/name).glob('*.blood'));txt=''.join(f'{file_sha(f)}  {f.relative_to(root)}\n' for f in files);out=D/'OVERLAY-SHA256.txt'
        if write:out.write_text(txt)
        else:assert out.read_text()==txt
        print(f'{n} exact source pins, {len(files)} exact staged 24-witness sources. Producer-only 5 original response fixtures; consumer common metadata contains no reply bytes.',flush=True)
    return names

def stage_overlay(root,write=False):
    root=Path(root);names=prepare(root,write)
    ws=root/'workspace.blood';s=ws.read_text();match=re.search(r'members\s*:\s*(\[[^\]]*\])',s);assert match
    members=json.loads(match[1]);assert not any(n in members for n in names)
    # Reuse existing actual native gRPC runtime and verified handler accessor.
    g=root/'pkg/grpc/server.blood';orig=(G/'pkg/grpc/server.blood').read_bytes();patched=orig+b'\n'+(DUAL/'grpc-handler-accessors.blood').read_bytes()
    if g.read_bytes()==orig:g.write_bytes(patched)
    else:assert g.read_bytes()==patched
    ws.write_text(s[:match.start(1)]+json.dumps(members+list(names))+s[match.end(1):])
    return 'kaspa.archive_witness24_server.main'

def main():
    p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--write-pins',action='store_true');p.add_argument('--prepare-only',action='store_true');x=p.parse_args()
    if x.prepare_only:prepare(x.stage,x.write_pins)
    else:print(stage_overlay(x.stage,x.write_pins))
if __name__=='__main__':main()
