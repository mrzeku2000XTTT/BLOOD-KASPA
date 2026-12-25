#!/usr/bin/env python3
"""Actual public TN10 24-header capture adapter and independent storage
oracle. Canonical original bodies only; official local protobuf encoder,
independent wire decode back to exact preimages. No peer, mining, signing
or invented predecessor state. Producer and consumer split on request."""
from pathlib import Path
import argparse,ast,gzip,hashlib,json,runpy,shutil,subprocess,sys
HERE=Path(__file__).resolve().parent;P=HERE.parent
B=P/"tn10-header-bundle-context";T=P/"tn10-transaction-evidence";E=P/"tn10-native-catalog-extension";D=P/"tn10-multiroute-context-acquisition"
A=P/"tn10-window-acquisition/generate.py"
sha=lambda b:hashlib.sha256(b).digest()
hx=bytes.fromhex
le=lambda n,w=8:int(n).to_bytes(w,"little")
zero=b"\0"*32
args=argparse.ArgumentParser();args.add_argument("--check",action="store_true")
args.add_argument("--emit",type=Path);args.add_argument("--split",type=Path);args.add_argument("--source",type=Path);opt=args.parse_args()
sys.dont_write_bytecode=True
capture=json.load(gzip.open(B/"public-header-bundle.json.gz"));proof=json.load(open(B/"source-receipt.json"))
assert sha((B/"public-header-bundle.json.gz").read_bytes()).hex()==proof["projection_sha256"]
# Prior body-source manifest is an exact immutable canonical projection
# from the same public original REST capture. Clean clone materializer
# restores only exact bytes if needed (not executable content).
if not (T/"public-body-source.json").exists():
    subprocess.run([sys.executable,str(T/"materialize.py")],cwd=T,check=True)
bod=json.load(open(T/"public-body-source.json"));bod_receipt=json.load(open(T/"source-receipt.json"))
assert sha((T/"public-body-source.json").read_bytes()).hex()==bod_receipt["source_projection_sha256"]
assert bod["original_batch_sha256"]==capture["original_batch_sha256"]==proof["original_batch_sha256"]
assert bod["header_bundle_pin"]==proof["fixtures"]["actual_full"]["pin"]
a={"__file__":str(A)};exec(compile(A.read_text().split("fixture_specs=")[0],str(A),"exec"),a)
body_ref=runpy.run_path(str(P/"block-body-validation/generate.py"),run_name="canonical_body_oracle")
codec=runpy.run_path(str(P/"peer-block-body-transport/verify_block.py"),run_name="body_protoc_codec")
# Reuse the audited pure transaction projection decoder independently
# re-serialize it and compare full/hash/ID/Merkle; no signature work.
parser=T/"generate_vectors.py";nodes=ast.parse(parser.read_text()).body
fn=next(x for x in nodes if isinstance(x,ast.FunctionDef) and x.name=="parse")
scope={"full":body_ref["full"]};exec(compile(ast.Module(body=[fn],type_ignores=[]),str(parser),"exec"),scope)
parse=scope["parse"]
raw=capture["rows"];ids=[hx(x["id"]) for x in raw];ix={x:i for i,x in enumerate(ids)}
pack_body=codec["transaction_text"];q=codec["quote"];pre=codec["pre"];merkle=codec["merkle"]
schema=E/"proto";prior_schema=json.load(open(P/"tn10-frontier-relay-intake/source-receipt.json"))["rust_sources"]
for name in ("messages.proto","p2p.proto"):
    assert sha((schema/name).read_bytes()).hex()==prior_schema["protocol/p2p/proto/"+name]
