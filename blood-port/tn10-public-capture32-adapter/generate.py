#!/usr/bin/env python3
"""Maximum existing 32-visible/64-candidate native evidence scenario.
Reuse frozen 24-source adapter's independent pure codec/oracle helpers.
Only original public canonical rows; no external peer or inferred state."""
from pathlib import Path
import argparse,ast,gzip,hashlib,json,runpy,shutil,subprocess,sys
HERE=Path(__file__).resolve().parent;P=HERE.parent
B=P/"tn10-header-bundle-context";T=P/"tn10-transaction-evidence";E=P/"tn10-native-catalog-extension"
A=P/"tn10-window-acquisition/generate.py";PRIOR=P/"tn10-public-capture24-adapter/generate.py"
sha=lambda b:hashlib.sha256(b).digest();hx=bytes.fromhex;le=lambda n,w=8:int(n).to_bytes(w,"little")
zero=b"\0"*32;sys.dont_write_bytecode=True
args=argparse.ArgumentParser();args.add_argument("--check",action="store_true");args.add_argument("--emit",type=Path)
args.add_argument("--split",type=Path);args.add_argument("--source",type=Path);opt=args.parse_args()
assert sha(PRIOR.read_bytes()).hex()=="4b2896378f9bc538330c42fbac5c1cf03a04ee1166606c34338b256a867c85ba"
capture=json.load(gzip.open(B/"public-header-bundle.json.gz"));proof=json.load(open(B/"source-receipt.json"))
assert sha((B/"public-header-bundle.json.gz").read_bytes()).hex()==proof["projection_sha256"]
if not (T/"public-body-source.json").exists():subprocess.run([sys.executable,str(T/"materialize.py")],cwd=T,check=True)
bod=json.load(open(T/"public-body-source.json"));bod_receipt=json.load(open(T/"source-receipt.json"))
assert sha((T/"public-body-source.json").read_bytes()).hex()==bod_receipt["source_projection_sha256"]
assert bod["original_batch_sha256"]==capture["original_batch_sha256"]==proof["original_batch_sha256"]
assert bod["header_bundle_pin"]==proof["fixtures"]["actual_full"]["pin"]
a={"__file__":str(A)};exec(compile(A.read_text().split("fixture_specs=")[0],str(A),"exec"),a)
body_ref=runpy.run_path(str(P/"block-body-validation/generate.py"),run_name="canonical_body_oracle")
codec=runpy.run_path(str(P/"peer-block-body-transport/verify_block.py"),run_name="body_protoc_codec")
parser=T/"generate_vectors.py";fn=next(x for x in ast.parse(parser.read_text()).body if isinstance(x,ast.FunctionDef) and x.name=="parse")
scope={"full":body_ref["full"]};exec(compile(ast.Module(body=[fn],type_ignores=[]),str(parser),"exec"),scope);parse=scope["parse"]
raw=capture["rows"];ids=[hx(x["id"]) for x in raw];ix={x:i for i,x in enumerate(ids)}
pack_body=codec["transaction_text"];q=codec["quote"];pre=codec["pre"];merkle=codec["merkle"]
schema=E/"proto";prior_schema=json.load(open(P/"tn10-frontier-relay-intake/source-receipt.json"))["rust_sources"]
for name in ("messages.proto","p2p.proto"):assert sha((schema/name).read_bytes()).hex()==prior_schema["protocol/p2p/proto/"+name]
protoc=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13");assert protoc
# Import ONLY explicitly named pure functions from exact frozen predecessor
# adapter (not its CLI, output writes, prior fixture generation or execution).
names={"pack","header","htext","rpc_tx","body","var","fields","one","wrapped","decode_header","decode_tx","reply","request","routes","source","ev","obj","catalog","roster","target_ctx","mux"}
defs=[x for x in ast.parse(PRIOR.read_text()).body if isinstance(x,ast.FunctionDef) and x.name in names]
assert {x.name for x in defs}==names
exec(compile(ast.Module(body=defs,type_ignores=[]),str(PRIOR),"exec"),globals())
exact={x["row"]:x for x in bod["exact_bodies"]};final=list(range(32));target=31
assert all(x in exact for x in final)
root=hx("f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370")
root_context=hx("3fd8411cf50d41a319050332f05b12a563b948dd1adc7202110ad699070e237b")
for i in final:
    assert hashlib.blake2b(header(i),key=b"BlockHash",digest_size=32).digest()==ids[i]
    w=proof["fixtures"]["actual_full"]["proofs"][i];assert w["hash"]==ids[i].hex()
    bits=int(raw[i]["header"]["bits"]);e=bits>>24;mant=bits&0xffffff
    threshold=mant>>(8*(3-e)) if e<=3 else mant<<(8*(e-3))
    assert int.from_bytes(hx(w["pow"]),"little")<=threshold
