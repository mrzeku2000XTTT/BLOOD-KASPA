"""Independent authority graph/closure, exact state pin and context seals.
Public canonical TN10 genesis, A/C/E projected 3-row headers; all external
state/cache/relay records in projection are synthetic sealed test data,
not historical authority or actual network MLS proof.
"""
import argparse,copy,hashlib,json,struct
from pathlib import Path
from auth_oracle import (make_bundles,record,rec_bytes,rec_literal,context_literal,seal,proof_fingerprint,
                         pack_u64,data,nums,work,daa_oracle,PINNED,LAB,GEN,GENHASH,canon_literal,rest_header)
HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parents[1]
OUT=HERE/"oracle_tests.blood"

def row(r,parents,cache=(),exact=False,complete=False):
    return dict(record=r,parents=list(parents),cache=list(cache),exact=exact,complete=complete)
def authority_pin(a):
    out=bytearray(b"KBAUTH02")
    out.extend(pack_u64(len(a["rows"])));out.extend(pack_u64(a["defender"]));out.extend(pack_u64(a["challenger"]))
    for r in a["rows"]:
        out.extend(rec_bytes(r["record"]));out.extend(bytes([r["exact"],r["complete"]]))
        out.extend(nums(r["parents"]));out.extend(nums(r["cache"]))
    return list(hashlib.sha256(out).digest())
def ancestor_closure(rows):
    past=[]
    for i,r in enumerate(rows):
        ps=r["parents"]
        assert (i==0 and not ps) or (i>0 and ps)
        assert all(p<i for p in ps)
        assert len(ps)==len(set(ps))
        for p in ps:
            assert rows[p]["record"]["work"]<r["record"]["work"]
            assert not (set(ps)-{p})&past[p]
        c={i}|set().union(*(past[p] for p in ps))
        assert set(r["cache"])<=c-{i} and len(r["cache"])==len(set(r["cache"]))
        past.append(c)
    return past
def row_lit(r):
    return "AuthorityRow {record:"+rec_literal(r["record"])+f',parents:{r["parents"]},exact_header_parents:{str(r["exact"]).lower()},cache:{r["cache"]},cache_complete:{str(r["complete"]).lower()}'+"}"
def bundle_literal(name,b):
    text=f"fn {name}()->Bundle {{\n    Bundle {{headers:[\n"
    text+="\n".join(f"        ClaimedHeader {{header:{canon_literal(h)},claimed_hash:{list(claim)}}}," for h,claim,_ in b["headers"])
    text+="\n    ],proof:["
    # Projected bundles each use single level. Pinned genesis generated
    # separately with loop to prevent huge repetitive source.
    text+=",".join(f"ProofRows {{headers:{p}}}" for p in b["proof"])+ "],daa_contexts:[\n"
    text+="\n".join("        "+context_literal(d)+"," for d in b["contexts"])
    text+=f"\n    ],relay_work_be:{work(b['relay'])}}}\n}}\n"
    return text