protoc=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13");assert protoc
def pack(text):return subprocess.check_output([protoc,"-I"+str(schema),"--encode=protowire.KaspadMessage","messages.proto"],input=text.encode("ascii"))
def header(i):return a["header"](raw[i]["header"])
def htext(h):
    t=" ".join(f"{k}:{int(h[k])}" for k in ["version","timestamp","bits","nonce","daaScore","blueScore"])
    t+=" "+" ".join(f"{k} {{bytes:{q(hx(h[k]))}}}" for k in ["hashMerkleRoot","acceptedIdMerkleRoot","utxoCommitment","pruningPoint"])
    t+=" blueWork:"+q(int(h["blueWork"],16).to_bytes(24,"big").lstrip(b"\0"))
    runs=[]
    for i,l in enumerate(h["parents"],1):
        ps=l["parentHashes"]
        if runs and runs[-1][1]==ps:runs[-1]=(i,ps)
        else:runs.append((i,ps))
    for i,ps in runs:t+=" parents {cumulativeLevel:"+str(i)+" "+" ".join(f"parentHashes {{bytes:{q(hx(x))}}}" for x in ps)+"}"
    return t
# Exact original body data for first24 only. Projection exclusions not
# recovered, and no absent material reconstructed from a Merkle hash.
exact={x["row"]:x for x in bod["exact_bodies"]}
initial=[i for i in range(24) if i not in (9,11,17,19,21)]
final=list(range(24));target=23;holes=sorted(set(final)-set(initial))
assert len(initial)==19 and all(x in exact for x in final)
pools=[initial,final];pins=[a["source_pin"]([raw[i] for i in r]) for r in pools]
root=hx("f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370")
root_context=hx("3fd8411cf50d41a319050332f05b12a563b948dd1adc7202110ad699070e237b")
for i in final:
    assert hashlib.blake2b(header(i),key=b"BlockHash",digest_size=32).digest()==ids[i]
    w=proof["fixtures"]["actual_full"]["proofs"][i];assert w["hash"]==ids[i].hex()
    bits=int(raw[i]["header"]["bits"]);e=bits>>24;mant=bits&0xffffff
    threshold=mant>>(8*(3-e)) if e<=3 else mant<<(8*(e-3))
    assert int.from_bytes(hx(w["pow"]),"little")<=threshold
def rpc_tx(t):
    outs=[]
    for x in t["outputs"]:
        b=hx(x["scriptPublicKey"])
        outs.append(dict(amount=x["value"],scriptPublicKey=dict(version=int.from_bytes(b[:2],"little"),scriptPublicKey=b[2:].hex()),covenant=None))
    return dict(version=t["version"],inputs=t["inputs"],outputs=outs,lockTime=t["lockTime"],subnetworkId=t["subnetworkId"],gas=t["gas"],payload=t["payload"])
def body(i):
    b=exact[i];assert b["id"]==ids[i].hex()
    raws=list(map(hx,b["preimages"]));parsed=[parse(x) for x in raws]
    assert [body_ref["txid"](t).hex() for t in parsed]==b["transaction_ids"]
    assert [hashlib.blake2b(p,key=b"TransactionHash",digest_size=32).hexdigest() for p in raws]==b["full_hashes"]
    assert merkle(list(map(hx,b["full_hashes"]))).hex()==raw[i]["header"]["hashMerkleRoot"]
    assert all(pre(rpc_tx(t),0,t["storageMass"])==p for t,p in zip(parsed,raws))
    return raws,parsed
body_rows={i:body(i) for i in final}
for i in holes+[target]:
    txs=body_rows[i][1];assert len(txs)<=128 and txs[0]["subnetworkId"]==body_ref["CB"]
    assert all(t["subnetworkId"]==body_ref["NATIVE"] for t in txs[1:])
    assert all(a<=b for a,b in zip(body_ref["sums"](txs),(500000,1000000,500000)))
    # Exact independently known within-body IDs/outpoints, no double spend
    # or creator chaining; this does not execute scripts or prove funds.
    own={body_ref["txid"](t).hex():len(t["outputs"]) for t in txs}
    assert len(own)==len(txs)
    points=[]
    for t in txs[1:]:
        assert t["inputs"] and len(t["inputs"])<=128 and len(t["outputs"])<=128
        for x in t["inputs"]:
            o=x["previousOutpoint"];pt=(o["transactionId"],o["index"])
            assert pt not in points and not (pt[0] in own and pt[1]<own[pt[0]])
            points.append(pt)
