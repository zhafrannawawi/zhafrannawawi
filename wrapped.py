#!/usr/bin/env python3
"""Generate an animated "Git Wrapped" SVG card.

Usage:
  GH_TOKEN=xxx USERNAME=zhafrannawawi python scripts/wrapped.py   # real data
  python scripts/wrapped.py --sample                              # preview with fake data
Output: assets/wrapped.svg
"""
import json, os, sys, random, zlib, datetime as dt, urllib.request
from collections import defaultdict
from html import escape

USER = os.environ.get("USERNAME", "zhafrannawawi")
YEAR = int(os.environ.get("YEAR", dt.date.today().year))
TAGLINE = os.environ.get("TAGLINE", "BACKEND · ML")
OUT = os.environ.get("OUT", "assets/wrapped.svg")

LIME, PINK, LAV, ORANGE, BLUE = "#D4FF3A", "#FF4FB8", "#C7B5FF", "#FF6B1A", "#2F3BFF"
INK, CREAM, BG = "#0B0B0B", "#F4F1E8", "#0B0B0B"
LANG_COLORS = [LIME, PINK, LAV, ORANGE, "#5AD1FF"]
HEAT = ["#16221A", "#0E4429", "#00833A", "#26C24F", "#7CFF6B"]
DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]

# ---------------------------------------------------------------- data
def gql(query, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "git-wrapped"})
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.load(r)
    if "errors" in res:
        raise RuntimeError(res["errors"])
    return res["data"]["user"]

def fetch_real(token):
    q = """{ user(login:"%s") {
      contributionsCollection(from:"%d-01-01T00:00:00Z", to:"%d-12-31T23:59:59Z") {
        totalCommitContributions
        contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } } }
      repositories(first:100, ownerAffiliations:OWNER, isFork:false) { nodes {
        stargazerCount languages(first:5, orderBy:{field:SIZE, direction:DESC}) { edges { size node { name } } } } } } }""" % (USER, YEAR, YEAR)
    u = gql(q, token)
    cc = u["contributionsCollection"]
    days = {}
    for w in cc["contributionCalendar"]["weeks"]:
        for d in w["contributionDays"]:
            days[d["date"]] = d["contributionCount"]
    stars, langs = 0, defaultdict(int)
    for r in u["repositories"]["nodes"]:
        stars += r["stargazerCount"]
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] += e["size"]
    commits = cc["totalCommitContributions"] or cc["contributionCalendar"]["totalContributions"]
    return days, commits, stars, langs

def fetch_sample():
    rnd = random.Random(7)
    days, d = {}, dt.date(YEAR, 1, 1)
    while d.year == YEAR:
        on = rnd.random() < (0.55 if d.month in (3, 4, 9, 10, 11) else 0.3)
        days[d.isoformat()] = rnd.choice([1, 1, 2, 3, 5, 8, 12]) if on else 0
        d += dt.timedelta(days=1)
    return days, sum(days.values()), 24, {"JavaScript": 48, "TypeScript": 29, "Python": 21, "HTML": 2}

def analyse(days, commits, stars, langs):
    ys = {k: v for k, v in days.items() if k.startswith(str(YEAR))}
    month, wday = [0] * 12, [0] * 7
    best = cur = 0
    for k in sorted(ys):
        date = dt.date.fromisoformat(k)
        month[date.month - 1] += ys[k]
        wday[(date.weekday() + 1) % 7] += ys[k]
        cur = cur + 1 if ys[k] > 0 else 0
        best = max(best, cur)
    tot = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda x: -x[1])[:4]
    pct = [round(v * 100 / tot) for _, v in top]
    if pct: pct[0] += 100 - sum(pct)  # keep sum at 100
    levels = [("Rookie", 0), ("Explorer", 100), ("Adventurer", 300), ("Veteran", 800), ("Legend", 1500)]
    power = [n for n, t in levels if commits >= t][-1]
    return dict(days=ys, month=month, wday=wday, streak=best, commits=commits, stars=stars,
                langs=[(n, p) for (n, _), p in zip(top, pct) if p > 0], power=power,
                best_month=MONTHS[month.index(max(month))] if any(month) else "-",
                best_day=DAYS[wday.index(max(wday))][:3] if any(wday) else "-")

