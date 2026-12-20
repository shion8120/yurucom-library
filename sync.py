"""Sync the public YouTube feed. No user credentials, API keys or remote AI calls."""
from __future__ import annotations
import copy
import datetime as dt
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import time
import unicodedata
from urllib.request import Request, urlopen
from urllib.parse import urlsplit, parse_qs
import xml.etree.ElementTree as ET

from classify import classify
from newrefs import extract_refs

ROOT = Path(__file__).resolve().parent
ID = 'UCpLu0KjNy616-E95gPx7LZg'
FEED = f'https://www.youtube.com/feeds/videos.xml?channel_id={ID}'
JST = dt.timezone(dt.timedelta(hours=9))
VIDEO = re.compile(r'[a-zA-Z0-9_-]{11}')
EMAIL = re.compile(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}')
STAMP = re.compile(r'^\s*[▶▷・-]?\s*[\[(]?((?:\d{1,3}:)?\d{1,3}:\d{2})[\])]?\s*[-–|｜]?\s*(.+)$')

def request(url: str, max_bytes: int) -> bytes:
    req = Request(url, headers={'User-Agent':'YurucomLibrary/1.0 (public feed reader)',
                                'Accept-Language':'ja-JP,ja;q=0.9'})
    with urlopen(req, timeout=22) as response:
        body = response.read(max_bytes+1)
    if len(body)>max_bytes:
        raise ValueError("Unexpected response length")
    return body

def read_feed(raw: bytes) -> list[dict]:
    root = ET.fromstring(raw)
    if root.findtext('{*}channelId') not in {ID, ID[2:]}:
        raise ValueError('Unexpected channel')
    results = {}
    for entry in root.findall('{*}entry'):
        vid = entry.findtext('{*}videoId') or ''
        if not VIDEO.fullmatch(vid) or entry.findtext('{*}channelId') != ID:
            raise ValueError('Unexpected video identity')
        stamp = dt.datetime.fromisoformat(entry.findtext('{*}published').replace('Z','+00:00')).astimezone(JST)
        if stamp > dt.datetime.now(JST):
            continue
        title = (entry.findtext('{*}title') or '').strip()
        description = (entry.findtext('{*}group/{*}description') or '').strip()
        if not title or title.lower() in ('private video','deleted video'):
            continue
        description = EMAIL.sub('',description).replace('\u2060','').replace('\u200b','')
        results[vid] = dict(id=vid,title=EMAIL.sub('',title),description=description,published=stamp.isoformat())
    if not results:
        raise ValueError('Empty feed')
    return sorted(results.values(),key=lambda r:r['published'])

def fetch():
    for attempt in range(3):
        try:
            entries=read_feed(request(FEED, 2_000_000))
            print('YouTube feed:',len(entries),'entries. Latest:',entries[-1]['id'],entries[-1]['published'])
            return entries
        except (OSError, ValueError, ET.ParseError, AttributeError) as err:
            print('Feed unavailable:',type(err).__name__,getattr(err,'code',''))
            if attempt<2:
                time.sleep(6*(attempt+1))
    return None

def safe_description(block):
    """Resolve visually abbreviated links in the official watch-page description."""
    text=block.get('content','').encode('utf-16le')
    for run in sorted(block.get('commandRuns',[]),key=lambda r:r.get('startIndex',0),reverse=True):
        cmd=run.get('onTap',{}).get('innertubeCommand',{})
        url=cmd.get('urlEndpoint',{}).get('url','')
        start=run.get('startIndex',0)*2
        end=start+run.get('length',0)*2
        if not (0<=start<end<=len(text)):continue
        if re.fullmatch(r'(?:\d+:)?\d+:\d{2}',text[start:end].decode('utf-16le').strip()):continue
        if url.startswith(('https://www.youtube.com/redirect?', '/redirect?')):
            url=parse_qs(urlsplit(url).query).get('q',[''])[0]
        other=cmd.get('watchEndpoint',{}).get('videoId','')
        if not url and VIDEO.fullmatch(other) and 'startTimeSeconds' not in cmd.get('watchEndpoint',{}):
            url='https://www.youtube.com/watch?v='+other
        if url.startswith(('https://','http://')):
            text=text[:start]+url.encode('utf-16le')+text[end:]
    return EMAIL.sub('',text.decode('utf-16le')).replace('\u2060','').replace('\u200b','').strip()

