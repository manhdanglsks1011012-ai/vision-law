"""Run independent test modules with isolated HOME/XDG state; save evidence in release/checks."""
import concurrent.futures,json,os,pathlib,subprocess,tempfile,time
root=pathlib.Path(__file__).resolve().parents[1];out=root/'release/checks';out.mkdir(parents=True,exist_ok=True)
def run(file):
 with tempfile.TemporaryDirectory(prefix='vl-check-') as d:
  env=dict(os.environ,QT_QPA_PLATFORM='offscreen',HOME=d,XDG_CONFIG_HOME=d+'/config',XDG_DATA_HOME=d+'/data',XDG_CACHE_HOME=d+'/cache')
  env.pop('VISION_LAW_TEST_ROOT',None)
  start=time.monotonic()
  try:
   p=subprocess.run(['python3','-X','faulthandler','-m','unittest',file.stem,'-q'],cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=60)
   code=p.returncode;log=p.stdout
  except subprocess.TimeoutExpired as e:code=124;log=(e.stdout or b'').decode(errors='replace') if isinstance(e.stdout,bytes) else e.stdout or ''
  (out/(file.stem+'.log')).write_text(log)
  return {'module':file.stem,'code':code,'seconds':round(time.monotonic()-start,2)}
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 results=[]
 for result in pool.map(run,[p for p in sorted(root.glob('test_*.py')) if p.name!='test_profile.py']):
  results.append(result)
  if result['code']:print(json.dumps(result),flush=True)
 (out/'summary.json').write_text(json.dumps(results,indent=2))
 print('MODULES',len(results),'FAILED',sum(r['code']!=0 for r in results),flush=True)

raise SystemExit(any(r['code'] for r in results))