# Independent minimal protobuf wire decode: field tags and canonical
# scalar/length-delimited bodies only, exact allowed field sets.
def var(b,p):
    n=0;shift=0
    while p<len(b) and shift<70:
        w=b[p];p+=1;n|=(w&127)<<shift
        if w<128:return n,p
        shift+=7
    raise ValueError("bad varint")
def fields(b,allowed):
    d={};at=0
    while at<len(b):
        k,at=var(b,at);f=k>>3;kind=k&7
        assert f in allowed and kind==allowed[f]
        n,at=var(b,at)
        if kind==2:
            assert n<=len(b)-at;n=b[at:at+n];at+=len(n)
        d.setdefault(f,[]).append(n)
    return d
def one(d,k,default=None):
    a=d.get(k,[])
    if not a:return default
    assert len(a)==1;return a[0]
def wrapped(b,n):
    v=one(fields(b,{1:2}),1,b"");assert len(v)==n;return v
def decode_header(data):
    d=fields(data,{1:0,12:2,3:2,4:2,5:2,6:0,7:0,8:0,9:0,10:2,14:2,13:0});levels=[]
    for p in d.get(12,[]):
        s=fields(p,{1:2,2:0});n=one(s,2,0);ps=[wrapped(q,32).hex() for q in s.get(1,[])]
        assert ps and len(levels)<n<=251
        levels.extend([dict(parentHashes=ps) for _ in range(n-len(levels))])
    return dict(version=one(d,1,0),parents=levels,hashMerkleRoot=wrapped(one(d,3),32).hex(),
        acceptedIdMerkleRoot=wrapped(one(d,4),32).hex(),utxoCommitment=wrapped(one(d,5),32).hex(),
        timestamp=one(d,6,0),bits=one(d,7,0),nonce=one(d,8,0),daaScore=one(d,9,0),
        blueWork=one(d,10,b"").hex() or "00",blueScore=one(d,13,0),pruningPoint=wrapped(one(d,14),32).hex())
def decode_tx(data):
    d=fields(data,{1:0,2:2,3:2,4:0,5:2,6:0,8:2,9:0});version=one(d,1,0);ins=[];outs=[]
    assert version in (0,1)
    for b in d.get(2,[]):
        x=fields(b,{1:2,2:2,3:0,4:0});o=fields(one(x,1),{1:2,2:0});commit=one(x,4,0)
        ins.append(dict(previousOutpoint=dict(transactionId=wrapped(one(o,1),32).hex(),index=one(o,2,0)),signatureScript=one(x,2,b"").hex(),
            sequence=one(x,3,0),sigOpCount=commit if version==0 else 0,computeBudget=commit if version==1 else 0))
    for b in d.get(3,[]):
        x=fields(b,{1:0,2:2});s=fields(one(x,2),{1:2,2:0})
        outs.append(dict(amount=one(x,1,0),scriptPublicKey=dict(version=one(s,2,0),scriptPublicKey=one(s,1,b"").hex()),covenant=None))
    t=dict(version=version,inputs=ins,outputs=outs,lockTime=one(d,4,0),subnetworkId=wrapped(one(d,5),20).hex(),
           gas=one(d,6,0),payload=one(d,8,b"").hex())
    return pre(t,0,one(d,9,0))
def reply(i,route):
    txs=body_rows[i][1]
    text="block {header {"+htext(raw[i]["header"])+"} "+" ".join("transactions {"+pack_body(rpc_tx(t),t["storageMass"])+"}" for t in txs)+"} response_id:"+str(route)
    wire=pack(text);outer=fields(wire,{2:2,101:0});assert one(outer,101)==route
    inner=fields(one(outer,2),{1:2,2:2});canonical=a["header"](decode_header(one(inner,1)))
    assert canonical==header(i) and [decode_tx(x) for x in inner.get(2,[])]==body_rows[i][0]
    return wire
