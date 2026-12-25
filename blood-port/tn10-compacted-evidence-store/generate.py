#!/usr/bin/env python3
"""Independent compact byte oracle from already verified original native
KBSYNC01/KBCAT001/KBCAND01 immutable generations (17..33). Those original
bytes were independently source-oracle checked in prior capacity run;
no new compact runtime output is an input to this oracle.
"""
from pathlib import Path
import argparse,hashlib,json,stat
H=Path(__file__).resolve().parent;P=H.parent;sha=lambda b:hashlib.sha256(b).digest();hx=bytes.fromhex;le=lambda n,w=8:int(n).to_bytes(w,'little');get=lambda b,i,w:int.from_bytes(b[i:i+w],'little');zero=bytes(32)
B=P/'tn10-public-capture32-adapter/fixture-manifest.json';C=P/'tn10-durable-evidence-capacity/oracle.json'
assert sha(B.read_bytes()).hex()=='fea94c32692fbd851e2b320c4da67f5ce8a5c57bd4dc9cae55989c0f04222159'
assert sha(C.read_bytes()).hex()=='66ba3fd9cf1d3ab5e90bdc2e61a73f293b6218743639bab9f3ddfad16b69d102'
b=json.loads(B.read_text());c=json.loads(C.read_text());old_receipt=json.loads((P/'tn10-unified-capture32-runtime/VERIFICATION.json').read_text());new_receipt=json.loads((P/'tn10-durable-evidence-capacity/VERIFICATION.json').read_text())
a=argparse.ArgumentParser();a.add_argument('old_prefix',type=Path);a.add_argument('capacity_prefix',type=Path);a.add_argument('--record',action='store_true');z=a.parse_args()
assert z.old_prefix.name==z.capacity_prefix.name=='node'
for src,r in [(z.old_prefix,old_receipt),(z.capacity_prefix,new_receipt)]:
    actual={f.name:sha(f.read_bytes()).hex()for f in src.parent.glob(src.name+'-*')if stat.S_ISREG(f.lstat().st_mode)};assert actual==r['files']
def object_bytes(k,p):
    x=b'KBCOB001'+bytes([k])+le(len(p),4)+p;return x+sha(x)
def oldfile(src,tag,pin):
    f=src.parent/(src.name+'-'+tag+'-'+pin);raw=f.read_bytes();assert sha(raw).hex()==pin;return raw
