#!/usr/bin/env python3
"""Pure local request helper for the native read-only archive batch CLI."""
import argparse,struct
from pathlib import Path
def digest(s):
    try:b=bytes.fromhex(s)
    except ValueError:raise argparse.ArgumentTypeError('32-byte hex required')
    if len(b)!=32 or not any(b):raise argparse.ArgumentTypeError('nonzero 32-byte hex required')
    return b
def main():
    p=argparse.ArgumentParser();p.add_argument('--proof-generation',required=True,type=digest);p.add_argument('--state-generation',required=True,type=digest)
    p.add_argument('--status',action='store_true');p.add_argument('--lookup',action='append',default=[],metavar='TXID:INDEX');p.add_argument('--page',action='append',default=[],metavar='OFFSET:LIMIT');p.add_argument('--out',required=True,type=Path)
    a=p.parse_args();qs=[];budget=0
    if a.status:qs.append(b'\x01')
    try:
        for entry in a.lookup:
            id,index=entry.split(':');raw=bytes.fromhex(id);n=int(index)
            if len(raw)!=32 or not 0<=n<2**32:raise ValueError('lookup requires 32-byte TXID and u32 index')
            qs.append(b'\x02'+raw+struct.pack('<I',n))
        for entry in a.page:
            off,n=map(int,entry.split(':'))
            if not 0<=off<2**32 or not 1<=n<=128:raise ValueError('page requires u32 offset and limit1..128')
            budget+=n;qs.append(b'\x03'+struct.pack('<IH',off,n))
        if not 1<=len(qs)<=32 or budget>1024:raise ValueError('batch requires 1..32 requests and total requested page rows ≤1024')
    except ValueError as e:p.error(str(e))
    with a.out.open('xb') as f:f.write(b'KBAQR001'+a.proof_generation+a.state_generation+struct.pack('<H',len(qs))+b''.join(qs))
if __name__=='__main__':main()
