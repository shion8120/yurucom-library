"""Extract references from public episode notes. No network access or model call."""
import html
import ipaddress
import re
import unicodedata
from urllib.parse import urlsplit, urlunsplit

_URL = re.compile(r'https?://[^\s<>"『』「」【】。]+', re.I)
_HEADING = re.compile(
    r'^(?:【(.{1,100}?)】|[［\[]([^］\]]{1,90})[］\]](?!\()|'
    r'#{1,4}\s+([^#]{1,90})$|[■▼◆]\s*(.{1,85})$)'
)
_REFS = re.compile(
    r'参考(?:にした|にしたい|にさせていただいた)?(?:元|文献|資料|図書|書籍|書|書目|本|サイト|動画|論文|URL|リンク|記事|ページ)|'
    r'出典|引用(?:元|文献|資料|した|先|リンク)|種本|関連(?:動画|資料|論文|リンク|書籍|する過去回)|'
    r'(?:紹介した|出てきた|言及した|登場した|取り上げた|読んだ)(?:作品|本|書籍|論文|動画|資料)|'
    r'新刊|卒論|^書籍|^論文|^動画$|^記事$|^その他$|^Web$|^参考$|^資料$|^(?:references|bibliography|sources|further reading)\b', re.I
)
_STOP = re.compile(
    r'^(?:PR\b|広告|提供|協賛|スポンサー|プロモーション|タイアップ|お[知し]らせ|告知|サポーター|親チャンネル|公式(?:SNS|チャンネル)|'
    r'プロフィール|おたより|お便り|フォーム|SNS\b|お問い合わせ|お仕事|切り抜き|グッズ|目次|タイムスタンプ|'
    r'収録協力|関連チャンネル|概要|メンバーシップ|chapters\b|timestamps\b|sponsor\b)', re.I
)
_BULLET = re.compile(r'^(?:[○◯〇●◎・※◆►▶★•▪︎]+\s*|[-*+–—]\s+|[\[［(（]?\d{1,3}[\]］.、)）]\s*)')
_CLOCK = re.compile(r'^(?:\d{1,3}[:：]){1,2}\d\d\b')
_KIND = re.compile(r'^[【\[(［（]?(書籍|本|論文|原論文|動画|記事|Web|サイト|その他|book|paper|video)[】\]）)］:：]\s*', re.I)
_BOOK = re.compile(
    r'(?:amazon\.(?:co\.jp|com)|amzn\.to|amzn\.asia|link\.amazon|valuebooks\.jp|hanmoto\.com|'
    r'bookplus\.nikkei\.com|books\.google\.|books\.rakuten\.|book\.|aozora\.gr\.jp|'
    r'oreilly\.|shogakukan\.co\.jp/books/|penguin\.co\.uk/|publishersweekly\.com/97[89]|history\.army\.mil/.+/publications/catalog/|'
    r'openlibrary\.org/|/isbn/|/books?/(?:detail/|\d{4}/)?97[89](?:-?\d){10}(?=[/?#]|$)|ndlsearch\.ndl\.go\.jp/)', re.I
)
_PAPER = re.compile(
    r'(^|\.)(?:doi\.org|arxiv\.org|openreview\.net|aclanthology\.org|dl\.acm\.org|usenix\.org|'
    r'ieeexplore\.ieee\.org|proceedings\.mlr\.press|proceedings\.neurips\.cc|jstage\.jst\.go\.jp|'
    r'pubmed\.ncbi\.nlm\.nih\.gov|pmc\.ncbi\.nlm\.nih\.gov|journals\.plos\.org|europepmc\.org|'
    r'semanticscholar\.org|nature\.com/articles|sciencedirect\.com/science/article|'
    r'link\.springer\.com/(?:article|chapter)|nber\.org/papers|anlp\.jp/proceedings|'
    r'science\.org/doi|static\.googleusercontent\.com/media/research\.google\.com)|'
    r'/(?:europepmc/webservices|doi/10\.|proceedings/|full_papers/|papers?/|preprints?/|'
    r'pubs/download/dp\d+|[^/]*[-_]paper\.(?:html|pdf))', re.I
)
_VIDEO = re.compile(r'(?:^|\.)(?:youtube\.com/(?:watch\?|shorts/|live/|playlist\?|embed/)|youtu\.be/|vimeo\.com/|bilibili\.com/video/|nicovideo\.jp/watch/)',re.I)
_NO_LINK = re.compile(r'^(?:forms\.gle/|docs\.google\.com/forms/|yurugengo\.com/support|(?:www\.)?youtube\.com/@)',re.I)
_MERCHANT = re.compile(r'^(?:[（(]?(?:Amazon(?:\.co\.jp)?|バリューブックス|Value ?Books|楽天(?:ブックス)?|購入(?:先|リンク)?|出版社(?:サイト)?|公式(?:サイト)?|VB|YouTube|URL|リンク|Kindle)[）)]?\s*[→⇨:：\-]*)+$',re.I)
_MARKUP = re.compile(r'^\[([^\]]+)\]\((https?://.+)\)$')
_TYPES = ('書籍','論文','Web','動画','その他')