def page_details(raw,vid):
    """Some public watch pages only expose metadata in the text portion."""
    doc=json.JSONDecoder().raw_decode(raw.split('var ytInitialData = ',1)[1])[0]
    if doc.get('currentVideoEndpoint',{}).get('watchEndpoint',{}).get('videoId')!=vid:
        return {}
    results=doc['contents']['twoColumnWatchNextResults']['results']['results']['contents']
    sections={k:v for item in results for k,v in item.items()}
    info=sections['videoSecondaryInfoRenderer']
    if info['owner']['videoOwnerRenderer']['navigationEndpoint']['browseEndpoint']['browseId']!=ID:
        return {}
    title=''.join(r['text'] for r in sections['videoPrimaryInfoRenderer']['title']['runs'])
    stamp=re.search(r'<meta itemprop="datePublished" content="([^"]+)"',raw)
    if not stamp:return {}
    return dict(title=EMAIL.sub('',title),description=safe_description(info['attributedDescription']),
                published=stamp[1])

def player(vid):
    """Supplement RSS descriptions with runtime and live status when available."""
    assert VIDEO.fullmatch(vid)
    try:
        raw=request('https://www.youtube.com/watch?v='+vid+'&hl=ja&gl=JP',7_000_000).decode('utf8')
        if 'var ytInitialPlayerResponse = ' not in raw:
            return page_details(raw,vid)
        player=json.JSONDecoder().raw_decode(raw.split('var ytInitialPlayerResponse = ',1)[1])[0]
        info=player.get('videoDetails',{})
        if not info:return page_details(raw,vid)
        if info.get('videoId')!=vid or info.get('channelId')!=ID:
            return {}
        mf=player.get('microformat',{}).get('playerMicroformatRenderer',{})
        broadcast=mf.get('liveBroadcastDetails',{})
        if info.get('isUpcoming') or info.get('isLive') or broadcast.get('isLiveNow'):
            return {'pending':True}
        return {'duration':int(info.get('lengthSeconds') or 0),
                'live':bool(info.get('isLiveContent') or broadcast),
                'published':mf.get('publishDate',''),
                'description':EMAIL.sub('',info.get('shortDescription') or ''),
                'title':EMAIL.sub('',info.get('title') or '')}
    except (ValueError,AttributeError,KeyError,TypeError,OSError,IndexError):
        print('Runtime not available yet:',vid)
        return {}

def listing_times(raw,tab=None):
    """Read time badges when a watch page omits videoDetails on a hosted runner."""
    doc=json.JSONDecoder().raw_decode(raw.split('var ytInitialData = ',1)[1])[0]
    if doc.get('metadata',{}).get('channelMetadataRenderer',{}).get('externalId')!=ID:
        return {}
    times={}
    contents=doc['contents']
    if tab:
        sections=contents['twoColumnBrowseResultsRenderer']['tabs']
        views=[s['tabRenderer'] for s in sections if 'tabRenderer' in s]
        view=next((v for v in views if v.get('selected')),None)
        if not view or not view['endpoint']['commandMetadata']['webCommandMetadata']['url'].endswith('/'+tab):
            return {}
        contents=view['content']['richGridRenderer']['contents']
    stack=[contents]
    while stack:
        node=stack.pop()
        if isinstance(node,list):
            stack.extend(node)
        elif isinstance(node,dict):
            if 'lockupViewModel' not in node:
                stack.extend(node.values())
                continue
            card=node['lockupViewModel']
            vid=card.get('contentId','')
            if not VIDEO.fullmatch(vid) or card.get('contentType')!='LOCKUP_CONTENT_TYPE_VIDEO':
                continue
            times[vid]=0
            for row in card.get('contentImage',{}).get('thumbnailViewModel',{}).get('overlays',[]):
                for badge in row.get('thumbnailBottomOverlayViewModel',{}).get('badges',[]):
                    label=badge.get('thumbnailBadgeViewModel',{}).get('text','')
                    if re.fullmatch(r'(?:\d{1,3}:)?\d{1,3}:[0-5]\d',label):
                        times[vid]=sum(int(n)*60**i for i,n in enumerate(reversed(label.split(':'))))
    return times

@lru_cache(maxsize=2)
def channel_durations(tab='videos'):
    try:
        raw=request('https://www.youtube.com/channel/'+ID+'/'+tab+'?hl=ja',8_000_000)
        return listing_times(raw.decode('utf8'),tab)
    except (ValueError,AttributeError,KeyError,TypeError,OSError,IndexError):
        print('Channel durations unavailable. Retrying at the next scheduled update.')
        return {}

def metadata(vid):
    info=player(vid)
    if not info.get('pending') and not info.get('duration'):
        info['duration']=channel_durations().get(vid,0)
    return info

