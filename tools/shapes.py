"""Home's data: the shapes of the countries in the most projects, each with its number, and the bars inside the cards.

draw(links, kinds, code) -> HTML. links: [(country name, kind)], one for each country in each project; kinds: [(kind, word)]; code: country name -> code.
It is drawn again from the data at every build, so the countries and the numbers change as projects are added.
"""
import math
from collections import Counter
from html import escape as e
import mapsvg
import worldmap

MOST = 5
WORDS = ['no', 'one', 'two', 'three', 'four', 'five']
# A country keeps its color for good, wherever it ranks.
COLORS = {'Brazil': '#f2b632', 'China': '#d9553c', 'United States': '#2f7fb8', 'Canada': '#c77f9e', 'Australia': '#d98a2b', 'Argentina': '#5fb0c4', 'Mexico': '#8f5480',
          'United Kingdom': '#5a4596', 'Peru': '#c24a2c', 'Chile': '#17788f', 'Colombia': '#e0a21f', 'Panama': '#7d4f9c', 'Bolivia': '#c4703f', 'Paraguay': '#3f5fc4'}


def _shape(code):
    rings = mapsvg._load(world=True).get(worldmap.ISO.get(code), [])
    if code == 'US':  # the contiguous states
        rings = [r for r in rings if -130 < sum(p[0] for p in r) / len(r) < -60]
    if not rings:
        return ''  # too small for the map data
    big = max(rings, key=len)
    k = math.cos(math.radians((min(p[1] for p in big) + max(p[1] for p in big)) / 2))
    xs, ys = [p[0] * k for r in rings for p in r], [-p[1] for r in rings for p in r]
    s = min(190 / (max(xs) - min(xs)), 130 / (max(ys) - min(ys)))
    x0, y0 = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    d = ''.join('M' + ' '.join(f'{100 + (x * k - x0) * s:.1f} {70 + (-y - y0) * s:.1f}' for x, y in r) + 'Z' for r in rings if len(r) > 4)
    return f'<svg viewBox="0 0 200 140" aria-hidden="true"><path d="{d}"/></svg>'


def draw(links, kinds, code):
    n = Counter(c for c, _ in links)
    each = Counter(links)
    top = sorted(n, key=lambda c: (-n[c], c))[:MOST]
    items = ''
    for c in top:
        what = ', '.join(f'{each[c, k]}\xa0{w}' for k, w in kinds if each[c, k])
        items += f'<li style="--c:{COLORS.get(c, "#8fb4c0")}">{_shape(code.get(c, "")) or "<span></span>"}<strong>{n[c]}</strong><h3>{e(c)}</h3><p>{what}</p></li>'
    lead = f'The {WORDS[len(top)]} countries in the most projects.' if len(top) > 1 else ''
    return f'<p class="shapes-lead">{lead}</p>\n<ul class="shapes">{items}</ul>'


def bars(links, kind, show=3):
    """Inside a card: the countries in the most projects of its kind. All the cards share one scale."""
    n, each = Counter(c for c, _ in links), Counter(links)
    most = max(each.values(), default=1)
    top = sorted((c for c in n if each[c, kind]), key=lambda c: (-each[c, kind], -n[c], c))[:show]
    rows = ''.join(f'<span>{e(c)}</span><i style="--w:{100 * each[c, kind] / most:.0f}%"></i><span>{each[c, kind]}</span>' for c in top)
    return f'<em class="bars">{rows}</em>' if rows else ''