prev=zero;out=[];allobjects={}
for j,r in enumerate(b['generations'][17:]+c['generations']):
    src=z.old_prefix if r['revision']<=19 else z.capacity_prefix
    g=oldfile(src,'sync-generation',r['generation']);cat=oldfile(src,'catalog-manifest',r['catalog']);assert g[:8]==b'KBSYNC01'and cat[:8]==b'KBCAT001'and sha(g[:-32])==g[-32:]and sha(cat[:-32])==cat[-32:]
    assert get(g,8,8)==r['revision']and g[48:80]==sha(cat)and get(g,80,2)==get(cat,201,2)
    n=get(g,82,4);e=get(g,86,4);assert 90+n+e+32==len(g)
    tape=g[90:90+n];ev=g[90+n:-32];assert tape[:8]==b'KBSYNCT1'and ev[:8]==b'KBSYEV01'and sha(tape).hex()==r.get('tape_sha256',r.get('tape'))and sha(ev).hex()==r['phase_evidence']
    objects={};sources=[];events=[];edges=[]
    def obj(k,v):
        raw=object_bytes(k,v);d=sha(raw);assert d not in objects or objects[d]==(k,v,raw);objects[d]=(k,v,raw);return d
    def sourceref(w):
        assert w[:8]==b'KBSRC001';pin=w[8:40];clock=get(w,40,8);num=get(w,48,2);p=50;hs=[]
        for _ in range(num):
            id=w[p:p+32];m=get(w,p+32,4);p+=36;h=w[p:p+m];p+=m;hs.append(id+obj(1,h))
        assert p==len(w);s=pin+le(clock)+le(num,2)+b''.join(hs)
        for i,t in enumerate(sources):
            if t[:32]==pin:assert s==t;return i
        sources.append(s);return len(sources)-1
    pos=10
    for i in range(get(tape,8,2)):
        tag=tape[pos];ln=get(tape,pos+1,4);pos+=5;v=tape[pos:pos+ln];pos+=ln
        if tag==1:p=v[:44]+le(sourceref(v[44:]),2)
        elif tag==2:p=v[:8]+obj(2,v[8:])
        elif tag==3:p=obj(3,v)
        elif tag==4:p=v[:4]+le(sourceref(v[4:]),2)
        elif tag==5:p=v
        else:raise AssertionError(tag)
        events.append(bytes([tag])+le(len(p),2)+p)
    assert pos==len(tape)
    count=get(cat,201,2);assert 235+113*count==len(cat);raw_total=0
    for i in range(count):
        entry=cat[203+113*i:203+113*(i+1)];d=entry[77:109];raw=oldfile(src,'catalog-candidate',d.hex());raw_total+=len(raw)
        assert raw[:8]==b'KBCAND01'and sha(raw[:-32])==raw[-32:]and len(raw)==get(entry,109,4)
        typ=raw[8];row=get(raw,9,8);route=get(raw,17,4);pin=raw[21:53];id=raw[53:85];h=get(raw,85,4);num=get(raw,89,2);wirelen=get(raw,91,4);p=95
        header=raw[p:p+h];p+=h;start=p
        for _ in range(num):m=get(raw,p,4);p+=4+m
        bod=le(num,2)+raw[start:p];wire=raw[p:p+wirelen];p+=wirelen;assert p==len(raw)-32
        assert id+bytes([typ])+pin+le(row)+le(route,4)+sha(raw)+le(len(raw),4)==entry
        edges.append(entry+obj(1,header)+obj(2,bod)+obj(3,wire))
    refs=b''.join(bytes([k])+d+le(len(v),4)for d,(k,v,_)in sorted(objects.items()))
    x=b'KBCMP001'+le(j)+prev+sha(g)+g[:90]+cat[:203]+ev[8:104]+le(len(ev),4)+le(len(sources),2)+le(len(events),2)+le(len(edges),2)+le(len(objects),2)
    x+=ev+b''.join(sources)+b''.join(events)+b''.join(edges)+refs;x+=sha(x);prev=sha(x)
    objbytes=sum(len(raw)for _,_,raw in objects.values());size=len(x)+objbytes;original=raw_total+len(g)+len(cat)
    for d,v in objects.items():assert d not in allobjects or allobjects[d]==v;allobjects[d]=v
    out.append(dict(original_revision=r['revision'],compact_revision=j,compact_digest=prev.hex(),generation=sha(g).hex(),catalogue=sha(cat).hex(),source=ev[8:40].hex(),target=ev[40:72].hex(),checkpoint=ev[72:104].hex(),
        visible=r.get('source_count',32),evidence=count,events=len(events),source_windows=len(sources),objects=len(objects),headers=sum(k==1 for k,_,_ in objects.values()),bodies=sum(k==2 for k,_,_ in objects.values()),relay_wires=sum(k==3 for k,_,_ in objects.values()),
        isolated=r['isolated_bodies'],staged=r.get('staged',0),input_refs=r['input_refs'],high_water=r['high_water'],raw_equivalent_bytes=original,compact_bytes=size,object_bytes=objbytes,manifest_bytes=len(x),
        saved_bytes=original-size,all_unique_objects=len(allobjects),closure_pin=r['multiroute']['closure_pin'] if 'multiroute' in r else r['closure_pin'],phase_pin=r['multiroute']['phase_pin'] if 'multiroute' in r else r['phase_pin'],uncaptured=len(r['multiroute']['uncaptured']) if 'multiroute' in r else len(r['external_direct'])))
assert len(out)==17 and out[0]['original_revision']==17 and out[-1]['original_revision']==33 and out[-1]['evidence']==78 and out[-1]['objects']<3*out[-1]['evidence']
manifest=dict(scope='Independent exact content-index/source-window/original event/catalog byte oracle, original immutable actual fixture evidence; no current authority.',old_verification_sha256=sha((P/'tn10-unified-capture32-runtime/VERIFICATION.json').read_bytes()).hex(),capacity_verification_sha256=sha((P/'tn10-durable-evidence-capacity/VERIFICATION.json').read_bytes()).hex(),roster_sha256=b['files']['expanded32.roster']['sha256'],initial_source_prefix_generation=out[0]['generation'],generations=out)
s=json.dumps(manifest,indent=2,sort_keys=True)+'\n'
if z.record:(H/'oracle.json').write_text(s)
else:assert (H/'oracle.json').read_text()==s
print('Exact independent compact oracle',len(out),'generations; final',out[-1]['compact_digest'],'raw',out[-1]['raw_equivalent_bytes'],'compact',out[-1]['compact_bytes'],'saved',out[-1]['saved_bytes'],'unique blobs',out[-1]['objects'],flush=True)
