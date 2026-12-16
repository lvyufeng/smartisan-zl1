import concurrent.futures as cf, requests,subprocess,re
def refs(line):
 repo,default,fps,*url=line.rstrip().split('\t')
 try:
  a=subprocess.check_output(['git','ls-remote','--heads','https://github.com/'+repo+'.git'],timeout=18,text=True)
  return [(repo,s.split('refs/heads/')[1],s.split()[0],url[0].split('/arch/')[1] if url else '') for s in a.splitlines() if s.split('refs/heads/')[1]!=default]
 except: return []
def test(x):
 repo,b,rev,path=x
 for p in dict.fromkeys([path]+['arm/boot/dts/qcom/'+d+'dsi-panel-s6d6fa1-1080p-video.dtsi' for d in ('leeco/','')]):
  if not p:continue
  u=f'https://raw.githubusercontent.com/{repo}/{rev}/arch/{p}'
  try:
   r=requests.get(u,timeout=9)
   a=re.findall(r'mdss-dsi-panel-framerate\s*=\s*<(\w+)>',r.text)
   if a: return (repo,b,','.join(a),u)
  except:pass
 return repo,b,'unknown',rev

if __name__ == "__main__":
    with cf.ThreadPoolExecutor(10) as e:
        allrefs=sum(e.map(refs,open('panels.tsv')),[])
        print(len(allrefs),file=__import__('sys').stderr)
        for row in e.map(test,allrefs):print(*row,sep='\t',flush=True)
