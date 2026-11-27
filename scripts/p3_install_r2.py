from pathlib import Path
import argparse,json,hashlib,subprocess,shutil,zlib
HERE=Path(__file__).resolve().parent
report=json.loads((HERE/'p3-r2/validation.json').read_text(encoding='utf-8'))
target=Path(report['source']);patched=HERE/'p3-r2/pool-patched.r';backup=HERE/'p3-backup/pool.orig'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stopped():
 r=subprocess.run(['tasklist.exe','/FI','IMAGENAME eq AzurPromiliaJP.exe','/FO','CSV','/NH'],capture_output=True)
 if r.returncode or b'azurpromiliajp.exe' in r.stdout.lower():raise RuntimeError('GAME_STILL_RUNNING_OR_PROCESS_CHECK_FAILED')
def ensure_backup():
 assert sha(target)==report['original_sha256'],'SOURCE_CHANGED'
 backup.parent.mkdir(exist_ok=True)
 if not backup.exists():
  with backup.open('xb') as f:f.write(target.read_bytes())
 assert sha(backup)==report['original_sha256']
def record(action):
 p=HERE/'p3-r2/install-log.jsonl'
 with p.open('a',encoding='utf-8') as f:f.write(json.dumps({'action':action,'target_sha256':sha(target),'backup_sha256':sha(backup)})+'\n')
p=argparse.ArgumentParser();p.add_argument('action',choices=['backup','rehearse','deploy','rollback']);a=p.parse_args()
if a.action=='backup':ensure_backup();record('backup')
elif a.action=='rehearse':
 stopped();ensure_backup();shutil.copy2(backup,target);assert sha(target)==sha(backup);shutil.copy2(backup,target);assert sha(target)==report['original_sha256'];record('rehearse')
elif a.action=='deploy':
 stopped();ensure_backup()
 history=[json.loads(s) for s in (HERE/'p3-r2/install-log.jsonl').read_text().splitlines()]
 assert any(s['action']=='rehearse' for s in history),'REHEARSAL_REQUIRED'
 assert sha(patched)==report['patched_sha256']
 assert patched.stat().st_size==backup.stat().st_size
 assert zlib.crc32(patched.read_bytes())==zlib.crc32(backup.read_bytes())
 try:
  shutil.copy2(patched,target);assert sha(target)==report['patched_sha256']
 except BaseException:
  shutil.copy2(backup,target);assert sha(target)==report['original_sha256'];raise
 record('deploy')
else:
 stopped();assert sha(backup)==report['original_sha256']
 assert sha(target) in [report['patched_sha256'],report['original_sha256']],'UNEXPECTED_TARGET_CHANGED'
 shutil.copy2(backup,target);assert sha(target)==report['original_sha256'];record('rollback')
print(json.dumps({'action':a.action,'target_sha256':sha(target),'backup_sha256':sha(backup)}))
