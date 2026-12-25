#!/usr/bin/env python3
"""Build exact original archived qualification suffix; no node, keys or live data."""
import argparse,gzip,hashlib,importlib.util,json,sys,os
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent/'next-tn10-smt-branch-transition-review'
def mod(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
b=mod(P/'verify.py','branch_prior');l=b.l;s=b.s;r=b.r;p=b.p;v=b.v;le=p.le;blob=p.blob;hashes=p.hashes;hx=p.hx;sha=p.sha
def fixture(repo,reference):
 f=repo/'next-tn10-seq-commit-context/verify.py';src=p.pin(f,s.SEQGEN).decode().split('# Compile actual Rust collect/resolve/bounds/hash functions.',1)[0]
 g={'__file__':str(f),'__name__':'prior_exact_source_generator'};old=sys.argv;sys.argv=[str(f),'--upstream',str(reference)]
 try:exec(compile(src,'pinned_prior_sequence_fixture','exec'),g)
 finally:sys.argv=old
 return g
def generate(repo,reference):
 g=fixture(repo,reference);rows,markers,paths=l.original(g);cs=b.real_cases(g)
 with gzip.open(g['arc'],'rt')as f:cfg=json.loads(next(f));a=[json.loads(next(f))for _ in range(693)]
 raw=[g['head'](x['header'])for x in a];old=g['body'](a[692]);par=g['parent']
 header_pin=sha(b'KBQHED01'+le(len(raw))+b''.join(blob(x)for x in raw))
 d=b'KBQUAL01'+le(len(raw),2)+b''.join(le(len(x),4)+x for x in raw)
 d+=le(len(old),2)+b''.join(le(len(x),4)+x for x in old)
 d+=le(len(rows),2)+b''.join(k+le(bs)+bh+tip for k,bs,bh,tip in rows)
 d+=le(len(markers),2)+b''.join(le(bs)+bh+bytes([kind])+le(len(keys),2)+b''.join(keys)for bs,bh,kind,keys in markers)
 d+=le(len(par['lanes']),2)+b''.join(x['id']+k+x['tip']+le(x['last'])for k,x in sorted(par['lanes'].items()))
 d+=par['root']+par['payload_context']+g['states'][par['sp']]['seq']
 d+=bytes([len(cs)])
 for c in cs:
  d+=c['block']+le(c['score'])+c['before']+c['after']+le(len(c['old']),2)+b''.join(k+h for k,h in c['old'])+le(len(c['touches']),2)
  for k,t in c['touches']:d+=k+(b'\0'if t is None else b'\1'+t)
 assert len(d)<2*1024*1024
 return d,g,a,raw,header_pin
def main():
 q=argparse.ArgumentParser();q.add_argument('--repo',type=Path,required=True);q.add_argument('--reference',type=Path,required=True);q.add_argument('--output',type=Path);a=q.parse_args()
 d,g,rows,headers,hp=generate(a.repo,a.reference)
 print('qualification suffix',len(d),'bytes sha256',sha(d).hex(),'exact canonical header roster pin',hp.hex(),'headers',len(headers))
 if a.output:
  if a.output.exists():assert a.output.read_bytes()==d,'refuse overwrite changed file'
  else:a.output.write_bytes(d)
if __name__=='__main__':main()
