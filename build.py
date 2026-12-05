#!/usr/bin/env python3
"""researchmap の公開APIから個人ホームページ (index.html) を生成する。

使い方:
    python3 build.py            # researchmap から最新データを取得して index.html を生成
    python3 build.py rm.json    # 保存済みの JSON から生成

業績は researchmap を正本とし、このスクリプトを再実行するだけでサイトが更新される。
プロフィール文・研究関心・業績・経歴はすべて researchmap 側で編集する。
"""
import base64
import datetime
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request

RM_ID = "shintaro-horikawa"
ORCID = "0009-0009-5615-8353"
SCHOLAR = "https://scholar.google.com/citations?user=Vjmpoe0AAAAJ"
# J-GLOBAL: kept only in the structured data (sameAs), not shown as a visible link
JGLOBAL = "https://jglobal.jst.go.jp/detail?JGLOBAL_ID=202601001444839569"
RM_URL = f"https://researchmap.jp/{RM_ID}"
# 公開URL。GitHub Actions では自動で https://<ユーザー名>.github.io/ が入る。
# 独自ドメインを使う場合は、ここを書き換えるか環境変数 SITE_URL を設定する。
SITE_URL = os.environ.get("SITE_URL", "https://example.github.io/").rstrip("/") + "/"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "homepage-builder"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def load():
    if len(sys.argv) > 1:
        return json.load(open(sys.argv[1], encoding="utf-8"))
    return json.loads(fetch(f"https://api.researchmap.jp/{RM_ID}"))


def avatar_bytes(d):
    """写真はリポジトリの photo.jpg を優先し、なければ researchmap から取得する。
    （GitHub のサーバーからは researchmap の写真を取得できないことがあるため）"""
    local = os.path.join(os.path.dirname(os.path.abspath(__file__)), "photo.jpg")
    if os.path.exists(local):
        return open(local, "rb").read()
    try:
        return fetch(d.get("image") or f"{RM_URL}/avatar.jpg")
    except Exception:
        return b""


e = html.escape


def clean_url(u):
    """chatgpt 由来などのトラッキング用クエリを除去する。"""
    p = urllib.parse.urlsplit(u)
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query) if not k.startswith("utm_")]
    return urllib.parse.urlunsplit(p._replace(query=urllib.parse.urlencode(q)))


def ja(x):
    return (x or {}).get("ja") or (x or {}).get("en") or ""


def en(x):
    return (x or {}).get("en") or (x or {}).get("ja") or ""


def bi(x, tag="span"):
    """日英2言語のテキストを、言語切替用のspanで返す。"""
    j, n = ja(x), en(x)
    if j == n:
        return e(j)
    return f'<{tag} lang="ja">{e(j)}</{tag}><{tag} lang="en">{e(n)}</{tag}>'


def t(j, n):
    return f'<span lang="ja">{j}</span><span lang="en">{n}</span>'


def ym(s):
    if not s or s.startswith("9999"):
        return ""
    return s[:7].replace("-", ".")


def period(it):
    a, b = ym(it.get("from_date")), it.get("to_date", "")
    if b.startswith("9999"):
        return f"{a} – " + t("現在", "present")
    return f"{a} – {ym(b)}" if b else a


def links(it):
    out = []
    for s in it.get("see_also", []) or []:
        u = s.get("@id", "")
        if not u.startswith("http"):
            continue
        host = urllib.parse.urlsplit(u).netloc.replace("www.", "")
        out.append(f'<a class="ext" href="{e(clean_url(u))}" target="_blank" rel="noopener">{e(host)} ↗</a>')
    return out


def badge(ja_text, en_text, kind=""):
    return f'<span class="badge {kind}">{t(ja_text, en_text)}</span>'


