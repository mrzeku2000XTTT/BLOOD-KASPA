from pathlib import Path
import sys,re,subprocess,hashlib
H=Path(__file__).resolve().parent;P=H.parent;d=Path(sys.argv[1]);engine=sys.argv[2]
# Exact deterministic original source fixture; no external network or executable.
subprocess.run([sys.executable,str(H/'materialize.py')],check=True)
src=(H/'source-fixture.blood.native').read_text()
n=1052 if engine=='native' else 7
functions=re.findall(r'^fn src\d+\(\)->kaspa.archive_context.SourceBlock.*?$',src,re.M)
assert len(functions)==1052
text='namespace kaspa.archive_later_pruning\n'+'\n'.join(functions[:n])+'\n'
text+='fn fixture()->Vec<kaspa.archive_context.SourceBlock>{let v:Vec<kaspa.archive_context.SourceBlock>=[];'+''.join(f'v.push(src{i}())\n' for i in range(1,n+1))+'v}\n'
(d/'continuous/fixture_support_tests.blood').write_text(text)
# Actual independently pinned earlier exact small and large checked sources.
a=P/'archive-pruning-finality-authority';t=(a/'oracle_tests.blood').read_text()
t=t[t.index('fn small_chunk0'):t.index('test "original canonical prefix"')].replace('fn small_source()','pub fn small_source()')
if engine=='native':
 u=(a/'native_full_tests.blood').read_text();assert hashlib.sha256(u.encode()).hexdigest()=='145b1d8f71a65a37e0692210cde8f077e9a202bb21a2d8bac00a0da8c36a0f08'
 t+=u[u.index('fn full_chunk0'):u.index('test "native actual non-genesis pruning history"')].replace('fn full_source()','pub fn full_source()')
(d/'prune/fixture_support.blood').write_text('namespace kaspa.archive_pruning\n'+t)