body_rows={i:body(i) for i in final}
# Exact bounded combinatorial minimum retained roster; an omitted
# captured row must be a DIRECT parent of at least one retained row
# or the actual scheduler cannot request it in the initial source.
# Minimize retained count, then minimize retained public input count
# (i.e. maximize actual delivered-body input coverage). No target bits,
# nonces, work, transaction or original source mutated.
n=32;cover_sets=[{i}|{ix[hx(p)] for p in raw[i]["header"]["parents"][0]["parentHashes"] if hx(p) in ix and ix[hx(p)]<n} for i in final]
cover=[sum(1<<j for j in s) for s in cover_sets];full=(1<<n)-1
choices=[[i for i,x in enumerate(cover_sets) if j in x] for j in final]
mandatory={j for j,r in enumerate(choices) if len(r)==1}|{target}
weight={i:sum(len(t["inputs"]) for t in body_rows[i][1]) for i in final}
covered=0
for i in mandatory:covered|=cover[i]
best=[(999,999),None];calls=0
def solve(mask,chosen):
    global calls
    calls+=1
    if mask==full:
        score=(len(chosen),sum(weight[i] for i in chosen))
        if score<best[0]:best[:]=[score,chosen.copy()]
        return
    if len(chosen)>=best[0][0]:return
    todo=[j for j in final if not mask>>j&1]
    possible={i for j in todo for i in choices[j]}
    mx=max((cover[i]&~mask).bit_count() for i in possible)
    if len(chosen)+(len(todo)+mx-1)//mx>best[0][0]:return
    j=min(todo,key=lambda j:(len(choices[j]),-max((cover[i]&~mask).bit_count() for i in choices[j])))
    for i in sorted(choices[j],key=lambda i:(-(cover[i]&~mask).bit_count(),weight[i],i)):
        solve(mask|cover[i],chosen|{i})
solve(covered,mandatory)
initial=sorted(best[1]);holes=sorted(set(final)-set(initial));assert initial==[2,6,7,9,11,13,15,17,20,22,28,29,30,31]
assert len(holes)==18 and sum(weight[i] for i in holes)==216 and sum(len(body_rows[i][0]) for i in holes)==48
pools=[initial,final];pins=[a["source_pin"]([raw[i] for i in r]) for r in pools]
for i in holes:
    txs=body_rows[i][1];assert len(txs)<=128 and txs[0]["subnetworkId"]==body_ref["CB"]
    assert all(t["subnetworkId"]==body_ref["NATIVE"] for t in txs[1:])
    assert all(x<=y for x,y in zip(body_ref["sums"](txs),(500000,1000000,500000)))
    own={body_ref["txid"](t).hex():len(t["outputs"]) for t in txs};assert len(own)==len(txs)
    points=set()
    for t in txs[1:]:
        assert t["inputs"] and len(t["inputs"])<=128 and len(t["outputs"])<=128
        for x in t["inputs"]:
            o=x["previousOutpoint"];pt=(o["transactionId"],o["index"])
            assert pt not in points and not(pt[0] in own and pt[1]<own[pt[0]]);points.add(pt)
first=900;rs=routes(0,first)
primary_missing=set(map(hx,a["reconstruct"]([raw[i] for i in initial])[0][initial.index(target)]["frontier"]))
available=[(r,ix[id]) for r,id in rs if id in {ids[i] for i in holes}]
order=sorted(available,key=lambda x:(ids[x[1]] not in primary_missing,x[0]))
assert set(i for r,i in order)==set(holes) and len(order)==18
next_route=rs[-1][0]+1;end=routes(1,next_route)
assert len(end)==5 and all(id not in {ids[i] for i in final} for r,id in end)
wires={i:reply(i,r) for r,i in order};requests={i:request(i,r) for r,i in order}
assert max(map(len,wires.values()))<=16384
# No local seed body offered: this leaves complete 32-visible expansion
# at precise existing 64 distinct candidate-evidence object cap.
entries=[(ev(1,ids[target]+le(1)+le(first,4)+source(0)),[obj(0,i,1) for i in initial])]
phases=[(0,first,[],set())];staged=[]
for route,i in order:
    entries.append((ev(3,wires[i]),[obj(0,i,3,route,wires[i])]))
    staged.append(route);phases.append((0,first,staged.copy(),set()))