def entry(date, title, meta="", badges="", extra=None, desc=None):
    lk = " ".join(extra or [])
    d = ""
    if desc and (ja(desc) or en(desc)):
        d = f'<details><summary>{t("概要", "Summary")}</summary><p>{bi(desc)}</p></details>'
    return f"""<li class="entry">
  <time>{date}</time>
  <div class="body">
    <h4>{title}</h4>
    {f'<p class="meta">{meta}</p>' if meta else ''}
    {f'<div class="tags">{badges}{lk}</div>' if (badges or lk) else ''}
    {d}
  </div>
</li>"""


def split_profile(p):
    """researchmap のプロフィール欄（日英混在）を段落単位で日本語・英語に分ける。"""
    paras = [re.sub(r"<[^>]+>", "", x).strip() for x in re.split(r"</p>", ja(p))]
    paras = [x for x in paras if x]
    jp = [x for x in paras if re.search(r"[぀-ヿ一-鿿]", x)]
    enp = [x for x in paras if x not in jp]
    return jp, enp


def load_apps():
    """apps.json（開発したアプリの一覧）を読み込む。researchmap には載らない情報なのでここで管理する。"""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "apps.json")
    if not os.path.exists(path):
        return []
    return json.load(open(path, encoding="utf-8")).get("apps", [])


def render_apps(apps):
    if not apps:
        return ('<div class="apps-empty">'
                + t("<b>準備中</b>授業で使ってきたアプリを、英語教育に携わる皆さんに向けて、順次ここで公開していきます。",
                    "<b>Coming soon</b>Apps I have used in my own classes will be published here for English teachers.")
                + "</div>")
    cards = []
    for a in apps:
        name = t(e(a.get("name_ja") or a.get("name_en", "")), e(a.get("name_en") or a.get("name_ja", "")))
        short = a.get("short_name") or ""
        def rest(n):  # "Mini Talk｜日本語…" -> "日本語…" so the subtitle doesn't repeat the title
            return n[len(short):].lstrip(" ｜|:：-–") if short and n.startswith(short) else n
        sub = t(e(rest(a.get("name_ja") or a.get("name_en", ""))), e(rest(a.get("name_en") or a.get("name_ja", ""))))
        title = f'<h4>{e(short)}</h4><p class="app-sub">{sub}</p>' if short else f"<h4>{name}</h4>"
        icon = a.get("icon") or (a.get("short_name") or a.get("name_en") or "?")[:1]
        ipath = os.path.join(os.path.dirname(os.path.abspath(__file__)), icon)
        if icon.endswith(".svg") and os.path.exists(ipath):
            # inline the SVG so it follows the site's colours (incl. dark mode) and needs no extra file
            icon = re.sub(r"<!--.*?-->|<\?xml.*?\?>", "", open(ipath, encoding="utf-8").read(), flags=re.S).strip()
        elif icon.lower().endswith((".jpg", ".jpeg", ".png", ".webp")) and os.path.exists(ipath):
            # small images are embedded so the page (and preview.html) needs no extra file
            mime = "image/png" if icon.lower().endswith(".png") else "image/webp" if icon.lower().endswith(".webp") else "image/jpeg"
            b64 = base64.b64encode(open(ipath, "rb").read()).decode()
            icon = f'<img src="data:{mime};base64,{b64}" alt="" width="52" height="52">'
        else:
            icon = e(icon)
        catch = t(e(a.get("catch_ja", "")), e(a.get("catch_en") or a.get("catch_ja", ""))) if a.get("catch_ja") else ""
        pj, pe = a.get("points_ja", []), a.get("points_en") or a.get("points_ja", [])
        points = "".join(f"<li>{t(e(x), e(y))}</li>" for x, y in zip(pj, pe))
        def rich(v):
            """description can be a string, or a list where lines starting with ・ become a bullet list."""
            if isinstance(v, str):
                return e(v)
            out, items = [], []
            for line in v + [""]:
                if line.startswith("・"):
                    items.append(f"<li>{e(line[1:].strip())}</li>")
                    continue
                if items:
                    out.append(f'<ul class="app-more-list">{"".join(items)}</ul>'); items = []
                if line:
                    out.append(f"<p>{e(line)}</p>")
            return "".join(out)
        dj, de = a.get("description_ja", ""), a.get("description_en") or a.get("description_ja", "")
        desc = t(rich(dj), rich(de)) if isinstance(dj, list) else t(e(dj), e(de))
        if a.get("note_ja"):
            desc += f'<p class="app-note">{t(e(a["note_ja"]), e(a.get("note_en") or a["note_ja"]))}</p>'
        is_rich = isinstance(dj, list)
        if a.get("price_ja"):  # custom price label, e.g. "無料（API 料金は別）"
            free = badge(e(a["price_ja"]), e(a.get("price_en") or a["price_ja"]), "strong")
        else:
            free = badge("無料", "Free", "strong") if a.get("free") is True else ""
        tags = "".join(f'<span class="badge">{e(x)}</span>' for x in a.get("tags", []))
        url = a.get("url", "")
        link = (f'<a class="app-btn" href="{e(url)}" target="_blank" rel="noopener">'
                + t("アプリを開く", "Open app") + " ↗</a>") if url else ""
        paper = a.get("paper_url", "")
        if paper:
            link += (f' <a class="ext" href="{e(paper)}" target="_blank" rel="noopener">'
                     + t("関連論文", "Related paper") + " ↗</a>")
        # with catch/points the long description is folded away; without them it stays visible
        body = (f'<p class="app-catch">{catch}</p>' if catch else "") + \
               (f'<ul class="app-points">{points}</ul>' if points else "")
        more = (f'<details class="app-more"><summary>{t("詳しく見る", "More details")}</summary>'
                + (f'<div class="app-more-body">{desc}</div>' if is_rich else f'<p>{desc}</p>')
                + f'{f"<div class=tags>{tags}</div>" if tags else ""}</details>') if body else \
               (f'<p class="app-desc">{desc}</p>' + (f'<div class="tags">{tags}</div>' if tags else ""))
        cards.append(f"""<li class="app">
  <div class="app-head"><span class="app-icon" aria-hidden="true">{icon}</span>
    <div class="app-title">{title}</div></div>
  <div class="app-meta">{free}<span class="app-year">{e(str(a.get("year", "")))}</span></div>
  {body}
  {more}
  {f'<div class="app-actions">{link}</div>' if link else ''}
</li>""")
    cards.append('<li class="app app-next" aria-label="' + "More apps coming" + '">'
                 '<span class="app-plus" aria-hidden="true">＋</span>'
                 + t("<b>次のアプリを準備中</b>授業で使ってきたアプリを、順次ここに追加していきます。",
                     "<b>More apps on the way</b>Apps from my own classes will be added here over time.")
                 + "</li>")
    return f'<ul class="apps">{"".join(cards)}</ul>'


