#!/usr/bin/env python3
"""Audit independently a retained, isolated Blood physical owner; no DB write or network."""
from pathlib import Path
import re,struct,binascii,hashlib,json,sys,subprocess
BRIDGE,HIST,DEPTH,STOREPKG,COLD,DB,HEADERS,RUST,PORT,REPO=map(lambda a:Path(a).resolve(),sys.argv[1:])
def h(x):return hashlib.sha256(x).hexdigest()
def le(x):return int.from_bytes(x,'little')
def checkfiles(root,manifest):
 for line in manifest.read_text().splitlines():
  z,n=line.split('  ');assert h((root/n).read_bytes())==z,n
 return len(manifest.read_text().splitlines())
newhead='634c82cc1277fa77359e906b4393120a11f5eaab'
checks={}
for m in (BRIDGE,HIST,DEPTH,STOREPKG):assert checkfiles(m,m/'PACKAGE-SHA256.txt')>0
checks['original_source_files']=checkfiles(RUST,HIST/'RUST-SHA256.txt')
checks['archival_source_files']=checkfiles(PORT,HIST/'SOURCE-SHA256.txt')
for l in (HIST/'SOURCE-SHA256.txt').read_text().splitlines():
 z,n=l.split('  ');assert h(subprocess.check_output(['git','-C',REPO,'show',newhead+':blood-port/'+n]))==z
checks['pinned_pr122_head_files']=checks['archival_source_files']
assert subprocess.check_output(['git','-C',RUST,'rev-parse','HEAD'],text=True).strip()=='2607c4629fe3eddad4e957247c6955358fc96e04'
checks['old_native_staged_files']=checkfiles(COLD/'normal',STOREPKG/'STAGED-SHA256.txt')
exe=COLD/'store-view';assert h(exe.read_bytes())=='e6ae1f8bb2e691dc6d0259973d67b90a92cbf3c3f593a31e1734f7d721ad8934'
# Confirm the categories are NOT ten literal DB column names.
J=json.loads((BRIDGE/'EXPECTED-JOIN.json').read_text());missing=J['missing'];S=(BRIDGE/'depth/join.part').read_text()
assert [x.strip()for x in S.split('pub enum Header211Missing{',1)[1].split('}',1)[0].split(',')]==missing
assert re.findall(r'\.(\w+)',S.split('let missing:Vec<Header211Missing>=[',1)[1].split(']',1)[0])==missing
assert all(J[n] is False and n+':false' in S for n in ('physical_commit_available','actual_status','actual_write','current_admission'))
owner=(RUST/'consensus/src/pipeline/header_processor/processor.rs').read_text().split('fn commit_header(',1)[1].split('fn commit_trusted_header(',1)[0]
steps=['WriteBatch::default()', 'ghostdag_store.insert_batch','daa_excluded_store.insert_batch','headers_store.insert_batch','depth_store.insert_batch','StagingReachabilityStore::new','reachability::add_block','hst_write.get','if SortableBlock::new','reachability::is_chain_ancestor_of','hst_write.set_batch','relations_write.insert_batch','reachability_relations_write.insert_batch','self.statuses_store.set_batch','staging.commit(&mut batch)','self.db.write(batch)']
loc=[owner.index(k)for k in steps];assert loc==sorted(loc) and owner.count('self.db.write(batch)')==1
def rc(b):return binascii.crc32(b).to_bytes(4,'little')
def ledger(img):
 assert img[:9]==b'KBHCDAT1\x01' and img[-4:]==rc(img[:-4])
 rev=le(img[9:17]);n=le(img[17:21]);m={};p=21
 for i in range(n):
  kl,vl=struct.unpack_from('<HI',img,p);p+=6;k=img[p:p+kl];p+=kl;v=img[p:p+vl];p+=vl;assert len(k)==kl and len(v)==vl and k not in m;m[k]=v
 assert len(img)==p+4 and list(m)==sorted(m)
 return rev,m,h(b'KBHCGEN1'+img)
def snap():
 assert not DB.is_symlink() and DB.is_dir()
 paths=list(DB.iterdir());assert all(f.is_file() and not f.is_symlink() for f in paths)
 return {f.name:h(f.read_bytes()) for f in paths}