# ---------------------------------------------------------------- svg
CSS = """
text{font-family:'Archivo Black','Montserrat','Arial Black',Impact,sans-serif;font-weight:900}
.m{font-family:'JetBrains Mono','Fira Code','SF Mono',Consolas,monospace;font-weight:600;letter-spacing:3px}
.pop{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop .8s cubic-bezier(.2,.9,.3,1.25) forwards}
@keyframes pop{0%{opacity:0;transform:scale(.7) translateY(24px)}100%{opacity:1;transform:none}}
.fade{opacity:0;animation:fade .7s ease-out forwards}
@keyframes fade{to{opacity:1}}
.bar{transform-box:fill-box;transform-origin:bottom;transform:scaleY(0);animation:gy .8s cubic-bezier(.2,.9,.3,1.2) forwards}
@keyframes gy{to{transform:scaleY(1)}}
.seg{transform-box:fill-box;transform-origin:left;transform:scaleX(0);animation:gx 1s cubic-bezier(.3,.8,.2,1) forwards}
@keyframes gx{to{transform:scaleX(1)}}
.dot{opacity:.18;animation:dot .4s ease-out forwards}
@keyframes dot{to{opacity:1}}
.cell{opacity:0;animation:fade .5s ease-out forwards}
.tw{transform-box:fill-box;transform-origin:center;animation:fade .5s ease-out forwards,tw 2.8s ease-in-out infinite alternate}
@keyframes tw{from{transform:scale(1)}to{transform:scale(.55)}}
.spark{transform-box:fill-box;transform-origin:center;animation:spin 6s linear infinite}
@keyframes spin{0%{transform:rotate(0) scale(1)}50%{transform:rotate(180deg) scale(1.25)}100%{transform:rotate(360deg) scale(1)}}
.draw{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 1.6s ease-out forwards}
@keyframes draw{to{stroke-dashoffset:0}}
.sheen{animation:sheen 7s ease-in-out 2s infinite}
@keyframes sheen{0%{transform:translateX(-400px) skewX(-20deg)}40%,100%{transform:translateX(1400px) skewX(-20deg)}}
.blink{animation:blink 1.2s steps(1) infinite}
@keyframes blink{50%{opacity:0}}
"""

