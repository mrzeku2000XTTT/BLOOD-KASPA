"""Independent Python integer and sorted top-k oracle; synthetic arithmetic
scale benchmark plus one genuine current fixed-header handoff. No network."""
from pathlib import Path
import gzip,json,hashlib
HERE=Path(__file__).resolve().parent
DAA=661;PMT=27;N=96; BASE=1798150211853
def le(x,n=8):return int(x).to_bytes(n,"little")
def sha(b):return hashlib.sha256(b).digest()
def arr(b):return "["+",".join(map(str,b))+"]"
def rec(id,work,blue,daa,ts,bits):
 return dict(id=le(id)+bytes([73])+bytes(23),work=work,blue=blue,daa=daa,ts=ts,bits=bits)
def key(r):return (r["work"],r["id"])
def content(r):return r["id"]+r["work"].to_bytes(24,"big")+b"".join(le(r[k]) for k in ["blue","daa","ts","bits"])
def pin(owner,daa,pmt):
 return sha(b"KBNWC001"+content(owner)+le(len(daa))+b"".join(map(content,daa))+le(len(pmt))+b"".join(map(content,pmt)))
def target(bits):
 e,m=bits>>24,bits&0xffffff
 r=m>>(8*(3-e)) if e<=3 else (m<<(8*(e-3)))%(1<<256)
 assert 0<r<1<<255 and m<0x800000
 return r
def compact(n):
 if n==0:return 0
 size=(n.bit_length()+7)//8
 c=(n<<(8*(3-size))) if size<=3 else n>>(8*(size-3))
 if c&0x800000:c>>=8;size+=1
 return size<<24|c
def init():
 p=rec(1000000,1000000,90000000,90000039,BASE,503787339)
 ds=[rec(j+1,900000-j*100,89999999-j,89999999-j*40,BASE-(j+1)*4000,503787339+(j%11)*17) for j in range(DAA)]
 ms=ds[::25];assert len(ms)==27
 return p,ds,ms
def extras(p,step):
 count=[0,3,17,247,1,80,5,0][step%8];out=[]
 for j in range(count):
  work=p["work"]-1-j if step%4!=1 else 800000-j
  blue=p["blue"]-(30000 if j%7==0 else 1)
  out.append(rec(2000000+step*300+j,work,blue,p["daa"]-1,BASE+step*250-j*20,503787339+(j%13)*31))
 return out
