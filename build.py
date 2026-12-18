"""Build www.shpark.org from the BOM Lab publication data.

The publication list is not edited here. It is the BOM Lab site's
publications.json, shared by both sites; this script only lays it out.

    python3 -I build.py --pubs https://bom.ajou.ac.kr/publications.json \
        --coauthors coauthors.json \
        --media-origin https://bom.ajou.ac.kr --media-dir _site/images/pubs \
        --out _site/index.html

With --media-origin, the teaser images and videos are downloaded from the BOM
Lab site into --media-dir, so the built site does not depend on BOM's paths.
"""
import argparse
import html
import json
import re
import urllib.request
from pathlib import Path

ME = "Seong Hyeon Park"
EMAIL = "seonghyp@ajou.ac.kr"
SCHOLAR = "https://scholar.google.com/citations?user=ZRKX9B0AAAAJ"
BOM = "https://bom.ajou.ac.kr/"
AAIG = "https://ajouaigroup.github.io/"
CV = "seong-hyeon-park-cv.pdf"
DEPT = "https://sw.ajou.ac.kr/sw/faculty/professor02.do"
SHIN = "https://alinlab.kaist.ac.kr/shin.html"
CHOI = "https://adr.snu.ac.kr/faculty"

# Shown in small type under the links, not as part of the introduction.
LAB_NOTE = (f'This is my personal page. For more about the lab, including openings for prospective students, '
            f'please visit the <a href="{BOM}">BOM Lab website</a>.')

BIO = [
    f'I am an Assistant Professor in the <a href="{DEPT}">Department of Software</a> at Ajou University, '
    f'where I lead the <a href="{BOM}">Body, Object, and Motion (BOM) Lab</a>. '
    f'I am also a member of the <a href="{AAIG}">Ajou AI Group (AAIG)</a>.',
    "My research focuses on efficient algorithms for robot learning and computer vision in high-dimensional "
    "settings. Specifically, I work on learning control policies for dexterous, high-degree-of-freedom robotic "
    "hands, reconstructing dynamic scenes in 3D and 4D, and estimating motion from video. The common thread is "
    "understanding how bodies and objects move, and doing so efficiently enough to scale to real-world systems.",
    f'I received my Ph.D. from KAIST, where I was advised by <a href="{SHIN}">Jinwoo Shin</a>. I was also a '
    "Visiting Scholar at the Global AI Frontier Lab at New York University. Before my Ph.D., I worked with "
    f'<a href="{CHOI}">Jun-Won Choi</a> on motion prediction for vehicles and pedestrians.',
]

# Papers whose `year` is at least this go under "Recent Papers" with their
# figure or video; the rest go to the text list below.
RECENT_SINCE = 2026

# Marks equal advising (the BOM Lab site uses the same sign).
ADVISING_MARK = "&sect;"

LINK_ORDER = [("project", "project page"), ("arxiv", "arXiv"), ("page", "paper"),
              ("pdf", "pdf"), ("code", "code"), ("doi", "DOI")]

e = html.escape


def venue_line(p):
    """'ICLR, 2027' style: the short name and year inside the venue's parentheses.

    `venueLabel` (from overrides.json) replaces the short name on this site only;
    `note` (also from overrides.json, HTML) is added after it in parentheses.
    `awardNote` (overrides.json) follows the award in parentheses.
    """
    if p.get("venueLabel"):
        short, year = p["venueLabel"], p["year"]
    elif p["type"] == "preprint":
        short, year = "arXiv", p["year"]
    elif p["type"] == "workshop":
        short, year = p["venue"], None
    else:
        m = re.search(r"\(([^()]*?)(?:\s+(\d{4}))?\)\s*$", p["venue"])
        short, year = (m.group(1), m.group(2) or p["year"]) if m else (p["venue"], p["year"])
    s = f"<em>{e(short)}</em>" + (f", {year}" if year else "")
    if p.get("note"):
        s += f" ({p['note']})"
    if p.get("award"):
        s += f' <span class="award">{e(p["award"])}</span>'
        if p.get("awardNote"):
            s += f' ({e(p["awardNote"])})'
    return s


