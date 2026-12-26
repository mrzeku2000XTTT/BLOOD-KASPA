#!/usr/bin/env python3
"""Actual native public-only watch derivation CLI subprocess checks; public
upstream fixture data only. No files written, no key custody or network."""
from pathlib import Path
import hashlib,subprocess,json,sys,os
H=Path(__file__).resolve().parent;exe=Path(sys.argv[1]).resolve();base=Path(sys.argv[2]).resolve();base.mkdir()
m=json.loads((H/'fixture-manifest.json').read_text())
env={'PATH':'/usr/bin:/bin','HOME':str(base),'TMPDIR':str(base),'LANG':'C','LC_ALL':'C'}
def tree():return {str(p.relative_to(base)):hashlib.sha256(p.read_bytes()).hexdigest()for p in base.rglob('*')if p.is_file()}
record=[]
def cmd(name,args,rc=0):
 before=tree();r=subprocess.run([str(exe),*args],cwd=base,env=env,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=60)
 assert r.returncode==rc,(name,r.returncode,r.stdout[:128],r.stderr[:128])
 if rc==0:assert not r.stderr
 else:assert not r.stdout.strip()and r.stderr
 assert tree()==before
 record.append(dict(name=name,exit=rc,read_only=True));return r.stdout
def expected(c):
 v=dict(c['expected']);v.pop('chainCode');return v
for c in m['cases']:
 path='/'.join(map(str,c['path']))or'.'
 z=json.loads(cmd(c['name'],['derive',c['root'],path,c['network'].lower(),'ecdsa'if c['ecdsa']else'schnorr']))
 assert z==expected(c),(c['name'],z)
go=m['roots'][2]['public_extended_key']
v=json.loads(cmd('range-three',['range',go,'receive','0','3','mainnet','schnorr']))
assert v==[expected(c)for c in m['cases']if c['name'].startswith('go-receive-')]
v=json.loads(cmd('cosigner-account',['account',go,'change','0','simnet','schnorr','2']))
assert v==expected(next(c for c in m['cases']if c['name']=='cosigner-public-branch'))
ktub=m['roots'][1]['public_extended_key']
v=json.loads(cmd('sdk-receive-account',['account',ktub,'receive','1','testnet','schnorr']))
assert v==expected(next(c for c in m['cases']if c['name']=='pinned-sdk-testnet-receive-1'))
for name,s,e in m['invalid']:cmd('invalid-'+name,['derive',s,'.','mainnet','schnorr'],2)
for name,path in [('absolute','m/0'),('hardened','2147483648'),('hardened-suffix',"0'"),('noncanonical','00'),('empty-component','0//1'),('depth-bound','/'.join(['0']*17))]:
 cmd('invalid-path-'+name,['derive',go,path,'mainnet','schnorr'],2)
for name,args in [
 ('unsupported-network',['derive',go,'.','unknown','schnorr']),
 ('unsupported-mode',['derive',go,'.','mainnet','sign']),
 ('range-zero',['range',go,'receive','0','0','mainnet','schnorr']),
 ('range-cap',['range',go,'receive','0','65','mainnet','schnorr']),
 ('range-overflow',['range',go,'receive','2147483647','2','mainnet','schnorr']),
 ('private-prefix-reject',['derive','xprv','.','mainnet','schnorr']),
 ('depth-overflow',['derive',m['depth255'],'0','mainnet','schnorr']),
 ('hardened-cosigner',['account',go,'receive','0','mainnet','schnorr','2147483648']),
 ('unknown-current',['current',go]),('unknown-sign',['sign',go]),('unknown-import',['import-private',go])]:
 cmd(name,args,2)
assert 'Public-only HD derivation' in cmd('help',['--help'])
print(json.dumps(dict(native_executable_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),native_process_checks=len(record),exact_public_paths=len(m['cases']),public_range_entries=3,public_account_checks=2,known_upstream_address_matches=2,all_read_only_bytes_unchanged=True,signing_or_custody=False,current_balance=False,public_only=True,records=record),indent=2))
