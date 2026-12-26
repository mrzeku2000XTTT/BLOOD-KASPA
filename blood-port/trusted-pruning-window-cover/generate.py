#!/usr/bin/env python3
"""Independent exact source metadata/cover oracle, actual original skip-PoW archive.
Reconstructed canonical protobuf, not captured from an actual ordinary peer.
"""
from pathlib import Path
import hashlib,gzip,json,sys,runpy,subprocess,shutil
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda b:hashlib.sha256(b).digest();le=lambda n,w=8:int(n).to_bytes(w,"little");hx=bytes.fromhex
blob=lambda b:le(len(b))+b;nums=lambda a:le(len(a))+b"".join(map(le,a))
source=R/"testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz"
source_sha="b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970"
assert sha(source.read_bytes()).hex()==source_sha
packed=P/"scalable-pruning-proof-context/archive-source.bin"
if not packed.exists():subprocess.run([sys.executable,str(packed.parent/"materialize.py")],cwd=packed.parent,check=True)
archive_pin=sha(packed.read_bytes())
assert archive_pin.hex()=="27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2"
cases=[(206,657),(602,1052)]
N=1053
with gzip.open(source,"rt") as f:
 cfg=json.loads(next(f));hs=[json.loads(next(f))["header"] for _ in range(N)]
assert cfg["skip_proof_of_work"] and cfg["difficulty_window_size"]==32 and cfg["min_difficulty_window_size"]==16
assert cfg["blockrate"]["difficulty_sample_rate"]==2 and cfg["blockrate"]["past_median_time_sample_rate"]==10
assert cfg["blockrate"]["ghostdag_k"]==20 and cfg["blockrate"]["pruning_depth"]==450 and cfg["blockrate"]["finality_depth"]==200
ids=[hx(h["hash"])for h in hs];ix={x:i for i,x in enumerate(ids)}
def raw(h):
 b=le(h["version"],2)+le(len(h["parentsByLevel"]))+b"".join(le(len(l))+b"".join(map(hx,l))for l in h["parentsByLevel"])
 b+=b"".join(hx(h[k])for k in ("hashMerkleRoot","acceptedIdMerkleRoot","utxoCommitment"))
 b+=le(h["timestamp"])+le(h["bits"],4)+le(h["nonce"])+le(h["daaScore"])+le(h["blueScore"])
 return b+blob(int(h["blueWork"],16).to_bytes(24,"big").lstrip(b"\0"))+hx(h["pruningPoint"])
raws=list(map(raw,hs));p=16;archive=packed.read_bytes()
for i in range(N):
 nr=int.from_bytes(archive[p+33:p+37],"little")
 assert archive[p:p+32]==ids[i] and archive[p+37:p+37+nr]==raws[i]
 assert hashlib.blake2b(raws[i],key=b"BlockHash",digest_size=32).digest()==ids[i]
 p+=37+nr
rank=lambda i:(int(hs[i]["blueWork"],16),ids[i]);bs=lambda i:hs[i]["blueScore"];ds=lambda i:hs[i]["daaScore"];ts=lambda i:hs[i]["timestamp"]
def target(bits):
 exp=bits>>24;m=bits&0xffffff
 return m>>(8*(3-exp))if exp<=3 else m<<(8*(exp-3))
def compact(x):
 size=(x.bit_length()+7)//8
 word=x<<(8*(3-size))if size<=3 else x>>(8*(size-3))
 if word&0x800000:word>>=8;size+=1
 return size<<24|word
