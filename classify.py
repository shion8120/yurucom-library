"""Extractive Japanese summaries and topic tags for Yurucom uploads, offline.

Only the title, the episode's own introduction and chapter headings contribute.
Timings, sponsorships, bibliographies and the channel footer are never prompts.
"""
import html
import re
import unicodedata
from collections import Counter
from difflib import SequenceMatcher

# Bracket short ASCII names to avoid incidental matches such as "AI" in "Saily".
_RULES = {
    "AI": r"(?<![a-z])AI(?![a-z])|人工知能|人工無脳|OpenAI|ChatGPT|ニューラルネット|機械学習|言語モデル|Transformer|LLM|ディープラーニング|深層学習|強化学習|TPU|NVIDIA|エヌビディア",
    "生成AI": r"生成AI|AI生成|動画編集AI|AIの(謎表現|口癖)|AIに(資料|酷使)|生成系AI|生成モデル|ChatGPT|GPT[-0-9]|Claude|Gemini|画像生成|動画生成|AI(の|が)(書|描)|AI.{0,4}(文章|画像|作画|動画編集)|AIエージェント|エージェントAI|プロンプト|MCP|RLHF",
    "大規模言語モデル": r"言語モデル|LLM|GPT[-0-9]|単語ベクトル|RLHF|ChatGPT|AI.{0,4}(単語|言葉|文章)",
    "AI倫理": r"AI(倫理|アラインメント|の権利|ガバナンス)|人類.{0,4}(滅|絶滅)|超知能|AIの暴走",
    "機械学習": r"機械学習|強化学習|ニューラルネット|深層学習|ディープラーニング|教師(なし|あり)学習|勾配降下|回帰分析|TPU|学習データ|モンテカルロ木探索|単語ベクトル",
    "アルゴリズム": r"アルゴリズム|ダイクストラ|ソート|並び替え|最短経路|計算量|二分探索|分割統治|木探索|最適化問題|オーダー記法",
    "数学": r"数学|数論|統計|確率分布|2の補数|ソフトウェア見積|機械式コンピュータ|定理|期待値|行列積|線形代数|ゲーム理論|数式|集合論|浮動小数|近似解|グラフ理論|オーダー記法|計算量",
    "計算理論": r"チューリングマシン|停止問題|計算可能|計算理論|決定問題|コンピュータの限界|形式意味論|計算複雑性",
    "数理モデル": r"数理モデル|数理モデリング|数式モデル",
    "情報理論": r"情報理論|シャノン|エントロピー|符号化|情報量|誤り訂正|データ圧縮|ファイルサイズ|モールス信号",
    "乱数": r"乱数|ランダム性|メルセンヌ",
    "量子コンピュータ": r"量子(計算|コンピュータ|アニー|ビット|シミュレータ|回路|情報|物理学)",
    "物理": r"物理学|量子力学|電磁気|熱力学|光速|電磁誘導|超伝導|熱伝導|音波|熱雑音",
    "プログラミング": r"プログラ[ミマム]|[a-z]言語|Python|Ruby|JavaScript|コーディング|ソースコード|オブジェクト指向|コンパイラ|Qiita|テキストエディタ|アプリを作",
    "言語設計": r"プログラミング言語|言語設計|パラダイム|オブジェクト指向|型システム|多態性|構造化プログラミング|関数型|意味論",
    "ソフトウェア開発": r"ソフトウェア|開発(現場|者|者体験|手法|チーム|期間|速度)|システム開発|アプリ開発|サービス開発|チーム開発|設計原則|要件定義|見積[りも]|サイト[制製]作|リリース|リファクタリング|DX(推進|失敗)|技術リーダー|データ連携|動画編集AIを作|Microsoft製品|銀の弾丸|プリンシプル",
    "オープンソース": r"オープンソース|(?<![a-z])OSS(?![a-z])|伽藍とバザール|バザール方式",
    "ノーコード": r"ノーコード|ローコード|no[- ]?code",
    "Lisp": r"Lisp|Clojure|Scheme言語",
    "UNIX": r"Unix|ターミナル|コマンドライン",
    "OS": r"(?<![a-z])OS(?![a-z])|オペレーティングシステム|Linux|プロセス管理|カーネル|拡張子",
    "マークアップ言語": r"マークアップ|HTML|XML|LaTeX|(?<![a-z])TeX(?![a-z])|Markdown",
    "データベース": r"データベース|RDB|SQL|データの正規化|データ配置|トランザクション|データ管理",
    "データ構造": r"データ構造|連結リスト|二分木|データ配置|ハッシュテーブル|ハッシュマップ|配列|有向グラフ",
    "データ可視化": r"インフォグラフィック|可視化|視覚化|棒グラフ|折れ線グラフ|円グラフ|散布図",
    "文字コード": r"文字コード|文字化け|Unicode|UTF[- ]?8|Shift.?JIS|幽霊文字|幽霊漢字|異体字|文字集合|文字ヶ",
    "バグ": r"バグ|デバッグ|不具合|未定義動作|誤動作|[12]\d{3}年問題|技術ウミガメ|計算をミス",
    "分散システム": r"分散(合意|処理|システム|データベース|コンピューティング)|合意形成アルゴリズム|同期(する|させる|したい|が難しい|問題|」)|ビザンチン|パクソス|デッドロック|食事する哲学者|ブロックチェーン",
    "情報整理": r"情報(の)?(整理|管理)|整理(術|方法)|索引|Notion|データ管理|ドライブの共有|共有ドライブ|ファイル管理|読書メモ|メモ術|タスク整理",
    "インターネット": r"(?<!フィジカル)インターネット|ネット回線|ネット接続|[a-z]?SNS(?![a-z])|ブログ|ブロガー|アフィリエイター|ドメイン|ブラウザ|ダークウェブ|ネットリテラシー|ピアリング",
    "ネットワーク": r"(?<!ニューラル)ネットワーク|ネット回線|ルータ|パケット|通信網|TCP|IPv[46]|IPアドレス|フィジカルインターネット|Wi[- ]?Fi|DNS|CDN|有線LAN|ピアリング|光回線|サーバー",
    "通信": r"通信|[3456]G(?![a-z])|伝送|電話|電信|海底ケーブル|携帯料金|スマホの料金|モールス|USB規格|USBケーブル|USBの標準|電波|メールの送信",
    "Web": r"(?<![a-z])Web(?![a-z])|ウェブ|ホームページ|サイト(?:を|に|[制作製])|ブラウザ|HTML|JavaScript|HTTP|Cookie|URL|ドメイン|スクレイピング|アフィリエイター|ブロガー",
    "検索エンジン": r"検索エンジン|Google検索|PageRank|ページランク|検索結果の順位",
    "Google": r"Google|グーグル|PageRank",
    "Wikipedia": r"Wikipedia|ウィキペディア",
    "API": r"(?<![a-z])API(?![a-z])|MCP|RESTful|GraphQL",
    "暗号": r"暗号|エニグマ|公開鍵|秘密鍵|RSA|ハッシュ関数|PPAP|HTTPS|パスキー|匿名通信",
    "セキュリティ": r"セキュリティ|サイバー|脆弱性|マルウェア|ウイルス|ハッ(キン|カ)|ランサムウェア|フィッシング詐欺|なりすまし|架空請求|改ざん|PPAP|不正アクセス|乗っ取り|データ削除|データの復元|情報流出|詐欺的な|ダークウェブ",
    "プライバシー": r"個人情報|プライバシー|匿名通信|匿名化|Cookie|完全匿名|完全削除|データ消去|個人データ",
    "認証": r"認証|認可|パスワード|パスキー|秘密の(合言葉|質問)|ログイン|生体認証",
    "暗号資産": r"暗号(通貨|資産)|仮想通貨|ブロックチェーン|イーサリアム|ステーブルコイン",
    "ビットコイン": r"ビットコイン|Bitcoin",
    "金融・決済": r"銀行|金融|送金|決済|為替|振り?込(?:み|む|ま|手数料)|預金|口座振替|電子マネー|キャッシュレス|クレジットカード|デビットカード|フィンテック|PayPay|全銀(?:ネット|システム)|ネットバンキング",
    "インフラ": r"インフラ|電力網|物流|データセンター|IT環境|基幹システム|銀行のシステム|全銀(?:ネット|システム)|決済網|銀行間ネットワーク",
    "ハードウェア": r"ハードウェア|ハードウエア|IoT|ハードとソフト|パソコン|(?<![a-z])PC(?![a-z])|キーボード|マウス|周辺機器|ゲーム機|USB|ハードディスク|HDD|SSD|機械式コンピュータ|ハードの違い|CPU|電卓|タッチ操作|論理回路",
    "半導体": r"半導体|集積回路|ムーアの法則|トランジスタ|シリコンチップ|マイクロプロセッサ|プロセッサ|TPU",
    "電子回路": r"回路|加算器|トランジスタ|論理ゲート|電気信号|抵抗器|真空管",
    "メモリ": r"メモリ|キャッシュ(?!レス)|記憶装置|RAM|DRAM|HDD|SSD|データ削除|記憶と計算",
    "GPU": r"GPU|グラフィックボード|NVIDIA|エヌビディア",
    "QRコード": r"QRコード|二次元コード",
    "ゲーム": r"(?<!イミテーション)ゲーム(?!理論)|囲碁|ポケモン|ポケカ|将棋|ゲーマー|ゲーミング",
    "ロボット": r"ロボット|ロボティクス|アンドロイド|人型ロボ",
    "音・映像": r"録音|音声(圧縮|ファイル|処理|認識)|映像|オーディオ|ゲーム音楽|マイク(?!ロ)|スピーカー|ヘッドホン|音楽|動画編集|動画配信|MP3|Netflix",
    "VR": r"(?<![a-z])VR(?![a-z])|仮想現実|バーチャルリアリティ",
    "デザイン": r"デザイン|(?<![a-z])U[IX](?![a-z])|フールプルーフ|アフォーダンス|使いやすさ|タッチ操作|ユーザビリティ|AI生成画像",
    "心理学": r"心理学|認知(科学|バイアス)|錯覚|プロテウス効果|効果現象|ヒューマンエラー|アフォーダンス|フールプルーフ",
    "歴史": r"歴史|発明|世界初|誕生秘話|黎明期|ルネサンス|[一二三四五六七八九十百\d]{2,}年前|世紀|昭和|大正|明治|近現代|コンピュータ史|敗北史|人類史|戦時中|歴代|[12]\d{3}年(代|問題)|陸軍|パラダイム・?シフト|ルネサンス|史上初|日本初|起源",
    "人物": r"伝記|生い立ち|バベッジ|ダイクストラ|ビル・?ゲイツ|ジョブズ|ポール・?グレアム|岡崎文次|岡崎さん|チューリングの人生|女性プログラマ|IT起業家|天才.{0,5}(人生|逸話)|知られざる.{0,6}研究者",
    "チューリング": r"チューリング",
    "ノイマン": r"ノイマン",
    "ビジネス": r"ビジネス|IT企業|Microsoft|マイクロソフト|起業|経営|投資|新規事業|収益|売上|株価|料金プラン|取引先|儲か|大企業|スタートアップ|アフィリエイター|プロブロガー",
    "社会": r"社会|政治|政府|国家|格差|民主主義|国防|法規制|フェイクニュース|人類.{0,4}(滅|絶滅)|仕事を奪|右傾化|デジタル庁|通信主権",
    "仕事術": r"仕事術|業務|商売道具|効率化|働き方|職場|タスク管理|見積[りも]|納期|プロジェクト管理|技術リーダー|執筆方法|自動化|テキストエディタ",
    "研究": r"研究者|研究室|研究内容|卒論|修士論文|博士(号|論文)|研究テーマ",
    "教育・学習": r"学校|入試|大学生|勉強法|好奇心|試験|基本情報技術者|ITパスポート|専攻|勉強|学び方|教育|教員|授業|学科|プログラミング体験",
    "哲学": r"哲学(?!者の問題)|自由意志|認識論|存在論|心身問題|実在論",
    "言語学": r"言語学(?!ラジオ)|言葉づかい|言葉遣い|母語|自然言語|日本語|言語習得|言語能力|言語の進化|多義性|単語|漢字|誤植|方言|文法|語彙|形態素|音韻",
    "読書": r"読書|名著|本を読|一冊|[新著種]本|言い切る本|書評|読了|書店|引用ポイント|読んでみた|読んだ本|言い切る本",
    "本・映画": r"映画|小説|漫画化|SF作品|プロジェクト・ヘイル・メアリー",
    "用語・名前": r"用語|命名|語源|失敗たとえ|効果現象|名前の由来",
    "入門": r"入門|機械[オお][ンん][チち]|機械音痴|ド素人|初心者|基礎から|はじめての|初めての|初学者|プログラミング体験",
    "ゲスト": r"ゲスト|専門家に(聞|聞い|教|解説)|お招き|お迎え|先生に聞|[とに]対談|特別出演|(?:教授|講師|准教授)が|[をに]聞きました",
    "おたより": r"おたより|お便り|リスナー(から|の投稿|のあるある)|商売道具|投稿を(読|紹介)|みんなの.{0,6}集め",
    "クイズ": r"クイズ|ウミガメ(の)?スープ|早押し|問題を解|ITパスポート|オチを当て|当てよう",
    "雑談": r"雑談|反省会|アメリカンジョーク|実話怪談|ビンゴ|撮り終わり|ゆる学徒カフェで",
    "リスナー": r"視聴者参加|リスナー(参加|交流|に会|と遊)|お客さんと",
    "日常": r"家事|掃除|自炊|加湿器|歯[が茎に]|日常生活|実話怪談|マグカップ",
    "ライブ": r"生配信|ライブ放送|ライブ配信|生放送",
}
_PATTERNS = {tag: re.compile(rx, re.I) for tag, rx in _RULES.items()}

