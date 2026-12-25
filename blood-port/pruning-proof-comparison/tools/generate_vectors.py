"""Independent MLS comparison oracle: Python integers with Uint192 clamp,
explicit maps/selected paths, prior set-based GHOSTDAG oracle. Synthetic
metadata and archived public GHOSTDAG graph views; no network or mining.
"""
import argparse,copy,hashlib,json,struct
from pathlib import Path
from level_oracle import derive,header,own_work,color,dfs,GENESIS_BITS,EASY,HARD,NONE
HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parents[1]
OUT=HERE/"oracle_tests.blood"
MAX=(1<<192)-1

def rawhash(n):return n.to_bytes(32,"big")
def wbytes(n):return list(n.to_bytes(24,"big"))

def make_side(global_headers,levels,genesis,reverse_pool=False,reverse_headers=False):
    # Share raw header identities, while each proof can have different
    # hash pool / metadata-table row positions.
    present=set(x for l in levels for x in l)
    ids=sorted(present,reverse=reverse_headers)
    allhashes={genesis}|present|{p for r in present for level in global_headers[r]["parents"] for p in level}
    poolids=sorted(allhashes,reverse=reverse_pool)
    pool=[rawhash(i) for i in poolids]
    hashidx={x:i for i,x in enumerate(poolids)};rowidx={x:i for i,x in enumerate(ids)}
    hs=[]
    for r in ids:
        h=copy.deepcopy(global_headers[r]);h["id"]=hashidx[r]
        h["parents"]=[[hashidx[p] for p in ps] for ps in h["parents"]]
        hs.append(h)
    return dict(pool=pool,hs=hs,rows=[[rowidx[x] for x in l] for l in levels],genesis=hashidx[genesis],
                identities=ids)

def derive_side(side,top,m,k):
    lev,pp,roots,tips,anchors=derive(side["pool"],side["hs"],side["rows"],side["genesis"],top,m,k)
    ids=side["identities"]
    records=[[dict(hash=ids[x[0]],sp=None if x[1]==NONE else ids[x[1]],score=x[4],work=x[5]) for x in rows] for rows in lev]
    return records,ids[pp],side["hs"][pp]["work"]

def sat_add(a,b):return min(MAX,a+b)
def sat_sub(a,b):return max(0,a-b)

def oracle(a,b,top,m,k,def_relay,chal_relay):
    dl,dp,dpp=derive_side(a,top,m,k)
    cl,cp,cpp=derive_side(b,top,m,k)
    dper=sat_sub(def_relay,dpp);cper=sat_sub(chal_relay,cpp)
    default=dict(level=NONE,common=None,dper=dper,cper=cper,dd=0,cd=0,dt=0,ct=0)
    for level in range(top+1):
        if cl[level][-1]["score"]<2*m:continue
        dmap={r["hash"]:r for r in dl[level]};cmap={r["hash"]:r for r in cl[level]}
        path=[cl[level][-1]]
        while path[-1]["sp"] is not None:path.append(cmap[path[-1]["sp"]])
        common=next((r for r in path if r["hash"] in dmap),None)
        if common is None:continue
        dd=sat_sub(dl[level][-1]["work"],dmap[common["hash"]]["work"])
        cd=sat_sub(cl[level][-1]["work"],common["work"])
        dt=sat_add(dd,dper);ct=sat_add(cd,cper)
        return dict(superior=ct>dt,reason="SuperiorCommonWork" if ct>dt else "InsufficientBlueWork",
                    level=level,common=common["hash"],dper=dper,cper=cper,dd=dd,cd=cd,dt=dt,ct=ct)
    if rawhash(dp)==a["pool"][a["genesis"]]:
        return dict(default,superior=True,reason="DefenderGenesis")
    for level in reversed(range(top+1)):
        if cl[level][-1]["score"]>=2*m and dl[level][-1]["score"]<2*m:
            return dict(default,superior=True,reason="SuperiorHigherThreshold",level=level)
    return dict(default,superior=False,reason="NotEnoughHeaders")