isolated=set(holes)
entries.append((ev(4,le(next_route,4)+source(1)),[obj(1,i,2 if i in isolated else 1) for i in final]))
phases.append((1,next_route,[],isolated));assert len(entries)==20
records=[];items={};prev=zero;catpin=zero;catrev=-1;pool_audit={}
for j,(k,first_r,stage,bodies) in enumerate(phases):
    event,add=entries[j]
    for key,e in add:assert key not in items;items[key]=e
    if add:catrev+=1;catpin=catalog(items,catrev,catpin)
    p,checkpoint,context,missing=a["checkpoint"]([raw[i] for i in pools[k]],ids[target].hex());assert p==pins[k]
    cpin=sha(checkpoint);rs=routes(k,first_r);high=rs[-1][0]
    refs=sum(weight[i] for i in bodies)
    data=b"KBSYEV01"+p+ids[target]+cpin+le(high,4)+le(len(stage),2)+le(pools[k].index(target),2)+le(len(pools[k]),2)+le(context["links"],2)+ids[pools[k][context["anchor"]]]
    data+=le(context["daa_deficit"])+le(context["min_deficit"])+le(context["pmt_deficit"])+le(len(bodies),2)+le(len(bodies),2)+le(refs)+le(len(rs),2)
    data+=b"".join(le(route,4)+id+bytes([route in stage]) for route,id in rs)+le(len(checkpoint),4)+checkpoint
    tape=b"KBSYNCT1"+le(j+1,2)+b"".join(x[0] for x in entries[:j+1])
    gen=b"KBSYNC01"+le(j)+prev+catpin+le(len(items),2)+le(len(tape),4)+le(len(data),4)+tape+data;gen+=sha(gen);prev=sha(gen)
    mu=mux(k,cpin,rs,stage,high,j+1)
    if str(k) not in pool_audit:
        pool_audit[str(k)]={key:mu[key] for key in ("closure_pin","target_closure_pins","direct","higher","pruning","captured","uncaptured","slots","primary_needed_count")}
        # Individual slot dependency roster is invariant within pool;
        # phase-specific staging goes in actual generation routes below.
        for slot in pool_audit[str(k)]["slots"]:slot["staged"]=False
    out=dict(revision=j,source_pin=p.hex(),source_rows=pools[k],checkpoint_pin=cpin.hex(),catalog=catpin.hex(),generation=prev.hex(),
        tape=sha(tape).hex(),phase_evidence=sha(data).hex(),count=len(items),high_water=high,source_count=len(pools[k]),
        staged=len(stage),isolated_bodies=len(bodies),input_refs=refs,suffix_links=context["links"],daa=context["daa"],pmt=context["pmt"],
        daa_deficit=context["daa_deficit"],pmt_deficit=context["pmt_deficit"],
        routes=[dict(route=r,id=id.hex(),original_row=ix.get(id),staged=r in stage) for r,id in rs])
    out["multiroute"]={key:mu[key] for key in ("closure_pin","phase_pin","next_route","next_id","primary_needed_count","direct","higher","pruning","captured","uncaptured")}
    records.append(out)
