#!/usr/bin/env python3
"""Draws assets/skyline.svg: the last year of contributions as an isometric city.

Reads the public contribution calendar, so it needs no token. Standard library only.
"""
import base64
import datetime as dt
import pathlib
import re
import sys
import urllib.request

USER = "HarmanPreet-Singh-XYT"
ROOT = pathlib.Path(__file__).resolve().parent.parent


def fetch_days():
    req = urllib.request.Request(f"https://github.com/users/{USER}/contributions", headers={"User-Agent": "skyline"})
    with urllib.request.urlopen(req, timeout=30) as res:
        page = res.read().decode()
    counts = {}
    for target, text in re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>\s*([^<]+?)\s*</tool-tip>', page):
        number = re.match(r"([\d,]+) contribution", text)
        counts[target] = int(number.group(1).replace(",", "")) if number else 0
    days = []
    for tag in re.findall(r"<td[^>]*ContributionCalendar-day[^>]*>", page):
        date = re.search(r'data-date="([\d-]+)"', tag)
        ident = re.search(r'\bid="([^"]+)"', tag)
        level = re.search(r'data-level="(\d)"', tag)
        if date and ident and level and ident.group(1) in counts:
            days.append((dt.date.fromisoformat(date.group(1)), counts[ident.group(1)], int(level.group(1))))
    days.sort()
    # Fail loudly rather than overwrite a good picture if GitHub changes its markup.
    if len(days) < 300:
        sys.exit(f"Only parsed {len(days)} days; leaving the old skyline in place.")
    return days


def font(name, family, extra=""):
    data = base64.b64encode((ROOT / "assets" / "fonts" / name).read_bytes()).decode()
    return f"@font-face{{font-family:{family};{extra}src:url(data:font/woff2;base64,{data}) format('woff2')}}"


def shade(colour, factor):
    return "#" + "".join(f"{int(int(colour[i:i + 2], 16) * factor):02x}" for i in (1, 3, 5))


def streaks(days):
    best = run = 0
    for _, count, _level in days:
        run = run + 1 if count else 0
        best = max(best, run)
    return best


def draw(days):
    total = sum(c for _, c, _level in days)
    busiest = max(days, key=lambda d: d[1])
    active = sum(1 for _, c, _level in days if c)
    peak = max(busiest[1], 1)
    first_sunday = days[0][0] - dt.timedelta(days=(days[0][0].weekday() + 1) % 7)

    a = 17  # half the width of one tile
    ox, oy = 90 + 7 * a, 150
    colours = ["#1c2745", "#8a3a24", "#c64a1d", "#f25c1c", "#ff8a4c"]
    cells = []
    for date, count, level in days:
        offset = (date - first_sunday).days
        col, row = offset // 7, offset % 7
        cells.append((col + row, col, row, count, level))
    cells.sort()

    bars = []
    for _, col, row, count, level in cells:
        h = 4 + (140 * (count / peak) ** 0.4 if count else 0)
        x = ox + (col - row) * a
        y = oy + (col + row) * a / 2
        top = colours[level]
        w, d = a - 1.5, (a - 1.5) / 2
        bars.append(
            f'<g class="bar" style="animation-delay:{col * 0.025:.3f}s">'
            f'<path d="M{x - w} {y - h}L{x} {y - h + d}V{y + d}L{x - w} {y}Z" fill="{shade(top, 0.72)}"/>'
            f'<path d="M{x} {y - h + d}L{x + w} {y - h}V{y}L{x} {y + d}Z" fill="{shade(top, 0.52)}"/>'
            f'<path d="M{x} {y - h - d}L{x + w} {y - h}L{x} {y - h + d}L{x - w} {y - h}Z" fill="{top}"/></g>'
        )

    height = int(oy + 60 * a / 2 + 40)
    nice = busiest[0].strftime("%b %-d, %Y")
    facts = [(f"{active}", "days with contributions"), (f"{streaks(days)}", "day longest streak"), (f"{busiest[1]}", f"on the busiest day, {nice}")]
    side = "".join(
        f'<g transform="translate(48,{height - 176 + i * 58})"><text class="d" font-size="38" fill="#eef0f7">{n}</text>'
        f'<text class="b" x="96" y="-4" font-size="21" fill="#a3abc4">{label}</text></g>'
        for i, (n, label) in enumerate(facts)
    )
    style = (
        font("mona-sans.woff2", "M", "font-weight:200 900;font-stretch:75% 125%;")
        + font("figtree.woff2", "F", "font-weight:300 900;")
        + ".d{font-family:M,Verdana,sans-serif;font-weight:800;font-stretch:120%}.b{font-family:F,Verdana,sans-serif;font-weight:500}"
        + ".bar{animation:rise .8s cubic-bezier(.2,0,0,1) both}@keyframes rise{from{transform:translateY(-26px)}}"
        + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    )
    label = f"{total:,} GitHub contributions in the last year, across {active} active days."
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{height}" viewBox="0 0 1200 {height}" role="img" aria-label="{label}">'
        f"<style>{style}</style>"
        f'<rect width="1200" height="{height}" rx="28" fill="#0a1020"/>'
        f'<g>{"".join(bars)}</g>'
        f'<g text-anchor="end"><text class="d" x="1152" y="94" font-size="68" fill="#ff5a1f">{total:,}</text>'
        f'<text class="b" x="1152" y="132" font-size="25" fill="#eef0f7">contributions in the last year</text></g>'
        f"{side}</svg>"
    )


if __name__ == "__main__":
    svg = draw(fetch_days())
    (ROOT / "assets" / "skyline.svg").write_text(svg)
    print(f"skyline.svg {len(svg) // 1024} KB")
