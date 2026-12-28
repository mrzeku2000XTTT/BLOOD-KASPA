"""Read-only exact source-stage composition for two explicit archival writer profiles.

No target execution, compiler, stage output, network, lock, database, or pointer write.
Caller supplies the exact old public source-stage closure and outer packet manifest.
"""
import argparse,hashlib,json,os,pathlib,re,stat
P=pathlib.Path
H=P(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
SOURCE64="4c4dc916bbab4ce1fc05aa3453b22587a782febd600492bd2ccb2b374bfa4545"
ORIGIN66="a60219612b542154aa9cd4892086ba4ef82c3e92b6f1a80083d090e0a437c675"
GUARDED_PUBLIC="b532536f01e9b02d3c03bf9a2144c9682d5282a5b90762512396c262b99f23c5"
MODES={
 "standalone":(240,"0d24a6643cf02f23aae9d2e899460ba4338ade6f68dab43d90257d64f1214825",
               241,"1af8c91b28e9de71460707335e98bb691caa1e41383fffb26dcac287903f83a1",
               242,"57194a32140881be75e236e36c5986aaa763064713d3f2b5bb2e5a018ef01b6f"),
 "peer119":(385,"b67b44055976a2d5080ae3ffb142a49ae159015c357b92a8c26b53a76fed4cb4",
            386,"e361058612e30625add25c8002070574d35f28937362955136f03d4d7e226d8b",
            387,"f2479e722cd545e1024e5b46a0814741f2fee09567e10939e4b3bb183412234c")}
MAX_FILE=16*1024*1024;MAX_TOTAL=64*1024*1024
def require(ok,label):
    if not ok:raise ValueError(label)
def safe_root(path):
    p=P(os.path.abspath(path));require(p.resolve(strict=True)==p and stat.S_ISDIR(p.lstat().st_mode),'source root');return p
def parts(name):
    p=pathlib.PurePosixPath(name)
    require(p.parts and not p.is_absolute() and str(p)==name and all(re.fullmatch('[A-Za-z0-9._-]+',s) and s not in ('.','..')for s in p.parts),'unsafe relative source path')
    return p.parts
def read(root,name,digest=None):
    path=root
    for s in parts(name)[:-1]:
        path=path/s;require(stat.S_ISDIR(path.lstat().st_mode),'unsafe parent')
    path=path/parts(name)[-1];st=path.lstat()
    require(stat.S_ISREG(st.st_mode) and st.st_size<=MAX_FILE,'bad source file')
    stamp=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    fd=os.open(path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0))
    with os.fdopen(fd,'rb') as f:
        require(stamp(os.fstat(f.fileno()))==stamp(st),'identity changed before read')
        b=f.read(MAX_FILE+1)
        require(stamp(os.fstat(f.fileno()))==stamp(st),'identity changed while reading')
    require(len(b)==st.st_size and stamp(path.lstat())==stamp(st),'identity changed after read')
    if digest is not None:require(sha(b)==digest,'pin mismatch '+name)
    return b
def ledger(rows):return ''.join(f'{h}  {n}\n' for n,h in sorted(rows.items())).encode()
def parse(b):
    rows={}
    for line in b.decode().splitlines():
        h,n=line.split('  ',1);parts(n);require(re.fullmatch('[a-f0-9]{64}',h) and n not in rows,'bad ledger row')
        rows[n]=h
    return rows
def tree(root,pins):
    possible={'/'.join(parts(n)[:i]) for n in pins for i in range(1,len(parts(n)))}
    rows={};total=0
    def visit(folder,prefix):
        nonlocal total
        for x in sorted(folder.iterdir()):
            n=prefix+x.name;s=x.lstat()
            if stat.S_ISDIR(s.st_mode):
                require(n in possible,'unexpected directory');visit(x,n+'/')
            else:
                require(n in pins and stat.S_ISREG(s.st_mode),'unexpected file')
                b=read(root,n,pins[n]);total+=len(b);require(total<=MAX_TOTAL,'source total cap');rows[n]=b
    visit(root,'');require(set(rows)==set(pins),'source roster incomplete');return rows
def verify_packet(expected):
    require(re.fullmatch('[a-f0-9]{64}',expected),'exact packet SHA required')
    raw=read(H,'PACKAGE-SHA256.txt',expected);pins=parse(raw)
    require(ledger(pins)==raw and 'PACKAGE-SHA256.txt' not in pins,'manifest canonical')
    tree(H,pins|{'PACKAGE-SHA256.txt':expected});return pins

