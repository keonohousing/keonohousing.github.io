#!/usr/bin/env python3
"""검색엔진(네이버·구글)용 페이지 만들기.

data/site.json 을 읽어서
  1) index.html 의 <div id="root"> 안에 회사 소개·사례 목록을 글자로 미리 넣고
  2) 시공 사례·완공 사례·기획모델마다 따로 주소가 있는 페이지(ongoing/, works/, models/)를 만들고
  3) sitemap.xml 에 모든 주소를 적습니다.

홈페이지 내용을 관리 화면(Pages CMS)에서 저장하면 GitHub Actions 가 이 파일을 자동으로 실행합니다.
직접 실행: python3 tools/build_pages.py
"""
import datetime
import hashlib
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://keonohousing.github.io"
KINDS = ["ongoing", "works", "models"]
NAME = {"ongoing": "시공 사례", "works": "완공 사례", "models": "기획모델"}
HOME_ANCHOR = {"ongoing": "build", "works": "works", "models": "models"}
START, END = "<!--SEO-START-->", "<!--SEO-END-->"

e = lambda s: html.escape(str(s or ""), quote=True)


def img(u):
    u = str(u or "").lstrip("/")
    return u if re.fullmatch(r"images/[^\s\"'<>]+", u) else ""


def tel(p):
    return re.sub(r"[^0-9+]", "", str(p or ""))


def meta_line(w, k):
    return " · ".join(x for x in [w.get("kind"), w.get("area"), w.get("stage") if k == "ongoing" else w.get("year")] if x)


def plain(d):
    """설명에서 줄머리 기호를 빼고 한 줄로."""
    lines = [re.sub(r"^\s*[·•-]\s*", "", l).strip() for l in str(d or "").split("\n")]
    return " ".join(l for l in lines if l)


def cut(s, n):
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def seo_desc(s, d, limit=80):
    """검색용 설명: 전화번호까지 합쳐 80자(네이버 권장) 이내. 길면 낱말 단위로 자릅니다."""
    tail = f" 건오건축 {d.get('phone') or ''}".rstrip()
    room = limit - len(tail)
    if len(s) > room:
        s = s[: room - 1]
        s = (s.rsplit(" ", 1)[0] if " " in s else s).rstrip(" ·,.") + "…"
    return s + tail


def slugs(items, k):
    """사례마다 바뀌지 않는 주소 이름. 대표 사진 파일명(예 geochang-01.jpg → geochang)을 쓰고, 없으면 제목으로 만듭니다."""
    out, used = [], set()
    for w in items:
        p = next((img(x) for x in w.get("photos") or [] if img(x)), "")
        m = re.match(r"images/([a-z][a-z0-9]*)", p.lower())
        s = m.group(1) if m else "c" + hashlib.sha1(str(w.get("t", "")).encode()).hexdigest()[:6]
        base, n = s, 2
        while s in used:
            s, n = f"{base}-{n}", n + 1
        used.add(s)
        out.append(s)
    return out


