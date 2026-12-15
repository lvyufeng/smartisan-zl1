import requests,concurrent.futures,re,collections
def query(q):
 try:
  d=requests.get('https://api.github.com/search/repositories',params={'q':q,'per_page':80},timeout=12).json()
  return [(r['full_name'],r['default_branch']) for r in d.get('items',[])]
 except: return []
def panel(pair):
 repo,ref=pair
 for dir in ('leeco/','','leeco/zl1/'):
  url=f'https://raw.githubusercontent.com/{repo}/{ref}/arch/arm/boot/dts/qcom/{dir}dsi-panel-s6d6fa1-1080p-video.dtsi'
  try:
   data=requests.get(url,timeout=7).text
   fps=re.findall(r'mdss-dsi-panel-framerate\s*=\s*<([0-9]+)>',data)
   if fps:return (repo,ref,','.join(fps),url)
  except requests.RequestException:pass
 return repo,ref,'unknown',''
with concurrent.futures.ThreadPoolExecutor(10) as ex:
 ls=sorted(set(sum(ex.map(query,['kernel leeco msm8996','kernel zl1 leeco','kernel le pro3','kernel msm8996 zl1']),[])))
 for x in ex.map(panel,ls):print(*x,sep='\t',flush=True)