own=[(1<<256)//(target(h["bits"])+1)for h in hs]
past=[];gd=[];bluecontext=[];ps=[];dw=[];pm=[];pmts=[];nonfallback=0
for i,h in enumerate(hs):
 ps.append([ix[hx(z)]for z in h["parentsByLevel"][0]]if h["parentsByLevel"]else [])
 ancestors={i}
 for j in ps[i]:ancestors|=past[j]
 past.append(ancestors)
 if not ps[i]:
  gd.append(dict(sp=None,blue=[],red=[],sizes={}));bluecontext.append({});dw.append([]);pm.append([]);pmts.append(ts(i));continue
 sp=max(ps[i],key=rank);others=sorted(ancestors-past[sp]-{i},key=rank)
 ctx=bluecontext[sp].copy();ctx[sp]=0;blue=[sp];red=[];sparse={sp:0}
 for j in others:
  touched={q for q in ctx if q not in past[j] and j not in past[q]}
  if len(blue)>=21 or len(touched)>20 or any(ctx[q]>=20 for q in touched):red.append(j);continue
  ctx[j]=len(touched);sparse[j]=len(touched);blue.append(j)
  for q in touched:ctx[q]+=1;sparse[q]=ctx[q]
 assert bs(i)==bs(sp)+len(blue)==len(ctx) and rank(i)[0]==rank(sp)[0]+sum(own[j]for j in blue)
 gd.append(dict(sp=sp,blue=blue,red=red,sizes=sparse));bluecontext.append(ctx)
 # Independent full selected-chain stream, not cache copy+merge.
 stream=[];j=i
 while j:
  spj=gd[j]["sp"];merged=[spj]+sorted(gd[j]["blue"][1:]+gd[j]["red"],key=rank,reverse=True)
  eligible=[q for q in merged if q and bs(q)>=max(0,bs(j)-64)]
  if j==i:assert ds(j)==ds(spj)+len(eligible)
  stream.extend((q,ds(spj)+o)for o,q in enumerate(eligible,1));j=spj
 d=sorted([q for q,v in stream if v%2==0],key=rank)[-32:]
 m=sorted([q for q,v in stream if v%10==0],key=rank)[-27:]
 assert len(set(d))==len(d) and len(set(m))==len(m)
 if len(d)<16:expected=hs[sp]["bits"]
 else:
  remove=min(d,key=lambda q:(ts(q),rank(q)));remaining=[q for q in d if q!=remove]
  avg=sum(target(hs[q]["bits"])for q in remaining)//len(remaining)
  elapsed=max(1,max(map(ts,d))-ts(remove));expected=compact(min((1<<255)-1,avg*elapsed//(len(remaining)*2000)));nonfallback+=1
 assert expected==h["bits"],(i,expected,h["bits"])
 t=sorted(map(ts,m));count=min(11,len(t));end=(len(t)+count+1)//2
 pmt=(sum(t[end-count:end])+count//2)//count if count else ts(sp)
 assert ts(i)>pmt;dw.append(d);pm.append(m);pmts.append(pmt)
# Exact pinned protoc, independent normalized canonical header schema.
hp=runpy.run_path(str(P/"peer-header-transport/verify_headers.py"),run_name="trusted_cover_header")
proto=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13")
assert proto
schema=R/"protocol/p2p/proto"
def digest_ghost(i):
 g=gd[i];selected=ids[g["sp"]]if g["sp"]is not None else bytes([254])*32
 return (le(bs(i))+rank(i)[0].to_bytes(24,"big")+selected
 +le(len(g["blue"]))+b"".join(ids[q]for q in g["blue"])
 +le(len(g["red"]))+b"".join(ids[q]for q in g["red"])
 +le(len(g["sizes"]))+b"".join(ids[q]+le(g["sizes"][q])for q in sorted(g["sizes"],key=lambda q:ids[q])))
def ghost_text(i):
 g=gd[i];selected=ids[g["sp"]]if g["sp"]is not None else bytes([254])*32
 return " ".join([f"blueScore: {bs(i)}",f"blueWork: {hp['quote'](rank(i)[0].to_bytes(24,'big').lstrip(bytes([0])))}",hp["hash_text"]("selectedParent",selected)]
 +[hp["hash_text"]("mergeSetBlues",ids[q])for q in g["blue"]]+[hp["hash_text"]("mergeSetReds",ids[q])for q in g["red"]]
 +["bluesAnticoneSizes { "+hp["hash_text"]("blueHash",ids[q])+f" anticoneSize: {g['sizes'][q]} }}"for q in sorted(g["sizes"],key=lambda q:ids[q])])
def header_txt(i):return hp["header_text"](hp["parse_preimage"](raws[i]))
def encode(rows,bad=False):
 entries=[]
 for n,i in enumerate(rows):
  gt=ghost_text(i)
  if bad and n==0:
   # Correct canonical score/work and schema, wrong selected parent hash.
   gg=gd[i]["sp"]
   replacement=ids[0]if gg!=0 else ids[1]
   old=hp["hash_text"]("selectedParent",ids[gg]if gg is not None else bytes([254])*32)
   gt=gt.replace(old,hp["hash_text"]("selectedParent",replacement),1)
  entries.append("headers { header { "+header_txt(i)+" } ghostdagData { "+gt+" } }")
 return subprocess.check_output([proto,f"-I{schema}","--encode=protowire.TrustedDataChunkMessage","p2p.proto"],input=" ".join(entries).encode())
def report(point,frontier):
 assert hs[frontier]["pruningPoint"]==ids[point].hex() and point in past[frontier] and bs(frontier)+1>=bs(point)+450
 j=frontier
 while j!=point:j=gd[j]["sp"];assert j is not None
 owners=[point]+sorted([i for i in past[frontier] if i not in past[point] and point not in past[i]],key=rank)
 dc=set();lg=set();wins=[]
 for b in owners:
  un=set(dw[b]);covered=set();j=b
  while un:
   assert j
   for q in gd[j]["blue"]+gd[j]["red"]:
    covered.add(q)
    if q in un:
     un.remove(q);k=gd[q]["sp"]
     if k is not None:covered.add(k)
   j=gd[j]["sp"]
  dc|=covered;j=b
  for _ in range(21):
   lg.add(j);j=gd[j]["sp"]
   if j in (None,0):break
  wins.append(dict(owner=b,pmt=pmts[b],difficulty=dw[b],median=pm[b],cover=sorted(covered)))
 trusted=dc|lg;minimum=min(rank(q)[0]for q in trusted);queue=owners[:];seen=set(queue)
 for j in queue:
  if j not in trusted and rank(j)[0]<minimum:continue
  trusted.add(j)
  for q in ps[j]:
   if q not in seen:seen.add(q);queue.append(q)
 tail=[];cut=point;sc=bs(gd[point]["sp"])
 while True:
  if cut not in trusted:tail.append(cut)
  if cut==0 or bs(cut)+200<=sc:break
  cut=gd[cut]["sp"]
 for w in wins:w["missing_pmt_metadata"]=[q for q in w["median"]if q not in trusted]
 roster=sorted(trusted);metadata=sha(b"KBTRMD01"+le(len(roster))+b"".join(le(j)+ids[j]+blob(raws[j])+digest_ghost(j)for j in roster))
 pin=b"KBTRCV01"+archive_pin+b"".join(map(le,[point,frontier,frontier+1,bs(frontier)+1,cut]))
 for x in [owners,sorted(dc),sorted(lg),roster,tail]:pin+=nums(x)
 pin+=minimum.to_bytes(24,"big")+le(len(wins))
 for w in wins:pin+=le(w["owner"])+le(w["pmt"])+b"".join(nums(w[k])for k in ("difficulty","median","cover","missing_pmt_metadata"))
 pin=sha(pin+metadata)
 # Deliberately reverse wire map order, split actual reconstructed records.
 rev=roster[::-1];chunks=[encode(rev[k:k+32])for k in range(0,len(rev),32)]
 bad=[encode(rev[:32],True)]+chunks[1:]
 wire=lambda a:sha(b"KBTCW001"+le(len(a))+b"".join(map(blob,a))).hex()
 return dict(point=point,frontier=frontier,source_rows=frontier+1,virtual_score=bs(frontier)+1,anticone=owners,
   difficulty_cover=sorted(dc),legacy_metadata=sorted(lg),retained_metadata=roster,header_only_tail=tail,cutoff=cut,minimum_work=minimum,
   windows=wins,metadata_digest=metadata.hex(),cover_digest=pin.hex(),chunks=[x.hex()for x in chunks],wire_pin=wire(chunks),bad_chunks=[x.hex()for x in bad],bad_wire_pin=wire(bad))
results=[report(*c)for c in cases]
# Native fixture source includes genuine canonical metadata only, no caller-asserted trust.
def hexf(name,b):return f'priv fn {name}()->Vec<u8>{{unhex(b"{b}")}}\n'
def arr(a):return "["+",".join(str(x)+"u64"for x in a)+"]"
out=['namespace kaspa.scalable_proof\n']
for z in results:
 k=z["point"];out.extend([hexf(f"cover_pin_{k}",z["cover_digest"]),hexf(f"metadata_pin_{k}",z["metadata_digest"]),hexf(f"wire_pin_{k}",z["wire_pin"]),hexf(f"bad_wire_pin_{k}",z["bad_wire_pin"])])
 out.append(f'priv fn good_chunks_{k}()->Vec<Vec<u8>>{{['+",".join('unhex(b"'+x+'")'for x in z["chunks"])+']}\n')
 # Store only the changed chunk, reconstruct unchanged chunks from prior.
 out.append(f'priv fn bad_chunks_{k}()->Vec<Vec<u8>>{{let x=good_chunks_{k}();x[0]=unhex(b"{z["bad_chunks"][0]}");x}}\n')
 out.append(f'priv fn expected_roster_{k}()->Vec<u64>{{{arr(z["retained_metadata"])}}}\n')
 out.append(f'priv fn expected_owners_{k}()->Vec<u64>{{{arr(z["anticone"])}}}\n')
 out.append(f'priv fn expected_tail_{k}()->Vec<u64>{{{arr(z["header_only_tail"])}}}\n')
receipt=dict(scope="Original Custom450 skip-PoW complete archive, explicit original relay single-parent frontier, reconstructed trusted metadata; no current admission",source_sha256=source_sha,archive_pin=archive_pin.hex(),rows=N,nonfallback=nonfallback,test_cases=[{k:v for k,v in z.items()if k not in ("chunks","bad_chunks")} | {"chunk_hashes":[sha(hx(x)).hex()for x in z["chunks"]],"bad_chunk_sha256":sha(hx(z["bad_chunks"][0])).hex(),"wire_bytes":sum(len(x)//2 for x in z["chunks"])}for z in results])
for name,payload in [("native_fixture.blood","".join(out)),("source-receipt.json",json.dumps(receipt,sort_keys=True,indent=2)+"\n")]:
 p=H/name
 if "--check" in sys.argv:assert p.read_text()==payload,name
 else:p.write_text(payload)
for z in results: print(z["point"],"owners",z["anticone"],"DAA cover",len(z["difficulty_cover"]),"legacy",len(z["legacy_metadata"]),"retained",len(z["retained_metadata"]),"tail",len(z["header_only_tail"]),"PMT absent",sum(len(x["missing_pmt_metadata"])for x in z["windows"]),"cover",z["cover_digest"])
