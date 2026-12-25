"""Independent public unkeyed digest oracle; local verification only."""
import hashlib
import sys
import blake3

def digest(tag, data):
    if tag == 0:return hashlib.blake2b(data,digest_size=32).digest()
    if tag == 1:return hashlib.blake2s(data,digest_size=32).digest()
    if tag == 2:return blake3.blake3(data).digest()
    if tag == 3:return hashlib.sha256(data).digest()
    raise ValueError("unknown hash")
if __name__ == "__main__":
    for line in sys.stdin:
        tag,h=line.split()
        print(digest(int(tag),bytes.fromhex(h) if h!="-" else b"").hex(),flush=True)
