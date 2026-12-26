"""Exact previously verified p602 compact proof + UTXO and new independent
multipoint actual SMT witness, reconstructed archival producer only."""
from pathlib import Path
import argparse,hashlib,json,runpy,subprocess,sys,re,tempfile,shutil,os
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
A=P/'archive-compact-pruning-proof-wire';U=P/'archive-pruning-wire-utxo-state';M=P/'archive-smt-multipoint-stream';G=P/'archive-wire-scaled-proof-geometry';S=P/'scalable-pruning-proof-context'
sha=lambda x:hashlib.sha256(x).hexdigest();hx=bytes.fromhex;le=lambda n:int(n).to_bytes(8,'little')
a=argparse.ArgumentParser();a.add_argument('--write',action='store_true');a.add_argument('--emit',type=Path,required=True);a.add_argument('--multi-input',type=Path);o=a.parse_args();o.emit.mkdir(exist_ok=True)
# Exact prior independent descriptor/protobuf oracle definitions, do not
# rerun earlier UTXO or full native archival replay.
src=(A/'generate.py').read_text().split('a,pa=one(206')[0];assert src.count('return r,result')==1
g={'__file__':str(A/'generate.py')};exec(compile(src.replace('return r,result','return r,result,frames'),str(A/'generate.py'),'exec'),g)
aa=g['build'](206,657,None);bb=g['build'](402,855,aa);_,c,proof=g['one'](602,1052,bb,92)
cp=json.load(open(A/'source-receipt.json'));assert c==cp['actual'][1]
u=json.load(open(U/'source-receipt.json'));geo=json.load(open(G/'source-receipt.json'));multi=json.load(open(M/'FIXTURES.json'));mm=next(x for x in multi['cases']if x['row']==602)
assert c['point_id']==u['point']==mm['point']==geo['point_id'] and c['point_root']==u['root']==geo['point_root'] and c['point_sequence']==u['sequence']==mm['sequence']==geo['point_sequence']
source=g['source'];assert sha(source)==cp['source_pin']==geo['source_pin']
# Recover only exact earlier original reconstructed UTXO wire; independent
# previous receipt proved typed state, root and all canonical wire bytes.
utxo=[hx(x)for x in re.findall(r'unhex\(b"([0-9a-f]+)"\)',(U/'utxo-fixture.blood.source').read_text())];assert len(utxo)==2 and sum(map(len,utxo))==u['wire_bytes']
def group(xs):return le(len(xs))+b''.join(le(len(x))+x for x in xs)
assert sha(b'KBAUTW01'+hx(u['point'])+hx(u['root'])+group(utxo))==u['wire_pin']==geo['snapshot_pin']
# Use prior independent exact multipoint case, no new source state calculation
# if known source inputs are available, otherwise regenerate from public archive.
def files(folder):
    v=[(folder/f'602-{x}.bin').read_bytes()for x in ('context','producer','tamper')]
    assert [sha(x)for x in v]==[mm['context_pin'],mm['producer_pin'],mm['tamper_pin']];return v
if o.multi_input:ctx,smtp,smtn=files(o.multi_input)
else:
    with tempfile.TemporaryDirectory(prefix='p602-original-smt-',dir=os.environ.get('TMPDIR')or H.parent.parent)as t:
        subprocess.run([sys.executable,str(M/'generate.py'),'--emit',t],check=True,timeout=360);ctx,smtp,smtn=files(Path(t))
def parse_group(data,start=0):
    n=int.from_bytes(data[start:start+8],'little');p=start+8;out=[]
    for _ in range(n):
        z=int.from_bytes(data[p:p+8],'little');p+=8;out.append(data[p:p+z]);p+=z
    return out,p
