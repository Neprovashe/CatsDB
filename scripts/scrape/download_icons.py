
    
  
#!/usr/bin/env python3
"""Download Mewgenics ability icons and connect them to the existing SQLite DB.
Run: python download_icons.py (from the folder containing this file and cat_tracker.db).
"""
import re, sqlite3
from pathlib import Path
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

BASE_DIR=Path(__file__).resolve().parents[2]
DB_PATH=BASE_DIR/'cat_tracker.db'
API_URL='https://mewgenics.wiki.gg/api.php'
PAGE='Passive_Abilities'
STATIC_DIR=BASE_DIR/'static'/'icons'
HEADERS={'User-Agent':'MewgenicsCatTracker/1.0 (personal local database icon downloader)'}

def safe_filename(value):
    return re.sub(r'[^a-zA-Z0-9_-]+','_',value.strip()).strip('_').lower() or 'ability'

def image_url(img):
    value=img.get('src') or img.get('data-src') or img.get('data-original')
    if not value:
        srcset=img.get('srcset') or img.get('data-srcset')
        if srcset: value=srcset.split(',')[0].strip().split(' ')[0]
    if not value or value.startswith('data:'): return None
    return urljoin('https://mewgenics.wiki.gg/',value)

def get_rows(session):
    response=session.get(API_URL,params={'action':'parse','page':PAGE,'prop':'text','format':'json'},timeout=45)
    response.raise_for_status(); payload=response.json()
    if 'parse' not in payload: raise RuntimeError(f'Wiki API error: {payload}')
    soup=BeautifulSoup(payload['parse']['text']['*'],'html.parser'); found=[]
    for table in soup.find_all('table'):
        headers=[th.get_text(' ',strip=True).lower() for th in table.find_all('th')]
        if not headers or not any('name' in h for h in headers): continue
        name_i=next((i for i,h in enumerate(headers) if 'name' in h),None)
        type_i=next((i for i,h in enumerate(headers) if 'type' in h),None)
        if name_i is None: continue
        for row in table.find_all('tr'):
            cells=row.find_all(['td','th'],recursive=False)
            if len(cells)<=name_i: continue
            name=cells[name_i].get_text(' ',strip=True)
            if not name or name.lower() in ('name','icon'): continue
            img=(cells[0].find('img') if cells else None) or row.find('img')
            url=image_url(img) if img else None
            if not url: continue
            typ=cells[type_i].get_text(' ',strip=True).lower() if type_i is not None and len(cells)>type_i else ''
            found.append((name,typ,url))
    unique={}
    for row in found: unique.setdefault(row[0].casefold(),row)
    return list(unique.values())

def main():
    if not DB_PATH.exists(): raise SystemExit(f'Database not found: {DB_PATH}. Keep this script next to cat_tracker.db.')
    session=requests.Session(); session.headers.update(HEADERS)
    print('Reading icon links from the Mewgenics Wiki...')
    rows=get_rows(session); print(f'Found {len(rows)} rows with images.')
    if not rows: raise SystemExit('No icon images found; wiki layout may have changed. Database was not modified.')
    conn=sqlite3.connect(DB_PATH)
    try:
        for table in ('Skills','Passives'):
            cols={r[1] for r in conn.execute(f'PRAGMA table_info({table})')}
            if not cols: raise SystemExit(f'Missing database table: {table}')
            if 'IconPath' not in cols: conn.execute(f'ALTER TABLE {table} ADD COLUMN IconPath TEXT')
        stats={'Skills':0,'Passives':0,'not_matched':0,'failed':0}
        for name,typ,url in rows:
            if typ=='passive': targets=['Passives']
            elif typ in ('active','basic attack','basicattack'): targets=['Skills']
            else: targets=['Skills','Passives']
            matched=False
            for table in targets:
                rec=conn.execute(f'SELECT rowid FROM {table} WHERE lower(trim(Name))=lower(trim(?))',(name,)).fetchone()
                if not rec: continue
                matched=True; folder='skills' if table=='Skills' else 'passives'
                directory=STATIC_DIR/folder; directory.mkdir(parents=True,exist_ok=True)
                try:
                    r=session.get(url,timeout=45); r.raise_for_status()
                    ctype=r.headers.get('Content-Type','').lower()
                    if not ctype.startswith('image/'): raise ValueError(f'Unexpected content type: {ctype}')
                    ext='.svg' if 'svg' in ctype else '.webp' if 'webp' in ctype else '.jpg' if 'jpeg' in ctype else '.png'
                    dest=directory/(safe_filename(name)+ext); dest.write_bytes(r.content)
                    rel=dest.relative_to(BASE_DIR/'static').as_posix()
                    conn.execute(f'UPDATE {table} SET IconPath=? WHERE rowid=?',(rel,rec[0]))
                    stats[table]+=1; print(f'{table}: {name}')
                except Exception as exc:
                    stats['failed']+=1; print(f'FAILED {name}: {exc}')
                break
            if not matched: stats['not_matched']+=1; print(f'Not in local DB: {name}')
        conn.commit(); print('\nFinished:',stats)
        print('Restart Flask and reload the page to display downloaded icons.')
    finally: conn.close()

if __name__=='__main__': main()

