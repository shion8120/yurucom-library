"""Build a static, searchable archive using only the public display fields."""
import base64
import copy
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlsplit
from sync import ROOT, VIDEO, read, JST, EMAIL

KINDS = {'書籍','論文','動画','Web','その他'}

def normalized(text):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC',text).casefold())

def key(ref):
    return ref['kind'], normalized(ref['title'])

def check_link(url):
    if not url:
        return
    u=urlsplit(url)
    if u.scheme not in {'https','http'} or not u.hostname or u.username or u.password or re.search(r'[\s\\<>"]',url):
        raise ValueError('Invalid source URL')

def validate(data):
    videos=data['videos']
    ids={v['id'] for v in videos}
    if len(ids)<263 or len(ids)!=len(videos) or sum(v['num'].startswith('初期') for v in videos)!=4:
        raise ValueError('Missing or repeated episodes')
    if not all(VIDEO.fullmatch(i) for i in ids):
        raise ValueError('Bad video identifier')
    for s in data['series']:
        if not set(s['videos'])<=ids or not re.fullmatch(r'[a-zA-Z0-9_-]+',s['id']):
            raise ValueError('Unexpected playlist')
    for v in videos:
        if not (v['tags'] and v['summary'].strip() and v['title'].strip()):
            raise ValueError('Incomplete metadata: '+v['id'])
        if any(not isinstance(t,str) or re.search(r'[<>"&\s]',t) for t in v['tags']):
            raise ValueError('Bad tag')
        dt.datetime.strptime(v['date'],'%Y%m%d')
        if not isinstance(v['duration'],int) or v['duration']<0:raise ValueError('Invalid duration')
        stamps=[s for s,_ in v['chapters']]
        if sorted(set(stamps))!=stamps or any(t<0 or (v['duration'] and t>=v['duration']) for t in stamps):
            raise ValueError('Invalid chapter')
        if not all(0<=n<len(data['refs']) for n in v['refs']):
            raise ValueError('Unresolved cross reference')
        for link in v['links'].values():check_link(link)
    for r in data['refs']:
        if r['kind'] not in KINDS or not r['title'].strip():
            raise ValueError('Untitled reference')
        check_link(r['url'])
    if EMAIL.search(json.dumps(data,ensure_ascii=False)):
        raise ValueError('Review the data for contact details')

def assemble(base,additions):
    data=copy.deepcopy(base)
    index={}
    for i,r in enumerate(data['refs']):
        index.setdefault(key(r),[]).append(i)
    if set(additions)&{v['id'] for v in data['videos']}:
        raise ValueError('Reviewed episodes cannot be replaced')
    for vid,x in sorted(additions.items(),key=lambda pair:pair[1]['published']):
        if x['id']!=vid:raise ValueError('Identifier mismatch')
        v={k:x[k] for k in ('id','title','duration','tags','summary','chapters','date')}
        v.update(auto=True,refs=[],links={},notes={},num='ライブ' if x['live'] else '',incomplete=x['incomplete'])
        for r in x['sources']:
            check_link(r['url'])
            code=key(r)
            candidates=index.setdefault(code,[])
            idx=next((i for i in candidates if r['url'] and data['refs'][i]['url']==r['url']),None)
            if idx is None:
                author=normalized(r['author'])
                idx=next((i for i in candidates if author and normalized(data['refs'][i]['author'])==author),None)
            if idx is None:
                idx=len(data['refs'])
                data['refs'].append(r)
                candidates.append(idx)
            if r['url'] and data['refs'][idx]['url']!=r['url']:
                v['links'][str(idx)]=r['url']
            if idx not in v['refs']:v['refs'].append(idx)
        data['videos'].append(v)
    data['videos'].sort(key=lambda v:v['date'])
    seq=0
    for v in data['videos']:
        if not v['num'].startswith('初期') and v['num']!='ライブ':
            seq+=1
            v['num']='#'+str(seq)
    validate(data)
    return data

def catalog_bytes(data):
    return json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').encode('utf8')

def render(data):
    def asset(s):return (ROOT/s).read_text(encoding='utf8')
    html=asset('index.template.html')
    payload=catalog_bytes(data)
    replacements={'N':str(len(data['videos'])),'STYLE':asset('library.css'),'ART':asset('workstation.svg'),
        'JS':asset('library.js'),'LOGO':asset('logo.svg'),
        'ICON':base64.b64encode((ROOT/'logo.svg').read_bytes()).decode(),
        'VERSION':hashlib.sha256(payload).hexdigest(),'DATA':payload.decode('utf8')}
    for k,value in replacements.items():html=html.replace('@@'+k+'@@',value)
    if re.search(r'@@[A-Z]+@@',html) or len(html.encode())>20_000_000:raise ValueError('Invalid build')
    return html.encode('utf8')

def main():
    data=assemble(read('catalog.json'),read('updates.json'))
    dist=ROOT/'dist'
    dist.mkdir(exist_ok=True)
    page=render(data)
    payload=catalog_bytes(data)
    files={'index.html':page,'logo.svg':(ROOT/'logo.svg').read_bytes(),'catalog.json':payload}
    for path,content in files.items():(dist/path).write_bytes(content)
    status=dict(sha256=hashlib.sha256(page).hexdigest(),catalogSha256=hashlib.sha256(payload).hexdigest(),videos=len(data['videos']),
                latest=data['videos'][-1]['id'],references=len(data['refs']),
                tags=len({t for v in data['videos'] for t in v['tags']}))
    (dist/'status.json').write_text(json.dumps(status)+'\n',encoding='utf8')
    print(status)
if __name__=='__main__':
    main()
