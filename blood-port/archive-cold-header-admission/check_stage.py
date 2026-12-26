from pathlib import Path
import runpy,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;B=P/'archive-post-elected-header-context'
def stage(w):
 runpy.run_path(str(B/'verify.py'),run_name='prior')['stage'](w,False)
 q=w/'virtual';(q/'post_tests.blood').unlink()
 shutil.copyfile(H/'pipeline.blood',q/'pipeline.blood')
 if (H/'tests.blood').exists():shutil.copyfile(H/'tests.blood',q/'cold_tests.blood')
 if (H/'vectors.blood').exists():shutil.copyfile(H/'vectors.blood',q/'cold_vectors.blood')
if __name__=='__main__':stage(Path(sys.argv[1]))
