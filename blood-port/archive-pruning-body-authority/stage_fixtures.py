"""Reuse exact prior fixture bytes, no new native source duplication in public checkpoint."""
from pathlib import Path
import sys,re,hashlib
H=Path(__file__).resolve().parent;P=H.parent;d=Path(sys.argv[1]);engine=sys.argv[2]
source=P/'archive-pruning-finality-authority'
small=(source/'oracle_tests.blood').read_text();sx=small[small.index('fn small_chunk0'):small.index('test "original canonical prefix"')]
parts=['namespace kaspa.archive_pruning\n',sx.replace('fn small_source()','pub fn small_source()')]
if engine=='native':
 x=(source/'native_full_tests.blood').read_text();assert hashlib.sha256(x.encode()).hexdigest()=='145b1d8f71a65a37e0692210cde8f077e9a202bb21a2d8bac00a0da8c36a0f08'
 x=x[x.index('fn full_chunk0'):x.index('test "native actual non-genesis pruning history"')];parts.append(x.replace('fn full_source()','pub fn full_source()'))
 s=(P/'archive-history-bridge/fixtures_tests.blood').read_text();src=re.findall(r'^fn source\d+\(\)->kaspa.archive_context.SourceBlock.*?$',s,re.M);assert len(src)==320
 fixture=re.search(r'^fn fixture\(\)->Vec<kaspa.archive_context.SourceBlock>.*?$',s,re.M).group(0)
 (d/'review/fixture_support_tests.blood').write_text('namespace kaspa.archive_pruning_body\n'+'\n'.join(src)+'\n'+fixture+'\n')
(d/'prune/fixture_support.blood').write_text(''.join(parts))
