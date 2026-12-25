from pathlib import Path
import sys,re,subprocess,hashlib
H=Path(__file__).resolve().parent;P=H.parent;d=Path(sys.argv[1]);engine=sys.argv[2]
prev=P/'archive-mass-sequence-boundary/fixtures_tests.blood';n=602 if engine=='native' else 7
if not prev.is_file():
 # Fresh checkout may omit prior large raw fixture. Independently recreate
 # exact canonical source chunks from original pinned public archive.
 subprocess.run([sys.executable,str(H/'generate.py'),'--check','--fixture',str(d/'continuous/fixture_support_tests.blood')],check=True)
else:
 src=prev.read_text();rows=re.findall(r'^fn src(\d+)\(\)->kaspa.archive_context.SourceBlock.*?$',src,re.M);assert len(rows)==645
 functions=re.findall(r'^fn src\d+\(\)->kaspa.archive_context.SourceBlock.*?$',src,re.M)[:n]
 functions=[x.replace('hex_bytes("','unhex(b"') for x in functions]
 text='namespace kaspa.archive_continuous\n'+'\n'.join(functions)+'\n'
 text+='fn fixture()->Vec<kaspa.archive_context.SourceBlock>{let v:Vec<kaspa.archive_context.SourceBlock>=[];'+''.join(f'v.push(src{i}())\n' for i in range(1,n+1))+'v}\n'
 (d/'continuous/fixture_support_tests.blood').write_text(text)
# Prior exact checked large-header source, no test fixture duplication.
a=P/'archive-pruning-finality-authority';
if engine=='native':
 t=(a/'native_full_tests.blood').read_text();assert hashlib.sha256(t.encode()).hexdigest()=='145b1d8f71a65a37e0692210cde8f077e9a202bb21a2d8bac00a0da8c36a0f08'
 t=t[t.index('fn full_chunk0'):t.index('test "native actual non-genesis pruning history"')].replace('fn full_source()','pub fn full_source()')
 (d/'prune/fixture_support.blood').write_text('namespace kaspa.archive_pruning\n'+t)