# Broader categories for recurring technical concepts. Only first-degree
# relationships are inherited, avoiding long chains of incidental associations.
_BROADER = {
    "生成AI": ("AI",), "大規模言語モデル": ("AI","言語学"), "AI倫理": ("AI","社会"),
    "機械学習": ("AI",), "乱数": ("数学","アルゴリズム"), "計算理論": ("数学","アルゴリズム"),
    "数理モデル": ("数学","研究"), "情報理論": ("通信","数学"), "量子コンピュータ": ("物理",),
    "言語設計": ("プログラミング",), "Lisp": ("プログラミング","言語設計"),
    "UNIX": ("OS","プログラミング"), "マークアップ言語": ("プログラミング",),
    "ノーコード": ("ソフトウェア開発","プログラミング"), "オープンソース": ("ソフトウェア開発",),
    "データ構造": ("プログラミング","アルゴリズム"), "データベース": ("情報整理","データ構造"),
    "データ可視化": ("デザイン",), "認証": ("セキュリティ",),
    "ビットコイン": ("暗号資産","暗号"), "暗号資産": ("暗号","分散システム"),
    "検索エンジン": ("Web","アルゴリズム"), "Wikipedia": ("インターネット",),
    "API": ("プログラミング","Web"), "ネットワーク": ("インターネット",),
    "半導体": ("ハードウェア",), "メモリ": ("ハードウェア",), "GPU": ("ハードウェア","半導体"),
    "QRコード": ("情報理論",), "VR": ("ハードウェア","音・映像"),
    "ノイマン": ("人物","歴史","数学"), "文字コード": ("言語学","歴史"), "ライブ": ("雑談",),
}
_AD = re.compile(
    r"https?://|www\.|@|【\s*(?:PR|広告|告知|提供)|^(?:PR|広告|提供|スポンサー)[ :：]|"
    r"プロモコード|割引|返金保証|クーポン|キャンペーン|購入はこちら|特典|提供で|タイアップ|"
    r"お知らせ|申し込み|予約受付|宣伝|登録者|チャンネル登録|(?:投稿|応募|お申込|たより|便り|問い合わせ)フォーム|お待ちして|"
    r"募集|送ってください|リリース記念|[ごに]加入|採用情報|ご依頼|お仕事の依頼|"
    r"次回予告|サポーター|切り抜き|発表のお知らせ|プレゼント|コラボ企画|プレミア公開|"
    r"グッズ|試しください|をもらおう|Surfshark|Saily|Genspark|GEEKOM|Udemy|"
    r"お便りの内容|おたよりの内容|ご期待|お楽しみに|オープニング|振り返り|復習|前回の|予告|引き続き|前回まで|広告案件|お得な|PR案件|リクエスト|買いませんか|ITeens Lab|大事なお知らせ|本日発売|[0-9]+%OFF|購入リンク|"
    r"コードを入力|来場者|アンケート|チェックアウト|締め切り|申込|無料体験|新刊発売",
    re.I,
)
_END = re.compile(r"(?:^|\n)\s*(?:【(?:目次|参考|出典|関連|書籍|資料|チャプター|親チャンネル|サポーター|プロフィール)|(?:\d{1,2}:)?\d{1,3}:\d\d\b)")
_NOISE = re.compile(r"^(?:第?\s*\d+\s*問|オープニング|エンディング|まとめ|はじめに|本日のテーマ|次回|あとがき|休憩|振り返り|イントロ|番組紹介|挨拶|おわりに|雑談|本編|告知|終わり|ダイジェスト|それでは|本日のゲスト)$")
_NUM = re.compile(r"\s*[#＃]\s*\d+\s*$")


