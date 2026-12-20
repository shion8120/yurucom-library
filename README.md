# ゆるコン図書館

[公開サイトを開く](https://shion8120.github.io/yurucom-library/)

[ゆるコンピュータ科学ラジオ](https://www.youtube.com/@yurucom)の非公式索引です。分野別のタグや書名・著者名で検索できます。[ゆる言語学ラジオの初期4回](https://www.youtube.com/playlist?list=PL911pe0HjN9iZEulk_blX31GEnnTzcXOW)も含みます。各回のタイトル・概要欄・目次をもとに整理しています。口頭のみで言及した文献や非公開動画は網羅していません。

## 更新の仕組み

開いた画面は起動時と表示中の5分ごと、タブへの復帰時や再接続時にサイトの公開データを確認します。一覧の横にある「自動更新」の時刻は、その端末で最後に公開版と照合した時刻です。ボタンを押すと今すぐ確認できます。YouTubeの巡回は別の処理で行います。

変更がある場合のみ、公開した `dist/catalog.json` を取得して `status.json` のハッシュと照合します。動画・出典・タグの一覧を一緒に更新し、検索条件、しおりや視聴状況は維持します。通信が切れたり配信中のファイルが一致しなかったりした場合は元の一覧を表示し、次回再試行します。

GitHub Actions が毎時17分・47分の設定で[公式チャンネルの公開フィード](https://www.youtube.com/feeds/videos.xml?channel_id=UCpLu0KjNy616-E95gPx7LZg)を確認します。配信側の反映や[GitHub Actionsの混雑](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)によって掲載が遅れる場合があります。

- 初期収録分は catalog.json、新着は updates.json で管理。取得した概要欄の全文は保存しません。
- 新着の要約はタイトル・導入文・目次から話題を抽出して組み立てます。タグは分野の用語や言い回しから判定します。参考資料は概要欄から書誌とURLを抽出し、既存の書誌と照合します。外部の生成AIサービスは使用しません。
- 動画IDで重複を防止し、フィード掲載中に概要欄が変わった新着回は再処理します。自動処理の結果には誤りがありえます。原典は各回のYouTubeリンクからご確認ください。
- フィードを3回取得できなかったときは、公式の動画・ライブ一覧と動画ページを照合して新着を確認します。既存分の説明変更やショート動画はフィード復旧後に確認します。
- 取得・検証に失敗した場合は公開中の版を保持します。次の定期実行で再試行し、公開済みの版と内容が一致したときは再配信を省きます。
- しおりや視聴状況はブラウザ内に保存します。閲覧者の検索履歴や保存状況を管理者に送る機能はありません。動画のサムネイルはYouTubeから読み込みます。

手動確認は Actions の「Update and publish the library」から実行できます。ローカルでは Python 3.11 以降で `python sync.py`、`python test_update.py`、`python build.py` の順に実行します。配信対象は dist 内の静的ファイルです。