def fp(side):
    w=bytearray(b"KBPRF001")
    def u64(x):w.extend(struct.pack("<Q",x))
    def data(b):u64(len(b));w.extend(b)
    def arr(a):u64(len(a));[u64(x) for x in a]
    u64(side["genesis"]);data(b"".join(side["pool"]));u64(len(side["hs"]))
    for h in side["hs"]:
        for n in (h["id"],h["level"],h["score"],h["daa"],h["bits"]):u64(n)
        data(bytes(wbytes(h["work"])))
        offsets=[0];flat=[]
        for ps in h["parents"]:flat+=ps;offsets.append(len(flat))
        arr(offsets);arr(flat)
    u64(len(side["rows"]))
    for l in side["rows"]:arr(l)
    return hashlib.sha256(w).digest()

def hdr(h):
    offsets=[0];flat=[]
    for ps in h["parents"]:flat+=ps;offsets.append(len(flat))
    return f'HeaderMeta {{hash_id:{h["id"]},level:{h["level"]},blue_score:{h["score"]},daa_score:{h["daa"]},work_be:{wbytes(h["work"])},offsets:{offsets},parents:{flat}}}'

def side_literal(s):
    return ("ProofInput {pool:"+str(list(b"".join(s["pool"])))+",headers:["+",".join(hdr(h) for h in s["hs"])+
            "],bits:"+str([h["bits"] for h in s["hs"]])+",proof:["+",".join(f"ProofRows {{headers:{l}}}" for l in s["rows"])+
            "],genesis_id:"+str(s["genesis"])+"}")

def daa_literal(s):
    return "["+",".join(f'DaaWitness {{hash:{list(s["pool"][h["id"]])},expected_bits:{h["bits"]}}}' for h in reversed(s["hs"]))+"]"

def emit(name,a,b,top,m,k,drelay,crelay):
    result=oracle(a,b,top,m,k,drelay,crelay)
    pp=a["hs"][a["rows"][0][-1]]
    ctx=f'TrustedContext {{genesis_hash:{list(a["pool"][a["genesis"]])},defender_pruning_point:{list(a["pool"][pp["id"]])},defender_proof_digest:{list(fp(a))},defender_daa:{daa_literal(a)},challenger_daa:{daa_literal(b)},defender_relay_work_be:{wbytes(drelay)},challenger_claimed_relay_work_be:{wbytes(crelay)},max_level:{top},m:{m},max_parents:64,k:{k}}}'
    common=[] if result["common"] is None else list(rawhash(result["common"]))
    fields="&&".join(f'r.{name}=={wbytes(result[key])}' for name,key in [("defender_period_work","dper"),("challenger_period_work","cper"),("defender_level_diff","dd"),("challenger_level_diff","cd"),("defender_total","dt"),("challenger_total","ct")])
    return f'''
test "{name}" {{
    let a={side_literal(a)}
    let b={side_literal(b)}
    let c={ctx}
    assert proof_digest(a,{top},64)==.Some({list(fp(a))})
    let .Ok(r)=compare_trusted(.Some(move a),b,.Some(move c)) else {{assert false;return}}
    assert r.superior=={str(result["superior"]).lower()}
    assert r.reason is .{result["reason"]}
    assert r.level=={result["level"]}&&r.common_hash=={common}
    assert {fields}
}}
''',result

def mk(gid,level,parents,work,bits=EASY,score=1):
    return header(gid,level,score,score,work,parents,bits)
def chain(g,ids,top,bits=EASY,prior=None,firstwork=0):
    out={}
    for i,r in enumerate(ids):
        p=prior if i==0 else ids[i-1]
        if p is None:out[r]=mk(r,top,[],0,bits,0)
        else:out[r]=mk(r,top,[[p]]*(top+1),firstwork+(i+1)*10,bits,i+1)
    return out

