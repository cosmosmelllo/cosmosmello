"""Outline maps of the Americas for cosmosmello, drawn from Natural Earth (public domain) via world-atlas.

map spec (projects.csv, column `map`), items separated by ';':
  dot LAT LON
  route LAT LON > LAT LON > ...      physical link, solid line
  money LAT LON > LAT LON            money link, dashed line
"""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
ISO = {'AR': '032', 'BO': '068', 'BR': '076', 'CA': '124', 'CL': '152', 'CO': '170', 'EC': '218', 'MX': '484',
       'PE': '604', 'PY': '600', 'US': '840', 'UY': '858', 'VE': '862',
       'BS': '044', 'GY': '328', 'PA': '591', 'DO': '214', 'SR': '740', 'SV': '222'}
SOFT = {'Transport': '#8cc0d8', 'Energy': '#e8c46e', 'Mining': '#eb9575', 'Digital': '#bcaee0', 'Finance': '#8fd0ae',
        'Water': '#86cfcd', 'Public works': '#e0a3c0'}
LON0, LAT0 = math.radians(-78), math.radians(8)


def _proj(lon, lat):  # Lambert azimuthal equal-area
    l, p = math.radians(lon), math.radians(lat)
    k = math.sqrt(2 / (1 + math.sin(LAT0) * math.sin(p) + math.cos(LAT0) * math.cos(p) * math.cos(l - LON0)))
    x = k * math.cos(p) * math.sin(l - LON0)
    y = k * (math.cos(LAT0) * math.sin(p) - math.sin(LAT0) * math.cos(p) * math.cos(l - LON0))
    return x, -y


def _load(world=False):
    t = json.load(open(os.path.join(HERE, 'countries-110m.json')))
    sx, sy = t['transform']['scale']; tx, ty = t['transform']['translate']
    arcs = []
    for a in t['arcs']:
        x = y = 0; pts = []
        for dx, dy in a:
            x += dx; y += dy; pts.append((x * sx + tx, y * sy + ty))
        arcs.append(pts)
    def ring(idx):
        out = []
        for i in idx:
            pts = arcs[i] if i >= 0 else arcs[~i][::-1]
            out.extend(pts if not out else pts[1:])
        return out
    countries = {}
    for g in t['objects']['countries']['geometries']:
        polys = g['arcs'] if g['type'] == 'MultiPolygon' else [g['arcs']] if g['type'] == 'Polygon' else []
        rings = []
        for poly in polys:
            r = ring(poly[0])
            cx = sum(p[0] for p in r) / len(r); cy = sum(p[1] for p in r) / len(r)
            if world or -170 <= cx <= -30 and -60 <= cy <= 70:
                rings.append(r)
        if rings:
            countries[g.get('id', '')] = rings
    return countries


_C = None


def svg(width, height, spec='', countries=(), sector='Transport', projects=None, label='Map', zoom=False):
    """projects: list of (spec, countries, sector) to draw several; else one."""
    global _C
    if _C is None:
        _C = _load()
    items = projects or [(spec, countries, sector)]
    allp = [_proj(lon, lat) for rings in _C.values() for r in rings for lon, lat in r if lat < 62 and lon > -130]
    if zoom:
        fp = [_proj(float(b), float(a)) for sp, _, _ in items for it in sp.split(';') if it.strip()
              for a, b in (seg.split() for seg in it.strip().split(' ', 1)[1].split('>'))]
        allp = fp
    minx = min(p[0] for p in allp); maxx = max(p[0] for p in allp); miny = min(p[1] for p in allp); maxy = max(p[1] for p in allp)
    if zoom:
        cx, cy = (minx + maxx) / 2, (miny + maxy) / 2
        span = max(maxx - minx, (maxy - miny) * width / height, 0.5) * 1.5
        hs = span * height / width
        minx, maxx, miny, maxy = cx - span / 2, cx + span / 2, cy - hs / 2, cy + hs / 2
    pad = 14
    s = min((width - 2 * pad) / (maxx - minx), (height - 2 * pad) / (maxy - miny))
    ox = (width - s * (maxx - minx)) / 2 - s * minx; oy = (height - s * (maxy - miny)) / 2 - s * miny
    P = lambda lon, lat: (round(_proj(lon, lat)[0] * s + ox, 1), round(_proj(lon, lat)[1] * s + oy, 1))
    hi = {ISO[c] for _, cs, _ in items for c in cs if c in ISO}
    base, high = [], []
    for cid, rings in _C.items():
        d = ''.join('M' + 'L'.join(f'{x},{y}' for x, y in (P(*q) for q in r)) + 'Z' for r in rings)
        (high if cid in hi else base).append(d)
    out = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{label}" class="map">',
           f'<defs><clipPath id="mc{width}{height}"><rect width="{width}" height="{height}" rx="4"/></clipPath></defs>',
           f'<g clip-path="url(#mc{width}{height})"><rect width="{width}" height="{height}" fill="#45484a"/>',
           f'<path d="{"".join(base)}" fill="none" stroke="#ffffff" stroke-opacity="0.22" stroke-width="0.6" stroke-linejoin="round"/>',
           f'<path d="{"".join(high)}" fill="#ffffff" fill-opacity="0.07" stroke="#ffffff" stroke-opacity="0.5" stroke-width="0.7" stroke-linejoin="round"/>']
    dots = []
    for sp, _, sec in items:
        col = SOFT.get(sec.split(',')[0].strip(), '#e8c46e')
        for it in [x.strip() for x in sp.split(';') if x.strip()]:
            kind, rest = it.split(' ', 1)
            pts = [P(float(b), float(a)) for a, b in (seg.split() for seg in rest.split('>'))]
            if kind == 'dot':
                dots.append((pts[0], col))
            else:
                dash = ' stroke-dasharray="3 3"' if kind == 'money' else ''
                w = 1.4 if kind == 'money' else 2.4
                out.append(f'<polyline points="{" ".join(f"{x},{y}" for x, y in pts)}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"{dash}/>')
                if kind == 'money':
                    dots.append((pts[0], col + '|small'))
    for (x, y), col in dots:
        small = col.endswith('|small'); col = col.split('|')[0]
        out.append(f'<circle cx="{x}" cy="{y}" r="{2.2 if small else 3.6}" fill="{col}" stroke="#45484a" stroke-width="1"/>')
    out.append('</g></svg>')
    return ''.join(out)