def _clean(text):
    s = unicodedata.normalize("NFKC", html.unescape(str(text or "")))
    s = re.sub(r"[\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]", "", s)
    return re.sub(r"[ \t\r]+", " ", s).strip()


def _intro(desc):
    before = _END.split(desc, 1)[0]
    parts = re.split(r"【(?:番組)?(?:概要|あらすじ|内容|今回のテーマ)】", before)
    lines = []
    skipped = False
    for raw in parts[-1].splitlines():
        line = _NUM.sub("", raw.strip())
        if not line:
            skipped = False
            continue
        if re.match(r"^(?:【|\[|■|▼|※)?(?:PR(?:\b|[:】])|広告|スポンサー|コラボ企画|提供[：:]|お知らせ)",line,re.I):
            skipped = True
            continue
        if skipped and not re.match(r"今回(?:のテーマ|は|の動画)|この動画で",line):
            continue
        if (not 6 <= len(line) <= 320 or _AD.search(line) or
                line.startswith(("【", "※", "☆", "◯", "○", "→", "・", "●", "▼", "■", "#"))):
            continue
        lines.append(line)
    return max(lines, key=lambda line: (bool(re.search(
        r"今回は|(?:話し|聞き|解説し|見ていき|紹介し|考え|取り上げ)(?:ました|ます)|今回のテーマ|について|とは[?。]",line
    )), len(line)), default="")


