"""Local-only fresh network namespace preflight, never use without unshare."""
import fcntl
import os
import socket
import struct
from pathlib import Path

def activate(outer):
    current=os.readlink("/proc/self/ns/net")
    if current==outer:
        raise RuntimeError("network namespace not isolated")
    def interfaces():
        return [r.split(":",1)[0].strip() for r in Path("/proc/net/dev").read_text().splitlines()[2:]]
    if interfaces()!=["lo"]:
        raise RuntimeError("fresh namespace has non-loopback interfaces")
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
        flags=struct.unpack("16sh",fcntl.ioctl(s.fileno(),0x8913,struct.pack("16sh",b"lo",0))[:18])[1]
        fcntl.ioctl(s.fileno(),0x8914,struct.pack("16sh",b"lo",flags|1))
    def assert_routes():
        if interfaces()!=["lo"]:
            raise RuntimeError("unexpected interface added")
        routes=Path("/proc/net/route").read_text().splitlines()
        # Only loopback route/interface allowed. No external routes/default route.
        for line in routes[1:]:
            row=line.split()
            if not row: continue
            if row[0]!="lo" or row[1]=="00000000":
                raise RuntimeError("nonlocal IPv4 route")
        # IPv6 kernel reject/default entries sometimes appear on lo; only lo allowed.
        for line in Path("/proc/net/ipv6_route").read_text().splitlines():
            if line.split()[-1]!="lo":
                raise RuntimeError("nonlocal IPv6 route")
    assert_routes()
    # Positive bind check without any connect to an outside address.
    with socket.socket() as s:
        s.bind(("127.0.0.1",0))
        assert s.getsockname()[0]=="127.0.0.1"
    return dict(outer_namespace=outer,inner_namespace=current,interfaces=interfaces(),
                ipv4_routes=Path("/proc/net/route").read_text(),
                ipv6_interfaces=sorted(set(l.split()[-1] for l in Path("/proc/net/ipv6_route").read_text().splitlines())),
                bind_verified=True),assert_routes

def isolated_env(home):
    home=Path(home)
    home.mkdir(parents=True,exist_ok=True)
    for name in ("data","config","cache","tmp"):
        (home/name).mkdir(exist_ok=True)
    # Do not inherit KASPAD_* settings, user HOME/config, proxy values, credentials,
    # LD_PRELOAD or other injected configuration. Explicit fresh sandbox paths only.
    return {"PATH":"/usr/bin:/bin","HOME":str(home),"XDG_DATA_HOME":str(home/"data"),
            "XDG_CONFIG_HOME":str(home/"config"),"XDG_CACHE_HOME":str(home/"cache"),
            "TMPDIR":str(home/"tmp"),"LANG":"C","LC_ALL":"C"}