def _key(text):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC', text).casefold())


def _url(raw):
    """Keep only public HTTP(S) source links, trimming markup and tracking."""
    if not raw:
        return ''
    raw = raw.rstrip('、。；，,.）】』」')
    for left, right in [('(', ')'), ('[', ']')]:
        while raw.endswith(right) and raw.count(left) < raw.count(right):
            raw = raw[:-1]
    try:
        parts = urlsplit(raw)
        host = parts.hostname or ''
        if (parts.scheme not in ('https', 'http') or '.' not in host or parts.username is not None
                or parts.password is not None or parts.port not in (80, 443, None)
                or re.search(r'[\s\\<>"\x00-\x1f]', raw) or '%' in host
                or host.endswith(('.local','.localhost','.internal'))):
            return ''
        try:
            if not ipaddress.ip_address(host).is_global:
                return ''
        except ValueError:
            pass
    except ValueError:
        return ''
    if _NO_LINK.search(host.removeprefix('www.') + parts.path):
        return ''
    if host.removeprefix('www.') in ('youtu.be','youtube.com','m.youtube.com'):
        match = re.search(r'(?:youtu\.be/|[?&]v=|/(?:live|shorts|embed)/)([\w-]{11})(?![\w-])', raw, re.ASCII)
        if match:
            return 'https://www.youtube.com/watch?v=' + match[1]
    query = '&'.join(p for p in parts.query.split('&')
                     if not re.match(r'(?:utm_\w+|si|srsltid|gclid|fbclid|tag|ref|ref_)=' ,p,re.I))
    return urlunsplit(parts._replace(query=query))


def _type(hint):
    if re.search(r'論文|卒論|paper',hint,re.I):
        return '論文'
    if re.search(r'動画|過去回|video',hint,re.I):
        return '動画'
    if re.search(r'書籍|本|参考書|図書|新刊|book',hint,re.I):
        return '書籍'
    if re.search(r'サイト|Web|記事',hint,re.I):
        return 'Web'
    return 'その他' if hint=='その他' else ''


def _split_title(label, kind):
    # Treat a leading website name as publisher, not as an inferred paper author.
    match = re.match(r'^([^「『]{0,100})「(.+)」(?:[^」]*)$',label)
    if match:
        publisher, title = match.groups()
        if kind in ('動画','その他') and publisher:
            return label,''
        return title.strip(),publisher.strip() if kind!='論文' else ''
    match = re.match(r'^([^『]{0,110})『(.+)』(.*)$',label)
    if match:
        author, title, suffix = match.groups()
        if not author and re.fullmatch(r'[（(][^）)]{1,60}(?:著|編)[）)]',suffix.strip()):
            author = suffix.strip()[1:-1]
        author = re.sub(r'(?:著者[：:]|著$|編$|共著$)', '', author).strip(' ・：:')
        edition=re.fullmatch(r'\s*[（(]\s*(第[0-9０-９]+版)\s*[）)]\s*',suffix)
        if edition:
            title += '（'+unicodedata.normalize('NFKC',edition[1])+'）'
        return title.strip(),author
    return label,''


