"""The standard project page. One design; every value comes from the record passed to render().

A field that is missing from the record shows its standard blank value, so render({}) is the empty template.
Values are trusted HTML prepared by build.py (already escaped, with source links added there).

Record: name, sector, status, summary, place, host (country code, or a list when it is in several), at (lat, lon),
  route [[(lat, lon), ...], ...] one list for each line, confirmed,
  countries [(name, roles)], missing_roles, builder, builder_facts {label: value},
  owners [((name, kind), (controller, kind) or None, share)], company (None: the owners hold it directly), operator, concession, owners_note,
  authorities [(name, public or private, power)], total_label, total_kind, total (number, millions of US dollars),
  funders [(name, amount in millions, kind, paid)], money_note, sources [html], record, checked
"""
import math
import mapsvg

STEPS = ['Announced', 'In licensing', 'Licensed', 'Under construction', 'Operating']
NOT_FOUND = '<span class="pp-mute">Not found</span>'
W, H = 520, 330
NAMES = {}  # country code -> name, filled in by build.py


def _inside(x, y, rings):
    hit = False
    for r in rings:
        for (ax, ay), (bx, by) in zip(r, r[1:] + r[:1]):
            if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
                hit = not hit
    return hit


def _names(codes, land, lines):
    """Name each host country: inside it where the name fits, or on the water along its own coast. Otherwise no name."""
    busy = [(a[0] + (b[0] - a[0]) * t / 20, a[1] + (b[1] - a[1]) * t / 20) for ln in lines for a, b in zip(ln, ln[1:] or ln) for t in range(21)]
    out = ''
    for c in codes:
        name = NAMES[c]
        w, own = len(name) * 4.4 + 2, land[mapsvg.ISO[c]]
        box = [(dx * w, dy) for dx in (-1, -.5, 0, .5, 1) for dy in (-9, 0, 9)]
        seen = [(x, y) for x in range(10, W, 12) for y in range(10, H, 12) if _inside(x, y, own)]
        if not seen:
            continue
        mx, my = sum(p[0] for p in seen) / len(seen), sum(p[1] for p in seen) / len(seen)
        spots = []
        for x in range(int(w) + 12, W - int(w) - 11, 4):
            for y in range(24, H - 23, 4):
                if any(abs(bx - x) < w + 8 and abs(by - y) < 17 for bx, by in busy):
                    continue
                spots.append((math.hypot(x - mx, y - my), x, y))
        def in_own(s):
            return all(_inside(s[1] + dx, s[2] + dy, own) for dx, dy in box)

        def on_coast(s):  # open water, and this country is the first land beside the name
            if any(_inside(s[1] + dx, s[2] + dy, rs) for dx, dy in box for rs in land.values()):
                return False
            for side in (1, -1):
                for step in range(4, 40, 4):
                    x = s[1] + side * (w + step)
                    hit = next((k for k, rs in land.items() if _inside(x, s[2], rs)), None)
                    if hit:
                        if hit == mapsvg.ISO[c]:
                            return True
                        break
            return False

        for test in (in_own, on_coast):
            spot = next((s for s in sorted(spots) if test(s)), None)
            if spot:
                water = ' class="water"' if not _inside(spot[1], spot[2], own) else ''
                out += f'<text{water} x="{spot[1]}" y="{spot[2]}">{name}</text>'
                busy += [(spot[1] + dx, spot[2]) for dx, _ in box]
                break
    return out


