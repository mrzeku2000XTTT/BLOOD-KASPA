"""Full original 5000-row independent oracle using exact prior implementation."""
from pathlib import Path
import hashlib
P=Path(__file__).resolve().parent.parent/'archive-continuous-pruning-scalable/generate.py'
raw=P.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='3aa76527527ddfaad9c902c95fbc4f567eeef1ba03a834a48b382fb248c587da'
s=raw.decode()
def r(a,b):
 global s
 assert s.count(a)>=1,(a,'prior oracle marker missing')
 s=s.replace(a,b)
r('N=2054','N=5000')
r('kaspa.scalable_','kaspa.fullarchive_')
r('kaspa.archive_scalable','kaspa.archive_full')
r("P/'archive-continuous-pruning-later/source-receipt.json'","P/'archive-continuous-pruning-scalable/source-receipt.json'")
r('fd[:732]','fd[:1734]')
r('cd[:732]','cd[:1734]')
r("[(657,206),(855,402),(1052,602),(1252,802),(1452,1003),(1652,1202),(1855,1403),(2054,1601)]","[(657,206),(855,402),(1052,602),(1252,802),(1452,1003),(1652,1202),(1855,1403),(2054,1601),(2255,1802),(2455,2002),(2653,2200),(2852,2401),(3055,2604),(3254,2803),(3456,3007),(3652,3201),(3853,3403),(4055,3602),(4252,3801),(4456,4004),(4654,4202),(4853,4403)]")
r("if f['row']>1052","if f['row']>2054")
r('if i>1052','if i>2054')
exec(compile(s,str(P),'exec'),{'__file__':__file__,'__name__':'__main__'})
