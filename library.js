'use strict';
(() => {
const $ = s => document.querySelector(s);
const $$ = s => [...document.querySelectorAll(s)];
const esc = s => String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const draw = {
 search:'<circle cx="10.5" cy="10.5" r="7"/><path d="m16 16 5 5"/>',
 info:'<circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-9v.4"/>',
 video:'<rect x="2" y="4" width="20" height="16" rx="3"/><path d="m10 9 5 3-5 3z" fill="currentColor"/>',
 play:'<path d="m7 4 12 8-12 8z" fill="currentColor"/>',
 library:'<path d="M4 4v16M8 4v16M12 6v14m3-15 4-1 3 15-4 1z"/>',
 bookmark:'<path d="M6 3h12a1 1 0 0 1 1 1v17l-7-4.5L5 21V4a1 1 0 0 1 1-1z"/>',
 shuffle:'<path d="M3 6h2c6 0 8 12 14 12h2M3 18h2c2 0 3.5-1.3 5-3.2m4-5.6C15.5 7.3 17 6 19 6h2m-3-3 3 3-3 3m0 6 3 3-3 3"/>',
 grid:'<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
 list:'<path d="M8 5h13M8 12h13M8 19h13M3 5h.4M3 12h.4M3 19h.4"/>',
 sliders:'<path d="M3 7h3m4 0h11M3 17h11m4 0h3"/><circle cx="8" cy="7" r="2.3"/><circle cx="16" cy="17" r="2.3"/>',
 sort:'<path d="M6 3v18m-3-3 3 3 3-3M11 5h10m-10 6h7m-7 6h4"/>',
 down:'<path d="m6 9 6 6 6-6"/>',up:'<path d="m6 15 6-6 6 6"/>',
 x:'<path d="M6 6l12 12M18 6 6 18"/>',out:'<path d="M14 4h6v6M20 4 10 14m9-1v6a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1h6"/>',
 book:'<path d="M12 6C9 4 6 4 2 5v14c4-1 7-1 10 1 3-2 6-2 10-1V5c-4-1-7-1-10 1v14"/>',
 paper:'<path d="M5 3h9l5 5v13H5zM14 3v6h5M9 13h6m-6 4h4"/>',
 check:'<path d="M4 12l5 5L20 6"/>',clock:'<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>',
 tag:'<path d="M3 3h9l10 10-9 9L3 12z"/><circle cx="8" cy="8" r="1"/>',
 right:'<path d="m9 6 6 6-6 6"/>',left:'<path d="m15 6-6 6 6 6"/>',
 globe:'<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c-6 4-6 14 0 18 6-4 6-14 0-18"/>',
 copy:'<rect x="8" y="8" width="12" height="13" rx="2"/><path d="M15 5V3H4v13h1"/>'
};
const icon = k => `<svg class="ico" aria-hidden="true" viewBox="0 0 24 24">${draw[k]}</svg>`;
$$('i[data-icon]').forEach(el=>el.outerHTML=icon(el.dataset.icon));
const publicRoot='https://shion8120.github.io/yurucom-library/';
const localFile=location.protocol==='file:';
const covers=JSON.parse($('#covers')?.textContent||'{}');
$('#covers')?.remove();
let version=$('meta[name="catalog-version"]').content;
let db,videos,refs,series,all,byID,tags,counts,options;
const types=['書籍','論文','Web','動画','その他'];
const symbols=['book','paper','globe','video','library'];
const pages={videos:'動画一覧',refs:'参考資料',saved:'保存済み'};
const sorts={new:'新しい順',old:'古い順',short:'短い順',long:'長い順',many:'資料が多い順',name:'タイトル順',freq:'紹介回が多い順'};
const aliases={AI:'人工知能 artificial intelligence',暗号:'暗号化 cryptography',大規模言語モデル:'LLM 自然言語処理',機械学習:'machine learning 深層学習',生成AI:'生成系AI',ネットワーク:'network',OS:'オペレーティングシステム',Web:'ウェブ',言語設計:'プログラミング言語',暗号資産:'仮想通貨 暗号通貨',データベース:'DB',アルゴリズム:'algorithm',情報理論:'シャノン',量子コンピュータ:'量子計算','金融・決済':'フィンテック Fintech'};
const normalize = text => String(text).normalize('NFKC').toLowerCase().replace(/[\u30a1-\u30f6]/g,ch=>String.fromCharCode(ch.charCodeAt(0)-96)).replace(/[\s・\-ー–—_、。，]/g,'');
const groups={
 'AI・計算の理論':'AI 生成AI 機械学習 大規模言語モデル AI倫理 アルゴリズム 数学 乱数 数理モデル 情報理論 計算理論 量子コンピュータ 物理',
 '開発・データ':'プログラミング ソフトウェア開発 API オープンソース ノーコード 言語設計 Lisp マークアップ言語 OS UNIX バグ データベース データ構造 文字コード データ可視化 情報整理 分散システム',
 '通信・セキュリティ':'暗号 セキュリティ 認証 プライバシー 暗号資産 ビットコイン インターネット ネットワーク 通信 Web 検索エンジン Google Wikipedia インフラ',
 '機械・メディア':'ハードウェア 半導体 電子回路 メモリ GPU ロボット QRコード ゲーム 音・映像 デザイン VR',
 '人・歴史・社会':'歴史 人物 チューリング ノイマン 社会 ビジネス 金融・決済 仕事術 研究 教育・学習 言語学 哲学 心理学 読書 本・映画',
 '番組・企画':'初期回 入門 ゲスト おたより クイズ 雑談 リスナー ライブ 日常 用語・名前'
};

function refreshGroups(){
 delete groups['ほかの分野'];
 if(tags.some(t=>!Object.values(groups).some(g=>g.split(' ').includes(t)))) groups['ほかの分野']=tags.filter(t=>!Object.values(groups).some(g=>g.split(' ').includes(t))).join(' ');
}
const groupIndex=t=>Object.values(groups).findIndex(g=>g.split(' ').includes(t));
function time(n){return [Math.floor(n/3600)||null,Math.floor(n/60)%60,n%60].filter(x=>x!==null).map((x,i)=>i?String(x).padStart(2,'0'):x).join(':')}
const date=v=>v.date.replace(/(\d{4})(\d\d)(\d\d)/,'$1.$2.$3');
const channel=v=>v.num.startsWith('初期')?'ゆる言語学ラジオ':'ゆるコンピュータ科学ラジオ';
const yt=v=>'https://www.youtube.com/watch?v='+v.id;
const ext=(url,label,css='')=>!/^https?:\/\//i.test(url)?label:`<a class="${css}" href="${esc(url)}" target="_blank" rel="noopener noreferrer">${label} ${icon('out')}</a>`;
const bind=(s,fn)=>$(s).addEventListener('click',fn);
const modal=$('#modal'), body=$('#dialogBody');
let storageOK=true;
function read(k,def){try{return JSON.parse(localStorage.getItem('yurulib.v1.'+k))??def}catch{return def}}
function save(k,v){try{localStorage.setItem('yurulib.v1.'+k,JSON.stringify(v))}catch{storageOK=false}}
const loadSet=k=>new Set([read(k,[])].flat().filter(id=>typeof id==='string'&&/^[\w-]{11}$/.test(id)));
let saved=loadSet('saved'), watched=loadSet('watched'),view=read('view','grid')==='list'?'list':'grid';
const filters={year:'公開年',from:'チャンネル・形式',duration:'再生時間',kind:'参考資料',series:'シリーズ',seen:'視聴状況'};
function indexCatalog(data){
 const {videos,refs,series}=data;
 const all=[...videos].reverse(),byID=new Map(videos.map(v=>[v.id,v]));
 const counts=new Map();
 refs.forEach((r,i)=>{r.idx=i;r.episodes=[];r.search=normalize([r.title,r.author,r.kind].join('|'))});
 for(const v of all){
  v.series=series.filter(s=>s.videos.includes(v.id));
  v.books=v.refs.map(i=>v.links[i]?{...refs[i],url:v.links[i]}:refs[i]);v.books.forEach(b=>b.episodes.push(v));
  v.tags.forEach(t=>counts.set(t,(counts.get(t)||0)+1));
  v.search=normalize([v.title,v.id,v.summary,v.num,v.date,v.num.startsWith('初期')?'ゆる言語学ラジオ':'ゆるコンピュータ科学ラジオ',
   ...v.tags.flatMap(t=>[t,aliases[t]||'']),...v.chapters.map(c=>c[1]),...v.series.map(s=>s.title)].join('|'));
  v.full=v.search+'|'+v.books.map(b=>b.search).join('|');
 }
 const tags=[...counts.keys()].sort((a,b)=>counts.get(b)-counts.get(a)||a.localeCompare(b,'ja'));
 const options={year:[...new Set(all.map(v=>v.date.slice(0,4)))],from:['本編','ゆる言語学ラジオ 初期4回','ライブ'],duration:['30分未満','30〜45分未満','45〜60分未満','60分以上'],kind:[...types,'資料あり','資料未掲載'],series:series.map(s=>s.title).sort((a,b)=>a.localeCompare(b,'ja')),seen:['未視聴','視聴済み']};
 return {db:data,videos,refs,series,all,byID,tags,counts,options};
}
function installIndex(index){
 ({db,videos,refs,series,all,byID,tags,counts,options}=index);
 refreshGroups();
 $('#total').textContent=videos.length;
 $('#recent').textContent='最新の収録回　'+date(all[0])+' 公開';
}
installIndex(indexCatalog(JSON.parse($('#data').textContent)));
$('#data').remove();
const defaults=()=>({page:'videos',q:'',tags:[],match:'all',sort:'new',type:'',ref:'',...Object.fromEntries(Object.keys(filters).map(k=>[k,'']))});
const inList=(a,s)=>a.includes(s)?s:'';
const sortsFor=p=>p==='refs'?['new','old','freq','name']:['new','old','short','long','many'];
function params(){
 const q=new URLSearchParams(location.hash.slice(1)),p=defaults();
 p.page=inList(Object.keys(pages),q.get('page'))||p.page;
 p.tags=[...new Set(q.getAll('tag').filter(t=>counts.has(t)))];
 p.match=q.get('match')==='any'?'any':'all';
 p.q=(q.get('q')||'').slice(0,150);
 p.sort=inList(sortsFor(p.page),q.get('sort'))||'new';
 p.type=inList(types,q.get('type'));
 if(p.page!=='refs'&&q.has('ref')&&refs[Number(q.get('ref'))])p.ref=String(Number(q.get('ref')));
 for(const k in filters)p[k]=inList(options[k],q.get(k));
 return p;
}
let state=params(), results=[],limit=24, detail=null, backStack=[], opener=null, toastTimer;
function updateURL(id='',push=false){
 const obj=new URLSearchParams(),d=defaults();
 for(const k in d)if(k==='tags')state.tags.forEach(t=>obj.append('tag',t));else if(d[k]!==state[k]&&state[k])obj.set(k,state[k]);
 if(id)obj.set('video',id);
 const hash='#'+obj.toString();
 if(hash===location.hash)return;
 if(push)history.replaceState({...history.state,limit,top:window.scrollY},'',location.href);
 history[push?'pushState':'replaceState']({modal:!!id,returnToList:!!id&&(push||!!history.state?.returnToList),limit},'',hash);
}
function commit(change={},jump=false){
 Object.assign(state,change);
 if(state.tags.length<2)state.match='all';
 if(modal.open)closeModal(false);
 limit=24;updateURL();render();
 if(jump)$('#results').scrollIntoView({block:'start'});
}
function keyword(s){return s.normalize('NFKC').trim().split(/[\s　]+/).map(normalize).filter(Boolean)}
function includesTerm(haystack,word){
 if(['ai','os','db','vr'].includes(word))return new RegExp('(^|[^a-z])'+word+'(?![a-z])').test(haystack);
 return haystack.includes(word);
}
function matches(v,s,words){
 if(s.page==='saved'&&!saved.has(v.id))return false;
 if(s.seen&&watched.has(v.id)!==(s.seen==='視聴済み'))return false;
 if(s.from&&s.from!==(v.num.startsWith('初期')?options.from[1]:v.num==='ライブ'?'ライブ':'本編'))return false;
 if(s.year&&!v.date.startsWith(s.year))return false;
 if(s.duration&&!v.duration)return false;
 if(s.duration&&s.duration!==options.duration[[1800,2700,3600,Infinity].findIndex(t=>v.duration<t)])return false;
 if(s.series&&!v.series.some(x=>x.title===s.series))return false;
 if(s.kind&&!((s.kind==='資料あり'&&v.refs.length)||(s.kind==='資料未掲載'&&!v.refs.length)||v.books.some(r=>r.kind===s.kind)))return false;
 if(s.ref!==''&&!v.refs.includes(+s.ref))return false;
 if(s.tags.length&&!s.tags[s.match==='any'?'some':'every'](t=>v.tags.includes(t)))return false;
 return words.every(w=>w.startsWith('#')&&!/^#\d/.test(w)?v.tags.some(t=>normalize(t)===w.slice(1)):includesTerm(v.full,w));
}
function find(s){
 const words=keyword(s.q);
 let list=all.filter(v=>matches(v,s,words));
 if(s.page==='refs'){
  const subset=new Set(list);
  return refs.filter(r=>(!s.type||s.type===r.kind)&&(!types.includes(s.kind)||s.kind===r.kind)).map(r=>({...r,episodes:r.episodes.filter(v=>subset.has(v)&&words.every(w=>w.startsWith('#')||includesTerm(r.search,w)||includesTerm(v.search,w)))})).filter(r=>r.episodes.length).sort((a,b)=>s.sort==='freq'?b.episodes.length-a.episodes.length:s.sort==='name'?a.title.localeCompare(b.title,'ja'):s.sort==='old'?a.episodes.at(-1).date-b.episodes.at(-1).date:b.episodes[0].date-a.episodes[0].date);
 }
 return list.sort((a,b)=>({old:a.date-b.date,short:(a.duration||Infinity)-(b.duration||Infinity),long:b.duration-a.duration,many:b.refs.length-a.refs.length})[s.sort]||0);
}
function notify(msg){
 const n=$('#notice');n.hidden=false;n.textContent=msg;clearTimeout(toastTimer);toastTimer=setTimeout(()=>n.hidden=true,2200);
}
const tagBtn=(t,quick=false)=>`<button class="${quick?'':'tag c'+groupIndex(t)}" data-tag="${esc(t)}" aria-pressed="${state.tags.includes(t)}"><b>#</b>${esc(t)}</button>`;
const bookmark=(v,full=false)=>`<button class="save ${full?'action':'iconbtn'}" title="${saved.has(v.id)?'保存を解除':'保存する'}" aria-label="${saved.has(v.id)?'保存を解除':'保存する'}　${esc(v.title)}" data-save="${v.id}" aria-pressed="${saved.has(v.id)}">${icon('bookmark')}${full?(saved.has(v.id)?'保存済み':'保存する'):''}</button>`;
function cover(v){
 return `<div class="cover"><img loading="lazy" decoding="async" alt="" width="320" height="180" referrerpolicy="no-referrer" src="${covers[v.id]?'data:image/jpeg;base64,'+covers[v.id]:'https://i.ytimg.com/vi/'+v.id+'/mqdefault.jpg'}">${v.duration?`<span class="time">${time(v.duration)}</span>`:''}${watched.has(v.id)?`<span class="seen">${icon('check')}視聴済み</span>`:''}</div>`
}
function listSources(v){
 if(view!=='list')return '';
 const selected=v.books.filter(r=>r.kind==='書籍'||r.kind==='論文');
 if(!selected.length)return '';
 return '<div class="listbib">'+selected.map(r=>'<span class="listlink">'+icon(r.kind==='書籍'?'book':'paper')+(r.url?ext(r.url,esc(r.title)):esc(r.title))+'</span>').join('')+'</div>';
}
function videoCard(v){
 const n=v.refs.length;
 return `<article class="item" data-id="${v.id}">
 <a class="thumb" tabindex="-1" aria-hidden="true" href="#video=${v.id}" data-detail="${v.id}">${cover(v)}</a>
 <div class="desc"><div class="meta"><time>${date(v)}</time>
 <button class="sources" data-detail="${v.id}" data-section="sources">${icon('book')}${n?'資料 '+n+'件':'資料未掲載'}</button>${bookmark(v)}</div>
 <h3 class="video-title"><a href="#video=${v.id}" data-detail="${v.id}">${esc(v.title)}</a></h3>
 <p class="summary">${esc(v.summary)}</p><div class="tagrow">${v.tags.map(t=>tagBtn(t)).join('')}</div>${listSources(v)}</div></article>`
}
function refTitle(r){
 return `<div class="rtitle"><span class="kind k${types.indexOf(r.kind)}">${icon(symbols[types.indexOf(r.kind)])}${r.kind}</span>${r.author?`<span>${esc(r.author)}</span>`:''}</div>
 <div class="rname">${r.url?ext(r.url,esc(r.title)):esc(r.title)}</div>`
}
function refCard(r){
 return `<article class="resource">${refTitle(r)}
 <div class="origins">${r.episodes.slice(0,2).map(v=>`<button data-detail="${v.id}">${icon('video')}<span>${esc(v.title)}</span></button>`).join('')}</div>
 <button class="jump" data-ref="${r.idx}">紹介した全${refs[r.idx].episodes.length}本を見る ${icon('right')}</button></article>`
}
function showCards(add=false){
 const cards=$('#cards');
 cards.className=(state.page==='refs'?'references ':'')+view;
 if(!results.length){
  const none=state.page==='saved'&&!saved.size;
  cards.innerHTML=`<div class="empty">${icon(none?'bookmark':'search')}<h3>${none?'保存した動画はまだありません':'条件に合う結果がありません'}</h3><p>${none?'気になる回のしおりマークを押すと、このブラウザに保存できます。':'キーワードを短くするか、タグや絞り込みを減らしてみてください。'}</p><button class="primary" data-action="${none?'home':'reset'}">${none?'動画一覧へ':'検索条件をクリア'}</button></div>`;
 }else{
  if(!add)cards.replaceChildren();
  const start=cards.children.length;
  cards.insertAdjacentHTML('beforeend',results.slice(start,limit).map(state.page==='refs'?refCard:videoCard).join(''));
 }
 const count=Math.min(results.length,limit);
 $('#more').innerHTML=results.length>count?`<p>${results.length}件中 ${count}件を表示</p><button class="action" data-action="more">さらに表示 ${icon('down')}</button><button class="action" data-action="all">すべて表示</button>`:'';
}
function render(){
 const p=state.page;
 results=find(state);
 if($('#q').value!==state.q)$('#q').value=state.q;
 $('#clearQ').hidden=!state.q;
 $('#savedCount').textContent=[...saved].filter(id=>byID.has(id)).length||'';
 $$('nav button').forEach(b=>b.dataset.page===p?b.setAttribute('aria-current','page'):b.removeAttribute('aria-current'));
 $('#quick').innerHTML=['AI','暗号','アルゴリズム','プログラミング'].map(t=>tagBtn(t,true)).join('')+`<button class="alltags" data-action="tags">${icon('grid')}すべてのタグ</button>`;
 const label=results.length+(p==='refs'?'件':'本');
 $('#heading').innerHTML=pages[p]+`<span>${label}</span>`;$('#countStatus').textContent=pages[p]+label;
 $('#sort').innerHTML=sortsFor(p).map(k=>`<option value="${k}" ${k===state.sort?'selected':''}>${sorts[k]}</option>`).join('');
 $$('[data-view]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.view===view));
 const active=Object.keys(filters).filter(k=>state[k]);
 $('#nFilters').textContent=active.length||'';$('.filter').classList.toggle('on',!!active.length);
 let chunks=state.tags.map(t=>`<button class="chip" data-tag="${esc(t)}"># ${esc(t)} ${icon('x')}</button>`);
 if(state.tags.length>1)chunks.unshift(`<button class="mode" data-action="mode">${state.match==='all'?'すべて含む':'いずれかを含む'} ${icon('shuffle')}</button>`);
 if(state.tags.length)chunks.push(`<button class="action small" data-action="tags">タグを変更</button>`);
 if(state.ref!=='')chunks.push(`<button class="chip" data-drop="ref">${esc(refs[+state.ref].title)} ${icon('x')}</button>`);
 active.forEach(k=>chunks.push(`<button class="chip" data-drop="${k}">${esc(state[k])} ${icon('x')}</button>`));
 if(state.series)chunks.push(ext('https://www.youtube.com/playlist?list='+series.find(s=>s.title===state.series).id,'公式再生リスト','clear'));
 if(state.q||chunks.length)chunks.push(`<button class="clear" data-action="reset">条件をクリア</button>`);
 $('#active').innerHTML=chunks.join('');
 $('#refTypes').innerHTML=p==='refs'?['',...types].map(t=>`<button class="refType" aria-pressed="${state.type===t}" data-type="${t}">${t||'すべて'}</button>`).join(''):'';
 $('[data-action="random"]').disabled=!results.length;
 showCards();
}
function openPanel(title,html,kind='',back=false){
 if(!modal.open)opener=document.activeElement;
 modal.className=kind;
 body.innerHTML=`<div class="panel-head">${back?`<button data-action="back" class="plain" aria-label="前の詳細">${icon('left')}</button>`:''}<h2 id="modalTitle">${esc(title)}</h2><button class="plain" data-action="close" aria-label="閉じる" autofocus>${icon('x')}</button></div>${html}`;
 if(!modal.open)modal.showModal();
 modal.scrollTop=0;
 body.querySelector('[autofocus]').focus({preventScroll:true});
}
function closeModal(sync=true){
 if(!modal.open)return;
 modal.close();detail=null;backStack=[];if(sync){if(history.state?.returnToList)history.back();else updateURL()}
 if(opener?.isConnected)opener.focus({preventScroll:true});
}
modal.addEventListener('cancel',e=>{e.preventDefault();closeModal()});
modal.addEventListener('click',e=>{
 if(e.target!==modal)return;
 const b=modal.getBoundingClientRect();
 if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)closeModal();
});
function showTags(){
 let selected=[...state.tags],match=state.match;
 openPanel('タグから探す',`<div class="panel-pad">
 <label class="subsearch">${icon('search')}<input id="tagQ" type="search" placeholder="全${tags.length}タグから検索" aria-label="タグ名を検索"></label>
 <div class="match"><label><input type="radio" name="logic" value="all" ${match==='all'?'checked':''}>すべて含む</label><label><input type="radio" name="logic" value="any" ${match==='any'?'checked':''}>いずれかを含む</label></div>
 <div id="choices"></div></div><div class="panel-bottom"><button class="clear" id="untag">タグを解除</button><button class="primary" id="applyTags"></button></div>`,'tag-panel');
 function updateCount(){
  const n=find({...state,tags:selected,match}).length;
  $('#applyTags').textContent=n+(state.page==='refs'?'件':'本')+'を表示';
 }
 function choices(){
  const q=normalize($('#tagQ').value);
  $('#choices').innerHTML=Object.entries(groups).map(([label,items])=>{
   const filtered=items.split(' ').filter(t=>counts.has(t)&&normalize(t+' '+(aliases[t]||'')).includes(q));
   if(!filtered.length)return '';
   return `<section><h3>${label}</h3><div class="pick">${filtered.map(t=>`<button aria-pressed="${selected.includes(t)}" data-pick="${t}"># ${t}<span>${counts.get(t)}</span></button>`).join('')}</div></section>`;
  }).join('')||'<p class="hint">一致するタグはありません。</p>';
  updateCount();
 }
 choices();
 $('#tagQ').oninput=choices;
 bind('#choices',e=>{
  const b=e.target.closest('button[data-pick]');if(!b)return;
  const t=b.dataset.pick;
  selected=toggle(selected,t);b.setAttribute('aria-pressed',selected.includes(t));updateCount();
 });
 $$('.match input').forEach(el=>el.onchange=()=>{match=el.value;updateCount()});
 bind('#untag',()=>{selected=[];$('#tagQ').value='';choices()});
 bind('#applyTags',()=>commit({tags:selected,match},true));
}
function filterPanel(){
 const fields=Object.keys(filters).filter(k=>k!=='kind'||state.page!=='refs');
 let tmp={...state};
 openPanel('絞り込み',`<div class="panel-pad"><div class="fields">${fields.map(k=>`<label>${filters[k]}<select data-field="${k}"><option value="">すべて</option>${options[k].map(v=>`<option ${state[k]===v?'selected':''} value="${esc(v)}">${esc(v)}${k==='year'?'年':''}</option>`).join('')}</select></label>`).join('')}</div>
 <p class="hint">シリーズは両チャンネルの公式再生リストに基づきます。視聴状況は動画詳細で記録できます。</p></div>
 <div class="panel-bottom"><button class="clear" id="unfilter">絞り込みを解除</button><button class="primary" id="applyFilter"></button></div>`,'filter-panel');
 const update=()=>$('#applyFilter').textContent=find(tmp).length+(state.page==='refs'?'件':'本')+'を表示';
 const form=$$('[data-field]');
 form.forEach(el=>el.onchange=()=>{tmp[el.dataset.field]=el.value;update()});
 bind('#unfilter',()=>{form.forEach(el=>{el.value=tmp[el.dataset.field]=''});update()});
 bind('#applyFilter',()=>commit(tmp,true));update();
}
function detailView(v,where='',isBack=false){
 const entering=!detail&&!new URLSearchParams(location.hash.slice(1)).get('video');
 if(detail&&detail!==v&&!isBack)backStack.push({video:detail,top:modal.scrollTop});
 detail=v;
 const n=v.refs.length;
 const sameTopic=a=>a.tags.filter(t=>v.tags.includes(t)).length+3*a.series.filter(t=>v.series.includes(t)).length+2*a.refs.filter(t=>v.refs.includes(t)).length;
 const related=all.filter(t=>t!==v&&sameTopic(t)).sort((a,b)=>sameTopic(b)-sameTopic(a)||Math.abs(a.date-v.date)-Math.abs(b.date-v.date)).slice(0,4);
 const rlist=[...v.books].sort((a,b)=>types.indexOf(a.kind)-types.indexOf(b.kind));
 const special=v.num.startsWith('初期')?'ゆる言語学ラジオ #'+(62+Number(v.num.slice(-1))):v.num==='ライブ'?'ライブ配信':'本編 '+v.num;
 const seen=watched.has(v.id);
 openPanel('動画詳細',`<div class="panel-pad"><div class="topdetail"><a href="${yt(v)}" target="_blank" rel="noopener noreferrer" aria-label="YouTubeで視聴">${cover(v)}</a>
 <div><div class="facts">${esc(special)}　${date(v)}</div><h3>${esc(v.title)}</h3>
 <div class="tagrow">${v.tags.map(t=>tagBtn(t)).join('')}</div></div></div>
 <p class="synopsis">${esc(v.summary)}</p>${v.auto?`<p class="hint autogen">公式の概要欄から要約・タグ・資料を自動作成しました。${v.incomplete?'一部の情報を取得できていません。':''}${ext(yt(v),'元の動画を確認')}</p>`:''}
 <div class="actions"><a class="play" target="_blank" rel="noopener noreferrer" href="${yt(v)}">${icon('video')}YouTubeで見る ${icon('out')}</a>
 ${bookmark(v,true)}<button class="action watched" aria-pressed="${seen}" data-seen="${v.id}">${icon('check')}${seen?'視聴済み':'視聴済みにする'}</button>
 <button class="action" data-action="copy" title="この回の詳細ページを共有">${icon('copy')}共有</button></div>
 <div class="inline-status" role="status"></div>
 <div class="detail-jumps"><button data-action="toSources">参考資料（${n}）${icon('down')}</button>${v.chapters.length?`<button data-action="toChapters">目次（${v.chapters.length}）${icon('down')}</button>`:''}<button data-action="toRelated">関連動画 ${icon('down')}</button></div>
 ${v.series.length?`<div class="seriesline">シリーズ ${v.series.map(s=>`<button data-series="${esc(s.title)}">${esc(s.title)}（${s.videos.length}本）${icon('right')}</button>`).join('')}</div>`:''}
 <section class="detailBlock" id="sources"><h3>${icon('book')}参考資料 <small>${n}件</small></h3>
 ${n?`<ul class="bib">${rlist.map(r=>`<li><div>${refTitle(r)}${v.notes?.[r.idx]?`<p class="hint">${esc(v.notes[r.idx])}</p>`:''}</div>${r.episodes.length>1?`<button class="jump" data-ref="${r.idx}">全${r.episodes.length}本 ${icon('right')}</button>`:''}</li>`).join('')}</ul>`:'<p class="hint">この回の概要欄からは個別の参考資料を確認できませんでした。</p>'}</section>
 <section class="detailBlock" id="chapters"><h3>${icon('clock')}目次 <small>${v.chapters.length?'時刻からYouTubeで再生':''}</small></h3>
 ${v.chapters.length?v.chapters.map(([n,t])=>`<a class="chapter" target="_blank" rel="noopener noreferrer" href="${yt(v)}&amp;t=${n}s"><b>${time(n)}</b><span>${esc(t)}</span>${icon('out')}</a>`).join(''):'<p class="hint">公開されている目次はありません。</p>'}</section>
 <section class="detailBlock" id="related"><h3>関連する動画</h3>${related.map(t=>`<button class="related" data-detail="${t.id}"><span>${esc(t.title)}</span>${icon('right')}</button>`).join('')}</section>
 <p class="hint credit">出典　${ext(yt(v),esc(channel(v))+' の動画概要欄')}</p>
 </div>`,'detail-panel',!!backStack.length);
 updateURL(v.id,entering);
 if(where==='sources')$('#sources').scrollIntoView({block:'start'});
 else if(typeof where==='number')modal.scrollTop=where;
}
function about(){
 const early=videos.filter(v=>v.num.startsWith('初期')).length,live=videos.filter(v=>v.num==='ライブ').length;
 const n=videos.filter(v=>v.refs.length).length, chapters=videos.reduce((n,v)=>n+v.chapters.length,0);
 openPanel('ゆるコン図書館について',`<div class="panel-pad prose">
 <p>「ゆるコンピュータ科学ラジオ」の公開動画を、分野や参考資料から探せる非公式の索引です。番組や出演者とは関係ありません。</p>
 <h3>収録範囲</h3><p>初回の全件照合は${esc(db.asof)}です。毎時17分・47分に公式フィードの確認を予約し、新しい動画を追加します。${ext('https://www.youtube.com/@yurucom','公式チャンネル')}の通常動画${videos.length-early-live}本、ライブ${live}本、${ext('https://www.youtube.com/playlist?list=PL911pe0HjN9iZEulk_blX31GEnnTzcXOW','ゆる言語学ラジオの初期4回')}（#63〜66）の計${videos.length}本です。${ext('https://www.youtube.com/playlist?list=PL0GEQcnC7e3auBOwpAdGRufSsy-uomSJP','公式の全まとめ')}で初回確認時に非公開だった3枠と、テーマ別リストにのみあった非公開2枠は除いています。一覧の本編番号は通常動画の公開順です。公開日は日本時間です。</p>
 <h3>要約・タグ・目次</h3><p>各回のタイトル、公式の概要欄、目次から独自に要約・分類しています。タグは全${tags.length}種で、複数のタグを選べます。時刻付き目次は全${chapters.toLocaleString()}項目です。字幕や全編の聞き取りに基づく索引ではありません。</p>
 <h3>本・論文とその他の資料</h3><p>${n}本から書籍${refs.filter(r=>r.kind==='書籍').length}点、論文${refs.filter(r=>r.kind==='論文').length}点を含む${refs.length}点を整理しました。資料名と種別で同じものをまとめています。書籍には漫画・雑誌、論文には学位論文などを含みます。原論文や書名を補った項目は詳細に注記しました。</p>
 <p>番組共通の告知などは除きました。口頭でのみ紹介された資料や非公開情報は網羅していません。紹介先には番組が掲載した購入リンクや短縮URLも含まれます。リンク先の内容は変更されることがあります。</p>
 <h3>自動更新について</h3><p>新着はタイトル・概要欄・目次の語句を使って要約とタグを作り、参考文献などの記載から書籍・論文や関連資料を抽出します。公開直後や記載形式によっては、掲載の遅れや抜け、誤分類が生じる場合があります。フィードに掲載中の新着は説明の変更も確認します。<br>画面を開いたとき、復帰したとき、表示中は5分ごとに公開版と照合します。一覧の更新アイコンで今すぐ確認できます。接続が切れても現在の一覧はそのまま使えます。サムネイルはYouTubeから読み込みます。</p><h3>使い方</h3><p>スペース区切りで複数語を検索できます。「#AI」のように入力すると、タグが完全に一致する回を探せます。「/」で検索欄に移動し、Esc で詳細を閉じます。「おまかせ」は現在の結果から1本選びます。保存・視聴状況はお使いのブラウザだけに記録します。</p></div>`,'about-panel');
}
function exportCSV(){
 const quote=s=>'"'+String(s).replace(/^[=+@\-\t\r]/,"'$&").replaceAll('"','""')+'"';
 const rows=state.page==='refs'?[['種別','資料名','著者・発行元','URL','紹介回','動画URL','補足'],...results.flatMap(r=>r.episodes.map(v=>[r.kind,r.title,r.author,v.links[r.idx]||r.url,v.title,yt(v),v.notes[r.idx]||'']))]:[['公開日','チャンネル','動画名','URL','再生時間','要約','タグ','書籍','論文','他の資料','保存','視聴済み'],...results.map(v=>[date(v),channel(v),v.title,yt(v),v.duration?time(v.duration):'',v.summary,v.tags.join(' / '),...['書籍','論文',''].map(t=>v.books.filter(r=>t?r.kind===t:!['書籍','論文'].includes(r.kind)).map(r=>r.title).join(' / ')),saved.has(v.id)?'○':'',watched.has(v.id)?'○':''])];
 const blob=new Blob(['\ufeff'+rows.map(r=>r.map(quote).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'});
 const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='ゆるコン図書館_'+pages[state.page]+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000);
}
function toggle(a,t){return a.includes(t)?a.filter(v=>v!==t):[...a,t]}
function panelStatus(s){const el=$('.inline-status');if(el)el.textContent=s;else notify(s)}
function saveMark(id,isSaved){
 const bucket=isSaved?saved:watched,k=isSaved?'saved':'watched';
 const turningOn=!bucket.has(id);
 if(turningOn)bucket.add(id);else bucket.delete(id);
 save(k,[...bucket]);
 const top=window.scrollY;
 render();
 if(detail)detailView(detail,modal.scrollTop,true);
 else window.scrollTo(0,top);
 panelStatus(storageOK?(isSaved?(turningOn?'動画を保存しました':'保存を解除しました'):(turningOn?'視聴済みにしました':'未視聴に戻しました')):'ブラウザへの保存が無効です。この画面でのみ記録します。');
}
function tabChange(p){
 const s={...defaults(),page:p};
 if(p!==state.page && ![p,state.page].includes('saved'))Object.assign(s,{q:state.q,tags:state.tags,match:state.match,year:state.year,series:state.series,from:state.from});
 commit(s);window.scrollTo(0,0);
}
const actions={
 skipResults:()=>{const results=$("#results");results.focus({preventScroll:true});results.scrollIntoView({block:"start"})},
 toSources:()=>$('#sources').scrollIntoView({block:'start'}),toChapters:()=>$('#chapters').scrollIntoView({block:'start'}),toRelated:()=>$('#related').scrollIntoView({block:'start'}),
 home:()=>{commit(defaults());window.scrollTo(0,0)}, tags:showTags,filters:filterPanel,about,
 close:()=>closeModal(),back:()=>{const r=backStack.pop();if(r)detailView(r.video,r.top,true)},
 reset:()=>commit({...defaults(),page:state.page}),clearQ:()=>{commit({q:''});$('#q').focus()},
 mode:()=>commit({match:state.match==='all'?'any':'all'}),
 top:()=>window.scrollTo(0,0),csv:exportCSV,more:()=>{limit+=24;showCards(true)},all:()=>{limit=Infinity;showCards(true)},
 random:()=>{const pool=state.page==='refs'?[...new Set(results.flatMap(r=>r.episodes))]:results;if(pool.length)detailView(pool[Math.floor(Math.random()*pool.length)])},
 copy:async()=>{const url=publicRoot+'#video='+detail.id;
 try{if(navigator.share){await navigator.share({title:detail.title,url});return}
 await navigator.clipboard.writeText(url);panelStatus('詳細ページのURLをコピーしました')}catch(e){if(e.name!=='AbortError')panelStatus('詳細ページ　'+url)}}
};
document.addEventListener('click',e=>{
 const b=e.target.closest('button,a');if(!b||e.button!==0||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;
 const d=b.dataset;
 if(!Object.keys(d).length)return;
 e.preventDefault();
 if(d.action)actions[d.action]?.();
 else if(d.page)tabChange(d.page);
 else if(d.detail)detailView(byID.get(d.detail),d.section);
 else if(d.save)saveMark(d.save,true);
 else if(d.seen)saveMark(d.seen,false);
 else if(d.view){view=d.view;save('view',view);render()}
 else if(d.tag)commit(detail?{...defaults(),tags:[d.tag]}:{tags:toggle(state.tags,d.tag)},!!b.closest('#cards')||!!detail);
 else if(d.series)commit({...defaults(),series:d.series,sort:'old'},true);
 else if('ref' in d)commit({...defaults(),ref:d.ref},true);
 else if('type' in d)commit({type:d.type});
 else if(d.drop)commit({[d.drop]:''});
});
$('#q').oninput=e=>{if(!e.isComposing)commit({q:e.target.value})};
$('#q').oncompositionend=e=>commit({q:e.target.value});
$('#search').onsubmit=e=>{e.preventDefault();commit({q:$('#q').value},true)};
$('#sort').onchange=e=>commit({sort:e.target.value});
window.addEventListener('keydown',e=>{
 if(e.key==='/'&&!modal.open&&!e.altKey&&!e.ctrlKey&&!e.metaKey&&!/input|select/i.test(e.target.tagName)){e.preventDefault();$('#q').focus();$('#q').select()}
});
window.addEventListener('scroll',()=>$('.totop').hidden=window.scrollY<620,{passive:true});
window.addEventListener('storage',e=>{if(e.key==='yurulib.v1.catalog')return;saved=loadSet('saved');watched=loadSet('watched');render();if(detail)detailView(detail,modal.scrollTop,true)});
document.addEventListener('error',e=>{
 const img=e.target;
 if(img instanceof HTMLImageElement && img.closest('.cover')){
  img.hidden=true;img.parentElement.classList.add('missing');
 }
},true);
function route(){
 closeModal(false);state=params();limit=history.state?.limit||24;render();
 const id=new URLSearchParams(location.hash.slice(1)).get('video');
 if(byID.has(id))detailView(byID.get(id));else if(Number.isFinite(history.state?.top))window.scrollTo(0,history.state.top);
}
window.addEventListener('hashchange',route);
route();

// The release manifest is small. Only fetch the catalog when its content changes.
const syncButton=$('#syncNow'), syncLabel=$('#syncLabel');
const period=5*60*1000;
const fingerprint=s=>typeof s==='string'&&/^[0-9a-f]{64}$/.test(s);
async function fetchText(resource){
 const cancel=new AbortController(), timer=setTimeout(()=>cancel.abort(),18000);
 try{
  const response=await fetch(publicRoot+resource,{cache:'no-store',credentials:'omit',referrerPolicy:'no-referrer',signal:cancel.signal});
  if(!response.ok)throw Error('No release available');
  return await response.text();
 }finally{clearTimeout(timer)}
}
function applyLocalReferenceFixes(data){
 const fix=JSON.parse($('#localReferenceFixes')?.textContent||'[]');
 for(const [before,after] of fix){
  const i=data.refs.findIndex(r=>['title','kind','author','url'].every(k=>r[k]===before[k]));
  if(i<0)continue;
  data.refs[i]=after;
  if(before.url!==after.url)for(const v of data.videos)if(v.links[i]===before.url)v.links[i]=after.url;
 }
}
async function verifiedIndex(raw,status){
 if(typeof raw!=='string'||raw.length>18000000||!fingerprint(status.catalogSha256))throw Error('Bad release');
 const digest=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(raw));
 const hash=Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,'0')).join('');
 if(hash!==status.catalogSha256)throw Error('Version mismatch');
 const data=JSON.parse(raw);
 const {videos:next,refs:books,series:shows}=data;
 if(!Array.isArray(next)||next.length<videos.length||next.length!==status.videos||next.at(-1).id!==status.latest||
    !Array.isArray(books)||books.length!==status.references||!Array.isArray(shows))throw Error('Incomplete catalog');
 const validID=id=>typeof id==='string'&&/^[\w-]{11}$/.test(id);
 const text=x=>typeof x==='string';
 const positive=n=>Number.isInteger(n)&&n>=0;
 for(const v of next){
  if(!validID(v.id)||!text(v.num)||!text(v.title)||!text(v.summary)||!text(v.date)||!/^\d{8}$/.test(v.date)||
     !positive(v.duration)||!v.tags.length||!v.tags.every(t=>text(t)&&!/[\s<>"&]/.test(t))||
     !v.refs.every(i=>positive(i)&&i<books.length)||!v.links||!v.notes||
     !v.chapters.every(([sec,title])=>positive(sec)&&text(title)))throw Error('Bad episode');
 }
 if(!books.every(r=>types.includes(r.kind)&&text(r.title)&&text(r.author)&&text(r.url))||
    !shows.every(s=>text(s.title)&&/^[\w-]+$/.test(s.id)&&s.videos.every(validID)))throw Error('Bad resources');
 if(localFile)applyLocalReferenceFixes(data);
 const index=indexCatalog(data);
 if(index.byID.size!==next.length||!videos.every(v=>index.byID.has(v.id))||index.tags.length!==status.tags)throw Error('Missing entries');
 return index;
}
function useRelease(index,hash){
 const previous=state.ref===''?null:refs[+state.ref];
 const current=detail?.id, top=modal.scrollTop;
 const draft=$('#q').value;
 const anchor=window.scrollY>$('#results').offsetTop?$$('#cards .item').find(el=>el.getBoundingClientRect().bottom>0):null;
 const y=anchor?.getBoundingClientRect().top;
 installIndex(index);
 version=hash;
 if(previous){
  const id=refs.findIndex(r=>r.title===previous.title&&r.kind===previous.kind);
  state.ref=id<0?'':String(id);
 }
 const deepLink=new URLSearchParams(location.hash.slice(1)).get('video');
 state={...params(),ref:state.ref};
 backStack.forEach(item=>item.video=byID.get(item.video.id));
 render();
 if(draft!==state.q&&document.activeElement===$('#q'))$('#q').value=draft;
 if(current)detailView(byID.get(current),top,true);
 else if(!modal.open&&byID.has(deepLink))detailView(byID.get(deepLink));
 else if(previous)updateURL();
 if(anchor){
  const next=$('#cards [data-id="'+anchor.dataset.id+'"]');
  if(next)window.scrollBy(0,next.getBoundingClientRect().top-y);
 }
}
function syncState(label,description,failed=false){
 syncLabel.textContent=label;
 syncButton.toggleAttribute('data-failed',failed);
 syncButton.title=description+'。今すぐ確認';
 syncButton.setAttribute('aria-label',syncButton.title);
}
let lastAttempt=0;
async function refreshCatalog(manual=false){
 if(syncButton.disabled)return;
 syncButton.disabled=true;
 lastAttempt=Date.now();
 syncLabel.textContent='確認中';
 try{
  const status=JSON.parse(await fetchText('status.json?t='+lastAttempt));
  if(!fingerprint(status.catalogSha256))throw Error('Invalid release status');
  let message='公開版と一致しています';
  if(status.catalogSha256!==version){
   const raw=await fetchText('catalog.json?v='+status.catalogSha256);
   const next=await verifiedIndex(raw,status);
   const added=next.videos.length-videos.length;
   useRelease(next,status.catalogSha256);
   if(localFile){
    try{localStorage.setItem('yurulib.v1.catalog',JSON.stringify({raw,status}))}catch{}
   }
   message=added?'新着動画を'+added+'本追加しました':'動画の情報を更新しました';
   notify(message);
  }else if(manual)notify(message);
  const time=new Date().toLocaleTimeString('ja-JP',{hour:'2-digit',minute:'2-digit',hour12:false});
  syncState('自動更新 '+time,time+' に公開版を確認しました');
 }catch{
  syncState('再確認','公開版の確認に失敗しました。表示中の一覧を保持しています',true);
  if(manual)notify('更新を確認できませんでした。自動で再試行します');
 }finally{syncButton.disabled=false}
}
async function startUpdates(){
 syncButton.disabled=true;
 if(localFile){
  try{
   const cache=read('catalog',null);
   if(cache&&cache.status.videos>=videos.length&&cache.status.catalogSha256!==version){
    useRelease(await verifiedIndex(cache.raw,cache.status),cache.status.catalogSha256);
   }
  }catch{ /* Keep the embedded copy if the optional local cache is unreadable. */ }
 }
 syncButton.disabled=false;
 refreshCatalog();
 setInterval(()=>{if(!document.hidden)refreshCatalog()},period);
}
bind('#syncNow',()=>refreshCatalog(true));
window.addEventListener('online',()=>refreshCatalog());
window.addEventListener('pageshow',e=>{if(e.persisted)refreshCatalog()});
document.addEventListener('visibilitychange',()=>{
 if(!document.hidden&&Date.now()-lastAttempt>10000)refreshCatalog();
});
startUpdates();

})();
