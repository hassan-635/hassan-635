"""Download the GitHub stats cards, add the moving border, save them in the repo."""
import html, re, sys, time, urllib.request, xml.dom.minidom
from pathlib import Path

def ring(x, y, w, h, rx, delay=0.0):
    out = ""
    for width, opacity in ((7, 0.18), (2.5, 1)):  # soft glow, then bright line
        out += (f'<rect x="{x+2}" y="{y+2}" width="{w-4}" height="{h-4}" rx="{rx}" pathLength="100" '
                f'fill="none" stroke="#eef0f3" stroke-width="{width}" stroke-opacity="{opacity}" '
                f'stroke-linecap="round" stroke-dasharray="18 82">'
                f'<animate attributeName="stroke-dashoffset" from="0" to="-100" dur="5s" '
                f'begin="-{delay}s" repeatCount="indefinite"/></rect>')
    return out

def add_ring(svg):
    root = re.search(r"<svg\b[^>]*>", svg).group(0)
    box = re.search(r'viewBox=["\']([^"\']+)["\']', root)
    if box:
        x, y, w, h = (float(v) for v in box.group(1).replace(",", " ").split())
    else:
        x = y = 0
        w, h = (float(re.search(rf'\s{k}=["\']([\d.]+)', root).group(1)) for k in ("width", "height"))
    end = svg.rindex("</svg>")
    return svg[:end] + ring(x, y, w, h, 10) + svg[end:]

def main():
    readme = Path("README.md")
    text = readme.read_text(encoding="utf-8")
    Path("assets").mkdir(exist_ok=True)
    failed = False
    cards = {"streak": "streak-stats.demolab.com", "langs": "github-stats-extended.vercel.app"}
    urls_file = Path("scripts/stats-urls.txt")
    urls = dict(l.split(" ", 1) for l in urls_file.read_text().split("\n") if l.strip())
    for name, host in cards.items():
        try:
            for attempt in range(3):
                try:
                    req = urllib.request.Request(urls[name].strip(), headers={"User-Agent": "profile-stats"})
                    svg = urllib.request.urlopen(req, timeout=60).read().decode("utf-8")
                    break
                except Exception:
                    if attempt == 2:
                        raise
                    time.sleep(10)
            if "<svg" not in svg or re.search(r"something went wrong|rate limit", svg, re.I):
                raise ValueError("service returned an error card")
            result = add_ring(svg)
            xml.dom.minidom.parseString(result.encode("utf-8"))
            Path(f"assets/{name}.svg").write_text(result, encoding="utf-8")
            # point the README at the local copy only after it exists
            text = re.sub(rf'src="https://{re.escape(host)}[^"]*"', f'src="assets/{name}.svg"', text)
            print("updated", name)
        except Exception as error:
            failed = True
            print("failed", name, error)
    readme.write_text(text, encoding="utf-8")
    sys.exit(1 if failed else 0)

if __name__ == "__main__":
    main()
