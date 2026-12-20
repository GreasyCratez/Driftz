"""Build and exercise the standalone plugin in this SDK checkout."""
import os,sys,shutil,subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sdk=root.parents[1]
os.chdir(root)
def run(*args):
    subprocess.run(args,check=True)
py=sys.executable
run(py,'tools/run_tests.py')
run(py,'tools/make_skin.py')
run(py,root.parent/'GreasyCratez-Handbook/tools/logo_check.py',root)
run(py,sdk/'tools/build.py',root)
ext='.exe' if os.name=='nt' else ''
lib='build/native/driftz'+('.dll' if ext else '.dylib' if sys.platform=='darwin' else '.so')
for block in (32,128,512):
    run(sdk/'.sdk-tools'/('host_sim'+ext),lib,'test','--block',str(block),'--seconds','6','--wav','build/test.wav')
run(sdk/'.sdk-tools'/('preset_report_check'+ext),lib)
run(py,sdk/'tools/preview_ui.py',root)
(root/'docs/skin-preview').mkdir(exist_ok=True,parents=True)
shutil.copyfile('build/preview/TUI-1-STATION.png','docs/skin-preview/Driftz.png')
run(py,sdk/'tools/package.py',root,'--out',root/'dist')
