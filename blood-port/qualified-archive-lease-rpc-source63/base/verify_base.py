"""Exact base selector for existing public PR154 configured41 stage. Read only."""
import hashlib,json,pathlib,re,stat
H=pathlib.Path(__file__).resolve().parent
P=pathlib.Path
def sha(b):return hashlib.sha256(b).hexdigest()
def git(b):return hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
def safe(root,name):
 root=P(root);n=P(name)
 if n.is_absolute()or not n.parts or any(x in('.','..','')for x in n.parts):raise ValueError(f'unsafe relative source {name}')
 if not root.is_dir()or root.is_symlink():raise ValueError('invalid source root')
 q=root/n
 if not q.resolve().is_relative_to(root.resolve()):raise ValueError(f'outside source root: {name}')
 for parent in [q,*q.parents]:
  if parent==root:break
  if parent.is_symlink():raise ValueError(f'symlink source {name}')
 if not q.is_file()or not stat.S_ISREG(q.stat().st_mode):raise ValueError(f'missing regular source {name}')
 return q
def read(root,name):return safe(root,name).read_bytes()
def ledger(b):
 rows={}
 for line in b.decode().splitlines():
  z,n=line.split('  ',1)
  if not re.fullmatch('[a-f0-9]{64}',z)or n in rows or n.startswith('/')or '..'in P(n).parts or (n!='LICENSE'and not n.endswith('.blood')):raise ValueError('malformed/duplicate source row')
  rows[n]=z
 return rows
def serialize(d):return ''.join(f'{sha(v)}  {n}\n'for n,v in sorted(d.items())).encode()
def expected(mode):
 if mode not in {'PURE','NATIVE'}:raise ValueError('invalid mode')
 p=json.loads(read(H,'BASE-SELECTOR.json'))['modes'][mode]
 bundled=read(H,f'PROPOSED-{mode}-STAGE-SHA256.txt')
 if sha(bundled)!=p['sha256']or git(bundled)!=p['git_blob']or len(ledger(bundled))!=p['file_count']:raise ValueError('packet base ledger mismatch')
 return p,bundled
def reconstruct_base(node_root,mode,prior_stage):
 """Require explicit exact existing source-only stage, NOT a clean checkout build.
    Check public ledger bytes in caller's pinned checkout too; no subprocess,
    alternative source search, generated vectors, output, or compiler.
 """
 mode=mode.upper()
 p,base=expected(mode)
 node=P(node_root)
 if node.is_symlink():raise ValueError('symlink public checkout root')
 public=read(node,p['public_ledger'])
 if public!=base:raise ValueError('public configured41 ledger mismatch')
 src=P(prior_stage)
 if not src.is_dir()or src.is_symlink():raise ValueError('invalid prior stage')
 actual=set()
 for q in src.rglob('*'):
  if q.is_symlink():raise ValueError(f'symlink in prior stage: {q.relative_to(src)}')
  if q.is_file():actual.add(q.relative_to(src).as_posix())
  elif not q.is_dir():raise ValueError(f'nonregular prior stage: {q.relative_to(src)}')
 want=ledger(base)
 if actual!=set(want):raise ValueError(f'prior stage not exact: {sorted(set(want)-actual)[:8]} absent; {sorted(actual-set(want))[:8]} extra')
 result={}
 for n,z in want.items():
  b=read(src,n)
  if sha(b)!=z:raise ValueError(f'prior source hash mismatch: {n}')
  result[n]=b
 if serialize(result)!=base:raise ValueError('prior stage ledger order mismatch')
 return result