def _map(d):
    """The host countries in yellow with the project's site or route; all the Americas when the record is blank.

    One host: the map frames the whole country. Several hosts: it frames the site or route, so the crossing is visible.
    """
    shapes = mapsvg._load()
    codes = d.get('host') or []
    codes = [codes] if isinstance(codes, str) else codes
    hosts = [mapsvg.ISO[c] for c in codes]
    at, route = d.get('at'), d.get('route') or []
    marks = [p for ln in route for p in ln] or ([at] if at else [])
    if len(hosts) > 1 and marks:
        lats, lons = [p[0] for p in marks], [p[1] for p in marks]
        cx, cy = (min(lons) + max(lons)) / 2, (min(lats) + max(lats)) / 2
        half = max((max(lons) - min(lons)) * .85, (max(lats) - min(lats)) * 1.2, 11)
        rings = [[(cx - half, cy), (cx + half, cy)]]
        ref = rings[0]
    elif hosts:
        rings = shapes[hosts[0]]
        if codes[0] == 'US':  # frame the contiguous states
            rings = [max((r for r in rings if sum(p[0] for p in r) / len(r) > -130), key=len)]
        ref = max(rings, key=len)
    else:
        rings = [[(x, y) for x, y in r if y < 60 and x > -130] for rs in shapes.values() for r in rs]
        rings = [r for r in rings if r]
        ref = [(-110, -52), (-45, 55)]
    lon0 = math.radians((min(p[0] for p in ref) + max(p[0] for p in ref)) / 2)
    lat0 = math.radians((min(p[1] for p in ref) + max(p[1] for p in ref)) / 2)

    def proj(lon, lat):  # Lambert azimuthal equal-area
        l, p = math.radians(lon) - lon0, math.radians(lat)
        k = math.sqrt(2 / max(.05, 1 + math.sin(lat0) * math.sin(p) + math.cos(lat0) * math.cos(p) * math.cos(l)))
        return k * math.cos(p) * math.sin(l), -k * (math.cos(lat0) * math.sin(p) - math.sin(lat0) * math.cos(p) * math.cos(l))

    pts = [proj(*p) for r in rings for p in r]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    s = min((W - 56) / (x1 - x0), (H - 44) / max(y1 - y0, 1e-6))

    def place(lon, lat):
        x, y = proj(lon, lat)
        return round(W / 2 + (x - (x0 + x1) / 2) * s, 1), round(H / 2 + (y - (y0 + y1) / 2) * s, 1)

    def path(rs):
        out = ''
        for r in rs:
            line = []
            for p in r:
                x, y = place(*p)
                q = (max(-900, min(W + 900, x)), max(-900, min(H + 900, y)))
                if not line or abs(q[0] - line[-1][0]) + abs(q[1] - line[-1][1]) > 1.5:
                    line.append(q)
            if len(line) > 3 and any(-40 < x < W + 40 for x, _ in line) and any(-40 < y < H + 40 for _, y in line):
                out += 'M' + ' '.join(f'{x:g} {y:g}' for x, y in line) + 'Z'
        return out

    near = path([r for c, rs in shapes.items() if c not in hosts for r in rs])
    own = ''.join(f'<path class="pp-host" d="{path(shapes[h])}"/>' for h in hosts)
    drawn = [[place(lon, lat) for lat, lon in ln] for ln in route]
    line = ''.join('<polyline{} points="{}"/>'.format(c, ' '.join(f'{x:g},{y:g}' for x, y in ln))
                   for c in ('', ' class="in"') for ln in drawn)
    ends = [ln[-1] for ln in route] + [route[0][0]] if route else [at] if at else []
    names = _names(codes, {c: [[place(*p) for p in r] for r in rs] for c, rs in shapes.items()}, drawn + ([[place(at[1], at[0])]] if at else [])) if len(hosts) > 1 else ''
    dots = ''.join('<circle cx="{}" cy="{}" r="8"/>'.format(*place(lon, lat)) for lat, lon in ends)
    what = 'route' if route else 'position'
    label = f'Map showing the {what} of {d["name"]}' if marks and d.get('name') else 'Map of the Americas, with no project marked'
    return f'<svg class="pp-map" viewBox="0 0 {W} {H}" role="img" aria-label="{label}"><path class="pp-near" d="{near}"/>{own}{line}{dots}{names}</svg>'


def _facts(rows):
    return '<dl class="pp-facts">' + ''.join(f'<dt>{a}</dt><dd>{b or NOT_FOUND}</dd>' for a, b in rows) + '</dl>'


def _two(pair):
    return f'{pair[0]}<br><span class="pp-small">{pair[1]}</span>' if pair else NOT_FOUND


def _money(d):
    total = d.get('total')
    funders = d.get('funders', [])
    if total is None:  # blank: equal parts in the funder colors
        parts = [('0%', 'Funder name', 'US$0, type', 'US$0 paid so far', 25, str(i)) for i in range(3)] + [('0%', 'Not found', 'US$0', 'Funder not traced', 25, 'nf')]
    else:
        pct = lambda a: '100%' if a == total else f'{a / total * 100:.1f}%'
        parts = [(pct(a), n, f'US${a:,.0f} million {k}', paid, a / total * 100, str(i % 4)) for i, (n, a, k, paid) in enumerate(funders)]
        left = total - sum(f[1] for f in funders)
        if left > 0:
            parts.append((pct(left), 'Not found', f'US${left:,.0f} million', 'Funder not traced', left / total * 100, 'nf'))
    bar = ''.join(f'<i class="pp-c{c}" style="flex-grow:{w:.1f}"></i>' for *_, w, c in parts)
    cols = ''.join(f'<li><i class="pp-c{c}" aria-hidden="true"></i><p class="pp-pct">{p}</p><p class="pp-who">{n}</p><p class="pp-amt">{a}<br>{b}</p></li>'
                   for p, n, a, b, _, c in parts)
    note = f'<p class="pp-note">{d["money_note"]}</p>' if d.get('money_note') else ''
    return f'''<section class="pp-money"><h2>Money</h2><p class="pp-total">{d.get('total_label', 'US$0')}</p><p class="pp-kind">{d.get('total_kind', 'Total cost of the project')}</p>
<div class="pp-bar" aria-hidden="true">{bar}</div><ul>{cols}</ul>{note}</section>'''


