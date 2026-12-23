# generator

[プロフィール](https://github.com/warasugitewara)の README と `assets/` の画像を、
[Portfolio](https://github.com/warasugitewara/Portfolio) の公開データから作り直します。
毎日 5:50（日本時間）に始まり、Portfolio の main に入った内容が反映されます。すぐ反映したいときは Actions → profile → **Run workflow**。

Secret は要りません。Portfolio も草も、公開の分だけを読みます。途中で失敗したときは何も書き込まず、ページは前回のまま残ります。

| 出るもの | もとのデータ（Portfolio） |
|---|---|
| 部屋の絵・昼と夜 | `src/assets/room/`、配色は `src/styles/main.css` |
| 名前・肩書き・数字 | `profile.json`、台数は `infrastructure.json` から計算 |
| サーバーのランプ | `infrastructure.json`（1 つが CT / VM 1 台。灰色は停止中） |
| 猫のせりふ | `fortunes.json` から日替わり |
| 自己紹介の文 | `i18n-ja.json` / `i18n-en.json` の `about.description` |
| 作品のカード | `featured.json` の上から 6 件。左の絵は `room.json` の位置から切り抜く |
| モニターの草 | GitHub の直近 15 週 |

## 直したいとき

- 文章・作品・台数: Portfolio 側を直す
- カードの枚数、カードの絵の位置、右上の一言（`corner_note`、空にすると消える）: `config.json`
- 目印（`portfolio:start` と `portfolio:end`）の外側: `README.md` を直接直す
- いちばん下の 1 行: `closing.py`

```sh
PORTFOLIO_DIR=../Portfolio python3 -m unittest discover -s generator/tests -t .
python3 -m generator ../Portfolio
```

Python の標準ライブラリだけで動きます。

## 文字

`glyphs.json` は [DotGothic16](https://github.com/fontworks-fonts/DotGothic16) と [白源 (HackGen)](https://github.com/yuru7/HackGen) v2.10.0 から、
英数字と記号の輪郭だけを取り出して形式を変えた派生物です（`build_glyphs.py`）。どちらも SIL Open Font License 1.1 で、このファイルも同じ条件です。
白源そのものではありません。ライセンス文は `licenses/` にあります。
