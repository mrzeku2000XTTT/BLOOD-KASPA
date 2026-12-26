#!/usr/bin/env python3
"""Exact prior actual native live genesis no-op harness, plus actual scaled
MLS defender geometry and root checks; no synthetic current candidate."""
from pathlib import Path
import hashlib,json
H=Path(__file__).resolve().parent;P=H.parent;U=P/'tn10-unified-genesis-ibd-completion';F=U/'verify_live.py'
for line in (U/'SOURCE-SHA256.txt').read_text().splitlines():
 d,n=line.split('  ')
 if n=='verify_live.py':assert hashlib.sha256(F.read_bytes()).hexdigest()==d
s=F.read_text()
n="  assert not proof['currentSynchronized'] and not proof['currentImportAllowed']"
assert s.count(n)==1
s=s.replace(n,n+'''
  ml=proof['scaledCurrentMlsBase']
  assert ml['scope']=='actual configured genesis local scaled MLS defender only'
  assert ml['sourcePin']=='e2aa81b4549984882dfd155288aa694e11b5ea4cfb0954919f9394c07960ed5c'
  # Independent singleton root-per-level representation: one row0 per
  # level; no selected parent, empty blue/red, score0, zero U192 work.
  le=lambda x:x.to_bytes(8,'little')
  row=le(1)+le(0)+le(2**64-1)+le(0)+le(0)+le(0)+bytes(24)
  geometry=sha(b'KBSPL001'+le(0)+le(251)+row*251)
  assert geometry=='b3763bd33e80199aaececdb4ba05ca73b7f721068bd1d39961ef798e29be7ca5' and ml['geometryDigest']==geometry
  assert ml['point']==o['configured_genesis'] and ml['levelCount']==ml['proofRefs']==251 and ml['uniqueHeaders']==1
  assert ml['conditionalSelfComparison']=='DefenderGenesis' and ml['localDefenderAuthenticated'] and ml['localEmptyUtxoRootMatches'] and ml['localUtxoRows']==0
  assert not any(ml[k]for k in ['relayHistoryAuthenticated','ordinarySequenceMatches','selectedHistoryBound','ordinaryCurrentBaseAvailable','currentAdoptionAllowed','currentImportAllowed'])
  assert ml['currentDeclaredPointMissingFromActualWire']==(profile is not None)
''')
exec(compile(s,str(F),'exec'),{'__file__':str(F),'__name__':'__main__'})
