"""Render a weighted Voronoi (power diagram) of public repository language bytes."""
import json, math, os, urllib.request, urllib.parse
from collections import Counter
from datetime import datetime, timezone
from html import escape
from pathlib import Path

USER = os.getenv('GITHUB_USERNAME', 'mayanksinha-dev')
OUT = Path(__file__).resolve().parents[1] / 'assets' / 'voronoi-territory.svg'
W, H = 560, 285
COLORS = ['#38BDF8','#38bdf8','#c084fc','#fbbf24','#fb7185','#2dd4bf','#818cf8','#f97316','#94a3b8']

def api(path):
    headers = {'Accept':'application/vnd.github+json','User-Agent':'profile-language-territory','X-GitHub-Api-Version':'2022-11-28'}
    if os.getenv('GITHUB_TOKEN'): headers['Authorization'] = 'Bearer '+os.environ['GITHUB_TOKEN']
    with urllib.request.urlopen(urllib.request.Request('https://api.github.com'+path, headers=headers),timeout=40) as r:
        return json.load(r)

def fetch():
    totals = Counter(); page = 1
    while True:
        repos = api(f'/users/{urllib.parse.quote(USER, safe="")}/repos?type=owner&per_page=100&page={page}')
        for repo in repos:
            if repo['fork'] or repo['private'] or repo['name'].lower()==USER.lower(): continue
            full_name = urllib.parse.quote(repo['full_name'], safe='/')
            totals.update(api(f'/repos/{full_name}/languages'))
        if len(repos)<100: break
        page += 1
    return totals

def clip(poly,a,b,c):
    result=[]
    for p,q in zip(poly,poly[1:]+poly[:1]):
        fp=a*p[0]+b*p[1]-c; fq=a*q[0]+b*q[1]-c
        if fp<=0: result.append(p)
        if (fp<=0)!=(fq<=0):
            t=fp/(fp-fq); result.append((p[0]+t*(q[0]-p[0]),p[1]+t*(q[1]-p[1])))
    return result

def area(poly):
    return abs(sum(p[0]*q[1]-q[0]*p[1] for p,q in zip(poly,poly[1:]+poly[:1])))/2 if poly else 0

def cells(sites, weights):
    result=[]
    for i,(x,y) in enumerate(sites):
        poly=[(0,0),(W,0),(W,H),(0,H)]
        for j,(u,v) in enumerate(sites):
            if i==j: continue
            poly=clip(poly,2*(u-x),2*(v-y),u*u+v*v-x*x-y*y+weights[i]-weights[j])
            if not poly: break
        result.append(poly)
    return result

def territory(shares):
    n=len(shares)
    if n==1: return [[(0,0),(W,0),(W,H),(0,H)]]
    # Deterministic golden-angle sites, with coordinate descent on power weights.
    sites=[(W*(.5+.43*math.sqrt((i+.5)/n)*math.cos(i*2.399963)),H*(.5+.43*math.sqrt((i+.5)/n)*math.sin(i*2.399963))) for i in range(n)]
    weights=[0.]*n; target=[s*W*H for s in shares]
    for _ in range(90):
        for i in range(n):
            lo,hi=weights[i]-4*(W*W+H*H),weights[i]+4*(W*W+H*H)
            for _ in range(24):
                weights[i]=(lo+hi)/2
                if area(cells(sites,weights)[i])<target[i]: lo=weights[i]
                else: hi=weights[i]
            weights[i]=(lo+hi)/2
        polys=cells(sites,weights)
        if max(abs(area(p)-t) for p,t in zip(polys,target))<W*H*.0001: break
    return cells(sites,weights)

def render(totals=None, out=OUT):
    data = sorted(((k,v) for k,v in (totals or {}).items() if v>0),key=lambda x:(-x[1],x[0]))
    if len(data)>9: data=data[:8]+[('Other',sum(v for _,v in data[8:]))]
    total=sum(v for _,v in data)
    p=['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="400" viewBox="0 0 960 400" role="img" aria-labelledby="title desc">','<title id="title">Mayank Sinha â€” languages by area</title>','<desc id="desc">'+escape(', '.join(f'{k}: {v/total:.1%}' for k,v in data) if total else ('Awaiting first data refresh' if totals is None else 'No language bytes found'))+'</desc>']
    def rect(x,y,w,h,fill,stroke='none',r=10): p.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}"/>')
    def txt(x,y,s,size=12,color='#94a3b8',weight=400,anchor='start'):
        p.append(f'<text x="{x}" y="{y}" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(s))}</text>')
    rect(1,1,958,398,'#0d1020','#282e46',18)
    txt(26,32,'GITHUB / LANGUAGE TERRITORY',11,'#38BDF8',700); txt(26,62,'Mayank Sinha â€” languages by area',24,'#EAF4FF',650)
    txt(934,32,'REPOSITORY LANGUAGE BYTES',11,'#94a3b8',600,'end')
    txt(934,60,'Updated '+str(datetime.now(timezone.utc).date())+' UTC' if totals is not None else 'Awaiting first data refresh',11,anchor='end')
    rect(24,82,560,285,'#101D35','#282e46',13); rect(596,82,340,285,'#101D35','#282e46',13)
    if total:
        shares=[v/total for _,v in data]
        polys=territory(shares)
        p.append('<defs><clipPath id="map"><rect x="24" y="82" width="560" height="285" rx="13"/></clipPath></defs><g clip-path="url(#map)">')
        for i,poly in enumerate(polys):
            if not poly: continue
            coords=' '.join(f'{x+24:.2f},{y+82:.2f}' for x,y in poly)
            p.append(f'<polygon points="{coords}" fill="{COLORS[i]}" fill-opacity=".76" stroke="#0d1020" stroke-width="2" stroke-linejoin="round"/>')
        p.append('</g>')
        txt(614,106,'LANGUAGE',10,weight=650); txt(918,106,'SHARE',10,weight=650,anchor='end')
        for i,((name,v),s) in enumerate(zip(data,shares)):
            y=129+i*26; rect(615,y-10,10,10,COLORS[i],r=3)
            label=name if len(name)<=29 else name[:26]+'â€¦'
            txt(634,y,label,13,'#EAF4FF',500); txt(918,y,f'{s:.1%}' if s>=.001 else '<0.1%',13,'#EAF4FF',600,'end')
    else:
        txt(304,225,'Language territory appears after refresh' if totals is None else 'No public language data found',13,anchor='middle'); txt(766,225,'No data yet',12,anchor='middle')
    txt(26,386,'PUBLIC OWNED NON-FORK REPOSITORIES Â· PROFILE REPO EXCLUDED',10,weight=600); txt(934,386,'Area approximates share of bytes, not proficiency',10,anchor='end')
    p.append('</svg>'); out.parent.mkdir(parents=True,exist_ok=True); out.write_text('\n'.join(p),encoding='utf-8')

if __name__=='__main__':
    import sys
    render(None if '--placeholder' in sys.argv else fetch())

