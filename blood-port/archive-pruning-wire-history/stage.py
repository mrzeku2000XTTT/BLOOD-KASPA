"""Stage exact network proof observer prefix and explicit archival 255-level clone.
Original current observer never changed or truncated.
"""
from pathlib import Path
import sys,hashlib,shutil
H=Path(__file__).resolve().parent;P=H.parent;root=Path(sys.argv[1]);engine=sys.argv[2]
raw=(P/'peer-pruning-wire-sync/core/wire.blood').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='59bab72c94077cc5b4f715946320df5571f41d40a03f0adff70fa8695a06eecc'
s=raw.decode()
end='pub fn proof_import_allowed(r:ProofReview)->bool{false}'
assert s.count(end)==1
prior=s[:s.index(end)+len(end)]+'\n'
other=prior.replace('namespace kaspa.pruningwire','namespace kaspa.archive_pruningwire').replace('LEVELS:u64=251','LEVELS:u64=255')
d=root/'observer';d.mkdir()
(d/'current.blood').write_text(prior)
(d/'archive.blood').write_text(other)
(d/'package.blood').write_text('Package{name:"kaspa_archive_proof_wire_observers",src:".",caps:[],deps:[Dep{name:"kaspa_peer_header_transport"},Dep{name:"kaspa_peer_message_stream"}]}\n')
# Exact archived 1200 original source already independently verified by
# earlier authority. Use only its original canonical input helper.
if engine=='native':
 a=P/'archive-pruning-finality-authority/native_full_tests.blood'
 s=a.read_text();assert hashlib.sha256(s.encode()).hexdigest()=='145b1d8f71a65a37e0692210cde8f077e9a202bb21a2d8bac00a0da8c36a0f08'
 s=s[s.index('fn full_chunk0'):s.index('test "native actual non-genesis pruning history"')].replace('fn full_source()','pub fn full_source()')
 (root/'prune/fixture_support.blood').write_text('namespace kaspa.archive_pruning\n'+s)
src=(H/'native-fixture.blood.source').read_text()
if engine!='native':src='namespace kaspa.archive_pruning_wire_history\n'+next(x for x in src.splitlines()if x.startswith('fn wire0()'))+'\n'
(root/'adapter/fixture_support_tests.blood').write_text(src)