assert records[-1]["count"]==64 and records[-1]["isolated_bodies"]==18 and records[-1]["input_refs"]==216
assert [x["multiroute"]["next_route"] for x in records[:-2]]==[x[0] for x in order]
assert records[-1]["multiroute"]["next_route"] is None and records[-1]["multiroute"]["primary_needed_count"]==30
roster_wire=b"KBNACQ01"+le(len(pools),2)+b"".join(source(k)[8:] for k in range(2))
server={f"reply{i}.wire":wires[i] for _,i in order}
client={"expanded32.roster":roster_wire,**{f"request{i}.wire":requests[i] for _,i in order}}
manifest=dict(scope="Actual public 32-header max bounded capture; 18 independently reconstructed original public captured full bodies, no fabricated history or current state. Explicit offline route metadata only.",
    original_batch_sha256=capture["original_batch_sha256"],header_projection_sha256=proof["projection_sha256"],
    body_projection_sha256=bod_receipt["source_projection_sha256"],prior_adapter_sha256=sha(PRIOR.read_bytes()).hex(),
    schema_sha256={x:prior_schema["protocol/p2p/proto/"+x] for x in ("messages.proto","p2p.proto")},clock_ms=1798150300000,
    target_row=target,target_id=ids[target].hex(),first_route=first,next_expansion_route=next_route,local_body_offer=False,
    pools=[dict(rows=x,pin=p.hex()) for x,p in zip(pools,pins)],reference_pin=pins[1].hex(),
    minimal_retained=dict(algorithm="exact bitset minimum set cover, ties maximize delivered input refs",solver_calls=calls,mandatory=sorted(mandatory),retained_count=len(initial),retained_input_refs=sum(weight[i] for i in initial)),
    pairs=[dict(row=i,route=r,id=ids[i].hex(),request_sha256=sha(requests[i]).hex(),response_sha256=sha(wires[i]).hex(),
        response_bytes=len(wires[i]),transaction_count=len(body_rows[i][0]),input_refs=weight[i],isolation_mass=body_ref["sums"](body_rows[i][1]),
        body_root=raw[i]["header"]["hashMerkleRoot"],tx_ids=exact[i]["transaction_ids"],full_hashes=exact[i]["full_hashes"]) for r,i in order],
    files={k:dict(bytes=len(v),sha256=sha(v).hex()) for k,v in {**server,**client}.items()},producer_files=sorted(server),consumer_files=sorted(client),
    generations=records,pool_audit=pool_audit,storage_cap=64,root_context_pin=root_context.hex(),unavailable_predecessor_count=5)
def write_exact(name,text):
    p=HERE/name
    if opt.check:assert p.read_text()==text,name
    else:p.write_text(text)
write_exact("fixture-manifest.json",json.dumps(manifest,indent=2,sort_keys=True)+"\n")
if opt.emit:
    opt.emit.mkdir(parents=True,exist_ok=True)
    for k,v in {**server,**client}.items():(opt.emit/k).write_bytes(v)
if opt.split:
    for directory,data in [("producer",server),("consumer",client)]:
        d=opt.split/directory;d.mkdir(parents=True,exist_ok=True)
        for k,v in data.items():(d/k).write_bytes(v)
        (d/"manifest.json").write_text((HERE/"fixture-manifest.json").read_text())
if opt.source:
    opt.source.mkdir(parents=True,exist_ok=True)
    text="namespace kaspa.capture32_adapter\n"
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
        text+=f'test "actual projected row{i} exact official relay decode body isolation"{{\n    let .Some(e)=kaspa.peerstream.decode_envelope(wire_{i}(),65536) else{{assert false;return}}\n    assert e.payload_field==2&&e.response_id=={route}&&e.request_id==0\n    let .Some(b)=kaspa.peerblockbody.decode_block(e.payload) else{{assert false;return}}\n    assert b.header.canonical==header_{i}()&&b.header.hash==hash_{i}()\n    let t=tx_{i}();let ids=ids_{i}();let fulls=fulls_{i}();assert b.body.transactions.len()==t.len()\n    for j in 0..t.len(){{assert b.body.transactions[j].canonical==t[j]&&b.body.transactions[j].id==ids[j]&&b.body.transactions[j].full_hash==fulls[j]}}\n    assert kaspa.block_body_validation.validate_body(t,b.body.hash_merkle_root,kaspa.block_body_validation.default_limits())==.Accepted(kaspa.block_body_validation.Totals{{compute:{c},transient:{t},storage_commitment:{s}}})\n}}\n'
    (opt.source/"producer_wire_tests.blood").write_text(text)
print("retained/holes",initial,holes,"solver_calls",calls,"reference",pins[1].hex())
print("selected route order",order,"expand",next_route,"remaining",[(r,x.hex()) for r,x in end])
print("final generation",records[-1]["generation"],"catalog",records[-1]["catalog"],"phase",records[-1]["multiroute"]["phase_pin"])
print("final evidence",records[-1]["count"],records[-1]["isolated_bodies"],records[-1]["input_refs"],"maxwire",max(map(len,wires.values())))
