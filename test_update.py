"""Offline release checks. Test entries are never written to the catalog."""
import copy
import hashlib
import json
from build import assemble, render, catalog_bytes
from newrefs import extract_refs
from sync import ID, merge, read, read_feed, listing_times, from_listings, safe_description

def test():
    base = read('catalog.json')
    old = copy.deepcopy(base)
    known = read('updates.json')
    fixture = '''<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015" xmlns:media="http://search.yahoo.com/mrss/">
    <yt:channelId>{root}</yt:channelId><entry><yt:videoId>TEST-AI-123</yt:videoId>
    <yt:channelId>{channel}</yt:channelId><title>生成AIと大規模言語モデルの仕組み</title>
    <published>2026-12-13T16:00:00Z</published>
    <media:group><media:description>人工知能の学習と文章生成について考えます。
【目次】
0:00 大規模言語モデルと機械学習
2:45 文章生成の仕組み
【参考文献】
◯『テスト書籍』
https://www.amazon.co.jp/dp/TESTTEST01
◯An example study
https://doi.org/10.0000/example
【おたよりフォーム】
https://example.org/form
    </media:description></media:group></entry></feed>'''
    xml=fixture.format(root=ID[2:],channel=ID).encode()
    items=read_feed(xml)
    once=merge(base,{},items,lambda _:dict(duration=250))
    entry=once['TEST-AI-123']
    assert 'AI' in entry['tags'] and len(entry['summary'])>12
    assert entry['date']=='20261214' and entry['chapters'][-1][0]==165
    assert sorted(r['kind'] for r in entry['sources'])==['書籍','論文']
    assert 'description' not in entry
    assert merge(base,once,items,lambda _:1/0)==once
    assert not merge(base,{},items,lambda _:{'pending':True})
    assert merge(base,once,[],lambda _:1/0)==once
    items[0]['title']='生成AIと大規模言語モデルの仕組み（補足）'
    items[0]['description']+='\n</script><script>shouldNeverRun</script>'
    again=merge(base,once,items,lambda _:{})
    assert len(again)==1 and again['TEST-AI-123']['title'].endswith('（補足）')
    removed=dict(items[0],description="同じ題材の補足。\n【目次】なし\n【参考文献】\n該当なし\n【告知】\n次回のお知らせ")
    corrected=merge(base,once,[removed],lambda _:dict(duration=250))['TEST-AI-123']
    assert not corrected['sources'] and not corrected['chapters'] and not corrected['incomplete']
    bibliography="【参考文献】\n● 大規模言語モデル入門 https://gihyo.jp/book/2023/978-4-297-13633-8\n● キテレツおもしろ自然言語処理 https://www.shoeisha.co.jp/book/detail/9784798170268/\nプロモーション：Notion AI\nhttps://example.org/promotion"
    editions="【参考文献】\n● 『マスタリングTCP/IP 入門編』（第6版） https://shop.ohmsha.co.jp/shopdetail/000000006383/\n● 『マスタリングTCP/IP 入門編』（第7版） https://www.ohmsha.co.jp/book/9784274235641.html"
    assert {r['title'][-4:] for r in extract_refs(editions,[])}=={'第6版）','第7版）'}
    publisher_refs=extract_refs(bibliography,base['refs'])
    assert len(publisher_refs)==2 and all(r['kind']=='書籍' for r in publisher_refs)
    assert any(r['author'].startswith('NRIネットコム株式会社') and 'Web技術の基本' in r['title'] for r in base['refs'])
    different=copy.deepcopy(again)
    different['TEST-AI-123']['sources']=[dict(title='大規模言語モデル入門',kind='書籍',
        author='別の著者',url='https://example.org/other-book')]
    conflict=assemble(base,different)
    assert conflict['refs'][conflict['videos'][-1]['refs'][0]]['author']=='別の著者'
    assert len(conflict['refs'])==len(base['refs'])+1
    data=assemble(base,again)
    assert len(data['videos'])==len(base['videos'])+1 and base==old
    assert data['videos'][-1]['auto'] and len(data['videos'][-1]['refs'])==2
    data['videos'][-1]['title']='</script><script>injected</script>'
    assert b'<script>injected' not in render(data)
    for payload in (b'<feed/>',fixture.format(root=ID,channel='unrelated').encode()):
        try:read_feed(payload)
        except ValueError:pass
        else:raise AssertionError('unexpected feed accepted')
    badges=[{'thumbnailBadgeViewModel':{'text':'1:02:03'}}]
    overlays=[{'thumbnailBottomOverlayViewModel':{'badges':badges}}]
    card={'contentId':'TEST-AI-123','contentType':'LOCKUP_CONTENT_TYPE_VIDEO',
          'contentImage':{'thumbnailViewModel':{'overlays':overlays}}}
    doc={'contents':[{'lockupViewModel':card}], 'metadata':{'channelMetadataRenderer':{'externalId':ID}}}
    payload='var ytInitialData = '+json.dumps(doc)+';'
    assert listing_times(payload)=={'TEST-AI-123':3723}
    assert listing_times(payload.replace(ID,'wrong'))=={}
    bank=dict(items[0],title='銀行の送金手数料はなぜ高い？',description="""【概要】
銀行の手数料は高すぎる？
【目次】
0:00 銀行はなぜ手数料を取る？
2:15 銀行同士をつなぐ全銀システム
5:00 スマホ決済の仕組み
8:00 銀行とインターネットは似ている""")
    testbank=merge(base,{},[bank],lambda _:{})['TEST-AI-123']
    assert '金融・決済' in testbank['tags'] and '全銀システム' in testbank['summary']
    assert testbank['summary'].count('？')<=1
    link='https://www.youtube.com/redirect?q=https%3A%2F%2Fexample.org%2Farticle'
    cmd={'innertubeCommand':{'urlEndpoint':{'url':link}}}
    zero={'innertubeCommand':{'watchEndpoint':{'videoId':'TEST-AI-123'}}}
    assert safe_description({'content':'0:00 最初','commandRuns':[{'onTap':zero,'length':4}]})=='0:00 最初'
    assert safe_description({'content':'📖 読む…','commandRuns':[{'onTap':cmd,'startIndex':3,'length':3}]})=='📖 https://example.org/article'
    first=base['videos'][0]['id']
    listing=lambda tab:{first:320,'TEST-AI-123':600}
    restored=from_listings(base,{},listing,lambda _:bank)
    assert len(restored)==1 and restored['TEST-AI-123']['duration']==600
    assert from_listings(base,restored,listing,lambda _:1/0)==restored
    for suspect in ({},{'TEST-AI-123':123}):
        try:from_listings(base,{},lambda _:suspect,lambda _:1/0)
        except ValueError:pass
        else:raise AssertionError('Unconfirmed channel')
    real=assemble(base,known)
    assert len(real['videos'])==len(base['videos'])+len(known)
    html=render(real).decode()
    payload=catalog_bytes(real)
    version=hashlib.sha256(payload).hexdigest()
    assert f'name="catalog-version" content="{version}"' in html
    assert html.split('id="data">',1)[1].split('</script>',1)[0].encode()==payload
    assert json.loads(payload)==real and 'id="syncNow"' in html
    assert 'TEST-AI-123' not in html and 'TESTTEST01' not in html
    assert json.loads(html.split('id="data">',1)[1].split('</script>',1)[0])['videos'][-1]['id']==real['videos'][-1]['id']
    print("PASS release and update checks")
if __name__=='__main__':
    test()
