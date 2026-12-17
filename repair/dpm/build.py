from pathlib import Path
import subprocess,concurrent.futures,os,json,struct,shutil,sys,queue
os.environ['BOOTCLASSPATH']=':'.join(l for l in Path('../art-in/boot.list').read_text().splitlines() if ':classes' not in l)
items=json.load(open('items.json'))
items.append(dict(arch="arm64",path="./framework/oat/arm64/dpmapi.odex",dex=[["/system/framework/dpmapi.jar"]],raw=True))
q=queue.Queue()
for i in [12]:q.put(Path(f'w{i}'))
def compile(i):
 t=items[i];a=t['arch'];name=Path(t['path']).stem
 loc=t['dex'][0][0]
 src=Path(f'dex/{i}/input.jar')
 if name=='services':src=Path('../services.jar')
 if name in ('KeyguardSmartisan','SettingsSmartisan'):src=Path(f'dex/{i}/fixed.jar')
 if not t['raw'] and not src.exists():return
 out=Path('rc3-dpm')/str(i)
 out.mkdir(exist_ok=True,parents=True)
 if (out/'ok.odex').exists():return
 w=q.get()
 try:
  f=w/'root/work/input.jar'
  if not t['raw']:shutil.copyfile(src,f);f.chmod(0o644)
  variant='kryo' if a=='arm64' else 'cortex-a53'
  cmd=f'python3 -B capture.py /system/bin/dex2oat -j2 --runtime-arg -Xms64m --runtime-arg -Xmx512m --runtime-arg -Xnorelocate --boot-image=/system/framework/boot.art --instruction-set={a} --instruction-set-variant={variant} --instruction-set-features=default --compile-pic --dex-file={loc if t["raw"] else "/work/input.jar"} --dex-location={loc} --oat-file=/work/out/new.odex --oat-location=/system/{t["path"][2:]} --no-generate-debug-info'
  tmp=w/'root/work/out/new.odex'
  for _ in range(60):
   tmp.unlink(missing_ok=True)
   with (out/'log').open('w') as l:
    r=subprocess.run(cmd.split(),cwd=w,stdout=l,stderr=l,timeout=480)
   s=(out/'log').read_text()
   if 'Check failed: &stack_variable' not in s:break
  assert r.returncode==0 and 'dex2oat took' in s
  b=tmp.read_bytes()[4096:];art=(w/f'root/work/{a}/boot.art').read_bytes()
  assert b[:8]==b'oat\n064\0' and b[60:68]==art[16:20]+art[24:28]
  assert struct.unpack_from('<I',b,20)[0]==len(t['dex'])
  tmp.rename(out/'ok.odex')
  print('OK',i,name,flush=True)
 except Exception as e:print('FAIL',i,name,str(e),flush=True)
 finally:q.put(w)
with concurrent.futures.ThreadPoolExecutor(5) as p:list(p.map(compile,[218]))