def gen():
    text="// Independent MLS work comparison cases.\nnamespace kaspa.pruningproofstructure\n"
    metrics={"cases":0,"superior":0,"inferior":0,"reasons":{}}
    def add(name,hs,al,bl,top,m,k,dr,cr,comment=None):
        nonlocal text
        a=make_side(hs,al,0,False,False);b=make_side(hs,bl,0,True,True)
        t,result=emit(name,a,b,top,m,k,dr,cr)
        if comment:text+="\n// "+comment+"\n"
        text+=t;metrics["cases"]+=1;metrics["superior" if result["superior"] else "inferior"]+=1
        metrics["reasons"][result["reason"]]=metrics["reasons"].get(result["reason"],0)+1
        print(name,result["reason"],result["level"],result["common"],result["dt"],result["ct"])
    # Same prefix g,A, then two distinct branches; compare source first
    # common level and relay/pruning-period work arithmetic.
    hs=chain(0,[0,1],0)
    hs.update(chain(0,[2,3],0,GENESIS_BITS,prior=1,firstwork=30))
    hs.update(chain(0,[4,5,6],0,EASY,prior=1,firstwork=30))
    # Header global cumulative work is synthetic and monotonic; local
    # computed proof work differs, and relay work is separate.
    add("common_defender_wins",hs,[[0,1,2,3]],[[0,1,4,5,6]],0,1,1,50,60)
    add("claimed_relay_changes_comparison",hs,[[0,1,2,3]],[[0,1,4,5,6]],0,1,1,50,10**10)
    add("relay_subtraction_saturates_zero",hs,[[0,1,2,3]],[[0,1,4,5,6]],0,1,1,0,1)
    hs_sat=copy.deepcopy(hs)
    for r in (4,5,6):hs_sat[r]["bits"]=GENESIS_BITS
    add("saturated_equal_totals_defender_favored",hs_sat,[[0,1,2,3]],[[0,1,4,5,6]],0,1,1,MAX,MAX)
    add("same_proof_equal_work_rejected",hs,[[0,1,2,3]],[[0,1,2,3]],0,1,1,100,100)
    add("common_challenger_wins",hs,[[0,1,4,5,6]],[[0,1,2,3]],0,1,1,60,50)

    # Common is a defender side-branch header (B), not on its selected chain.
    hs={0:mk(0,0,[],0,score=0),1:mk(1,0,[[0]],10),2:mk(2,0,[[0]],10),
        3:mk(3,0,[[1]],20,GENESIS_BITS),4:mk(4,0,[[2,3]],40),
        5:mk(5,0,[[2]],20),6:mk(6,0,[[5]],30)}
    add("common_defender_off_selected_chain",hs,[[0,1,2,3,4]],[[0,2,5,6]],0,1,0,40,30)

    # First level with common qualifying challenger decides even if upper
    # level would reverse. Level floor makes chain length outweigh bits.
    hs=chain(0,[0],1)
    hs.update(chain(0,[1,2,3],1,GENESIS_BITS,prior=0,firstwork=10))
    hs.update(chain(0,[4,5,6,7,8],1,EASY,prior=0,firstwork=10))
    add("first_common_level_immediate_failure",hs,[[0,1,2,3]]*2,[[0,4,5,6,7,8]]*2,1,1,0,40,60)
    add("first_common_level_immediate_success",hs,[[0,4,5,6,7,8]]*2,[[0,1,2,3]]*2,1,1,0,60,40)

    # Lower proof views cropped after divergence. Upper proof views share
    # earlier selected ancestor A; strict upper-depth anchors occur later
    # on each side, so no lower common header.
    hs=chain(0,[0,1],1)
    hs.update(chain(0,[2,3,4],1,EASY,prior=1,firstwork=30))
    hs.update(chain(0,[5,6,7,8],1,EASY,prior=1,firstwork=30))
    add("first_common_at_upper_level",hs,[[2,3,4],[0,1,2,3,4]],[[5,6,7,8],[0,1,5,6,7,8]],1,1,0,60,70)

    # No common at any qualifying level; both non-genesis and equally
    # qualifying (fail), or only challenger higher levels qualify (pass).
    hs=chain(0,[0],0)
    hs.update(chain(0,[1,2,3],0,EASY,prior=0,firstwork=10))
    hs.update(chain(0,[4,5,6],0,EASY,prior=0,firstwork=10))
    add("disjoint_equally_qualified_not_enough",hs,[[1,2,3]],[[4,5,6]],0,1,1,40,40)
    add("defender_genesis_no_common",hs,[[0]],[[4,5,6]],0,1,1,0,40)
    add("identical_genesis_exact_exception",hs,[[0]],[[0]],0,1,1,0,0)
    add("unqualified_challenger_common_ignored",hs,[[0,1,2,3]],[[0,4]],0,2,1,40,20)
    hs={0:mk(0,2,[],0,score=0),1:mk(1,0,[[0]],10),2:mk(2,0,[[1]],20)}
    hs.update(chain(0,[3,4,5],2,EASY,prior=0,firstwork=10))
    add("no_common_highest_qualifying_level",hs,[[0,1,2],[0],[0]],[[3,4,5]]*3,2,1,1,20,40)

    # Synthetic lower-level projection has fewer than 2M local score
    # despite qualified upper; shape is conditional on trusted metadata,
    # not proof of physical cross-level header ancestry.
    hs={0:mk(0,1,[],0,score=0),1:mk(1,1,[[0],[0]],10),
        2:mk(2,1,[[1],[1]],20),3:mk(3,1,[[2],[2]],30),4:mk(4,1,[[1],[3]],40)}
    add("lower_unqualified_upper_common",hs,[[0,1,4],[0,1,2,3,4]],
        [[0,1,4],[0,1,2,3,4]],1,2,0,40,41)

    # Six public original color-fixture histories, defender selected-parent
    # past vs challenger selected-tip past. Hash pools encode the original
    # UTF-8 IDs as raw bytes in these cases.
    for f in sorted((ROOT/"testing/integration/testdata/dags").glob("dag*.json")):
        raw=f.read_bytes();d=json.loads(raw)
        names=[d["GenesisID"]]+[x["ID"] for x in d["Blocks"]];pos={v:i for i,v in enumerate(names)}
        # Preserve raw lexical order via integer of exact padded 32-byte hash.
        codes=[int.from_bytes(v.encode().ljust(32,b"\0"),"big") for v in names]
        parents=[[]]+[[pos[p] for p in x["Parents"]] for x in d["Blocks"]]
        recs=color(parents,[rawhash(i) for i in codes],[own_work(GENESIS_BITS)]*len(names),d["K"])
        tip=max(range(len(names)),key=lambda r:(recs[r][4],rawhash(codes[r])))
        dt=recs[tip][0]
        hs={}
        for i,c in enumerate(codes):
            ps=[[codes[p] for p in parents[i]]] if i else []
            hs[c]=mk(c,0,ps,recs[i][4],GENESIS_BITS,recs[i][3])
        al=[[codes[r] for r in sorted(dfs(parents,dt))]]
        bl=[[codes[r] for r in sorted(dfs(parents,tip))]]
        a=make_side(hs,al,codes[0]);b=make_side(hs,bl,codes[0],True,True)
        t,result=emit("archive_"+f.stem,a,b,0,1,d["K"],recs[dt][4],recs[tip][4])
        text+=f"\n// {f.name} SHA256 {hashlib.sha256(raw).hexdigest()}\n"+t
        metrics["cases"]+=1;metrics["superior" if result["superior"] else "inferior"]+=1
        metrics["reasons"][result["reason"]]=metrics["reasons"].get(result["reason"],0)+1
        print(f.stem,result["reason"])
    print(json.dumps(metrics,sort_keys=True))
    return text
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--check",action="store_true")
    args=p.parse_args();text=gen()
    if args.check:assert OUT.read_text()==text
    else:OUT.write_text(text)
