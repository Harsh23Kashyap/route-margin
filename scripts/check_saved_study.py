"""Recheck first outputs on a disposable copy without changing their bytes."""
from pathlib import Path
import json,shutil,subprocess,sys,tempfile
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='route-margin-saved-check-') as temp:
 out=Path(temp)/'evidence';shutil.copytree(root/'first-results',out,ignore=shutil.ignore_patterns('analysis.json','independent-validation.json'))
 for script in ['analyze.py','validate.py']:
  subprocess.run([sys.executable,str(root/'study'/script),str(out)],check=True)
 for name in ['analysis.json','independent-validation.json']:
  assert json.loads((out/name).read_text())==json.loads((root/'first-results'/name).read_text()),name
print('Saved analysis and independent checker match original outputs; no physics execution.')