def _record(label, url, hint, by_url, by_name):
    if url in by_url:
        return dict(by_url[url])
    label = label.strip(' *')
    entry = _KIND.match(label)
    if entry:
        hint, label = _type(entry[1]),label[entry.end():].strip()
    parts = urlsplit(url)
    addr = (parts.hostname or '') + parts.path + ('?'+parts.query if parts.query else '')
    if _VIDEO.search(addr):
        kind = '動画'
    elif _PAPER.search(addr) or re.search(r'\b(?:arXiv:|doi:\s*10\.)',label,re.I):
        kind = '論文'
    elif hint:
        kind = hint
    elif _BOOK.search(addr) or ('『' in label and '「' not in label) or 'ISBN' in label:
        kind = '書籍'
    else:
        kind = 'Web' if url else 'その他'
    title, author = _split_title(label, kind)
    if not title:
        title = 'YouTube ' + url.split('watch?v=')[-1] if 'youtube.com/watch?v=' in url else addr
    if not title or title in ('なし','無し','該当なし','特になし'):
        return None
    old = by_name.get((kind,_key(title)))
    if old and (not author or not old['author'] or _key(author)==_key(old['author'])):
        title, author = old['title'],old['author'] or author
    return dict(title=title,kind=kind,url=url,author=author)


def _header(line):
    if _BULLET.match(line) or _URL.match(line):
        return None
    heading = _HEADING.match(line)
    if heading:
        name = next(v for v in heading.groups() if v is not None)
        rest = line[heading.end():].lstrip(' ：:')
        if rest and _KIND.match(line):
            return None
        return name, rest
    name, *rest = re.split(r'[:：]',line,maxsplit=1)
    name = name.strip('【】▼■◆ ')
    if len(name)<60 and not re.search('[『「。]',name) and (_REFS.search(name) or _STOP.match(name)):
        return name, rest[0].strip() if rest else ''
    return None


def _items(notes):
    """Scan reference blocks. Pair following links with pending labels only."""
    active, hint, pending, volumes = False, '', '', ''
    for raw in notes.splitlines():
        line = re.sub(r'[\s\u2060\u200b\ufeff]+',' ',raw).strip()
        if not line or line.startswith(('→','⇨','※','注：','注:')):
            continue
        line = line.replace('**','')
        header = _header(line)
        if header:
            if pending:
                yield pending, '', hint
            pending, volumes = '', ''
            name, line = header
            active = bool(_REFS.search(name)) and not _STOP.match(name)
            hint = _type(name) if active else ''
        if not active or not line or _CLOCK.match(line):
            continue

        bullet = _BULLET.match(line)
        if bullet:
            line = _BULLET.sub('',line[bullet.end():],count=1)
        markdown = _MARKUP.match(line)
        if markdown:
            line = ' '.join(markdown.groups())
        link = _URL.search(line)
        label = (line[:link.start()] if link else line).rstrip(' ←→⇨（([<:：-*')
        merchant = _MERCHANT.fullmatch(label.replace(' ',''))
        if merchant:
            label = ''
        if link:
            url = _url(link[0])
            if not url:
                if not label:
                    pending = ''
                continue
            volume = re.fullmatch(r'[（(](上|中|下)[）)]',label)
            if volume and (pending or volumes):
                volumes = pending or volumes
                yield volumes + '（' + volume[1] + '）', url, hint
                pending = ''
                continue
            if pending and label:
                yield pending, '', hint
            if label or pending or not merchant or _VIDEO.search(urlsplit(url).netloc + urlsplit(url).path + '?'):
                yield label or pending, url, hint
            pending = ''
        elif label:
            # In the original show notes, additional prose often follows a citation.
            if not bullet and (label.startswith(('@', 'ライセンス:', '（', '('))
                               or re.search(r'[。！!？?]$|://|^https?:', label)):
                continue
            if pending:
                yield pending, '', hint
            pending = label
            volumes = ''
    if pending:
        yield pending, '', hint


def extract_refs(description: str, known: list[dict]) -> list[dict]:
    """Read labeled references and reuse existing metadata for exact source matches."""
    by_url, by_name, result, seen_urls = {},{},{},set()
    for source in known:
        if source.get('kind') not in _TYPES or not source.get('title'):
            continue
        ref = {k:source.get(k) or '' for k in ('title','kind','url','author')}
        ref['url'] = _url(ref['url'])
        if ref['url']:
            by_url[ref['url']] = ref
        by_name[ref['kind'],_key(ref['title'])] = ref
    notes = html.unescape(description).replace('\r','\n')
    for label,url,hint in _items(notes):
        if url and url in seen_urls:
            continue
        ref = _record(label,url,hint,by_url,by_name)
        if not ref:
            continue
        key = ref['kind'], _key(ref['title'])
        if key not in result or not result[key]['url'] and url:
            result[key] = ref
        if url:
            seen_urls.add(url)
    return list(result.values())
