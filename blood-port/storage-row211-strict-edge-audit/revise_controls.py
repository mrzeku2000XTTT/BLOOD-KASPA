#!/usr/bin/env python3
"""Rebind earlier UNRUN generated test matrix to tightened ordinary-shape rules."""
from pathlib import Path
import hashlib,sys
s=Path(sys.argv[1]).read_text();assert hashlib.sha256(s.encode()).hexdigest()=='386dad5f4ed45cc9d04bad5870a8a0dccf1a878defb30170412250579a87f7dc'
def one(a,b):
 global s;assert s.count(a)==1,a;s=s.replace(a,b)
one('n=self.num(8);need(n<=cap);v=','n=self.num(8);need(n<=cap and n<=(len(self.b)-self.p)//32);v=')
one('end=c.num(1);ps=c.ids(81);need(end>prev and len(ps)>0 and ps!=prior)','end=c.num(1);ps=c.ids(81);need(end>prev and len(ps)>0 and ps!=prior and (prev>0 or bytes([254])*32 not in ps))')
one('need(len(pre)<=16384 and hashlib.blake2b(pre,key=b"BlockHash",digest_size=32).digest()==cached)' .replace('"',"'"),'need(len(pre)==182+8*prev+32*refs+len(wb) and len(pre)<=16384 and hashlib.blake2b(pre,key=b\'BlockHash\',digest_size=32).digest()==cached)')
one('red=c.ids(256);need(bool(blue)and blue[0]==sp and not(set(blue)&set(red)))','red=c.ids(64);need(bool(blue)and blue[0]==sp and len(blue)+len(red)<=64 and int.from_bytes(compact[:8],\'little\')>=len(blue) and not(set(blue)&set(red)))')
one('n=c.num(8);need(n<=256);pairs={}','n=c.num(8);need(n<=1+(len(blue)-1)*21 and n==(len(b)-c.p)//34 and (len(b)-c.p)%34==0);pairs={}')
one("need(c.p==len(b));norm=b'KBH211G1'","need(c.p==len(b)and set(blue)<=set(pairs)and not(set(red)&set(pairs)));norm=b'KBH211G1'")
one('entries=c.p;k=gd[entries:entries+32];v=gd[entries+32:entries+34]','entries=c.p;k=gd[entries:entries+32];v=gd[entries+32:entries+34]\nassert k in bl;old_at=next(i for i in range(entries,len(gd),34)if gd[i:i+32]not in bl)')
one("('other_sparse_key',put(gd,entries,bytes([0xab])*32),True,False),","('missing_current_blue_sparse_key',put(gd,entries,bytes([0xab])*32),False,False),\n ('other_older_sparse_key',put(gd,old_at,bytes([0xab])*32),True,False),")
print(s,end='')