def build(d, avatar_src):
    g = {x["@type"]: x.get("items", []) for x in d["@graph"]}
    name_ja = ja(d["family_name"]) + " " + ja(d["given_name"])
    name_en = en(d["given_name"]) + " " + en(d["family_name"])
    kana = d["family_name"].get("ja-Kana", "") + " " + d["given_name"].get("ja-Kana", "")
    aff = d["affiliations"][0] if d.get("affiliations") else {}
    deg = d["degrees"][0] if d.get("degrees") else {}
    jp, enp = split_profile(d.get("profile"))
    lead_ja, lead_en = jp[0] if jp else "", enp[0] if enp else ""

    # 現職（終了日が「現在」の経歴）
    current = [x for x in g.get("research_experience", []) if x.get("to_date", "").startswith("9999")]
    roles = "".join(f"<li>{bi(x.get('job'))}<small>{bi(x.get('affiliation'))}</small></li>" for x in current)

    interests = "".join(f"<li>{bi(x['keyword'])}</li>" for x in g.get("research_interests", []))

    # 論文
    papers = []
    for x in sorted(g.get("published_papers", []), key=lambda i: i.get("publication_date", ""), reverse=True):
        b = ""
        if x.get("referee"):
            b += badge("査読あり", "Peer-reviewed", "strong")
        if x.get("published_paper_type") == "master_thesis":
            b += badge("修士論文", "Master's thesis")
        if x.get("invited"):
            b += badge("招待", "Invited")
        papers.append(entry(ym(x.get("publication_date")), bi(x["paper_title"]),
                            bi(x.get("publication_name")), b, links(x), x.get("description")))
    for x in sorted(g.get("misc", []), key=lambda i: i.get("publication_date", ""), reverse=True):
        b = badge("寄稿", "Article") + (badge("依頼", "Invited") if x.get("invited") else "")
        meta = bi(x.get("publication_name")) + (" · " + bi(x.get("publisher")) if x.get("publisher") else "")
        papers.append(entry(ym(x.get("publication_date")), bi(x["paper_title"]), meta, b, links(x), x.get("description")))

    books = []
    for x in sorted(g.get("books_etc", []), key=lambda i: i.get("publication_date", ""), reverse=True):
        b = badge("検定教科書", "MEXT textbook") if x.get("book_type") == "textbook" else badge("指導書", "Teacher's manual")
        books.append(entry(ym(x.get("publication_date")), bi(x["book_title"]), bi(x.get("publisher")), b,
                           links(x)[:1], x.get("description")))

    pres = []
    kinds = {"poster_presentation": ("ポスター", "Poster"), "oral_presentation": ("口頭", "Oral"),
             "invited_oral_presentation": ("招待講演", "Invited talk")}
    for x in sorted(g.get("presentations", []), key=lambda i: i.get("publication_date", ""), reverse=True):
        k = kinds.get(x.get("presentation_type"), ("発表", "Talk"))
        b = badge(*k, "strong" if "invited" in x.get("presentation_type", "") else "")
        meta = bi(x.get("event")) + (" · " + bi(x.get("location")) if x.get("location") else "")
        pres.append(entry(ym(x.get("publication_date")), bi(x["presentation_title"]), meta, b, links(x), x.get("description")))

    proj = []
    for x in g.get("research_projects", []):
        meta = bi(x.get("offer_organization")) + " · " + bi(x.get("system_name"))
        proj.append(entry(period(x), bi(x["research_project_title"]), meta, badge("助成", "Grant", "strong"),
                          links(x), x.get("description")))
    for x in g.get("social_contribution", []):
        meta = bi(x.get("event")) + (" · " + bi(x.get("location")) if x.get("location") else "")
        proj.append(entry(period(x) if x.get("from_date") else "", bi(x["social_contribution_title"]), meta, "",
                          links(x), x.get("description")))

    apps_html = render_apps(load_apps())

    media = []
    for x in g.get("media_coverage", []):
        media.append(entry(ym(x.get("publication_date")), bi(x["media_coverage_title"]), bi(x.get("publisher")),
                           "", links(x), x.get("description")))

    career = "".join(
        f'<li><time>{period(x)}</time><div><b>{bi(x.get("job"))}</b><span>{bi(x.get("affiliation"))}</span></div></li>'
        for x in sorted(g.get("research_experience", []), key=lambda i: i.get("from_date", ""), reverse=True))
    edu = "".join(
        f'<li><time>{period(x)}</time><div><b>{bi(x.get("affiliation"))}</b><span>{bi(x.get("department"))}</span></div></li>'
        for x in g.get("education", []))

    creds = "".join(
        f'<li><time>{ym(x.get("from_date"))}</time><div><b>{bi(x.get("other_title"))}</b></div></li>'
        for x in sorted(g.get("others", []), key=lambda i: i.get("from_date", ""), reverse=True))

    counts = [
        (len(g.get("published_papers", [])), "論文", "Papers"),
        (len(g.get("presentations", [])), "学会・研究発表", "Presentations"),
        (len(g.get("books_etc", [])), "教科書・指導書", "Textbooks"),
        (len(g.get("social_contribution", [])), "研修講師・社会貢献", "Outreach"),
    ]
    stats = "".join(f'<li><b>{n}</b>{t(a, b)}</li>' for n, a, b in counts)

    today = datetime.date.today().isoformat()
    av = avatar_src
    profile_ja = "".join(f"<p>{e(p)}</p>" for p in jp[1:])
    profile_en = "".join(f"<p>{e(p)}</p>" for p in enp[1:])

    def section(id_, ja_h, en_h, inner, note=""):
        return f"""<section id="{id_}">
  <h3>{t(ja_h, en_h)}</h3>{note}
  {inner}
</section>"""

    meta = {
        "name_ja": name_ja, "name_en": name_en,
        "job_ja": ja(aff.get("job")), "job_en": en(aff.get("job")),
        "aff_ja": ja(aff.get("affiliation")), "aff_en": en(aff.get("affiliation")),
        "alumni": [en(x.get("affiliation")) for x in g.get("education", [])],
        "interests": [en(x["keyword"]) for x in g.get("research_interests", [])],
        "lead_ja": lead_ja, "today": today,
    }
    return meta, render(TEMPLATE,
        name_ja=e(name_ja), name_en=e(name_en), kana=e(kana),
        page_title=e(page_title({"name_ja": name_ja, "name_en": name_en})),
        title=e(name_en), avatar=av,
        aff=bi(aff.get("affiliation")), job=bi(aff.get("job")),
        deg=bi(deg.get("degree")), deg_inst=bi(deg.get("degree_institution")),
        lead=t(e(lead_ja), e(lead_en)),
        profile=f'<div lang="ja">{profile_ja}</div><div lang="en">{profile_en}</div>',
        roles=roles, interests=interests, stats=stats,
        t_about=t("研究紹介", "About"), t_pub=t("論文", "Papers"), t_pres=t("発表", "Talks"),
        t_books=t("教科書", "Textbooks"), t_out=t("社会貢献", "Outreach"),
        t_media=t("メディア", "Media"), t_career=t("経歴", "Career"), t_apps=t("アプリ", "Apps"),
        rm=RM_URL, orcid=ORCID, scholar=SCHOLAR, today=today,
        sections="\n".join([
            section("apps", "英語教育アプリ", "Apps for English Teachers", apps_html,
                    '<p class="section-note">' + t("授業実践から生まれた教育用Webアプリを、英語教育に携わる方に向けて公開しています。どうぞご自由にお使いください。",
                                                    "Web apps for English teachers, built from my own classroom practice. Feel free to use them in your classes.") + "</p>"),
            section("publications", "論文・寄稿", "Publications", f'<ol class="list">{"".join(papers)}</ol>'),
            section("presentations", "研究発表", "Presentations", f'<ol class="list">{"".join(pres)}</ol>'),
            section("textbooks", "教科書・指導書", "Textbooks", f'<ol class="list">{"".join(books)}</ol>'),
            section("outreach", "プロジェクト・研修講師・社会貢献", "Projects & Outreach",
                    f'<ol class="list">{"".join(proj)}</ol>'),
            section("media", "メディア掲載", "Media", f'<ol class="list">{"".join(media)}</ol>'),
            section("career", "経歴", "Career",
                    f'<div class="cols"><div><h4 class="sub">{t("職歴", "Experience")}</h4><ol class="tl">{career}</ol></div>'
                    f'<div><h4 class="sub">{t("学歴", "Education")}</h4><ol class="tl">{edu}</ol>'
                    f'<h4 class="sub">{t("資格・認定", "Credentials")}</h4><ol class="tl">{creds}</ol></div></div>'),
        ]),
    )