def build(d):
    W = 960
    o = []
    A = o.append
    t = lambda x: escape(str(x))
    dl = lambda s: f'style="animation-delay:{s:.2f}s"'
    A(f'<svg width="{W}" height="@H@" viewBox="0 0 {W} @H@" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{t(USER)} Wrapped {YEAR}">')
    A(f'<style>{CSS}</style>')
    A('<defs><linearGradient id="av" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3A1C8F"/><stop offset="1" stop-color="#0E7490"/></linearGradient>'
      '<clipPath id="card"><rect width="960" height="@H@" rx="28"/></clipPath>'
      '<clipPath id="lb"><rect x="32" y="0" width="896" height="26" rx="13"/></clipPath></defs>')
    A('<g clip-path="url(#card)">')
    A(f'<rect width="960" height="@H@" fill="{BG}"/>')

    # header
    ini = (USER[:2]).upper()
    A('<g class="pop" style="animation-delay:.05s"><rect x="32" y="32" width="96" height="96" rx="26" fill="url(#av)"/>'
      f'<text x="80" y="86" text-anchor="middle" font-size="22" fill="#5AD1FF" class="m" style="letter-spacing:0">&lt;/&gt;</text>'
      f'<text x="80" y="112" text-anchor="middle" font-size="22" fill="{CREAM}">{t(ini)}</text></g>')
    A(f'<text x="152" y="90" font-size="68" fill="{CREAM}" class="fade" {dl(.15)}>My {YEAR}</text>')
    A(f'<text x="154" y="126" font-size="22" fill="{CREAM}" class="m fade" style="letter-spacing:0;animation-delay:.3s">@{t(USER)}</text>')
    px = 154 + len(USER) * 13.4 + 40
    pw = len(TAGLINE) * 14 + 36
    A(f'<g class="pop" style="animation-delay:.4s"><rect x="{px:.0f}" y="102" width="{pw}" height="34" rx="17" fill="{CREAM}"/>'
      f'<text x="{px + pw/2:.0f}" y="125" text-anchor="middle" font-size="16" fill="{INK}" class="m" style="letter-spacing:1px">{t(TAGLINE)}</text></g>')

    # commits tile
    A(f'<g class="pop" {dl(.45)}><rect x="32" y="164" width="440" height="214" rx="32" fill="{LIME}"/>'
      f'<text x="62" y="204" font-size="16" fill="{INK}" class="m">COMMITS</text>'
      f'<text x="58" y="304" font-size="104" fill="{INK}" letter-spacing="-3">{d["commits"]:,}</text></g>')
    mx = max(d["month"]) or 1
    for i, v in enumerate(d["month"]):
        h = max(5, 46 * v / mx)
        col = INK if v == mx else "#8FA524"
        A(f'<rect class="bar" x="{62 + i*32}" y="{358-h:.1f}" width="22" height="{h:.1f}" rx="6" fill="{col}" {dl(.9 + i*.06)}/>')

    # streak tile
    A(f'<g class="pop" {dl(.6)}><rect x="488" y="164" width="250" height="214" rx="32" fill="{PINK}"/>'
      f'<text x="518" y="204" font-size="16" fill="{INK}" class="m">STREAK</text>'
      f'<text x="514" y="292" font-size="96" fill="{INK}" letter-spacing="-3">{d["streak"]}</text>'
      f'<text x="518" y="326" font-size="22" fill="{INK}">days in a row</text></g>')
    n = min(d["streak"], 7)
    for i in range(7):
        on = i < n
        A(f'<rect x="{518 + i*28}" y="344" width="21" height="21" rx="7" fill="{INK}"'
          + (f' class="dot" {dl(1.1 + i*.12)}' if on else ' opacity=".18"') + '/>')

    # stars tile
    A(f'<g class="pop" {dl(.75)}><rect x="754" y="164" width="174" height="214" rx="32" fill="{BLUE}"/>'
      f'<text x="784" y="204" font-size="16" fill="{CREAM}" class="m">STARS</text>'
      f'<text x="780" y="338" font-size="84" fill="{CREAM}" letter-spacing="-2">{d["stars"]}</text></g>')
    A(f'<path class="spark" d="M884 196 Q888 218 910 222 Q888 226 884 248 Q880 226 858 222 Q880 218 884 196Z" fill="{CREAM}" opacity=".9"/>')

    # row 2
    y2 = 394
    A(f'<g class="pop" {dl(.9)}><rect x="32" y="{y2}" width="300" height="112" rx="30" fill="{LAV}"/>'
      f'<text x="62" y="{y2+38}" font-size="16" fill="{INK}" class="m">BEST MONTH</text>'
      f'<text x="60" y="{y2+90}" font-size="40" fill="{INK}">{t(d["best_month"])}</text></g>')
    A(f'<g class="pop" {dl(1.0)}><rect x="348" y="{y2}" width="230" height="112" rx="30" fill="{ORANGE}"/>'
      f'<text x="378" y="{y2+38}" font-size="16" fill="{INK}" class="m">BEST DAY</text>'
      f'<text x="376" y="{y2+92}" font-size="54" fill="{INK}">{t(d["best_day"])}</text></g>')
    A(f'<g class="fade" {dl(1.1)}><rect class="draw" pathLength="1" x="595" y="{y2+1}" width="332" height="110" rx="30" fill="none" stroke="{CREAM}" stroke-width="2.5" {dl(1.1)}/>'
      f'<text x="626" y="{y2+38}" font-size="16" fill="{CREAM}" class="m">POWER LEVEL</text>'
      f'<text x="624" y="{y2+90}" font-size="40" fill="{CREAM}">{t(d["power"])}</text></g>')

    # languages
    ly = 546
    top = d["langs"][0][0] if d["langs"] else "-"
    A(f'<text x="36" y="{ly+8}" font-size="16" fill="{CREAM}" class="m fade" {dl(1.2)}>LANGUAGES</text>')
    A(f'<text x="928" y="{ly+12}" text-anchor="end" font-size="30" fill="{CREAM}" class="fade" {dl(1.2)}>{t(top)}</text>')
    A(f'<g transform="translate(0,{ly+32})"><rect x="32" width="896" height="26" rx="13" fill="#1B1B1B"/><g clip-path="url(#lb)">')
    x = 32
    for i, (nm, p) in enumerate(d["langs"]):
        w = 896 * p / 100
        A(f'<rect class="seg" x="{x:.1f}" y="0" width="{w:.1f}" height="26" fill="{LANG_COLORS[i]}" {dl(1.3 + i*.15)}/>')
        x += w
    A('</g></g>')
    lx, lyy = 32, ly + 94
    for i, (nm, p) in enumerate(d["langs"]):
        label = f"{nm} {p}%"
        w = 30 + len(label) * 12 + 26
        if lx + w > 928:
            lx, lyy = 32, lyy + 36
        A(f'<g class="fade" {dl(1.6 + i*.1)}><rect x="{lx}" y="{lyy-17}" width="20" height="20" rx="6" fill="{LANG_COLORS[i]}"/>'
          f'<text x="{lx+30}" y="{lyy}" font-size="19" fill="{CREAM}" class="m" style="letter-spacing:0">{t(label)}</text></g>')
        lx += w

    # heatmap
    hy = lyy + 36
    start = dt.date(YEAR, 1, 1)
    offset = (start.weekday() + 1) % 7
    vals = [v for v in d["days"].values() if v > 0]
    qs = sorted(vals)
    def level(v):
        if v == 0 or not qs: return 0
        r = qs.index(v) / len(qs)
        return 1 if r < .25 else 2 if r < .55 else 3 if r < .85 else 4
    for k, v in sorted(d["days"].items()):
        dd = dt.date.fromisoformat(k)
        idx = (dd - start).days + offset
        col, row = idx // 7, idx % 7
        lv = level(v)
        cls = "tw" if lv == 4 else "cell"
        dly = 1.8 + col * .03 + (zlib.crc32(k.encode()) % 10) * .01 * (lv == 4)
        A(f'<rect class="{cls}" x="{32 + col*17}" y="{hy + row*17}" width="13" height="13" rx="3.5" fill="{HEAT[lv]}" style="animation-delay:{dly:.2f}s"/>')
    fy = hy + 7 * 17 + 40
    A(f'<rect x="32" y="{fy-22}" width="30" height="30" rx="9" fill="{CREAM}"/>')
    A(f'<text x="76" y="{fy}" font-size="24" fill="{CREAM}" class="m fade" style="letter-spacing:0;animation-delay:2.4s">github.com/{t(USER)}<tspan class="blink" fill="{LIME}">_</tspan></text>')
    A(f'<text x="928" y="{fy-2}" text-anchor="end" font-size="18" fill="#8A8A8A" class="m fade" style="animation-delay:2.4s">WRAPPED {YEAR}</text>')
    H = fy + 44
    A(f'<rect class="sheen" x="0" y="0" width="140" height="{H}" fill="#fff" opacity=".05"/>')
    A('</g></svg>')
    return "\n".join(o).replace("@H@", str(H))

def main():
    token = os.environ.get("GH_TOKEN")
    if "--sample" in sys.argv or not token:
        print("Using SAMPLE data (set GH_TOKEN for real stats)")
        raw = fetch_sample()
    else:
        raw = fetch_real(token)
    d = analyse(*raw)
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(build(d))
    print(f"Wrote {OUT}: {d['commits']} commits, streak {d['streak']}, {d['stars']} stars, {d['langs']}")

if __name__ == "__main__":
    main()
