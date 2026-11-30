from pathlib import Path
import subprocess,json,hashlib,base64,shutil
R=Path(__file__).resolve().parents[1];U=R/'fast-ui';S=R/'site-fast';seals=json.loads((R/'experiments/review-handoff-fast/original-file-seals.json').read_text())
if S.exists():shutil.rmtree(S)
S.mkdir()
for name,digest in seals['files'].items():
 if hashlib.sha256((R/name).read_bytes()).hexdigest() not in {digest,seals['git_blobs'][name]}:raise ValueError('Original file changed: '+name)
 if not name.startswith('website/'):continue
 target=S/'original'/name.removeprefix('website/');target.parent.mkdir(parents=True,exist_ok=True);raw_original=subprocess.check_output(['git','show',seals['baseline_head']+':'+name],cwd=R)
 if hashlib.sha256(raw_original).hexdigest()!=seals['git_blobs'][name]:raise ValueError('Original Git blob changed: '+name)
 target.write_bytes(raw_original)
(S/'original/.nojekyll').unlink(missing_ok=True)
shutil.copytree(S/'original/assets',S/'assets');raw=(R/'website/assets/study.json').read_bytes();(S/'data.json').write_bytes(raw);context={'baseline_head':seals['baseline_head'],'original_data_sha256':hashlib.sha256(raw).hexdigest(),'original_protocol_sha256':hashlib.sha256((R/'PROTOCOL.md').read_bytes()).hexdigest(),'evidence_kind':'completed original saved-patch study; separate executable audit in progress, not yet evaluated'};(S/'context.json').write_text(json.dumps(context,sort_keys=True,separators=(',',':'))+'\n');js=(U/'review.mjs').read_bytes();html=(U/'template.html').read_text().replace('<!--CSS-->',(R/'website/styles.css').read_text()+(U/'review.css').read_text()).replace('<!--EDITOR-->',(R/'templates/editor.html').read_text()).replace('EVIDENCE_SHA',context['original_data_sha256']).replace('REVIEW_INTEGRITY','sha256-'+base64.b64encode(hashlib.sha256(js).digest()).decode());(S/'index.html').write_text(html)
for name in ['review.mjs','review-model.mjs']:shutil.copy(U/name,S/name)
print('Built original642-case review handoff; no executable outcomes.')