def request(i,route):
    wire=pack(f"requestRelayBlocks {{hashes {{bytes:{q(ids[i])}}}}} request_id:{route}")
    outer=fields(wire,{10:2,102:0});assert one(outer,102)==route
    assert [wrapped(x,32) for x in fields(one(outer,10),{1:2})[1]]==[ids[i]]
    return wire
def routes(k,first):
    rows=pools[k];known={raw[i]["id"] for i in rows};direct={};affected={}
    for i in rows:
        v=raw[i]["header"]
        for p in v["parents"][0]["parentHashes"]:
            if p not in known:direct[p]=True
        for p in set(sum((x["parentHashes"] for x in v["parents"]),[])+[v["pruningPoint"]]):
            if p not in known:affected.setdefault(p,i)
    return [(first+j,hx(p)) for j,p in enumerate(sorted(direct,key=lambda z:(affected[z],hx(z))))]
first=800;rs=routes(0,first)
primary_missing=set(map(hx,a["reconstruct"]([raw[i] for i in initial])[0][initial.index(target)]["frontier"]))
available=[(r,ix[id]) for r,id in rs if id in {ids[i] for i in holes}]
order=sorted(available,key=lambda x:(ids[x[1]] not in primary_missing,x[0]))
assert set(i for r,i in order)==set(holes) and len(order)==5
next_route=rs[-1][0]+1
end=routes(1,next_route);assert len(end)==5 and all(id not in {ids[i] for i in final} for r,id in end)
wires={i:reply(i,route) for route,i in order};requests={i:request(i,route) for route,i in order}
seed=body_rows[target][0]
# Exact independent Progress/Catalog candidate object and event encoders.
def source(k):return b"KBSRC001"+pins[k]+le(1798150300000)+le(len(pools[k]),2)+b"".join(ids[i]+le(len(header(i)),4)+header(i) for i in pools[k])
def ev(tag,data):return bytes([tag])+le(len(data),4)+data
def obj(k,i,kind,route=0,w=b""):
    h=header(i);p=pins[k];bod=[] if kind==1 else body_rows[i][0];row=(1<<64)-1 if kind==3 else pools[k].index(i)
    o=b"KBCAND01"+bytes([kind])+le(row)+le(route,4)+p+ids[i]+le(len(h),4)+le(len(bod),2)+le(len(w),4)+h+b"".join(le(len(t),4)+t for t in bod)+w;o+=sha(o)
    key=ids[i]+bytes([kind])+p+le(route,4)
    entry=ids[i]+bytes([kind])+p+le(row)+le(route,4)+sha(o)+le(len(o),4);assert len(entry)==113
    return key,entry
def catalog(items,rev,prev):
    b=b"KBCAT001"+le(rev)+prev+bytes(153)+le(len(items),2)+b"".join(e for _,e in sorted(items.items()));return sha(b+sha(b))
entries=[(ev(1,ids[target]+le(1)+le(first,4)+source(0)),[obj(0,i,1) for i in initial]),
         (ev(2,le(initial.index(target))+le(len(seed),2)+b"".join(le(len(t),4)+t for t in seed)),[obj(0,target,2)])]
phases=[(0,first,[],set()),(0,first,[],{target})];staged=[]
for route,i in order:
    entries.append((ev(3,wires[i]),[obj(0,i,3,route,wires[i])]))
    staged.append(route);phases.append((0,first,staged.copy(),{target}))