CSS = """*{box-sizing:border-box}body{margin:0;background:#fff;color:#1c1a18;font:400 17px/1.75 "Noto Sans KR",system-ui,sans-serif;word-break:keep-all}
a{color:inherit}.wrap{max-width:960px;margin:0 auto;padding:0 18px}
header{position:sticky;top:0;background:#fff;border-bottom:1px solid #e2ddd6;z-index:5}header .wrap{display:flex;align-items:center;gap:12px;flex-wrap:wrap;padding-top:10px;padding-bottom:10px}
.logo{font-weight:900;font-size:1.25rem;text-decoration:none;color:#2a385f;margin-right:auto}.logo small{display:block;font-size:.7rem;letter-spacing:.12em;font-weight:700;color:#9c5f28}
nav a{padding:8px 10px;text-decoration:none;font-weight:700}
main{padding:28px 0 56px}.crumb{color:#57514b;margin:0 0 .6rem}h1{font-size:clamp(1.7rem,4vw,2.4rem);line-height:1.3;margin:.2rem 0 1rem}h2{font-size:1.4rem;margin:2.2rem 0 .8rem}
.bd{display:inline-block;font-weight:700;font-size:.85rem;padding:3px 12px;border-radius:20px;background:#9c5f28;color:#fff}.bd.ongoing{background:#2a385f}
dl.spec{display:flex;flex-wrap:wrap;gap:8px 28px;margin:1rem 0;padding:16px 20px;background:#f3f1ee;border-radius:12px}dl.spec div{display:flex;gap:8px}dl.spec dt{color:#57514b}dl.spec dd{margin:0;font-weight:700}
table{width:100%;border-collapse:collapse;border-top:2px solid #1c1a18}th,td{padding:10px 12px;border-bottom:1px solid #e2ddd6;text-align:left;vertical-align:top}th{width:8em;background:#f3f1ee;white-space:nowrap}
.desc p{margin:0 0 .6rem;font-size:1.06rem}.desc ul{padding-left:1.2em}
.gal{display:grid;gap:14px}figure{margin:0}figure img{width:100%;height:auto;display:block;border-radius:12px;background:#f3f1ee}figcaption{color:#57514b;font-size:.95rem;margin-top:4px}
.btn{display:inline-flex;align-items:center;justify-content:center;min-height:56px;padding:0 1.4em;border-radius:12px;font-weight:700;text-decoration:none;border:2px solid #2a385f;margin:6px 8px 0 0}.call{background:#2a385f;color:#fff}
.cta{margin:1.6rem 0;padding:20px;border-radius:14px;background:#f3f1ee}.cta p{margin:0 0 .4rem;font-weight:700}
.list{list-style:none;padding:0;margin:0;border-top:2px solid #1c1a18}.list li{border-bottom:1px solid #e2ddd6}.list a{display:block;padding:12px 4px;text-decoration:none}.list b{display:block}.list small{color:#9c5f28;font-weight:700}
footer{background:#2a385f;color:#d8d3cc;padding:28px 0;font-size:.95rem}footer b{color:#fff}
@media(prefers-color-scheme:dark){body,header{background:#151412;color:#f2eee9}header{border-color:#34302b}.logo{color:#c9d3ef}dl.spec,.cta,th{background:#1e1c19}dl.spec dt,.crumb,figcaption{color:#bdb5ac}.btn{border-color:#5b7fd6}.call{background:#2a385f}}"""


def head(title, desc, url, image):
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta property="og:type" content="article"><meta property="og:site_name" content="건오건축">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(url)}">{f'<meta property="og:image" content="{e(image)}">' if image else ''}
<link rel="canonical" href="{e(url)}">
<link rel="icon" href="/favicon.ico" sizes="any"><link rel="icon" type="image/png" sizes="192x192" href="/favicon.png"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;700;900&display=swap">
<style>{CSS}</style>
</head>
<body>
<header><div class="wrap"><a class="logo" href="/">건오건축<small>KEON O HOUSING</small></a>
<nav><a href="/ongoing/">시공 사례</a><a href="/works/">완공 사례</a><a href="/models/">기획모델</a><a href="/#contact">오시는 길</a></nav></div></header>
"""


def foot(d):
    ph = tel(d.get("phone"))
    return f"""<footer><div class="wrap"><b>{e(d.get('name'))}</b> · {e(d.get('address'))}<br>대표번호 <a href="tel:{e(ph)}">{e(d.get('phone'))}</a>{' · 영업시간 ' + e(d.get('hours')) if d.get('hours') else ''}{f'<br><a href="{e(d["blog"])}">네이버 블로그</a>' if str(d.get('blog','')).startswith('https://') else ''}</div></footer>
</body>
</html>
"""


def cta(d):
    ph = tel(d.get("phone"))
    return f"""<div class="cta"><p>비슷한 집을 생각하고 계신가요? 편하게 상담하세요.</p>