before=snap();assert set(before)=={'header-index.cp','header-index.wal'} and before['header-index.wal']=='c8460b1b9590236fb73b003065185b3607f5544d5b35d5e31ec5f267103f6ace'
cp=(DB/'header-index.cp').read_bytes();wal=(DB/'header-index.wal').read_bytes();assert wal[:8]==b'KBPWAL01'and wal[16:20]==cp[-4:]and wal[20:24]==rc(wal[:20]);imgs=[ledger(cp)]
assert all(b>>4==10 for b in wal[24:]) and (len(wal)-24)%2==0
d=bytes(((a&15)<<4)|(b&15)for a,b in zip(wal[24::2],wal[25::2]));pos=0
while pos<len(d):
 frame=d[pos:];assert frame[:4]==b'FRM1' and frame[8:12]==rc(frame[:8]);n=le(frame[4:8]);q=12+n;assert frame[q:q+4]==rc(frame[:q]);body=frame[12:q];pos+=q+4
 old,new,oc,nc,rm,ad,l=struct.unpack_from('<QQIIHHI',body)
 rev,m,pin=imgs[-1];assert old==rev and new==old+1 and rm==0 and ad>0
 img=body[-l:];is_rev,rows,ip=ledger(img);assert is_rev==new and nc==le(img[-4:]) and oc==le(cp[-4:]);r=32;declared={}
 for i in range(ad):
  kl,vl=struct.unpack_from('<HI',body,r);r+=6;k=body[r:r+kl];r+=kl;v=body[r:r+vl];r+=vl
  assert k not in m and k not in declared;declared[k]=v
 assert r+l==len(body)and rows=={**m,**declared};imgs.append((new,rows,ip));cp=img
assert len(imgs)==20 and pos==len(d)
row=json.loads((BRIDGE/'EXPECTED-GD-ROW.json').read_text());dp=json.loads((BRIDGE/'depth/EXPECTED-DEPTH-ROW.json').read_text());target=row['id'];parents=row['direct_parents'];assert target==dp['id'] and parents==dp['direct_parents']
raw=HEADERS.read_bytes();archive=h(raw);assert archive=='6433399f4bb735394818ce02a6cd92453231846e7685a72791a26cb9398abf25'
assert raw[:8]==b'KBPFAU01' and le(raw[8:16])==1200
ids=[];pre=None;i=16
for j in range(1200):
 bid=raw[i:i+32];n=le(raw[i+32:i+40]);v=raw[i+40:i+40+n];i+=40+n
 assert len(v)==n and hashlib.blake2b(v,key=b'BlockHash',digest_size=32).digest()==bid
 ids.append(bid.hex())
 if j==211:pre=v
assert i==len(raw)and ids[211]==target and [ids[j]for j in [206,205,204]]==parents
assert h(pre)==row['preimage_digest']
p=10;levs=[]
for _ in range(le(pre[2:10])):
 n=le(pre[p:p+8]);p+=8;levs.append([pre[p+32*i:p+32*i+32].hex()for i in range(n)]);p+=32*n
assert levs[0]==parents and levs==row['expanded_parents'] and pre[-32:].hex()==ids[0]
timestamp,bits,nonce,daa,score=struct.unpack_from('<QIQQQ',pre,p+96);value=struct.pack('<QQIQ',daa,timestamp,bits,score)
assert (daa,bits,score)==(row['daa'],row['bits'],row['score']);assert timestamp>row['pmt']
hist=json.loads((HIST/'AUDIT-RECEIPT.json').read_text())
assert hist['captured320_antipast']==338 and hist['same_scope_actual_full_header_commit'] is False
assert hist['staged_contexts']['657']['pruning_gate']=='Pass' and hist['staged_contexts']['657']['local_cutoff206_advance']==484894
assert row['row_pin']==J['gd_row_pin']and dp['row_pin']==J['depth_row_pin']
assert h(b'KBH211J1'+bytes.fromhex(''.join(J[k]for k in ('complete_identity','whole_pin','transcript_pin','gd_row_pin','depth_row_pin'))))==J['join_pin']
m=imgs[-1][1];head=bytes.fromhex(target);first=next(rev for rev,x,_ in imgs if b'\x09'+head in x)
assert first>0 and m[b'\x09'+head]==value
# Existence proof bounded to all keys in this one authenticated private store.
physical_families=['03','04','0500','0600','07','08','09','0fff','10ff','1112','1113','1200','1300','17','1eff','1fff','20']
counts={k:sum(key.startswith(bytes.fromhex(k))for key in m)for k in physical_families}
assert counts=={'03':0,'04':0,'0500':0,'0600':1,'07':0,'08':0,'09':13,'0fff':0,'10ff':0,'1112':5,'1113':8,'1200':5,'1300':8,'17':0,'1eff':0,'1fff':0,'20':0}
assert sum(counts.values())==len(m)==40
for prekey in ['03','04','0500','0600','08','1112','1200','17','20']:
 assert bytes.fromhex(prekey)+head not in m