def _tags(title, intro, labels, allowed):
    score = Counter()
    for tag, pattern in _PATTERNS.items():
        # A single incidental reference in an individual chapter counts less
        # than a recurring subject or a phrase in the title.
        score[tag] = (7 * bool(pattern.search(title)) + 3 * bool(pattern.search(intro))
                      + min(6, 2 * sum(bool(pattern.search(t)) for t in labels)))
    # A distinctive term in a single chapter is relevant even on a broad topic.
    for tag in ("AI","生成AI","暗号","QRコード","セキュリティ","API","計算理論","読書","乱数","電子回路"):
        if score[tag] == 2:
            score[tag] = 3
    if any("分散合意" in line for line in labels):
        score["分散システム"] = max(3,score["分散システム"])
    # A passing mention of a bank can be an example of a system failure.
    # Give the more specific infrastructure topic precedence when appropriate.
    if score["金融・決済"] == 3 and _PATTERNS["金融・決済"].findall(intro) == ["銀行"]:
        score["金融・決済"] = 0
    if score["金融・決済"] >= 3:
        if re.search(r"銀行のシステム|決済網|全銀(?:ネット|システム)", title):
            score["インフラ"] += 1
        if any(re.search(r"全銀(?:ネット|システム)|決済網|銀行間ネットワーク", line) for line in labels):
            score["インフラ"] = max(3,score["インフラ"])
    for tag, points in score.copy().items():
        if points < 3:
            continue
        for related in _BROADER.get(tag, ()):
            score[related] = max(score[related], min(5, points-1))
    candidates = [(t,n) for t,n in score.most_common() if t in allowed and n >= 3]
    if len(candidates) < 2:
        weak = [(t,n) for t,n in score.most_common() if t in allowed and n == 2]
        candidates += weak[:2-len(candidates)]
    # Keep the broad AI topic available when several subtopics compete.
    chosen = [t for t,_ in candidates[:4]]
    if "AI" in allowed and "AI" not in chosen and any(t in chosen for t in ("生成AI","大規模言語モデル","AI倫理")):
        chosen = ["AI"] + chosen[:3]
    return chosen or ["その他"]