def from_listings(base,prior,listing=channel_durations,lookup=player):
    """Recover new uploads if RSS is unavailable. Reconcile edits on the next RSS run."""
    seen={v['id'] for v in base['videos']} | set(prior)
    entries=[]
    details={}
    for tab in ('videos','streams'):
        durations=listing(tab)
        if not durations or not seen.intersection(durations):
            raise ValueError('Cannot verify the official '+tab+' listing')
        print('Public channel:',tab,len(durations),'items')
        for vid,seconds in durations.items():
            if vid in seen:continue
            info=lookup(vid)
            if info.get('pending'):continue
            if not info.get('title') or not info.get('published') or not info.get('description'):
                raise ValueError('Incomplete watch page for '+vid)
            stamp=dt.datetime.fromisoformat(info['published'].replace('Z','+00:00'))
            if not stamp.tzinfo or stamp>dt.datetime.now(JST):continue
            entries.append(dict(id=vid,title=info['title'],description=info['description'],
                                published=stamp.astimezone(JST).isoformat()))
            details[vid]=dict(duration=info.get('duration') or seconds,live=tab=='streams' or info.get('live',False))
            seen.add(vid)
    return merge(base,prior,entries,lambda vid:details[vid])

def chapters(text,duration):
    raw=unicodedata.normalize('NFKC',text)
    heading=re.search(r'^【[^】]*(?:目次|タイムスタンプ|チャプター)[^】]*】\s*$',raw,re.M)
    if heading:
        raw=raw[heading.end():]
    output=[]
    for line in raw.splitlines():
        if line.strip().startswith('【') and (heading or output):break
        m=STAMP.fullmatch(line)
        if not m or 'http' in line:continue
        parts=[int(x) for x in m[1].split(':')]
        if any(n>=60 for n in parts[1:]):continue
        seconds=sum(n*60**p for p,n in enumerate(reversed(parts)))
        if (output and seconds<=output[-1][0]) or (duration and seconds>=duration):continue
        output.append([seconds,m[2].strip()[:100]])
    return output if heading or len(output)>=2 else []

def explicitly_empty(text, names):
    raw=unicodedata.normalize('NFKC',text)
    return bool(re.search(r'^【(?:'+names+r')】[ \t]*(?:[:：][ \t]*)?(?:\n[ \t]*)?(?:特に(?:ありません|なし)|記載なし|該当なし|ありません|なし|無し)[。.]?[ \t]*$',raw,re.M))

def signature(row):
    return hashlib.sha256((row['title']+'\n'+row['published']+'\n'+row['description']).encode()).hexdigest()

def merge(base, saved, entries, lookup=metadata):
    """Leave reviewed episodes intact. Only auto-indexed entries may be revised."""
    changes=copy.deepcopy(saved)
    reviewed={v['id'] for v in base['videos']}
    allowed=sorted({tag for v in base['videos'] for tag in v['tags']} | {'金融・決済'})
    for item in entries:
        vid=item['id']
        if vid in reviewed:continue
        previous=changes.get(vid,{})
        digest=signature(item)
        if previous.get('signature')==digest and previous.get('duration') and not previous.get('incomplete'):
            continue
        extra=lookup(vid)
        if extra.get('pending'):continue
        duration=extra.get('duration') or previous.get('duration') or 0
        title=extra.get('title') or item['title']
        desc=item['description']
        if len(extra.get('description',''))>len(desc)+25:
            desc=extra['description']
        if not desc and previous:continue
        toc=chapters(desc,duration)
        summary,tags=classify(title,desc,toc,allowed)
        refs=extract_refs(desc,base['refs'])
        if not summary.strip():summary=title+'をテーマにした回です。'
        no_refs=explicitly_empty(desc,'参考文献|主要参考文献|参考資料')
        no_toc=explicitly_empty(desc,'目次|チャプター|タイムスタンプ')
        if previous and not refs and not no_refs and previous.get('sources'):
            refs=previous['sources']
        if previous and not toc and not no_toc and previous.get('chapters'):
            toc=[x for x in previous['chapters'] if not duration or x[0]<duration]
        stamp=dt.datetime.fromisoformat(item['published']).astimezone(JST)
        row=dict(id=vid,title=title,date=stamp.strftime('%Y%m%d'),published=item['published'],
                 duration=duration,live=extra.get('live',previous.get('live',False)),
                 summary=summary,tags=tags or ['その他'],chapters=toc,sources=refs,
                 incomplete=not bool(desc.strip()) or bool(re.search('【参考文献',desc) and not refs and not no_refs),
                 signature=digest)
        if row!=previous:
            print('Revised' if previous else 'Indexed', vid, len(toc),'chapters',len(refs),'references')
            changes[vid]=row
    return changes

def read(file):
    return json.loads((ROOT/file).read_text(encoding='utf8'))

def main():
    from build import assemble
    base=read('catalog.json')
    prior=read('updates.json')
    entries=fetch()
    if entries is None:
        print('Using official YouTube video and live listings while the feed is unavailable.')
        changed=from_listings(base,prior)
    else:
        changed=merge(base,prior,entries)
    assemble(base,changed)
    if changed!=prior:
        temp=ROOT/'updates.tmp'
        temp.write_text(json.dumps(changed,indent=2,ensure_ascii=False,sort_keys=True)+'\n',encoding='utf8')
        temp.replace(ROOT/'updates.json')
    else:
        print('Up to date.')
if __name__=='__main__':
    main()
