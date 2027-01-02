# generator

[プロフィール](https://github.com/warasugitewara)の README と `assets/` の画像を、
[Portfolio](https://github.com/warasugitewara/Portfolio) の公開データと GitHub の数字から作り直します。
朝・昼・晩の 1 日 3 回、Portfolio の main に入った内容が反映されます。すぐ反映したいときは Actions → profile → **Run workflow**。

GitHub の定期実行は予定より 3〜6 時間ほど遅れて始まるので、それぞれ約 4 時間早い時刻と本来の時刻の 2 回ずつ予約しています。
両方動いた日は 3 回より多く更新されます。

画像の時刻はどれも日本時間です。「Last updated」は実際に作り直した日時、「Updates daily around」は目安の時刻（`config.json` の `update_times`）です。

途中で失敗したときは何も書き込まず、ページは前回のまま残ります。

| 出るもの | もとのデータ |
|---|---|
| 名前・作っているもの | Portfolio の `profile.json`（`skip_bio` の語を含む部分は出さない） |
| 右上のランプと台数 | Portfolio の `infrastructure.json`（1 つが CT / VM 1 台。灰色は停止中） |
| リポジトリのカード | 関わっている公開リポジトリから上位 4 件（下の「カードの選び方」） |
| 名前の横のアイコン | GitHub のアイコン。変えると次の更新で入れ替わる |
| Play in your browser | Portfolio の `featured.json` で `demo` があり、`demo_label` が「Play」で始まるもの |
| その下のリンク | `config.json` の `links`。`"apps"` のところに、ゲーム以外の `demo`（「Try it」など）が入る |
| 1 年の動き | GitHub の contributions。直近 7 日の合計を線にしたもの |
| 連続日数 | GitHub の contributions。今の連続と、これまでの最長（下の「連続日数の数え方」） |
| 言語の比率 | 本人と org のリポジトリ（フォークは除く）を合計したバイト数。上位 5 つと、残りをまとめた Other |

学校・住んでいるところ・自己紹介の文は、Portfolio にあっても読みません（`tests/` で確かめています）。

## カードの選び方

候補は次の全部です（private と `exclude_repos` は除く）。

- 本人のリポジトリ（フォークは除く）
- org（`orgs`）のリポジトリ
- 本人のコミットが既定のブランチに入っている、他の人のリポジトリ。これまでの年ごとの contributions から探します。
  拾えないものは `extra_repos` に `owner/name` で足せます

並べ方は [org-stats](https://github.com/Poteto-Groove/org-stats) と同じで、star の多い順、同じならコミットの多い順、それも同じなら A-Z で並べます。

- 説明は各リポジトリの About をそのまま使います（空なら名前だけ）
- star と fork は、1 つでもあるときだけ数字が出ます
- コミットは、直近 365 日に既定のブランチへ入ったもの。マージと、bot・AI のアカウント（`exclude_accounts`）が作成者のものは数えません。
  他の人のリポジトリでは、本人の分だけを数えます
- 読めなかった日は、前回のカード（`assets/repos.json`）のままにします

## 連続日数の数え方

contributions が 1 つ以上ある日が続いた日数です。最長は直近 1 年ではなく、最初に contributions があった年からの全部で数えます。

- 日付は GitHub の contributions の日付のままです。コミットはコミットに書かれた時間帯の日付で入ります
- 1 日の変わり目も GitHub に合わせるので、日本時間の朝 9 時に次の日へ進みます
- その日の contributions がまだ 0 でも途切れたとは数えず、前の日までの日数を出します。0 のまま次の日に進むと 0 に戻ります
- ます目は 30 個で、1 つが 1 日です。31 日目からは 1 個目に戻り、前の色の上に次の色を塗り重ねます。
  色は 30 日ごとに変わる 12 色で、361 日目に最初の黄色へ戻ります（`stats.py` の `LAPS`）

## 言語に private と org を含める鍵

次の 2 つの Secret があると、private も含めて数えます。無いあいだは公開の分だけで、画像にもそう書かれます。
どちらも **Fine-grained token** で、必要な権限は **Metadata: Read-only** だけです（コードの中身は読めません）。

| Secret の名前 | Resource owner | Repository access |
|---|---|---|
| `STATS_TOKEN` | warasugitewara | All repositories |
| `STATS_ORG_TOKEN` | Poteto-Groove | All repositories |

- 外に出るのは合計した比率だけです。リポジトリの名前や内訳は、画像にもログにも出しません。
  private だけで使っている言語があれば、その名前は出ることがあります。隠したいときは `exclude_languages` に書きます
- 期限が切れたときや権限が足りないときは、最後に全部を読めた日の比率（`assets/languages.json`）をそのまま使い、画像に日付を添えます

## 直したいとき

- カードの説明: 各リポジトリの About を直す
- 名前の下の文・台数: Portfolio 側を直す
- 枚数、除くもの、右下の一言（`corner_note`、空にすると消える）: `config.json`
- リンクの行: `config.json` の `links`
- 更新の時刻: `.github/workflows/profile.yml` の `cron` と、画像に出す `config.json` の `update_times`
- 目印（`portfolio:start` と `portfolio:end`）の外側: `README.md` を直接直す
- いちばん下の 2 行（下の行は左右を裏返したもの）: `closing.py`

```sh
PORTFOLIO_DIR=../Portfolio python3 -m unittest discover -s generator/tests -t .
GITHUB_TOKEN=... python3 -m generator ../Portfolio
```

Python の標準ライブラリだけで動きます。

## 言語のアイコン

`icons.json` は [org-stats](https://github.com/Poteto-Groove/org-stats) と同じもので、[Simple Icons](https://simpleicons.org/)（CC0 1.0）の図形です。
Java・PowerShell・Batchfile は Simple Icons に無いので自作の絵を使います（公式のロゴではありません）。
どれにも無い言語は頭文字で出ます。足すときは `build_icons.py` に 1 行足して作り直します。
ロゴの商標はそれぞれの持ち主のものです。

## 動き

- contributions の数字: 開いたときに桁がひと回りして、今の数で止まる
- グラフ: 線の上を光が流れ、いちばん高いところの点がゆっくり明滅する
- 連続日数のます目: 開いたときに、今の色の分が左から順に点く

画面の外でも動きは進むので、数字と光は 15 秒ごとに繰り返します（`stats.py` の `CYCLE`）。
動きを減らす設定の端末ではどれも止まり、はじめから正しい数が見えます。

## 文字

`glyphs.json.gz` は [白源 (HackGen)](https://github.com/yuru7/HackGen) v2.10.0 の Regular と Bold から、
使う文字（Regular は JIS X 0208 まで）の輪郭だけを取り出して形式を変えた派生物です（`build_glyphs.py`）。白源そのものではなく、
このファイルも同じ SIL Open Font License 1.1 で配布します。ライセンス文は `licenses/` にあります。