isolated=set(holes)|{target}
entries.append((ev(4,le(next_route,4)+source(1)),[obj(1,i,2 if i in isolated else 1) for i in final]))
phases.append((1,next_route,[],isolated))
assert len(entries)==len(phases)==8
# All-target closure and multi-route phase commitment, independent sets.
def roster(v):return le(len(v))+b"".join(v)
def target_ctx(pool,t):
    local={ids[i]:i for i in pool};seen={t};todo=[t];direct=set();higher=set();prune=set()
    while todo:
        i=todo.pop();x=raw[i]["header"]
        for p in map(hx,x["parents"][0]["parentHashes"]):
            if p==root:continue
            if p not in local:direct.add(p)
            elif local[p] not in seen:
                assert local[p]<i;seen.add(local[p]);todo.append(local[p])
        higher.update(p for lev in x["parents"][1:] for p in map(hx,lev["parentHashes"]) if p!=root and p not in local)
        p=hx(x["pruningPoint"])
        if p!=root:prune.add(p)
    ready=set()
    for i in pool:
        if i in seen and all(p==root or p in local and local[p] in ready for p in map(hx,raw[i]["header"]["parents"][0]["parentHashes"])):ready.add(i)
    assert not ready and direct
    data=[ [ids[i] for i in pool if i in seen],[],sorted(direct),sorted(higher),sorted(prune)]
    pin=a["source_pin"]([raw[i] for i in pool])
    return dict(id=ids[t],needed=data[0],missing=data[2],higher=data[3],pruning=data[4],
        context=sha(b"KBDCTX01"+pin+ids[t]+root_context+b"".join(map(roster,data))+le(0)))
def mux(k,checkpoint,rs,staged,high,events):
    pool=pools[k];reports=[target_ctx(pool,i) for i in pool];primary=reports[-1]
    assert primary["id"]==ids[target]
    union=lambda key:sorted({q for t in reports for q in t[key]})
    direct=union("missing");higher=union("higher");pruning=union("pruning");reference={ids[i] for i in final}
    captured=[x for x in direct if x in reference];external=[x for x in direct if x not in reference]
    b=b"KBMUXC01"+pins[1]+pins[k]+ids[target]+le(len(reports))+b"".join(t["id"]+t["context"] for t in reports)
    b+=b"".join(map(roster,[direct,higher,pruning,captured,external]));closure=sha(b)
    c=b"KBMUXP01"+closure+checkpoint+le(events)+le(high)+le(len(staged))+le(len(rs))
    candidates=[];slots=[]
    for route,id in rs:
        active=route not in staged;known=id in reference;primary_need=id in primary["missing"]
        affected=[t["id"] for t in reports if id in t["missing"]];assert affected
        c+=le(route)+id+bytes([not active,known,primary_need,active])+roster(affected)
        if active and known:candidates.append((route,id,primary_need))
        slots.append(dict(route=route,id=id.hex(),staged=not active,captured=known,primary=primary_need,affected=[t.hex() for t in affected]))
    available=[x for x in candidates if x[2]] or candidates
    return dict(closure_pin=closure.hex(),phase_pin=sha(c).hex(),target_closure_pins=[t["context"].hex() for t in reports],
        direct=[x.hex() for x in direct],higher=[x.hex() for x in higher],pruning=[x.hex() for x in pruning],
        captured=[x.hex() for x in captured],uncaptured=[x.hex() for x in external],slots=slots,
        next_route=available[0][0] if available else None,next_id=available[0][1].hex() if available else "",
        primary_needed_count=len(primary["needed"]))