def verified_components(manifest):
    # The exact outer packet is authenticated before trusting child ledgers.
    outer=verify_packet(manifest)
    def child(folder,pin):
        raw=read(H,folder+"/PACKAGE-SHA256.txt",pin);rows=parse(raw)
        require(ledger(rows)==raw and "PACKAGE-SHA256.txt" not in rows,"child manifest canonical")
        wanted={folder+"/"+n:h for n,h in rows.items()}|{folder+"/PACKAGE-SHA256.txt":pin}
        require({n:h for n,h in outer.items() if n.startswith(folder+"/")}==wanted,"nested packet closure")
        return rows
    resume=child("resume-only",SOURCE64)
    guarded=child("guarded-directory",GUARDED_PUBLIC)
    original=parse(read(H,"GUARDED-ORIGIN66-SHA256.txt",ORIGIN66))
    require(set(original)-set(guarded)=={"derive_source.py"} and set(guarded)-set(original)==set(),
            "guarded public subset")
    require(all(original[n]==h for n,h in guarded.items()),"guarded payload bytes changed")
    comp=json.loads(read(H,"COMPOSITION.json",outer["COMPOSITION.json"]))
    require(comp["source64_exact_manifest"]==SOURCE64 and comp["guarded66_exact_manifest"]==ORIGIN66
            and comp["guarded_public_subset_manifest"]==GUARDED_PUBLIC
            and comp["omitted_private_local_derivation_helper"]["sha256"]==original["derive_source.py"],
            "composition provenance mismatch")
    return resume,guarded

def compose_maps(mode,writer_profile,actual,components):
    # Internal exact map validation shared by the source-only checker.
    # It cannot grant any operational writer authority.
    require(mode in MODES and writer_profile in ("resume-only","guarded-directory"),"explicit profile required")
    r,g=components;nc,h0,n1,h1,n2,h2=MODES[mode];suffix=mode.upper()
    base=parse(read(H,f"resume-only/BASE-{suffix}-SHA256.txt",h0))
    raw1=read(H,f"resume-only/PROPOSED-{suffix}-SHA256.txt",h1)
    require(len(actual)==nc and {k:sha(b) for k,b in actual.items()}==base,"base source bytes mismatch")
    def exact_overlay(m,folder,pins,keys,replaced,after_raw,count):
        values={n:read(H,folder+"/overlay/"+n,pins["overlay/"+n]) for n in keys}
        require(set(m)&set(values)==replaced,"unexpected replacement")
        result=m|values
        require(len(result)==count and ledger({n:sha(b) for n,b in result.items()})==after_raw,
                "stage ledger mismatch")
        require(all(result[n]==b for n,b in m.items() if n not in values),"unrelated source changed")
        return result
    resume_keys=["bundle-durable/resume_append.blood"]+(["bundle-durable-cli/cli.blood"] if mode=="standalone" else [])
    before=exact_overlay(actual,"resume-only",r,resume_keys,
                         {"bundle-durable-cli/cli.blood"} if mode=="standalone" else set(),raw1,n1)
    if writer_profile=="resume-only":
        return {"source_profile":mode,"writer_profile":writer_profile,"base_files":nc,
                "resume_only_files":n1,"final_files":n1,"final_ledger_sha256":h1,
                "stage_materialized":False,"actual_compiler":False,"runtime":False,"current_authority":False}
    require(read(H,f"guarded-directory/BASE-{suffix}-SHA256.txt",h1)==raw1,"guard predecessor ledger")
    raw2=read(H,f"guarded-directory/PROPOSED-{suffix}-SHA256.txt",h2)
    guarded_keys=["bundle-durable/resume_append.blood","bundle-durable/disk.blood","bundle-durable/writer_guard.blood"]
    result=exact_overlay(before,"guarded-directory",g,guarded_keys,
                         {"bundle-durable/resume_append.blood","bundle-durable/disk.blood"},raw2,n2)
    return {"source_profile":mode,"writer_profile":writer_profile,"base_files":nc,
            "resume_only_files":n1,"final_files":len(result),"final_ledger_sha256":h2,
            "stage_materialized":False,"actual_compiler":False,"runtime":False,"current_authority":False}

def compose(mode,writer_profile,base_stage,expected_manifest):
    require(mode in MODES and writer_profile in ("resume-only","guarded-directory"),"explicit profile required")
    require(hasattr(os,"O_NOFOLLOW"),"no-follow source verification unavailable")
    components=verified_components(expected_manifest)
    pins=parse(read(H,f"resume-only/BASE-{mode.upper()}-SHA256.txt",MODES[mode][1]))
    actual=tree(safe_root(base_stage),pins)
    return compose_maps(mode,writer_profile,actual,components)

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--mode",choices=MODES,required=True)
    a.add_argument("--writer-profile",choices=("resume-only","guarded-directory"),required=True)
    a.add_argument("--base-stage",type=P,required=True)
    a.add_argument("--expected-manifest",required=True)
    x=a.parse_args()
    print(json.dumps(compose(x.mode,x.writer_profile,x.base_stage,x.expected_manifest),sort_keys=True))