def links(p):
    out = []
    for key, label in LINK_ORDER:
        if p.get(key):
            url = p[key] if key != "doi" or p[key].startswith("http") else f"https://doi.org/{p[key]}"
            out.append((label, url))
    return out


def authors(p, coauthors):
    eq = set(p.get("equalContrib", []))
    adv = set(p.get("equalAdvising", []))
    out = []
    for i, a in enumerate(p["authors"]):
        star = ("*" if i in eq else "") + (ADVISING_MARK if i in adv else "")
        if a == ME:
            out.append(f"<strong>{e(a)}</strong>{star}")
        elif a in coauthors:
            out.append(f'<a href="{coauthors[a]}">{e(a)}</a>{star}')
        else:
            out.append(f"{e(a)}{star}")
    return ", ".join(out)


def media(p, base):
    t = p.get("teaser")
    if not t:
        return ""
    src = f'{base}/{t["src"].rsplit("/", 1)[-1]}'
    alt = e(t.get("alt", ""))
    if t["kind"] == "video":
        poster = f'{base}/{t["poster"].rsplit("/", 1)[-1]}'
        return (f'<video src="{src}" poster="{poster}" autoplay muted loop playsinline '
                f'aria-label="{alt}"></video>')
    return f'<img src="{src}" alt="{alt}" loading="lazy">'


def entry_block(p, coauthors, base, recent):
    ls = links(p)
    title_url = ls[0][1] if ls else "#"
    link_html = " / ".join(f'<a href="{u}">{e(n)}</a>' for n, u in ls)
    body = f"""<a class="title" href="{title_url}">{e(p['title'])}</a>
    <div class="authors">{authors(p, coauthors)}</div>
    <div class="venue">{venue_line(p)}</div>
    <div class="links">{link_html}</div>"""
    if recent:
        return f"""<div class="paper">
  <div class="media">{media(p, base)}</div>
  <div>
    {body}
  </div>
</div>"""
    return f"<li>\n    {body}\n</li>"


CSS = """
* { box-sizing: border-box; }
body { margin: 0; background: #fff; color: #1d1d1d;
  font: 15px/1.6 "Helvetica Neue", Helvetica, Arial, sans-serif; }
a { color: #1a64b8; text-decoration: none; }
a:hover { text-decoration: underline; }
.page { max-width: 940px; margin: 0 auto; padding: 48px 20px 56px; }
.intro { display: grid; grid-template-columns: 1fr 216px; gap: 44px; align-items: center; }
.intro h1 { font-size: 30px; font-weight: 400; text-align: center; margin: 0 0 18px; }
.intro p { margin: 0 0 12px; }
.contact { text-align: center; margin-top: 18px; }
.contact a { white-space: nowrap; }
.intro .lab-note { text-align: center; margin: 6px 0 0; font-size: 13.5px; color: #666; }
.portrait img { width: 216px; height: 288px; object-fit: cover; border-radius: 4px;
  border: 1px solid #e6e6e6; display: block; }
h2 { font-size: 21px; font-weight: 400; margin: 44px 0 6px; }
.lead { margin: 0 0 8px; color: #555; }
.paper { display: grid; grid-template-columns: 210px 1fr; gap: 28px; align-items: center; padding: 18px 0; }
.paper img, .paper video { width: 100%; display: block; border-radius: 3px; border: 1px solid #eee; background: #fff; }
.title { font-weight: 700; font-size: 15.5px; }
.authors, .venue, .links { margin-top: 3px; }
.award { color: #b3261e; font-weight: 600; margin-left: 4px; }
ul.others { list-style: none; padding: 0; margin: 6px 0 0; }
ul.others li { padding: 10px 0; }
ul.others .venue, ul.others .links { display: inline; }
ul.others .links::before { content: " / "; color: #1d1d1d; }
footer { margin-top: 48px; font-size: 13px; color: #888; text-align: right; }
footer a { color: #888; }
@media (max-width: 640px) {
  .page { padding: 28px 16px 40px; }
  .intro { grid-template-columns: 1fr; gap: 20px; }
  .portrait { order: -1; justify-self: center; }
  .portrait img { width: 150px; height: 200px; }
  .paper { grid-template-columns: 1fr; gap: 12px; }
}
"""