smt,pos=parse_group(smtp,8);bad,pos2=parse_group(smtn,8);assert smtp[:8]==smtn[:8]==b'KBMSMP01' and pos==len(smtp) and pos2==len(smtn) and len(smt)==len(bad)==2 and smt[0]==bad[0] and smt[1]!=bad[1]
headers,end=parse_group(ctx,272);assert len(headers)==3
assert mm['parent_row']==geo['application']['selected']==599 and mm['shortcut_row']==geo['application']['shortcut']==401
# Exact canonical point/parent/shortcut protobuf bytes independently encoded
# again from original full source raw canonical preimages.
hp=g['helper'];assert headers==[subprocess.check_output([g['proto'],f'-I{g["schema"]}','--encode=protowire.BlockHeader','p2p.proto'],input=hp['header_text'](hp['parse_preimage'](g['raw'][j])).encode('ascii'))for j in (602,599,401)]
snap=sha(b'KBASW001'+group(headers)+group(utxo)+group(smt));assert len(proof)==256
pack=g['pack'];quote=lambda x:'"'+''.join(f'\\{j:03o}'for j in x)+'"'
reqs=[pack('requestPruningPointProof {} request_id:92'),pack(f'requestPruningPointUTXOSet {{pruningPointHash {{bytes:{quote(hx(u["point"]))}}}}}'),pack(f'requestPruningPointSmtState {{pruningPointHash {{bytes:{quote(hx(u["point"]))}}}}}')]
# Note: field 44/59 zero route; route92 applies only to compact proof.
def events(ss):
    return [(0,reqs[0])]+[(1,f)for f in proof]+[(0,reqs[1])]+[(1,f)for f in utxo]+[(0,reqs[2])]+[(1,f)for f in ss]
ev=events(smt);neg=events(bad);assert len(ev)==len(neg)==263
def pin(ev):return sha(b'KBP602B1'+hx(c['point_id'])+hx(cp['source_pin'])+le(len(ev))+b''.join(bytes([n])+le(len(f))+hx(sha(f))for n,f in ev))
producer=b'KBP602P1'+group(proof)+group(utxo)+group(smt)
tamper=b'KBP602P1'+group(proof)+group(utxo)+group(bad)
# No data response bytes in consumer context except exact original canonical
# header source and true shortcut projection, separately checked in native harness.
pins=dict(source=cp['source_pin'],point=c['point_id'],parent=mm['parent'],shortcut=mm['shortcut'],root=u['root'],sequence=u['sequence'],compact_descriptor=c['descriptor'],compact_geometry=c['geometry'],compact_wire=c['wire_pin'],
 full_geometry=geo['geometry'],full_layout=geo['application']['layout_digest'],previous_full_candidate=geo['wire_pin'],utxo_wire=u['wire_pin'],utxo_state=u['state_digest'],utxo_payload=u['payload_sha256'],smt_root=mm['root'],smt_context=mm['context_pin'],smt_transcript=mm['transcript'],new_snapshot=snap,whole_transcript=pin(ev),tamper_transcript=pin(neg),producer_pin=sha(producer),tamper_pin=sha(tamper))
pins['proof_request']=reqs[0].hex();pins['utxo_request']=reqs[1].hex();pins['smt_request']=reqs[2].hex()
d=dict(scope='Previously verified original p602 compact proof+root-bound 987 UTXOs and distinct actual isolated prior SMT witness, exact reconstructed original producer, no historical capture or current adoption',pins=pins,counts=dict(proof_frames=256,proof_refs=513,proof_unique=192,utxo_rows=987,utxo_frames=2,smt_lanes=2,smt_frames=2,shortcut_links=67,app_events=263),source_dependencies={str(x.relative_to(P)):sha(x.read_bytes())for x in [A/'source-receipt.json',U/'source-receipt.json',U/'utxo-fixture.blood.source',G/'source-receipt.json',M/'PACKAGE-SHA256.txt',M/'VERIFICATION.json',M/'ACTUAL-MULTIPOINT-SMT.json',M/'FIXTURES.json',M/'core/stream.blood']})
def write(name,s):
    q=H/name
    if o.write:q.write_text(s)
    else:assert q.read_text()==s,name
write('FIXTURES.json',json.dumps(d,indent=2)+'\n')
s='namespace kaspa.archive_p602_bundle\n'
for k,v in pins.items():s+='priv fn pin_'+k+'()->Vec<u8>{['+','.join(map(str,hx(v)))+']}\n'
write('common/pins.blood',s)
for n,b in [('archive.bin',source),('smt-context.bin',ctx),('producer.bin',producer),('tamper.bin',tamper)]: (o.emit/n).write_bytes(b)
# Harness only; never client input or source linked into the consumer.
for n,y in [('full',ev),('tamper',neg)]: (o.emit/(n+'-events.json')).write_text(json.dumps([[d,b.hex()]for d,b in y],separators=(',',':'))+'\n')
print('exact p602 compact proof + UTXO and SMT producer',len(ev),'events',pins['whole_transcript'],pins['new_snapshot'],flush=True)