def _label(raw):
    line = _NUM.sub("", _clean(raw))
    line = re.sub(r"[?!！？]{2,}", lambda m:m[0][0], line).replace("?", "？").replace("!", "！")
    return line.strip(" 。！…・").replace("...","…")


def _different(a,b):
    # Word order and particles often change between two versions of the same
    # question. Compare the shared subject before testing character similarity.
    if "？" in a and "？" in b:
        def subjects(text):
            return set(re.findall(r"[一-龥々]{2,}|[ァ-ヴー]{3,}|[a-z0-9]{2,}",text.lower())) - {
                "理由", "違い", "方法", "本当", "何故", "問題", "ワケ", "仕組"
            }
        left, right = subjects(a), subjects(b)
        shared = left & right
        if (sum(map(len, shared)) >= 4 and
                (left <= right or right <= left or len(shared) >= 2)):
            return False
    normalize = lambda t: re.sub(r"[\W_]", "", t).lower()
    a,b = normalize(a),normalize(b)
    if not a or not b:
        return True
    return a not in b and b not in a and SequenceMatcher(None,a,b).ratio() < .66


def _balanced(line):
    for op, cl in (("「","」"),("『","』"),("(",")"),("【","】")):
        depth = 0
        for char in line:
            depth += (char == op) - (char == cl)
            if depth < 0:
                return False
        if depth:
            return False
    return True