for parent in parents:
 for st in ['09','1112','1200','17','0600','0500']:assert bytes.fromhex(st+parent)not in m
 for st in ['1113','1300']:assert bytes.fromhex(st+parent+target)not in m
# Prior native binary run only against exact frozen evidence. No writer available.
assert {line.split(':')[0].strip() for line in Path('/proc/net/dev').read_text().splitlines()[2:]}=={'lo'}
runs=[]
def get(cmd,rev,id,code=0,override=None):
 args=[str(exe),cmd,str(DB),imgs[-1][2],str(rev),override or imgs[rev][2],id,str(HEADERS)]
 z=subprocess.run(args,capture_output=True,timeout=20)
 assert z.returncode==code,(cmd,rev,code,z.returncode,z.stderr[:120]);assert before==snap()
 runs.append([cmd,rev,id[:12],z.returncode]);return json.loads(z.stdout) if z.stdout else None
for rev,yes in [(first-1,False),(first,True),(19,True)]:
 x=get('store-view',rev,target);assert x['header']['compactFound']==yes and not x['ordinary']['has']and not x['reachability']['has']and not x['ghostdag']['compactFound']and not x['currentAdmission']
 if yes:assert x['header']['value']==value.hex() and x['header']['archivePreimageSha']==h(pre)and x['header']['compact']==dict(daaScore=daa,timestamp=timestamp,bits=bits,blueScore=score)
 else:assert x['header']['compact'] is None
for par in parents:
 x=get('store-view',19,par);assert not any([x['header']['compactFound'],x['ordinary']['has'],x['reachability']['has'],x['ghostdag']['compactFound']])
control=get('store-view',19,ids[605]);assert all([control['header']['compactFound'],control['ordinary']['has'],control['reachability']['has'],control['ghostdag']['compactFound']]) and not control['ghostdag']['hasFullData']
for cmd in ['get-header','get-header-with-block-level','get-ghost-data','get-mergeset-blues','get-mergeset-reds','get-blues-anticone-sizes']:
 assert get(cmd,19,target,9)=={'error':'KeyNotFound','key':('08'if cmd.startswith('get-header')else'0500')+target}
assert get('store-view',19,target,5,imgs[18][2])is None and snap()==before and h(HEADERS.read_bytes())==archive
print(json.dumps(dict(scope='actual existing read-only native owner; NOT execution of new combined row211 bridge',original_source_checks=checks,original_regular_commit_order_steps=len(steps),physical_families=counts,physical_row_count=len(m),row211=target,actual_compact_fields=dict(daa=daa,timestamp=timestamp,bits=bits,score=score),existing_generation=imgs[-1][2],retained_generations=len(imgs),existing_first_row211_revision=first,original_archive_headers_checked=len(ids),physical_pin_matches_source_preimage=True,semantic_expected_join_pin=J['join_pin'],expected_only_not_new_join_output=True,ten_logical_missing=missing,retained_store_binary_sha=h(exe.read_bytes()),wal_sha=before['header-index.wal'],all_original_store_and_source_bytes_unchanged=True,native_readonly_calls=len(runs),expected_missing_refusals=6,expected_stale_refusals=1,runs=runs,fresh_compilation=False,combined_join_executed=False,actual_status=False,actual_write=False,current_admission=False),sort_keys=True,indent=2))