<a class="btn call" href="tel:{e(ph)}">전화 상담 {e(d.get('phone'))}</a><a class="btn" href="/">건오건축 홈페이지</a></div>"""


def detail(d, k, i, w, slug, sl):
    items = d[k]
    url = f"{SITE}/{k}/{slug}.html"
    photos = [img(p) for p in w.get("photos") or []]
    caps = w.get("caps") or []
    first = next((p for p in photos if p), "")
    title = f"{w.get('t')} | 건오건축 {NAME[k]}"
    desc = seo_desc(" · ".join(x for x in [meta_line(w, k), plain(w.get("d"))] if x), d)
    lines = str(w.get("d") or "").split("\n")
    tx = [l.strip() for l in lines if l.strip() and not re.match(r"^\s*[·•-]", l)]
    bu = [re.sub(r"^\s*[·•-]\s*", "", l).strip() for l in lines if re.match(r"^\s*[·•-]", l)]
    rows = []
    for lab, val in [("종류", w.get("kind")), ("면적" if k == "models" else "지역", w.get("area")), ("구성", w.get("rooms")),
                     ("공사 시기" if k == "ongoing" else "완공", w.get("stage") if k == "ongoing" else w.get("year"))]:
        if val:
            rows.append(f"<div><dt>{e(lab)}</dt><dd>{e(val)}</dd></div>")
    specs = w.get("specs") or []
    spec_html = ""
    if specs:
        trs = []
        for s in specs:
            sub = "".join(f"<br>{e(x.get('k'))} {e(x.get('v'))}" for x in s.get("sub") or [])
            trs.append(f"<tr><th scope=\"row\">{e(s.get('k'))}</th><td>{e(s.get('v'))}{sub}</td></tr>")
        spec_html = f"<h2>기본 사양</h2><table><tbody>{''.join(trs)}</tbody></table>"
    figs = []
    for j, p in enumerate(photos):
        if not p:
            continue
        c = caps[j] if j < len(caps) else ""
        alt = f"{w.get('t')} {c or '사진 ' + str(j + 1)}"
        figs.append(f'<figure><img src="/{e(p)}" alt="{e(alt)}" loading="lazy">{f"<figcaption>{e(c)}</figcaption>" if c else ""}</figure>')
    others = [f'<li><a href="/{k}/{sl[n]}.html"><b>{e(x.get("t"))}</b><small>{e(meta_line(x, k))}</small></a></li>'
              for n, x in enumerate(items) if n != i]
    note = '<p style="color:#57514b;font-size:.95rem">외관·실내 이미지는 이해를 돕기 위한 예시입니다. 평면과 면적은 대지 조건, 법규, 요청에 따라 달라질 수 있습니다.</p>' if k == "models" else ""
    return head(title, desc, url, f"{SITE}/{first}" if first else "") + f"""<main><div class="wrap">
<p class="crumb"><a href="/">처음</a> › <a href="/{k}/">{NAME[k]}</a></p>
<span class="bd {k}">{NAME[k]}</span>
<h1>{e(w.get('t'))}</h1>
{f'<dl class="spec">{"".join(rows)}</dl>' if rows else ''}
<div class="desc">{''.join(f'<p>{e(l)}</p>' for l in tx)}{f'<ul>{"".join(f"<li>{e(b)}</li>" for b in bu)}</ul>' if bu else ''}</div>
{spec_html}
<h2>{'이미지' if k == 'models' else '현장 사진'} {len(figs)}장</h2>
<div class="gal">{''.join(figs)}</div>
{note}
<p><a class="btn" href="/#view-{k}-{i}">홈페이지에서 크게 보기</a></p>
{cta(d)}
{f'<h2>다른 {NAME[k]}</h2><ul class="list">{"".join(others)}</ul>' if others else ''}
</div></main>
""" + foot(d)


def list_page(d, k, sl):
    items = d[k]
    url = f"{SITE}/{k}/"
    lead = {"ongoing": "기초부터 마감까지, 집이 지어지는 과정을 현장별로 정리했습니다.",
            "works": "건오건축이 설계·시공한 집과 건물의 완공 모습입니다.",
            "models": "건오건축이 미리 기획한 표준 모델입니다. 외관·실내 이미지와 평면도, 기본 사양을 볼 수 있습니다."}[k]
    first = next((img(p) for w in items for p in (w.get("photos") or []) if img(p)), "")
    lis = []
    for n, w in enumerate(items):
        p = next((img(x) for x in w.get("photos") or [] if img(x)), "")
        th = f'<img src="/{e(p)}" alt="" loading="lazy" style="width:120px;aspect-ratio:4/3;object-fit:cover;border-radius:8px;float:right;margin-left:12px">' if p else ""
        lis.append(f'<li><a href="/{k}/{sl[n]}.html">{th}<b>{e(w.get("t"))}</b><small>{e(meta_line(w, k))}</small><br>{e(cut(plain(w.get("d")), 90))}<span style="clear:both;display:block"></span></a></li>')
    return head(f"{NAME[k]} | 건오건축 대구 목조주택·철골주택", seo_desc(lead + ("" if k == "models" else " 대구·경북·경남·부산"), d), url,
                f"{SITE}/{first}" if first else "") + f"""<main><div class="wrap">