def _quote(s):
    return "「"+s.replace("「","『").replace("」","』")+"」"


def _summary(title, intro, labels, tags):
    title = _label(re.sub("【[^】]*】","", title)) or _label(title)
    if _AD.search(title):
        title = ""
    parts = [_label(x) for x in re.split(r"(?<=[。?!])", intro) if x.strip()]
    # Never treat an isolated question from a later chapter as the theme of
    # the whole episode. The heading may be a joke or an unrelated side story.
    questions = [x for x in [title] + parts[:1] + labels[:1]
                 if x.endswith("？") and x.count("？")==1 and 8<=len(x)<=32
                 and not re.search(r"^(?:その|それ|あれ|本当に|一体|答えを|まさか)|[。…]",x)
                 and _balanced(x)]
    question = questions[0] if questions else ""
    topics = []
    for i, line in enumerate(labels):
        if not 5 <= len(line) <= 25 or not _different(line,question or title):
            continue
        if not _balanced(line) or _AD.search(line) or re.search(
            r"^(?:って|では|でも|そして|しかし|それ|次は|さらに|その|なぜなのか|まとめ|今回は|皆さん|おまけ|オチ)"
            r"|(?:予告|再び|ですかね|[はがをでにと、…])$|(?:洗脳されよう|ちぎった|殺す|カス|キモい|宣伝)", line):
            continue
        # Prefer distinctive chapter headings related to the main topic.
        weight = sum(2 * bool(_PATTERNS[t].search(line)) for t in tags[:2] if t in _PATTERNS)
        # Several specific terms within a single field often indicate a
        # concrete example rather than a comparison with a different field.
        if tags[0] in _PATTERNS:
            terms = {m[0].lower() for m in _PATTERNS[tags[0]].finditer(line)}
            weight += 2 * (len(terms) >= 2)
        weight -= 3 * bool(question and "？" in line)
        weight -= 2 * bool(re.search(r"に似て|みたいな|っぽい|なんだっけ|そもそも", line))
        weight += 2 * bool(re.search(r"[a-zA-Z0-9]{2}|[ァ-ヴー]{3}|[一-龥]{3}|「|『",line))
        weight += 2 * bool(re.search(r"理由|ワケ$|歴史|仕組み|違い|原理|事例|方法|問題|役割|関係|原因|出自|シナリオ|本質|システム$", line))
        weight -= 3 * bool(re.search(r"見てみよう|挑戦しよう|イケてる|予備|楽しもう|新シリーズ|やってみよう|ヤバい|ゲスト紹介",line))
        weight += bool(7<=len(line)<=19)
        topics.append((-weight,i,line))
    chosen = []
    for _,i,line in sorted(topics):
        if all(_different(line,x) for _,x in chosen):
            chosen.append((i,line))
        if len(chosen)==2:
            break
    # Only noun phrases can be combined directly. Quote a chapter title
    # verbatim when it ends with a verb, euphemism or rhetorical question.
    def phrase(s):
        s = re.sub(r"無料な(?:ワケ|理由)$", "無料になる理由", s)
        if s.endswith("システム") and not re.search(r"は|[。！？」『【]", s):
            return s
        noun=re.search(r"理由|歴史|仕組み|違い|原理|事例|方法|問題|役割|関係|原因|出自|シナリオ|本質|共通点|課題|弱点|使い方|誕生|論文|由来|研究|問題点|影響|歴史|社会|方法|法則|活用|賛否|限界|例|構造|誤解|発展|背景|正体|対策|技術|解決策|事実|現象|工夫|目的|効率化|失敗|数式|法|単語|方式|事件|仕掛け|課題|発想|開発", s)
        return s if noun and s.endswith(noun[0]) and not re.search(r"は|[。！？」『【]",s) else _quote(s)
    if chosen:
        pieces = [phrase(s) for _,s in sorted(chosen)]
        topics_text = "や".join(pieces)
        if question:
            if len(pieces)==2:
                return question+" "+pieces[0]+"を取り上げ、"+pieces[1]+"にも触れる。"
            return question+" "+topics_text+"を切り口に掘り下げる。"
        if "クイズ" in tags and "クイズ" in title:
            return "クイズ形式で、"+topics_text+"といった話題を取り上げる。"
        if "おたより" in tags and re.search("おたより|お便り|リスナー",title+intro):
            return "リスナーからの投稿をもとに、"+topics_text+"について語り合う。"
        if "雑談" in tags:
            return "今回は雑談回。"+topics_text+"などの話題で盛り上がる。"
        anchor = tags[0] if tags[0] not in {"入門","その他","ゲスト","用語・名前","ライブ","人物","おたより","クイズ"} else ""
        if anchor and anchor not in topics_text:
            return anchor+"をめぐる話題から、"+topics_text+"を取り上げる。"
        if len(chosen) == 1:
            return _quote(chosen[0][1])+"を中心に、番組の中で取り上げたテーマを掘り下げる。"
        if pieces[0].startswith("「"):
            return pieces[0]+"を取り上げる。"+pieces[1]+"にも話が広がる。"
        return topics_text+"を中心に、番組で挙がった疑問を掘り下げる。"
    if question:
        secondary = next((text for text in parts if 6 <= len(text) <= 27
                          and _different(question,text) and _balanced(text)),None)
        return question+(" "+_quote(secondary)+"という話題も取り上げる。" if secondary
                          else " このテーマについて、番組で取り上げた問いを紹介する。")
    if parts and 6<=len(parts[0])<=36 and _balanced(parts[0]):
        return _quote(parts[0])+"というテーマを取り上げる。"
    if 1<=len(title)<=55 and _balanced(title):
        return _quote(title)+"をテーマにした回。さらに詳しい内容は元動画で確認できます。"
    return "この回のテーマを判別できる情報が不足しています。詳しくは元動画をご覧ください。"


def classify(title: str, description: str, chapters: list, allowed: list[str]) -> tuple[str,list[str]]:
    """Return a concise extractive summary and up to four tags. No network I/O."""
    title = _clean(title)[:240]
    intro = _intro(_clean(description[:12000] if description else ""))
    labels = []
    for row in chapters or []:
        if not isinstance(row, (tuple,list)) or len(row)<2 or not row[1]:
            continue
        label = _label(row[1])
        if label and not _AD.search(label) and not _NOISE.fullmatch(label) and label not in labels:
            labels.append(label)
    # The standalone script also accepts an empty pre-parsed chapter list.
    if not labels and description:
        for x in _clean(description[:12000]).splitlines():
            match=re.match(r"^\s*(?:\d{1,2}:)?\d{1,3}:\d{2}\s+(.+)$",x)
            if match and not _AD.search(match[1]):
                label = _label(match[1])
                if label and not _NOISE.fullmatch(label) and label not in labels:
                    labels.append(label)
            elif labels and x.strip().startswith("【"):
                break
    tags = _tags(title,intro,labels,set(allowed))
    summary = _summary(title,intro,labels,tags)
    if len(summary) < 30:
        summary += "詳しくは元動画で確認できます。"
    return summary,tags