def make():
    gp,gl,b,_=make_bundles()
    entries=json.loads((ROOT/"blood-port/live-header-fixtures/fixtures/tn10-getblocks.json").read_text())["capture"]["response"]["blocks"]
    A,B,C,D,E=[(rest_header(x["header"]),bytes.fromhex(x["verboseData"]["hash"])) for x in entries]
    root=record(GEN[1],GENHASH)
    ga=dict(rows=[row(root,[],[],True,True)],defender=0,challenger=0)
    # A's external selected parent and direct merge records synthetic;
    # actual archive has no authenticated windows/history. Use small
    # independently pinned complete LAB cache, three retained ancestor rows.
    ctx_a,ctx_c,ctx_e=b["contexts"]
    basework=D[0]["work"]-1000
    ctx_a["parent"]["work"]=basework
    for i,r in enumerate(ctx_a["merge"]):r["work"]=basework-500*(i+1)
    ctx_a["cache"]=ctx_a["cache"][:3]
    for i,r in enumerate(ctx_a["cache"]):r["work"]=basework-10001-i
    # Include actual archived B and D records with explicit synthetic
    # surrounding authority graph; their complete raw direct parent
    # sets are known from archived canonical headers.
    qid=B[0]["parents"][0][2]
    q=dict(hash=qid,work=basework-3000,score=C[0]["score"]-30000,daa=658110000,
        timestamp=A[0]["timestamp"]-100000,bits=A[0]["bits"])
    rows=[row(root,[],[],True,True)]
    for r in reversed(ctx_a["cache"]):rows.append(row(r,[len(rows)-1]))
    cache=list(reversed(range(1,len(rows))))
    p0=len(rows);rows.append(row(ctx_a["parent"],[cache[0]],cache,False,True))
    p1=len(rows);rows.append(row(ctx_a["merge"][0],[cache[0]]))
    p2=len(rows);rows.append(row(ctx_a["merge"][1],[cache[0]]))
    qidx=len(rows);rows.append(row(q,[0]))
    current_cache=[p0]+cache
    ai=len(rows);rows.append(row(record(*A),[p0,p1,p2],current_cache,True,True))
    bi=len(rows);rows.append(row(record(*B),[p0,p1,qidx],current_cache,True,True))
    di=len(rows);rows.append(row(record(*D),[p2],[],True,False))
    ci=len(rows);rows.append(row(record(*C),[ai,bi],current_cache,True,True))
    ei=len(rows);rows.append(row(record(*E),[ci,di],current_cache,True,True))
    # C's known merge-set includes B AND low-score Q (non-DAA),
    # proving an omitted non-DAA member still constitutes false context.
    ctx_c["merge"]=[record(*B),q]
    inherited=[ctx_a["parent"]]+ctx_a["cache"]
    ctx_c["cache"]=inherited
    ctx_e["cache"]=inherited
    relay=dict(hash=hashlib.sha256(b"synthetic authority relay descendant").digest(),work=E[0]["work"]+123,
               score=E[0]["score"]+1,daa=E[0]["daa"]+1,timestamp=E[0]["timestamp"]+100,bits=E[0]["bits"])
    ri=len(rows);rows.append(row(relay,[ei]))
    unrelated=dict(hash=hashlib.sha256(b"synthetic unrelated relay").digest(),work=E[0]["work"]+500,
        score=E[0]["score"]+2,daa=E[0]["daa"]+2,timestamp=E[0]["timestamp"]+200,bits=E[0]["bits"])
    ui=len(rows);rows.append(row(unrelated,[0]))
    a=dict(rows=rows,defender=ei,challenger=ri)
    past=ancestor_closure(rows)
    for rid,d in zip([ai,ci,ei],b["contexts"]):
        selected=max(rows[rid]["parents"],key=lambda p:(rows[p]["record"]["work"],rows[p]["record"]["hash"]))
        assert rows[selected]["record"]==d["parent"]
        expected=past[rid]-{rid}-past[selected]
        assert {rows[x]["record"]["hash"] for x in expected}=={x["hash"] for x in d["merge"]}
        assert {rows[x]["record"]["hash"] for x in rows[selected]["cache"]}=={x["hash"] for x in d["cache"]}
        score,bits,fallback,count=daa_oracle(d)
        assert (score,bits)==(rows[rid]["record"]["daa"],rows[rid]["record"]["bits"])
        assert count==len(rows[rid]["cache"])
    b["relay"]=E[0]["work"]
    ch=copy.deepcopy(b);ch["relay"]=relay["work"]
    return gp,gl,ga,a,b,ch,(p0,p1,p2,qidx,ai,bi,di,ci,ei,ri,ui),unrelated