records=[];items={};prev=zero;catpin=zero;catrev=-1
for j,(k,first_r,stage,bodies) in enumerate(phases):
    event,add=entries[j]
    for key,e in add:assert key not in items;items[key]=e
    if add:catrev+=1;catpin=catalog(items,catrev,catpin)
    p,checkpoint,context,missing=a["checkpoint"]([raw[i] for i in pools[k]],ids[target].hex());assert p==pins[k]
    cpin=sha(checkpoint);rs=routes(k,first_r);high=rs[-1][0]
    refs=sum(len(t["inputs"]) for i in bodies for t in body_rows[i][1])
    data=b"KBSYEV01"+p+ids[target]+cpin+le(high,4)+le(len(stage),2)+le(pools[k].index(target),2)+le(len(pools[k]),2)+le(context["links"],2)+ids[pools[k][context["anchor"]]]
    data+=le(context["daa_deficit"])+le(context["min_deficit"])+le(context["pmt_deficit"])+le(len(bodies),2)+le(len(bodies),2)+le(refs)+le(len(rs),2)
    data+=b"".join(le(route,4)+id+bytes([route in stage]) for route,id in rs)+le(len(checkpoint),4)+checkpoint
    tape=b"KBSYNCT1"+le(j+1,2)+b"".join(x[0] for x in entries[:j+1])
    gen=b"KBSYNC01"+le(j)+prev+catpin+le(len(items),2)+le(len(tape),4)+le(len(data),4)+tape+data;gen+=sha(gen);prev=sha(gen)
    out=dict(revision=j,source_pin=p.hex(),source_rows=pools[k],checkpoint_pin=cpin.hex(),catalog=catpin.hex(),generation=prev.hex(),
        tape=sha(tape).hex(),phase_evidence=sha(data).hex(),count=len(items),
        high_water=high,source_count=len(pools[k]),staged=len(stage),isolated_bodies=len(bodies),input_refs=refs,suffix_links=context["links"],
        daa=context["daa"],pmt=context["pmt"],daa_deficit=context["daa_deficit"],pmt_deficit=context["pmt_deficit"],
        routes=[dict(route=r,id=id.hex(),original_row=ix.get(id),staged=r in stage) for r,id in rs])
    out["multiroute"]=mux(k,cpin,rs,stage,high,j+1);records.append(out)
assert records[-1]["count"]==49 and records[-1]["isolated_bodies"]==6 and records[-1]["input_refs"]==150
assert [x["multiroute"]["next_route"] for x in records[1:-2]]==[x[0] for x in order]
assert records[-1]["multiroute"]["next_route"] is None
roster_wire=b"KBNACQ01"+le(len(pools),2)+b"".join(source(k)[8:] for k in range(2))
body_file=b"KBNBODY1"+le(len(seed),2)+b"".join(le(len(t),4)+t for t in seed)
server={f"reply{i}.wire":wires[i] for _,i in order}
shared={"expanded24.roster":roster_wire,**{f"request{i}.wire":requests[i] for _,i in order}}
client={"body23.bin":body_file,**shared}
manifest=dict(scope="Original public TN10 canonical captured header/body data reconstructed through pinned protobuf schema. No observed network packets, nonce search, accepted state, or fabricated missing ancestors.",
    original_batch_sha256=capture["original_batch_sha256"],header_projection_sha256=proof["projection_sha256"],body_projection_sha256=bod_receipt["source_projection_sha256"],
    schema_sha256={x:prior_schema["protocol/p2p/proto/"+x] for x in ("messages.proto","p2p.proto")},clock_ms=1798150300000,
    target_row=target,target_id=ids[target].hex(),first_route=first,next_expansion_route=next_route,
    pools=[dict(rows=x,pin=p.hex()) for x,p in zip(pools,pins)],reference_pin=pins[1].hex(),
    pairs=[dict(row=i,route=r,id=ids[i].hex(),request_sha256=sha(requests[i]).hex(),response_sha256=sha(wires[i]).hex(),
        response_bytes=len(wires[i]),transaction_count=len(body_rows[i][0]),input_refs=sum(len(t["inputs"]) for t in body_rows[i][1]),
        body_root=raw[i]["header"]["hashMerkleRoot"],tx_ids=exact[i]["transaction_ids"],full_hashes=exact[i]["full_hashes"],source_body="exact canonical public projection") for r,i in order],
    files={k:dict(bytes=len(v),sha256=sha(v).hex()) for k,v in {**server,**client}.items()},producer_files=sorted(server),consumer_files=sorted(client),
    generations=records,storage_cap=64,root_context_pin=root_context.hex(),unavailable_predecessor_count=5)
def write_exact(name,text):
    p=HERE/name
    if opt.check:assert p.read_text()==text,name
    else:p.write_text(text)
write_exact("fixture-manifest.json",json.dumps(manifest,indent=2,sort_keys=True)+"\n")
if opt.emit:
    opt.emit.mkdir(parents=True,exist_ok=True)
    for k,v in {**server,**client}.items():(opt.emit/k).write_bytes(v)
