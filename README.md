# 堀川晋太朗 ホームページ：公開手順書

researchmap の公開データから自動でホームページを作り、GitHub Pages で無料公開する仕組みです。
一度設定すれば、**researchmap を更新するだけで、毎週月曜の朝にサイトも自動で更新**されます。

## ファイル構成

| ファイル | 役割 |
|---|---|
| `build.py` | researchmap からデータを取得し、サイト一式（`site/`）を作るプログラム |
| `template.html` | デザインと固定の文章（キャッチコピーなど）。見た目を変えるときはここを編集 |
| `apps.json` | 開発したアプリの一覧（researchmap に載らないためここで管理） |
| `.github/workflows/build.yml` | GitHub 上で `build.py` を自動実行し、公開する設定 |
| `README.md` | この手順書 |

`site/` と `preview.html` は自動生成されるため、GitHub にアップロードする必要はありません。

---

## 1. GitHub Pages で公開する（初回のみ・約20分）

### 1-1. GitHub アカウントを作る
1. https://github.com/signup で無料アカウントを作成します。
2. **ユーザー名がそのままサイトのURLになります**（例：ユーザー名 `shintaro-horikawa` → `https://shintaro-horikawa.github.io/`）。名刺に載せても良い名前を選んでください。

### 1-2. リポジトリ（サイトの置き場所）を作る
1. 右上の「＋」→「New repository」を開きます。
2. Repository name：`ユーザー名.github.io`（例：`shintaro-horikawa.github.io`）
3. 「**Public**」を選びます（無料で公開するには Public が必要です）。
4. 「Add a README file」にチェックを入れて「Create repository」をクリックします。

### 1-3. 公開方法を「GitHub Actions」にする
1. リポジトリの「Settings」→ 左メニュー「Pages」を開きます。
2. 「Build and deployment」の「Source」で「**GitHub Actions**」を選びます。

> この設定を先に済ませてから次の手順に進んでください。順番が逆だと初回の公開が失敗します（失敗しても、設定後に手順 1-5 で再実行すれば直ります）。

### 1-4. ファイルをアップロードする
1. リポジトリのトップで「Add file」→「Upload files」を開きます。
2. `build.py`、`template.html`、`README.md`、`.gitignore` をドラッグ＆ドロップして「Commit changes」をクリックします。
3. もう一度「Add file」→「**Create new file**」を開きます。
4. ファイル名の欄に `.github/workflows/build.yml` と入力します（`/` を打つとフォルダが自動で作られます）。
5. 手元の `build.yml` の中身をすべてコピーして貼り付け、「Commit changes」をクリックします。

> `.github` は Mac の Finder では隠しフォルダとして見えないため、ドラッグではなくこの方法で作成します。

### 1-5. 公開を確認する
1. リポジトリの「**Actions**」タブを開き、「Build and deploy」が緑のチェックになるまで1〜2分待ちます。
2. `https://ユーザー名.github.io/` を開いてサイトが表示されれば完了です。
3. 赤い × になった場合は「Build and deploy」→ 右上の「Run workflow」で再実行します。

---

## 2. Google 検索に載せる（約15分）

### 2-1. Google Search Console に登録する
1. https://search.google.com/search-console を開き、Google アカウントでログインします。
2. 「プロパティを追加」→ 右側の「**URL プレフィックス**」に `https://ユーザー名.github.io/` を入力します。
3. 所有権の確認方法で「**HTML ファイル**」を選び、`google〇〇〇〇.html` をダウンロードします。
4. そのファイルを GitHub リポジトリのトップに「Upload files」でアップロードします（自動で公開サイトにも配置されます）。
5. 1〜2分待って Actions が緑になったら、Search Console で「確認」をクリックします。

### 2-2. サイトマップを送信し、登録をリクエストする
1. Search Console 左メニュー「サイトマップ」で `sitemap.xml` と入力して「送信」をクリックします。
2. 上部の検索欄（URL 検査）に `https://ユーザー名.github.io/` を入力し、「**インデックス登録をリクエスト**」をクリックします。
3. 数日〜2週間ほどで検索結果に表示されるようになります。

### 2-3. 既存のプロフィールからリンクする（効果大）
検索エンジンは「信頼できるサイトからのリンク」を重視します。以下にサイトのURLを登録してください。

- **researchmap**：基本情報の編集画面にある「URL」欄
- **ORCID**：プロフィールの「Websites & social links」
- **Google Scholar**：プロフィール編集の「ホームページ」欄
- 所属先の教員紹介ページ、学会の会員ページ、SNS のプロフィールなど

### 2-4. 表示を確認する（任意）
- 構造化データ：https://search.google.com/test/rich-results にサイトのURLを入力し、「Person」が検出されるか確認します。
- SNS・LINE での見え方：自分宛てに URL を送ると、写真と紹介文付きで表示されます。

