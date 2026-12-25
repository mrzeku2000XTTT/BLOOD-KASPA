"""Fixed-nonce public proof oracle reused from pow-validation/generate.py. No search."""
import ctypes,ctypes.util,struct
lib=ctypes.CDLL(ctypes.util.find_library("nettle"))
permute=lib.nettle_sha3_permute
A=ctypes.c_uint64*25
permute.argtypes=[ctypes.POINTER(A)]
permute.restype=None
RATE=136
MASK=(1<<64)-1

def left_encode(n):
    r=n.to_bytes(max(1,(n.bit_length()+7)//8),"big")
    return bytes([len(r)])+r
def encode_string(b): return left_encode(len(b)*8)+b

def cshake(domain,data,n=32):
    assert 0<len(domain) and n<=RATE
    header=left_encode(RATE)+encode_string(b"")+encode_string(domain)
    stream=header+b"\0"*((-len(header))%RATE)+data+b"\x04"
    stream+=b"\0"*((-len(stream))%RATE)
    stream=stream[:-1]+bytes([stream[-1]|128])
    state=A(*([0]*25))
    for k in range(0,len(stream),RATE):
        for i,w in enumerate(struct.unpack("<17Q",stream[k:k+RATE])): state[i]^=w
        permute(ctypes.byref(state))
    return struct.pack("<25Q",*state)[:n]

def rol(n,s): return ((n<<s)|(n>>(64-s)))&MASK
def rand(s):
    a,b,c,d=s
    res=(a+rol((a+d)&MASK,23))&MASK
    c^=a; d^=b; b^=c; a^=d; c^=(s[1]<<17)&MASK; d=rol(d,45)
    s[:]=[a,b,c,d]
    return res

def rank(m):
    # Independently written equivalent floating elimination with pivot order.
    a=[list(map(float,row)) for row in m]
    active=list(range(64))
    for col in range(64):
        pivot=next((i for i in active if abs(a[i][col])>1e-9),None)
        if pivot is None: continue
        active.remove(pivot)
        p=a[pivot][col]
        a[pivot][col+1:]=[x/p for x in a[pivot][col+1:]]
        for i in range(64):
            coeff=a[i][col]
            if i!=pivot and abs(coeff)>1e-9:
                a[i][col+1:]=[x-y*coeff for x,y in zip(a[i][col+1:],a[pivot][col+1:])]
    return 64-len(active)

def matrix(pre):
    s=list(struct.unpack("<4Q",pre))
    if not any(s): raise ValueError("zero seed")
    for iteration in range(1,9):
        nibbles=[]
        for _ in range(256):
            word=rand(s)
            nibbles.extend((word>>(4*i))&15 for i in range(16))
        m=[nibbles[i:i+64] for i in range(0,4096,64)]
        if rank(m)==64: return m,iteration
    raise ValueError("matrix bound")

def heavy(m,digest):
    v=[int(x,16) for x in digest.hex()]
    p=[sum(a*b for a,b in zip(row,v))>>10 for row in m]
    product=bytes(((p[2*i]<<4)|p[2*i+1])^digest[i] for i in range(32))
    return cshake(b"HeavyHash",product)

def pow_value(pre,stamp,nonce):
    m,n=matrix(pre)
    digest=cshake(b"ProofOfWorkHash",pre+struct.pack("<Q",stamp)+bytes(32)+struct.pack("<Q",nonce))
    return heavy(m,digest),n