<p class="crumb"><a href="/">처음</a> › {NAME[k]}</p>
<h1>건오건축 {NAME[k]}</h1><p>{e(lead)}</p>
<ul class="list">{''.join(lis) or '<li style="padding:12px 4px">준비 중입니다.</li>'}</ul>
{cta(d)}
</div></main>
""" + foot(d)


def index_block(d, S):
    """index.html 안에 미리 넣는 글자 내용 (스크립트가 실행되면 화면은 원래 디자인으로 바뀝니다)."""
    ph = tel(d.get("phone"))
    secs = []
    for k in KINDS:
        if not d.get(k):
            continue
        li = "".join(f'<li><a href="/{k}/{S[k][n]}.html">{e(w.get("t"))}</a> — {e(meta_line(w, k))}</li>' for n, w in enumerate(d[k]))
        secs.append(f'<h2><a href="/{k}/">{NAME[k]}</a></h2><ul>{li}</ul>')
    return f"""{START}
<div style="max-width:960px;margin:0 auto;padding:40px 18px;line-height:1.8">
<p style="color:#9c5f28;font-weight:700">{e(d.get('tag'))}</p>
<h1>{e(d.get('name'))} — {e(str(d.get('title','')).replace(chr(10), ' '))}</h1>
<p>{e(d.get('intro'))}</p>
<p><a href="tel:{e(ph)}">대표번호 {e(d.get('phone'))}</a> · {e(d.get('address'))}{' · 영업시간 ' + e(d.get('hours')) if d.get('hours') else ''}</p>
<h2>시공 분야</h2><ul>{''.join(f"<li><b>{e(s.get('t'))}</b> — {e(s.get('d'))}</li>" for s in d.get('services') or [])}</ul>
{''.join(secs)}
<h2>진행 과정</h2><ol>{''.join(f"<li><b>{e(s.get('t'))}</b> — {e(s.get('d'))}</li>" for s in d.get('steps') or [])}</ol>
</div>
{END}"""


def main():
    d = json.loads((ROOT / "data/site.json").read_text(encoding="utf-8"))
    S = {k: slugs(d.get(k) or [], k) for k in KINDS}
    urls = [f"{SITE}/"]
    for k in KINDS:
        folder = ROOT / k
        folder.mkdir(exist_ok=True)
        for old in folder.glob("*.html"):
            old.unlink()
        items = d.get(k) or []
        d[k] = items
        (folder / "index.html").write_text(list_page(d, k, S[k]), encoding="utf-8")
        urls.append(f"{SITE}/{k}/")
        for i, w in enumerate(items):
            (folder / f"{S[k][i]}.html").write_text(detail(d, k, i, w, S[k][i], S[k]), encoding="utf-8")
            urls.append(f"{SITE}/{k}/{S[k][i]}.html")

    idx = ROOT / "index.html"
    src = idx.read_text(encoding="utf-8")
    block = index_block(d, S)
    if START in src:
        src = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda m: block, src, flags=re.S)
    else:
        src, n = re.subn(r'(<div id="root">).*?(</div>\s*<noscript>)', lambda m: m.group(1) + block + m.group(2), src, count=1, flags=re.S)
        if not n:
            raise SystemExit('index.html 에서 <div id="root"> 를 찾지 못했습니다.')
    idx.write_text(src, encoding="utf-8")

    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date().isoformat()
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += [f"  <url><loc>{u}</loc><lastmod>{today}</lastmod></url>" for u in urls]
    sm.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(sm) + "\n", encoding="utf-8")
    print(f"페이지 {len(urls)}개 만들었습니다.")


if __name__ == "__main__":
    main()
