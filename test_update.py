"""Offline release checks. Test entries are never written to the catalog."""
import copy
import json
from build import assemble, render
from sync import ID, merge, read, read_feed, listing_times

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
    real=assemble(base,known)
    assert len(real['videos'])==len(base['videos'])+len(known)
    html=render(real).decode()
    assert 'TEST-AI-123' not in html and 'TESTTEST01' not in html
    assert json.loads(html.split('id="data">',1)[1].split('</script>',1)[0])['videos'][-1]['id']==real['videos'][-1]['id']
    print("PASS release and update checks")
if __name__=='__main__':
    test()