owner,ds,ms=init();initial=pin(owner,ds,ms); rows=[]
for step in range(N):
 other=extras(owner,step); others=[owner]+sorted(other,key=key,reverse=True)
 # Child score within selected parent+mergeset bound, so (only) genuinely
 # old synthetic blue-score values become non-DAA. No history assertion.
 blue=owner["blue"]+min(len(others),3)
 eligible=[r for r in others if r["blue"]>=blue-26440]
 sample_d=[r for j,r in enumerate(eligible,1) if (owner["daa"]+j)%40==0]
 sample_m=[r for j,r in enumerate(eligible,1) if (owner["daa"]+j)%100==0]
 nd=sorted(ds+sample_d,key=key,reverse=True)[:DAA];nm=sorted(ms+sample_m,key=key,reverse=True)[:PMT]
 oldids={r["id"] for r in ds};newids={r["id"] for r in nd}
 additions=len(newids-oldids);evictions=len(oldids-newids)
 left=min(nd,key=lambda r:(r["ts"],*key(r)));max_ts=max(r["ts"] for r in nd)
 mean=sum(target(r["bits"]) for r in nd if r["id"]!=left["id"])//(DAA-1)
 bits=compact(min((mean*max(1,max_ts-left["ts"]))//(100*40*(DAA-1)),(1<<255)-1));assert target(bits)>0
 times=sorted(r["ts"] for r in nm);end=(PMT+11+1)//2;pmt=(sum(times[end-11:end])+5)//11
 child=rec(1000001+step,owner["work"]+1000,blue,owner["daa"]+len(eligible),BASE+(step+1)*250,bits)
 assert child["ts"]>pmt
 rows.append(dict(step=step,child_daa=child["daa"],bits=bits,pmt=pmt,removed_id=left["id"].hex(),
   newly_sampled_daa=[x["id"].hex() for x in sample_d],newly_sampled_pmt=[x["id"].hex() for x in sample_m],
   non_daa=[x["id"].hex() for x in others if x not in eligible],aggregate_additions=additions,aggregate_evictions=evictions,
   cache_pin=pin(child,nd,nm).hex()))
 owner,ds,ms=child,nd,nm
# Additional full-capacity differential edge cases: tied minimum timestamp
# selects lowest work/hash, equal timestamps clamp duration to one; wide
# target sum/full 320-bit retarget saturates at configured maximum.
variants=[]
for mode in ("equal-timestamps","maximum-target-cap"):
 p,ds,ms=init()
 if mode=="equal-timestamps":
  p["ts"]=BASE-1000
  for r in ds:r["ts"]=BASE-1000
 else:
  p["bits"]=0x207fffff
  for j,r in enumerate(ds):r["bits"]=0x207fffff;r["ts"]=BASE-(j+1)*100000
 ms=ds[::25]
 nd=sorted(ds+[p],key=key,reverse=True)[:DAA]
 left=min(nd,key=lambda r:(r["ts"],*key(r)));mx=max(r["ts"] for r in nd)
 mean=sum(target(r["bits"]) for r in nd if r["id"]!=left["id"])//(DAA-1)
 bits=compact(min(mean*max(1,mx-left["ts"])//(100*40*(DAA-1)),(1<<255)-1))
 times=sorted(r["ts"] for r in ms);end=(PMT+11+1)//2;pmt=(sum(times[end-11:end])+5)//11
 child=rec(1000001,1001000,90000001,90000040,BASE+250,bits)
 variants.append(dict(mode=mode,bits=bits,pmt=pmt,removed=left["id"].hex(),next_pin=pin(child,nd,ms).hex()))
# Real actual immutable one-header capture. Use no public history from
# synthetic windows; bind restored partial evidence to revealed plan row.
p=HERE.parent/"tn10-header-bundle-context"
src=json.load(gzip.open(p/"public-header-bundle.json.gz"));r=src["rows"][0];h=r["header"]
raw=le(h["version"],2)+le(len(h["parents"]))
for l in h["parents"]:
 ps=l["parentHashes"];raw+=le(len(ps))+b"".join(bytes.fromhex(x) for x in ps)
raw+=b"".join(bytes.fromhex(h[k]) for k in ["hashMerkleRoot","acceptedIdMerkleRoot","utxoCommitment"])
raw+=le(h["timestamp"])+le(h["bits"],4)+le(h["nonce"])+le(h["daaScore"])+le(h["blueScore"])
work=int(h["blueWork"],16).to_bytes(24,"big").lstrip(b"\0");raw+=le(len(work))+work+bytes.fromhex(h["pruningPoint"])
assert hashlib.blake2b(raw,key=b"BlockHash",digest_size=32).hexdigest()==r["id"]
bpin=sha(b"KBTN1001"+le(1)+bytes.fromhex(r["id"])+le(len(raw))+raw)
fix=HERE.parent/"tn10-window-checkpoint/fixtures/fixed-one.bin";checkpoint=fix.read_bytes()
receipt=json.load(open(HERE.parent/"tn10-window-checkpoint/source-receipt.json"))["fixtures"]["fixed-one"]
assert sha(checkpoint).hex()==receipt["checkpoint_sha256"] and bpin.hex()==receipt["source_pin"]
vm=f'''namespace kaspa.tn10_numeric_window
fn actual_input()->Vec<kaspa.tn10_bundle.Input>{{[kaspa.tn10_bundle.Input{{id:{arr(bytes.fromhex(r["id"]))},preimage:{arr(raw)}}}]}}
fn actual_source()->Vec<u8>{{{arr(bpin)}}}
fn actual_saved()->Vec<u8>{{{arr(checkpoint)}}}
fn actual_saved_pin()->Vec<u8>{{{arr(sha(checkpoint))}}}
'''
vm+=f'fn initial_pin()->Vec<u8>{{{arr(initial)}}}\n'
(HERE/"oracle_tests.blood").write_text(vm)
def fixture_row(r):
 return 'Oracle{daa:'+str(r["child_daa"])+',bits:'+str(r["bits"])+',pmt:'+str(r["pmt"])+',removed:'+arr(bytes.fromhex(r["removed_id"]))+',daa_ids:['+",".join(arr(bytes.fromhex(x)) for x in r["newly_sampled_daa"])+'],pmt_ids:['+",".join(arr(bytes.fromhex(x)) for x in r["newly_sampled_pmt"])+'],non:['+",".join(arr(bytes.fromhex(x)) for x in r["non_daa"])+'],added:'+str(r["aggregate_additions"])+',removed_n:'+str(r["aggregate_evictions"])+',pin:'+arr(bytes.fromhex(r["cache_pin"]))+'}'
(HERE/"native_full_tests.blood").write_text('namespace kaspa.tn10_numeric_window\nfn all_cases()->Vec<Oracle>{[\n'+",\n".join(map(fixture_row,rows))+']}\ntest "full capacity 96 sequential numeric windows independent differential and scale benchmark"{assert run_cases(all_cases())}\n')
with open(HERE/"native_full_tests.blood","a") as f:
 for i,v in enumerate(variants):
  f.write(f'test "{v["mode"]} exact full-cache retarget edge differential"{{assert run_variant({i},{v["bits"]},{v["pmt"]},{arr(bytes.fromhex(v["removed"]))},{arr(bytes.fromhex(v["next_pin"]))})}}\n')
(HERE/"single_case_tests.blood").write_text('namespace kaspa.tn10_numeric_window\nfn one_case()->Vec<Oracle>{['+fixture_row(rows[0])+']}\ntest "one full capacity numeric update against independent exact oracle"{assert run_cases(one_case())}\n')
result=dict(scope="Synthetic full-capacity conditional arithmetic only; real current one-header handoff remains denied.",steps=N,
 daa_size=DAA,pmt_size=PMT,initial_cache_pin=initial.hex(),total_new_retained_targets=sum(r["aggregate_additions"] for r in rows),
 total_evictions=sum(r["aggregate_evictions"] for r in rows),reference_full_window_target_decodes=(DAA-1)*N,pmt_samples=sum(len(r["newly_sampled_pmt"]) for r in rows),cases=rows,
 variants=variants,fixed_header_id=r["id"],fixed_bundle_pin=bpin.hex(),fixed_checkpoint_pin=sha(checkpoint).hex())
(HERE/"source-receipt.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
print({k:v for k,v in result.items() if k!="cases"})
