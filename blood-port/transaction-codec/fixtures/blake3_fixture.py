"""Independent one-chunk BLAKE3 keyed mode, fixture verifier only.
Not a general hashing API. Implements specified BLAKE3 compression and
single-chunk root output for max 1024 bytes. Never handles secret keys."""
import struct
IV=[0x6A09E667,0xBB67AE85,0x3C6EF372,0xA54FF53A,0x510E527F,0x9B05688C,0x1F83D9AB,0x5BE0CD19]
PERM=[2,6,3,10,7,0,4,13,1,11,12,5,9,14,15,8]
MASK=(1<<32)-1
def rotate(n,b):return ((n>>b)|(n<<(32-b)))&MASK
def compress(cv,block,block_len,flags):
    s=cv[:]+IV[:4]+[0,0,block_len,flags]
    m=list(struct.unpack('<16I',block.ljust(64,b'\0')))
    def g(a,b,c,d,x,y):
        s[a]=(s[a]+s[b]+x)&MASK;s[d]=rotate(s[d]^s[a],16)
        s[c]=(s[c]+s[d])&MASK;s[b]=rotate(s[b]^s[c],12)
        s[a]=(s[a]+s[b]+y)&MASK;s[d]=rotate(s[d]^s[a],8)
        s[c]=(s[c]+s[d])&MASK;s[b]=rotate(s[b]^s[c],7)
    for k in range(7):
        g(0,4,8,12,m[0],m[1]);g(1,5,9,13,m[2],m[3]);g(2,6,10,14,m[4],m[5]);g(3,7,11,15,m[6],m[7])
        g(0,5,10,15,m[8],m[9]);g(1,6,11,12,m[10],m[11]);g(2,7,8,13,m[12],m[13]);g(3,4,9,14,m[14],m[15])
        if k!=6:m=[m[i] for i in PERM]
    return [s[i]^s[i+8] for i in range(8)]
def keyed(data,domain):
    assert len(data)<=1024 and len(domain)<=32
    cv=list(struct.unpack('<8I',domain.ljust(32,b'\0')))
    blocks=[data[i:i+64] for i in range(0,len(data),64)] or [b'']
    for i,b in enumerate(blocks):
        flags=16+(1 if i==0 else 0)+(2+8 if i+1==len(blocks) else 0)
        cv=compress(cv,b,len(b),flags)
    return struct.pack('<8I',*cv)
