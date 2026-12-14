"""Render public GitHub contribution analytics using the GraphQL API."""
import os, json, urllib.request
from datetime import date, timedelta, datetime, timezone
from pathlib import Path
from html import escape
from collections import defaultdict

USER = os.getenv('GITHUB_USERNAME', 'mayanksinha-dev')
OUT = Path(__file__).resolve().parents[1] / 'assets' / 'analytics-grid.svg'
TODAY = datetime.now(timezone.utc).date()
DARK, PANEL, BORDER, TEXT, MUTED, GREEN = '#0d1020','#101D35','#282e46','#EAF4FF','#94a3b8','#38BDF8'

def fetch():
    token = os.environ['GITHUB_TOKEN']
    query = '''query($login:String!, $from:DateTime!, $to:DateTime!) {
      user(login:$login) { contributionsCollection(from:$from,to:$to) {
        contributionCalendar { weeks { contributionDays { date contributionCount } } }
      } }
    }'''
    body = {'query':query,'variables':{'login':USER,'from':str(TODAY-timedelta(days=364))+'T00:00:00Z','to':str(TODAY)+'T23:59:59Z'}}
    req = urllib.request.Request('https://api.github.com/graphql',data=json.dumps(body).encode(),headers={'Authorization':'Bearer '+token,'Content-Type':'application/json','User-Agent':'profile-analytics'})
    with urllib.request.urlopen(req, timeout=40) as response:
        result = json.load(response)
    if result.get('errors') or not result.get('data',{}).get('user'):
        raise RuntimeError(str(result.get('errors','GitHub user not found')))
    weeks = result['data']['user']['contributionsCollection']['contributionCalendar']['weeks']
    return {date.fromisoformat(d['date']):d['contributionCount'] for w in weeks for d in w['contributionDays'] if TODAY-timedelta(days=364)<=date.fromisoformat(d['date'])<=TODAY}

def render(counts=None):
    live = counts is not None
    counts = counts or {}
    def total(n): return sum(counts.get(TODAY-timedelta(days=i),0) for i in range(n))
    streak = 0
    if live:
        d = TODAY if counts.get(TODAY,0) else TODAY-timedelta(days=1)
        while counts.get(d,0)>0 and streak<365:
            streak+=1; d-=timedelta(days=1)
    weekly=[sum(counts.get(TODAY-timedelta(days=7*(11-i)+j),0) for j in range(7)) for i in range(12)]
    weekdays=[0]*7
    for i in range(84):
        d=TODAY-timedelta(days=i); weekdays[d.weekday()]+=counts.get(d,0)
    active=sum(counts.get(TODAY-timedelta(days=i),0)>0 for i in range(30))
    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="472" viewBox="0 0 960 472" role="img" aria-labelledby="title desc">', '<title id="title">Mayank Sinha â€” GitHub in numbers</title>', '<desc id="desc">'+(f'{total(30)} contributions in 30 days, {streak} day streak, {active} active days in 30 days.' if live else 'Dashboard awaiting the first GitHub Actions data refresh.')+'</desc>']
    def rect(x,y,w,h,fill=PANEL,stroke=BORDER,rx=13): parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}"/>')
    def txt(x,y,s,size=12,color=MUTED,weight=400,anchor='start'):
        parts.append(f'<text x="{x}" y="{y}" font-family="system-ui, -apple-system, Segoe UI, sans-serif" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{escape(str(s))}</text>')
    def line(x1,y1,x2,y2,color=BORDER): parts.append(f'<path d="M{x1} {y1} L{x2} {y2}" stroke="{color}" fill="none"/>')
    rect(1,1,958,470,DARK,BORDER,18)
    txt(26,32,'GITHUB / ANALYTICS',11,GREEN,700); txt(26,62,'Mayank Sinha â€” in numbers',24,TEXT,650)
    txt(934,32,'PUBLIC CONTRIBUTIONS',11,MUTED,600,'end'); txt(934,60,('Updated '+str(TODAY)+' UTC') if live else 'Awaiting first data refresh',11,MUTED,400,'end')
    metrics=[('CONTRIBUTIONS',total(30),'Last 30 days'),('CURRENT STREAK',streak,'Consecutive active days'),('ACTIVE DAYS',f'{active} / 30','Last 30 days')]
    for i,(name,value,sub) in enumerate(metrics):
        x=24+i*308; rect(x,82,296,108); txt(x+17,105,name,11,MUTED,650); txt(x+17,148,value if live else 'â€”',32,GREEN,700); txt(x+17,174,sub,11,MUTED)
    rect(24,204,560,224); rect(596,204,340,224)
    txt(42,231,'Contribution trend',15,TEXT,650); txt(42,249,'12 rolling weeks Â· 7-day totals',11,MUTED)
    txt(614,231,'Weekly cadence',15,TEXT,650); txt(614,249,'Activity by weekday Â· last 84 days',11,MUTED)
    if live:
        maximum=max(weekly+[1]); top,base=269,382; scale=(base-top)/maximum
        for k in range(4):
            y=base-(base-top)*k/3; line(52,y,564,y); txt(49,y+4,round(maximum*k/3),9,MUTED,400,'end')
        coords=[(64+i*44,base-v*scale) for i,v in enumerate(weekly)]
        path=' '.join(f'{x},{y:.1f}' for x,y in coords)
        parts.append(f'<polygon points="64,{base} {path} {coords[-1][0]},{base}" fill="{GREEN}" opacity=".10"/>')
        parts.append(f'<polyline points="{path}" fill="none" stroke="{GREEN}" stroke-width="2.8" stroke-linejoin="round" stroke-linecap="round"/>')
        for x,y in coords: parts.append(f'<circle cx="{x}" cy="{y:.1f}" r="3" fill="{GREEN}"/>')
        txt(64,406,'12 weeks ago',10,MUTED); txt(548,406,'Now',10,MUTED,400,'end')
        m=max(weekdays+[1]);
        for i,(day,value) in enumerate(zip(['Mon','Tue','Wed','Thu','Fri','Sat','Sun'],weekdays)):
            x=624+i*44; h=value/m*102
            rect(x,278,24,104,'#20253b','none',4)
            if h: rect(x,382-h,24,h,GREEN,'none',4)
            txt(x+12,271,value,10,TEXT,500,'middle'); txt(x+12,405,day,10,MUTED,400,'middle')
    else:
        txt(304,329,'Trend appears after the first refresh',12,MUTED,400,'middle'); txt(766,329,'Cadence appears after refresh',12,MUTED,400,'middle')
    txt(26,452,'SOURCE: GITHUB CONTRIBUTION CALENDAR',10,MUTED,600); txt(934,452,'Activity includes more than commits',10,MUTED,400,'end')
    parts.append('</svg>'); OUT.parent.mkdir(parents=True,exist_ok=True); OUT.write_text('\n'.join(parts),encoding='utf-8')

if __name__=='__main__':
    import sys
    render(None if '--placeholder' in sys.argv else fetch())