def build(pubs, coauthors, base, photo):
    featured = [p for p in pubs if p["year"] >= RECENT_SINCE]
    others = [p for p in pubs if p["year"] < RECENT_SINCE]
    paras = "\n    ".join(f"<p>{x}</p>" for x in BIO)
    feat = "\n".join(entry_block(p, coauthors, base, True) for p in featured)
    rest = "\n".join(entry_block(p, coauthors, base, False) for p in others)
    legend = "* denotes equal contribution."
    if any(p.get("equalAdvising") for p in pubs):
        legend += f" {ADVISING_MARK} denotes equal advising."
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Seong Hyeon Park</title>
<meta name="description" content="Seong Hyeon Park, Assistant Professor, Department of Software, Ajou University. Robot learning and computer vision.">
<style>{CSS}</style>
</head>
<body>
<div class="page">
<section class="intro">
  <div>
    <h1>Seong Hyeon Park</h1>
    {paras}
    <p class="contact"><a href="mailto:{EMAIL}">Email</a> &nbsp;/&nbsp; <a href="{CV}">CV</a> &nbsp;/&nbsp; <a href="{SCHOLAR}">Google Scholar</a> &nbsp;/&nbsp; <a href="{BOM}">BOM Lab</a> &nbsp;/&nbsp; <a href="{AAIG}">Ajou AI Group</a></p>
    <p class="lab-note">{LAB_NOTE}</p>
  </div>
  <div class="portrait"><img src="{photo}" alt="Seong Hyeon Park"></div>
</section>

<h2>Recent Papers</h2>
<p class="lead">{legend}</p>
{feat}

<h2>Other Papers</h2>
<ul class="others">
{rest}
</ul>

<footer>Design adapted from <a href="https://jonbarron.info/">Jon Barron's website</a>.</footer>
</div>
</body>
</html>
"""


def load_json(src):
    if src.startswith(("http://", "https://")):
        with urllib.request.urlopen(src, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    return json.loads(Path(src).read_text(encoding="utf-8"))


def without_comments(d):
    return {k: v for k, v in d.items() if not k.startswith("_")}


def fetch_media(pubs, origin, dest):
    """Download every teaser file the publications point to into dest."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    for p in pubs:
        t = p.get("teaser") or {}
        for key in ("src", "poster"):
            path = t.get(key)
            if not path:
                continue
            url = origin.rstrip("/") + "/" + path.lstrip("/")
            with urllib.request.urlopen(url, timeout=60) as r:
                (dest / path.rsplit("/", 1)[-1]).write_bytes(r.read())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pubs", required=True, help="shared publication JSON: a path or https://bom.ajou.ac.kr/publications.json")
    ap.add_argument("--coauthors", required=True)
    ap.add_argument("--overrides", help="per-id field overrides for this site only")
    ap.add_argument("--media-base", default="images/pubs", help="where the page looks for teaser files")
    ap.add_argument("--media-origin", help="site to download teaser files from, e.g. https://bom.ajou.ac.kr")
    ap.add_argument("--media-dir", help="folder to download teaser files into (with --media-origin)")
    ap.add_argument("--photo", default="images/seong-hyeon-park-casual.jpg")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    pubs = load_json(a.pubs)
    if a.overrides:
        ov = without_comments(load_json(a.overrides))
        order = ov.pop("order", [])
        ids = [p["id"] for p in pubs]
        unknown = (set(ov) | set(order)) - set(ids)
        if unknown:
            raise SystemExit(f"overrides for unknown ids: {sorted(unknown)}")
        pubs = [{**p, **ov.get(p["id"], {})} for p in pubs]
        # "order": the listed ids are rearranged among the slots they already occupy.
        slots = sorted(ids.index(i) for i in order)
        by_id = {p["id"]: p for p in pubs}
        for slot, pid in zip(slots, order):
            pubs[slot] = by_id[pid]
    coauthors = without_comments(load_json(a.coauthors))
    if a.media_origin:
        if not a.media_dir:
            raise SystemExit("--media-origin needs --media-dir")
        fetch_media(pubs, a.media_origin, a.media_dir)
    Path(a.out).write_text(build(pubs, coauthors, a.media_base.rstrip("/"), a.photo), encoding="utf-8")
    print(f"wrote {a.out}: {len(pubs)} papers")


if __name__ == "__main__":
    main()
