# GitHub 最初のリポジトリ — セットアップメモ

対象アカウント: `stwin012913-art`（2026-12-12 に作成、公開リポジトリ0件）

## いま詰まっているところ

GitHubのOAuth接続自体は完了していますが、Museがアクセスできるリポジトリがまだありません。
理由は単純で、選べるリポジトリがまだ1つも存在しないからです（リポジトリ選択で「選ぶ」対象がない状態）。
これは認証の失敗ではないので、再認証は不要です。

## 進め方（承認後に Muse が実行）

1. リポジトリを作成する（名前と公開範囲は下の選択肢から）。
   - 候補名: `x-post-fetch`（推奨）/ `fx-vx-x-reader` / `x-reader`
   - 公開範囲: public（学習・共有向き）か private（まず自分用）か
   - ライセンス: public の場合は MIT が無難。private なら当面なしでも可
2. GitHub App のリポジトリ選択で、そのリポジトリを Muse に許可する。
   - Muse が `install-url` で選択画面のリンクを出すので、そこで選んでチャットに戻る。
3. このフォルダの中身を最初のコミットとして push する。
   - 対象: `README.md`, `x_fetch.py`, `tests/test_x_fetch.py`, `docs/endpoints.md`, `docs/github-setup.md`, `.gitignore`
   - 空のリポジトリへの初回pushでは、GitHub側が初期READMEを作る場合がある。その場合はこちらの `README.md` で置き換える。
4. push 後、Muse が読み取りで確認する（`get_file_contents` で README が読めるか、`list_commits` でコミットが見えるか）。
   - OAuthの「接続済み」表示だけではリポジトリに届いた証明にならないため、この確認までを完了条件にする。

## このパッケージの中身

- `x_fetch.py` — FxTwitter v2 主・VxTwitter 予備の取得ツール（標準ライブラリのみ）
- `README.md` — 使い方と、2026-12-12 実測の癖（User-Agent必須、検索503、VxのHTML失敗ページ等）
- `docs/endpoints.md` — エンドポイント詳細
- `tests/test_x_fetch.py` — ネットワーク不要のオフラインテスト

## 決めてほしいこと

- リポジトリ名（候補から、または自由に）
- public / private
- ライセンス（public の場合。MIT / なし / その他）

決まれば、作成→許可→push→確認まで Muse が進めます。GitHubへの書き込みは実行時に改めて承認カードが出ます。