def gen():
    gp,gl,ga,a,b,ch,ids,unrelated=make()
    p0,p1,p2,qidx,ai,bi,di,ci,ei,ri,ui=ids
    gen_h,gen_claim,_=gp["headers"][0]
    out="""// Independent authority and seal fixtures. Public canonical headers,
// synthetic SEALED lab state/ancestry/cache/relay: not real TN10 proof.
namespace kaspa.pruningproofstructure
"""
    out+=f'''
fn genesis_bundle(top:u64)->Bundle {{
    let proof:Vec<ProofRows>=[]
    for j in 0..top+1{{proof.push(ProofRows {{headers:[0]}})}}
    Bundle {{headers:[ClaimedHeader {{header:{canon_literal(gen_h)},claimed_hash:{list(gen_claim)}}}],
        proof:move proof,daa_contexts:[],relay_work_be:{work(0)}}}
}}
fn genesis_authority()->AuthorityInput {{
    AuthorityInput {{rows:[{row_lit(ga["rows"][0])}],defender_relay:0,challenger_relay:0}}
}}
fn projected_authority()->AuthorityInput {{
    AuthorityInput {{rows:[
'''+"\n".join("        "+row_lit(r)+"," for r in a["rows"])+f"\n    ],defender_relay:{ei},challenger_relay:{ri}}}\n}}\n"
    out+=bundle_literal("projected_bundle",b)
    pin_g=authority_pin(ga);pin_a=authority_pin(a);seal_b=seal(b,LAB);seal_c=seal(ch,LAB)
    missingmerge=copy.deepcopy(ch);missingmerge["contexts"][1]["merge"].pop()
    missingcache=copy.deepcopy(ch);missingcache["contexts"][1]["cache"].pop()
    altered_record=copy.deepcopy(ch);altered_record["contexts"][0]["parent"]["timestamp"]+=1
    altered_relay=copy.deepcopy(ch);altered_relay["relay"]+=1
    offrelay_a=copy.deepcopy(a);offrelay_a["challenger"]=ui
    offrelay_bundle=copy.deepcopy(ch);offrelay_bundle["relay"]=unrelated["work"]
    bad_cache_a=copy.deepcopy(a);bad_cache_a["rows"][p0]["cache"].append(qidx)
    unrelated_cache=copy.deepcopy(a);unrelated_cache["rows"][ai]["cache"].append(qidx)
    bad_topo=copy.deepcopy(a);bad_topo["rows"][p0]["parents"]=[p0]
    wrong_direct_a=copy.deepcopy(a);wrong_direct_a["rows"][ai]["exact"]=False
    wrong_hdr_a=copy.deepcopy(a);wrong_hdr_a["rows"][ai]["record"]["timestamp"]+=1
    derived_cache_a=copy.deepcopy(a);derived_cache_a["rows"][ei]["cache"].pop()
    wrong_selected_bundle=copy.deepcopy(ch)
    first=wrong_selected_bundle["contexts"][0]
    first["parent"],first["merge"][0]=first["merge"][0],first["parent"]
    out+=f'''
fn challenger_bundle()->Bundle {{
    let b=projected_bundle()
    b.relay_work_be={work(ch["relay"])}
    move b
}}
test "pinned canonical genesis candidate only never adopts" {{
    let a=genesis_authority()
    assert authority_pin(a)==.Some({pin_g})
    let .Ok(r)=validate_candidate(.Some(move a),.Some({pin_g}),.Some(genesis_bundle(250)),genesis_bundle(250),pinned_tn10(),.Some(.Genesis),.Some(.Genesis)) else {{assert false;return}}
    assert r.authentication.comparison.superior&&!r.adoption_allowed&&!r.authentication.import_allowed
    assert adoption_review(r) is .AwaitFullConsensusImport
}}
test "authority sealed actual headers synthetic lab context and relay ancestry" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let a=projected_authority()
    assert authority_pin(a)==.Some({pin_a})
    let .Ok(r)=validate_candidate(.Some(move a),.Some({pin_a}),.Some(projected_bundle()),challenger_bundle(),p,.Some(.Sealed({seal_b})),.Some(.Sealed({seal_c}))) else {{assert false;return}}
    assert r.authentication.comparison.superior&&r.verified_contexts==6
    assert r.authentication.comparison.challenger_total=={work(123)}
    assert r.challenger_relay_hash=={list(a["rows"][ri]["record"]["hash"])}
    assert r.authentication.challenger_daa[1].expected_daa_score==658139604
    assert r.authentication.challenger_daa[1].expected_bits==503787339
    assert r.authentication.challenger_daa[1].window_count==4
    assert !r.adoption_allowed&&!r.authentication.import_allowed
    assert adoption_review(r) is .LabOnly
}}
test "authority independently bound relay equality not superior" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let a=projected_authority()
    a.challenger_relay={ei}
    let .Ok(r)=validate_candidate(.Some(move a),.Some({authority_pin(dict(rows=a["rows"],defender=ei,challenger=ei))}),.Some(projected_bundle()),projected_bundle(),p,.Some(.Sealed({seal_b})),.Some(.Sealed({seal_b}))) else {{assert false;return}}
    assert !r.authentication.comparison.superior&&!r.adoption_allowed
    assert adoption_review(r) is .CandidateNotSuperior
}}
test "missing authority or expected pin fails closed" {{
    assert validate_candidate(.None,.None,.None,genesis_bundle(250),pinned_tn10(),.None,.None) is .Err(.MissingAuthority)
    assert validate_candidate(.Some(genesis_authority()),.None,.None,genesis_bundle(250),pinned_tn10(),.None,.None) is .Err(.MissingAuthorityPin)
    let a=genesis_authority()
    let bad=zeros(32)
    assert validate_candidate(.Some(move a),.Some(move bad),.Some(genesis_bundle(250)),genesis_bundle(250),pinned_tn10(),.Some(.Genesis),.Some(.Genesis)) is .Err(.AuthorityPinMismatch)
}}
test "peer omitted non DAA merge member even exact re-seal rejected" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let b=challenger_bundle()
    b.daa_contexts[1].mergeset.truncate(1)
    assert validate_candidate(.Some(projected_authority()),.Some({pin_a}),.Some(projected_bundle()),b,p,.Some(.Sealed({seal_b})),.Some(.Sealed({seal(missingmerge,LAB)}))) is .Err(.DaaMembershipMismatch)
}}
test "peer omitted sample even exact re-seal rejected" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let b=challenger_bundle()
    b.daa_contexts[1].parent_cache.truncate(3)
    assert validate_candidate(.Some(projected_authority()),.Some({pin_a}),.Some(projected_bundle()),b,p,.Some(.Sealed({seal_b})),.Some(.Sealed({seal(missingcache,LAB)}))) is .Err(.CacheMembershipMismatch)
}}
test "peer fabricated record field despite re-seal rejected" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let b=challenger_bundle()
    b.daa_contexts[0].selected_parent.timestamp_ms+=1
    assert validate_candidate(.Some(projected_authority()),.Some({pin_a}),.Some(projected_bundle()),b,p,.Some(.Sealed({seal_b})),.Some(.Sealed({seal(altered_record,LAB)}))) is .Err(.DaaRecordMismatch)
}}
test "peer wrong selected parent despite re-seal rejected" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let b=challenger_bundle()
    let old=b.daa_contexts[0].selected_parent.clone()
    b.daa_contexts[0].selected_parent=b.daa_contexts[0].mergeset[0].clone()
    b.daa_contexts[0].mergeset[0]=move old
    assert validate_candidate(.Some(projected_authority()),.Some({pin_a}),.Some(projected_bundle()),b,p,.Some(.Sealed({seal_b})),.Some(.Sealed({seal(wrong_selected_bundle,LAB)}))) is .Err(.DaaMembershipMismatch)
}}
test "relay free work claim cannot supersede verified authority record" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let b=challenger_bundle()
    b.relay_work_be={work(altered_relay["relay"])}
    assert validate_candidate(.Some(projected_authority()),.Some({pin_a}),.Some(projected_bundle()),b,p,.Some(.Sealed({seal_b})),.Some(.Sealed({seal(altered_relay,LAB)}))) is .Err(.RelayMismatch)
}}
test "higher-work unrelated relay despite exact trusted pin rejected" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let a=projected_authority()
    a.challenger_relay={ui}
    let b=challenger_bundle()
    b.relay_work_be={work(unrelated["work"])}
    assert validate_candidate(.Some(move a),.Some({authority_pin(offrelay_a)}),.Some(projected_bundle()),b,p,.Some(.Sealed({seal_b})),.Some(.Sealed({seal(offrelay_bundle,LAB)}))) is .Err(.RelayAncestry)
}}
test "authority false cache ancestry and non-topological parent" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let a=projected_authority()
    a.rows[{p0}].cache.push({qidx})
    assert validate_candidate(.Some(move a),.Some({authority_pin(bad_cache_a)}),.Some(projected_bundle()),challenger_bundle(),p,.Some(.Sealed({seal_b})),.Some(.Sealed({seal_c}))) is .Err(.AuthorityCache)
    let b=projected_authority()
    b.rows[{p0}].parents=[{p0}]
    assert validate_candidate(.Some(move b),.Some({authority_pin(bad_topo)}),.Some(projected_bundle()),challenger_bundle(),p,.Some(.Sealed({seal_b})),.Some(.Sealed({seal_c}))) is .Err(.AuthorityTopology)
}}
test "authority wrong direct parent or header field fails despite pin" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let a=projected_authority()
    a.rows[{ai}].exact_header_parents=false
    assert validate_candidate(.Some(move a),.Some({authority_pin(wrong_direct_a)}),.Some(projected_bundle()),challenger_bundle(),p,.Some(.Sealed({seal_b})),.Some(.Sealed({seal_c}))) is .Err(.DirectParentMismatch)
    let b=projected_authority()
    b.rows[{ai}].record.timestamp_ms+=1
    assert validate_candidate(.Some(move b),.Some({authority_pin(wrong_hdr_a)}),.Some(projected_bundle()),challenger_bundle(),p,.Some(.Sealed({seal_b})),.Some(.Sealed({seal_c}))) is .Err(.HeaderRecordMismatch)
}}
test "resulting parent cache independently rederived not just trusted" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let a=projected_authority()
    a.rows[{ei}].cache.truncate(3)
    assert validate_candidate(.Some(move a),.Some({authority_pin(derived_cache_a)}),.Some(projected_bundle()),challenger_bundle(),p,.Some(.Sealed({seal_b})),.Some(.Sealed({seal_c}))) is .Err(.DerivedCacheMismatch)
}}
'''
    full_a=copy.deepcopy(a);full_a["defender"]=0
    full_b=copy.deepcopy(ch);full_b["proof"]=[[0,1,2]]*251
    out+=f'''
test "differential old seal-only accepts omitted excluded merge member" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let b=challenger_bundle()
    b.daa_contexts[1].mergeset.truncate(1)
    let .Ok(r)=authenticate_compare(.Some(projected_bundle()),b,p,.Some(.Sealed({seal_b})),.Some(.Sealed({seal(missingmerge,LAB)}))) else {{assert false;return}}
    assert r.comparison.superior&&!r.import_allowed
    // Produced only to illustrate old assumption; authority path rejects
    // this numerically invisible omitted low-score merge member.
}}
test "unrelated older cache entry cannot be trusted by fresh state pin" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let a=projected_authority()
    a.rows[{ai}].cache.push({qidx})
    assert validate_candidate(.Some(move a),.Some({authority_pin(unrelated_cache)}),.Some(projected_bundle()),challenger_bundle(),p,.Some(.Sealed({seal_b})),.Some(.Sealed({seal_c}))) is .Err(.AuthorityCache)
}}
test "pinned projection lacks authenticated higher-parent ancestry" {{
    let a=projected_authority()
    a.defender_relay=0
    let b=challenger_bundle()
    b.proof=[]
    for j in 0..251{{b.proof.push(ProofRows {{headers:[0,1,2]}})}}
    assert validate_candidate(.Some(move a),.Some({authority_pin(full_a)}),.Some(genesis_bundle(250)),b,pinned_tn10(),.Some(.Genesis),.Some(.Sealed({seal(full_b,PINNED)}))) is .Err(.IndirectParentMismatch)
}}
'''
    dag_only=copy.deepcopy(a)
    dag_relay=dict(hash=hashlib.sha256(b"synthetic relay DAG only not selected chain").digest(),work=unrelated["work"]+10,
        score=unrelated["score"]+1,daa=unrelated["daa"]+1,timestamp=unrelated["timestamp"]+100,bits=unrelated["bits"])
    newrow=len(dag_only["rows"])
    dag_only["rows"].append(row(dag_relay,[ei,ui]));dag_only["challenger"]=newrow
    dag_bundle=copy.deepcopy(ch);dag_bundle["relay"]=dag_relay["work"]
    out+=f'''
test "relay DAG descendant but not selected chain is conservatively refused" {{
    let .Some(p)=lab_tn10_level_zero(1,1) else {{assert false;return}}
    let a=projected_authority()
    a.rows.push({row_lit(dag_only["rows"][-1])})
    a.challenger_relay={newrow}
    let .Ok(v)=verify_authority(a,{authority_pin(dag_only)}) else {{assert false;return}}
    assert a_past(a,v,{ei},{newrow})&&!selected_ancestor(a,v,{ei},{newrow})
    let b=challenger_bundle()
    b.relay_work_be={work(dag_bundle["relay"])}
    assert validate_candidate(.Some(move a),.Some({authority_pin(dag_only)}),.Some(projected_bundle()),b,p,.Some(.Sealed({seal_b})),.Some(.Sealed({seal(dag_bundle,LAB)}))) is .Err(.RelayAncestry)
}}
'''
    print("authority rows",len(a["rows"]),"genesisseal",bytes(pin_g).hex(),"synthetic seal",bytes(pin_a).hex())
    print("lab synthetic exact cache and DAA", [daa_oracle(d) for d in b["contexts"]])
    return out
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--check",action="store_true")
    args=p.parse_args();text=gen()
    if args.check:assert OUT.read_text()==text
    else:OUT.write_text(text)