---

## 3. 日々の更新

| やりたいこと | 方法 |
|---|---|
| 業績・経歴・プロフィールを更新 | **researchmap を更新するだけ**。毎週月曜 6:00 に自動反映 |
| すぐに反映したい | Actions タブ →「Build and deploy」→「Run workflow」 |
| キャッチコピーやデザインを変更 | GitHub 上で `template.html` を開き、鉛筆アイコンで編集して「Commit changes」をクリック（自動で再公開） |

**researchmap 側で整えておくと良い点**
- 一部のリンク末尾に付いている `?utm_source=chatgpt.com` はサイト上では自動で除去していますが、researchmap 上でも削除しておくときれいです。
- 「所属学協会」の学会名が空欄です。入力すれば、サイトにも項目を追加できます。

---

## 開発したアプリを載せる

アプリは researchmap に載らないため、リポジトリの `apps.json` で管理します。
今は空なので、サイトには「準備中」と表示されています。1件でも追加すると、カード形式の一覧に切り替わります。

GitHub 上で `apps.json` を開き、鉛筆アイコンで編集して「Commit changes」を押すと、1〜2分でサイトに反映されます。
Claude に「このアプリを載せて」と URL を渡してもらえれば、こちらで追加します。

```json
{
  "apps": [
    {
      "name_ja": "スピーキングテスト・アプリ",
      "name_en": "Speaking Test App",
      "description_ja": "大人数クラスで録画式スピーキングテストを実施・採点するWebアプリ。",
      "description_en": "A web app for running and scoring recorded speaking tests in large classes.",
      "year": 2025,
      "tags": ["Google Apps Script", "Speaking", "Assessment"],
      "url": "https://shintaro101-tech.github.io/speaking-test-app/",
      "paper_url": ""
    }
  ]
}
```

| 項目 | 内容 | 必須 |
|---|---|---|
| `name_ja` / `name_en` | アプリ名（日本語・英語） | どちらか一方 |
| `short_name` | カードに大きく出す短い名前（例：`Mini Talk`） | 任意 |
| `icon` | カード左上のアイコン。絵文字1つ（例：`💬`）か、`icons/` フォルダに置いた SVG・JPG・PNG ファイル（例：`icons/mini-talk.svg`、`icons/ai-alt.jpg`） | 任意 |
| `catch_ja` / `catch_en` | ひとことで伝えるキャッチコピー（太字で表示） | 任意 |
| `points_ja` / `points_en` | 特長3つ程度の短い箇条書き（✓付きで表示） | 任意 |
| `description_ja` / `description_en` | 詳しい説明。文字列のほか、行のリストにもできる（「・」で始まる行は箇条書き、1行目は太字）。キャッチコピーか箇条書きがあれば「詳しく見る」の中に畳まれる | 任意 |
| `year` | 公開・開発した年 | 任意 |
| `tags` | 技術や用途のラベル | 任意 |
| `url` | アプリのURL（「アプリを開く」ボタンになる） | 任意 |
| `paper_url` | 関連する論文や発表のURL | 任意 |
| `free` | `true` にすると「無料」ラベルを表示（省略時は表示しない） | 任意 |
| `price_ja` / `price_en` | 料金ラベルを自由な文言で表示（例：`無料（API 料金は別）`）。`free` より優先 | 任意 |
| `note_ja` / `note_en` | 「詳しく見る」の最後に灰色の枠で出す注意書き（料金・推奨ブラウザなど） | 任意 |

アプリ一覧の最後には「次のアプリを準備中」のカードが自動で表示されます。

複数載せるときは `{ ... }` を `,` で区切って並べます。上に書いたものから順に表示されます。

---

## 4. 独自ドメインを使う場合（任意・年1,500〜4,000円程度）

1. お名前.com や Cloudflare などのドメイン会社でドメインを購入します（例：`horikawa-shintaro.com`）。
2. GitHub の「Settings」→「Pages」→「Custom domain」にドメインを入力します。
3. 画面の案内に従って、ドメイン会社の管理画面で DNS を設定します。
4. 「Enforce HTTPS」にチェックを入れます。

サイト内の URL（検索用の情報やサイトマップ）は、自動で新しいドメインに切り替わります。
Search Console には新しいドメインを別途登録してください。

---

## 費用のまとめ

| 項目 | 費用 |
|---|---|
| GitHub アカウント・GitHub Pages・自動更新 | 無料 |
| Google Search Console | 無料 |
| 独自ドメイン（任意） | 年1,500〜4,000円程度 |

## 手元で試す場合（任意）

Mac のターミナルでこのフォルダに移動して、次を実行すると `site/` と `preview.html` が作られます。

```bash
python3 build.py
```
