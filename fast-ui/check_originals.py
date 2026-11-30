from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[1];s=json.loads((R/'experiments/review-handoff-fast/original-file-seals.json').read_text())
for name,digest in s['files'].items():
 assert hashlib.sha256((R/name).read_bytes()).hexdigest() in {digest,s['git_blobs'][name]},name
 assert hashlib.sha256(subprocess.check_output(['git','show',s['baseline_head']+':'+name],cwd=R)).hexdigest()==s['git_blobs'][name],name
print('All67baselinefiles preserved; only two documented original CSV line-ending forms allowed.')