def render(tpl, **kw):
    for k, v in kw.items():
        tpl = tpl.replace("{{" + k + "}}", str(v))
    return tpl


def page_title(m):
    """Title shown in search results and browser tabs."""
    return f"{m['name_ja'].replace(' ', '')}公式ページ / {m['name_en']} Official Portfolio"


def head_extras(m):
    """検索エンジン・SNS向けの情報（構造化データ、OGP、canonical）。"""
    desc = (f"{m['name_ja']}（{m['name_en']}）のホームページ。{m['aff_ja']} {m['job_ja']}。"
            "英語教育・教育テクノロジー、AIを活用したコミュニカティブ・ランゲージ・ティーチング（AI-Enhanced CLT）を研究。")
    photo = SITE_URL + "photo.jpg"
    person = {
        "@context": "https://schema.org",
        "@type": "Person",
        "name": m["name_ja"],
        "alternateName": m["name_en"],
        "url": SITE_URL,
        "image": photo,
        "jobTitle": [m["job_ja"], m["job_en"]],
        "worksFor": {"@type": "Organization", "name": m["aff_ja"], "alternateName": m["aff_en"]},
        "alumniOf": [{"@type": "CollegeOrUniversity", "name": n} for n in m["alumni"]],
        "knowsAbout": m["interests"],
        "description": m["lead_ja"],
        "identifier": {"@type": "PropertyValue", "propertyID": "ORCID", "value": ORCID},
        "sameAs": [RM_URL, f"https://orcid.org/{ORCID}", SCHOLAR, JGLOBAL],
    }
    ld = json.dumps(person, ensure_ascii=False, indent=2).replace("</", "<\\/")
    a = e
    return f"""<meta name="description" content="{a(desc)}">
<link rel="canonical" href="{a(SITE_URL)}">
<meta property="og:type" content="profile">
<meta property="og:title" content="{a(page_title(m))}">
<meta property="og:description" content="{a(desc)}">
<meta property="og:url" content="{a(SITE_URL)}">
<meta property="og:image" content="{a(photo)}">
<meta property="og:locale" content="ja_JP">
<meta property="og:locale:alternate" content="en_US">
<meta property="profile:first_name" content="{a(m['name_en'].split()[0])}">
<meta property="profile:last_name" content="{a(m['name_en'].split()[-1])}">
<meta name="twitter:card" content="summary">
<link rel="icon" href="photo.jpg">
<script type="application/ld+json">
{ld}
</script>
"""


HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = open(f"{HERE}/template.html", encoding="utf-8").read()

if __name__ == "__main__":
    data = load()
    photo = avatar_bytes(data)

    # preview.html: Claude Artifact 用のプレビュー（写真を埋め込み）
    uri = "data:image/jpeg;base64," + base64.b64encode(photo).decode() if photo else ""
    _, preview = build(data, uri)
    open(f"{HERE}/preview.html", "w", encoding="utf-8").write(preview)

    # site/: GitHub Pages に公開する一式
    meta, page = build(data, "photo.jpg")
    head, body = page.split('<div class="site"', 1)
    out = f"{HERE}/site"
    os.makedirs(out, exist_ok=True)
    full = ('<!doctype html>\n<html lang="ja">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            + head.strip() + "\n" + head_extras(meta)
            + '</head>\n<body>\n<div class="site"' + body + '\n</body>\n</html>\n')
    open(f"{out}/index.html", "w", encoding="utf-8").write(full)
    if photo:
        open(f"{out}/photo.jpg", "wb").write(photo)
    open(f"{out}/sitemap.xml", "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f'  <url><loc>{SITE_URL}</loc><lastmod>{meta["today"]}</lastmod></url>\n'
        '</urlset>\n')
    open(f"{out}/robots.txt", "w", encoding="utf-8").write(
        f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}sitemap.xml\n")
    # Google Search Console の確認用ファイル（google*.html）があれば一緒に公開する
    for f in os.listdir(HERE):
        if f.startswith("google") and f.endswith(".html"):
            open(f"{out}/{f}", "w", encoding="utf-8").write(open(f"{HERE}/{f}", encoding="utf-8").read())
    print(f"wrote preview.html and site/ for {SITE_URL}")
