import json,sys,time,urllib.request
API='https://publicapi.solotodo.com'; UA={'User-Agent':'MiCompu Build/1.0 (proyecto personal de armado de PC)'}
def get(u):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60) as r: return json.load(r)
        except Exception as e: print('retry',e,flush=True); time.sleep(3*(i+1))
    raise RuntimeError(u)
ALL=[(3,'cpu'),(2,'gpu'),(5,'mb'),(7,'ram'),(39,'ssd'),(8,'hdd'),(9,'psu'),(10,'case'),(12,'cool'),(87,'fan')]
ONLY=set(sys.argv[1].split(',')) if len(sys.argv)>1 else None
for cid,name in ALL:
    if ONLY and name not in ONLY: continue
    out=[]; page=1
    while True:
        d=get(f'{API}/products/?categories={cid}&page_size=200&page={page}')
        for p in d['results']: p.pop('description',None); out.append({'id':p['id'],'name':p['name'],'specs':p['specs']})
        if not d.get('next'): break
        page+=1; time.sleep(0.5)
    json.dump(out,open(f'{name}_all.json','w'),ensure_ascii=False); print(name,len(out),flush=True)