def render(d):
    st = d.get('status')
    now = STEPS.index(st) if st in STEPS else -1
    steps = ''.join(f'<li class="{"done" if i <= now else ""}{" now" if i == now else ""}"{" aria-current=" + chr(34) + "step" + chr(34) if i == now else ""}>{s}</li>' for i, s in enumerate(STEPS))
    slug = f' st-{st.lower().replace(" ", "-")}' if st else ''
    countries = ''.join(f'<li><p>{n}</p><span>{r}</span></li>' for n, r in d.get('countries', [('Country', 'Role')] * 3))
    missing = f'<p class="pp-small pp-gap">{d["missing_roles"]}: not found</p>' if d.get('missing_roles') else ''
    facts = d.get('builder_facts', {'Role': 'Role in the construction', 'Country': 'Country', 'Type': 'Private or state-owned', 'Legal name': 'Full legal name'})
    builder = d.get('builder', 'Company')
    build = f'<p class="pp-big">{builder}</p>{_facts(facts.items())}' if builder else '<p class="pp-big pp-mute">Not found</p><p class="pp-mute">The sources we checked don’t name the company that built it.</p>'
    blank_owner = (('Owner name', 'Type, country'), ('organization name', 'Type, country'), '0%')
    owners = ''.join('<li><b>{}</b><div><p>{}</p><span>{}{}</span></div></li>'.format(sh, a[0], a[1], f'<br>Controlled by {b[0]}' if b else '')
                     for a, b, sh in d.get('owners', [blank_owner, blank_owner]))
    company = d.get('company', 'Company name')
    held = (f'<p>{company}</p><span>A company created to hold this project</span>' if company
            else '<p class="pp-none">No separate company</p><span>The owners hold the project directly</span>')
    ends = d.get('concession', 'Concession until year, if there is one')
    who = d.get('operator', 'Organization name')
    run = f'<p>{who}</p><span>Runs the project day to day{"<br>" + ends if ends else ""}</span>' if who else f'<p>{NOT_FOUND}</p>'
    blank_auth = [('Organization name', 'Public', 'What it can approve, change or stop'), ('Organization name', 'Private', 'What it can approve, change or stop')]
    auth = ''.join(f'<tr><th scope="row">{_two((n, k))}</th><td>{p}</td></tr>' for n, k, p in d.get('authorities', blank_auth))
    sources = ''.join(f'<li>{s}</li>' for s in d.get('sources', ['Title of the source. Publisher, date. <span class="pp-tag">Type</span>'] * 2))
    return f'''<section class="pp-hero"><div class="wrap">
<div class="pp-text"><p class="pp-eyebrow">{d.get('sector', 'Sector')}, {(st or 'status').lower()}</p><h1>{d.get('name', 'Project name')}</h1>
<p class="pp-lead">{d.get('summary', 'What is being built, how big it is, and how it crosses a border.')}</p></div>
<div class="pp-where">{_map(d)}<p><b>{d.get('place', 'Place, state, country')}.</b> {'Approximate route.' if d.get('route') else 'Approximate position.' if d.get('at') else 'Exact or approximate position.'}</p></div>
</div></section>
<div class="wrap pp-body">
<ol class="pp-steps{slug}" aria-label="Status">{steps}</ol>
<p class="pp-small">Confirmed on {d.get('confirmed', 'date')}</p>
<section class="pp-sec"><h2>Countries</h2><ul class="pp-countries">{countries}</ul>{missing}</section>
<section class="pp-sec pp-build"><h2>Build company</h2>{build}</section>
<section class="pp-sec"><h2>Owner and operator</h2><div class="pp-chain">
<div><h3>Owned by</h3><ul>{owners}</ul></div><div><h3>Held through</h3>{held}</div><div><h3>Operated by</h3>{run}</div></div>
<p class="pp-small pp-gap">{d.get('owners_note', 'Shares on date')}</p></section>
<section class="pp-sec"><h2>Authorities</h2><table class="pp-table pp-auth"><thead><tr><th scope="col">Organization</th><th scope="col">Power over the project</th></tr></thead><tbody>{auth}</tbody></table></section>
{_money(d)}
<section class="pp-sec"><h2>Sources</h2><ol class="pp-sources">{sources}</ol></section>
<p class="pp-small pp-record">Record {d.get('record', 'number')}. Last checked {d.get('checked', 'date')}.</p>
</div>'''