if opt.split:
    for dir,data in [("producer",server),("consumer",client)]:
        d=opt.split/dir;d.mkdir(parents=True,exist_ok=True)
        for k,v in data.items():(d/k).write_bytes(v)
        (d/"manifest.json").write_text((HERE/"fixture-manifest.json").read_text())
if opt.source:
    # Separate source-only build fixture, never compiled into consumer.
    opt.source.mkdir(parents=True,exist_ok=True)
    text="namespace kaspa.capture24_adapter\n"
    text+='priv fn unhex(s:[u8])->Vec<u8>{let b:Vec<u8>=[];for j in 0..s.len()/2{let a=s[2*j];let c=s[2*j+1];b.push((if a>=97{a-87}else{a-48})*16+(if c>=97{c-87}else{c-48}))};move b}\n'
    lit=lambda x:'unhex(b"'+x.hex()+'")'
    for route,i in order:
        text+=f'priv fn wire_{i}()->Vec<u8>{{{lit(wires[i])}}}\n'
        text+=f'priv fn tx_{i}()->Vec<Vec<u8>>{{['+",".join(lit(x) for x in body_rows[i][0])+"]}\n"
        text+=f'priv fn header_{i}()->Vec<u8>{{{lit(header(i))}}}\n'
        text+=f'priv fn hash_{i}()->Vec<u8>{{{lit(ids[i])}}}\n'
        c,t,s=body_ref["sums"](body_rows[i][1])
        text+=f'priv fn ids_{i}()->Vec<Vec<u8>>{{['+",".join(lit(hx(x)) for x in exact[i]["transaction_ids"])+"]}\n"
        text+=f'priv fn fulls_{i}()->Vec<Vec<u8>>{{['+",".join(lit(hx(x)) for x in exact[i]["full_hashes"])+"]}\n"
        text+=f'test "original projected row{i} official relay decode and body isolation"{{\n    let .Some(e)=kaspa.peerstream.decode_envelope(wire_{i}(),65536) else{{assert false;return}}\n    assert e.payload_field==2&&e.response_id=={route}&&e.request_id==0\n    let .Some(b)=kaspa.peerblockbody.decode_block(e.payload) else{{assert false;return}}\n    assert b.header.canonical==header_{i}()&&b.header.hash==hash_{i}()\n    let t=tx_{i}();let ids=ids_{i}();let fulls=fulls_{i}();assert b.body.transactions.len()==t.len()\n    for j in 0..t.len(){{assert b.body.transactions[j].canonical==t[j]&&b.body.transactions[j].id==ids[j]&&b.body.transactions[j].full_hash==fulls[j]}}\n    assert kaspa.block_body_validation.validate_body(t,b.body.hash_merkle_root,kaspa.block_body_validation.default_limits())==.Accepted(kaspa.block_body_validation.Totals{{compute:{c},transient:{t},storage_commitment:{s}}})\n}}\n'
    text+=f'priv fn target23()->Vec<Vec<u8>>{{['+",".join(lit(x) for x in seed)+"]}\n"
    text+=f'test "original local seed row23 body isolation"{{\n    assert kaspa.block_body_validation.validate_body(target23(),{lit(hx(raw[23]["header"]["hashMerkleRoot"]))},kaspa.block_body_validation.default_limits())==.Accepted(kaspa.block_body_validation.Totals{{compute:0,transient:0,storage_commitment:0}})\n}}\n'

    (opt.source/"producer_wire_tests.blood").write_text(text)
print("actual initial/final",len(initial),len(final),"reference",pins[1].hex())
print("selected routes",order,"next expansion",next_route,"remaining",[(r,x.hex()) for r,x in end])
print("generation/catalog/phase",[(x["revision"],x["count"],x["generation"][:12],x["multiroute"]["phase_pin"][:12],x["multiroute"]["next_route"]) for x in records])
print("final body counts",records[-1]["isolated_bodies"],records[-1]["input_refs"],"max response",max(map(len,wires.values())))
