"""The standard project page. One design; every value comes from the record passed to render().

render({}) is the empty template and shows sample words. On a real record, a missing value shows "Not found",
except the optional ones, which only appear when they are known: opening, stopped_by, stopped_on, stopped_why,
concession, notes. Values are trusted HTML prepared by build.py (already escaped, with source links added there).

Record: name, sector, status, summary, place, host (country code, or a list when it is in several), at (lat, lon) or a list of them,
  route [[(lat, lon), ...], ...] one list for each line, confirmed, opening ("Expected to open in 2028"),
  stage (last stage reached, when suspended or cancelled), stopped_by, stopped_on, stopped_why,
  countries [(name, roles)], missing_roles, builder, builder_facts {Role, Country, Type, Legal name},
  owners [((name, kind), (controller, kind) or None, share)], owners_note, company (False: held directly),
  operator, concession, authorities [(name, public or private, power)], total_label, total_kind,
  total (number), funders [(name, amount or None, kind, paid, country, payment)], one for each payment; payment is optional:
  {type, when, now (what became of it), count (payments added up in the row)}, fmt (writes an amount as words), money_note,
  builders [(name, builder_facts)] when several companies built it, each with its own job,
  sources [html], record, checked
"""
import math
import mapsvg

STEPS = ['Announced', 'In licensing', 'Licensed', 'Under construction', 'Operating']
NOT_FOUND = '<span class="pp-mute">Not found</span>'
SOURCE_TYPES = ['Official', 'Company', 'News', 'Research']  # who is speaking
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


def _fade(w, h):
    """White gradients over the neighboring land, under the host country, so the map has no edges."""
    side = lambda k, x1, y1, x2, y2: f'<linearGradient id="fade{k}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"><stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
    a, b = round(w * .2), round(h * .22)
    return ('<defs>' + side(1, 0, 0, 1, 0) + side(2, 1, 0, 0, 0) + side(3, 0, 0, 0, 1) + side(4, 0, 1, 0, 0) + '</defs>'
            f'<path fill="url(#fade1)" d="M0 0H{a}V{h}H0Z"/><path fill="url(#fade2)" d="M{w} 0H{w - a}V{h}H{w}Z"/><path fill="url(#fade3)" d="M0 0H{w}V{b}H0Z"/><path fill="url(#fade4)" d="M0 {h}H{w}V{h - b}H0Z"/>')


def _map(d, W=W, H=H, dots=()):
    """The host countries in yellow with the project's site or route; all the Americas when the record is blank.

    dots: [(lat, lon, data attributes, name)], small marks for the map of all projects.
    The map frames the whole host country, or all of them when there are several. The land around fades into the white page.
    """
    shapes = mapsvg._load()
    codes = d.get('host') or []
    codes = [codes] if isinstance(codes, str) else codes
    hosts = [mapsvg.ISO[c] for c in codes]
    at, route = d.get('at'), d.get('route') or []
    ats = [at] if isinstance(at, tuple) else list(at or [])
    marks = [p for ln in route for p in ln] or ats
    if len(hosts) > 1 and marks:
        rings = [max((r for r in shapes[h] if c != 'US' or sum(p[0] for p in r) / len(r) > -130), key=len) for c, h in zip(codes, hosts)]
        rings = [[(x, min(y, 71)) for x, y in r] for r in rings]
        if 'US' in codes and 'CA' in codes:  # leave room for Alaska at the top
            rings.append([(-141, 71), (-156, 71)])
        ref = [p for r in rings for p in r]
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
    ends = [ln[-1] for ln in route] + [route[0][0]] if route else ats
    names = _names(codes, {c: [[place(*p) for p in r] for r in rs] for c, rs in shapes.items()}, drawn + ([[place(lon, lat)] for lat, lon in ats])) if len(hosts) > 1 else ''
    small = ''.join('<circle class="pp-dot" cx="{}" cy="{}" r="6" {}><title>{}</title></circle>'.format(*place(lon, lat), attrs, name) for lat, lon, attrs, name in dots)
    marks_svg = ''.join('<circle cx="{}" cy="{}" r="8"/>'.format(*place(lon, lat)) for lat, lon in ends)
    what = 'route' if route else 'position'
    label = f'Map of the Americas with the position of {len(dots)} projects' if dots else f'Map showing the {what} of {d["name"]}' if marks and d.get('name') else 'Map of the Americas, with no project marked'
    return f'<svg class="pp-map" viewBox="0 0 {W} {H}" role="img" aria-label="{label}"><path class="pp-near" d="{near}"/>{_fade(W, H)}{own}{line}{marks_svg}{small}{names}</svg>'


def _facts(rows):
    return '<dl class="pp-facts">' + ''.join(f'<dt>{a}</dt><dd>{b or NOT_FOUND}</dd>' for a, b in rows) + '</dl>'


def _two(pair):
    return f'{pair[0]}<br><span class="pp-small">{pair[1]}</span>' if pair else NOT_FOUND


def missing(d):
    """What a record still lacks, in words, for the source email at the bottom of its page."""
    if not d:
        return []
    gaps = [word for key, word in (('builder', 'build company'), ('owners', 'owners'), ('operator', 'operator'),
                                   ('authorities', 'authorities'), ('total', 'total cost')) if not d.get(key)]
    known = sum(x[1] or 0 for x in d.get('funders', []))
    if not known or (d.get('total') or 0) > known:
        gaps.append('funders')
    return gaps


def _million(a):
    return f'US${a:,.0f} million'


COLORS = '013452'  # the order in which funders take the colors in project.css


def _payments(rows, fmt):
    """What one funder paid, behind a button: type, date and amount of each payment."""
    out = ''
    for _, amount, kind, paid, _, *extra in rows:
        x = extra[0] if extra else {}
        what = ', '.join(w for w in (x.get('type') or kind.capitalize(), x.get('now') or ('' if x.get('when') else paid.lower())) if w)
        out += f'<tr><td>{what}</td><td>{x.get("when") or "Not found"}</td><td>{fmt(amount)}</td></tr>'
    n = sum(r[5].get('count', 1) if len(r) > 5 else 1 for r in rows)
    known = all(len(r) > 5 and r[5].get('when') for r in rows)
    label = f'{n} payment{"" if n == 1 else "s"}' if known else 'Details'
    return f'<details><summary>{label}</summary><table><thead><tr><th scope="col">Type</th><th scope="col">Date</th><th scope="col">Amount</th></tr></thead><tbody>{out}</tbody></table></details>'


def _money(d):
    """One line for each funder, the largest first, and a last one for what we could not trace."""
    total, note = d.get('total'), f'<p class="pp-note">{d["money_note"]}</p>' if d.get('money_note') else ''
    label, kind, fmt = d.get('total_label', 'US$0' if not d else 'Not found'), d.get('total_kind', 'Total cost of the project'), d.get('fmt', _million)
    rows = d.get('funders', []) if d else [(f'Funder name {i}', 0, 'type', '', 'Country', {'type': 'Type', 'when': 'Date'}) for i in (1, 2)]
    groups = {}
    for r in rows:
        if r[1] is not None:
            groups.setdefault(r[0], []).append(r)
    ranked = sorted(groups.items(), key=lambda g: -sum(r[1] for r in g[1]))
    lines = [(COLORS[i % 6], n, fmt(sum(r[1] for r in g)) if d else 'US$0', sum(r[1] for r in g) or 1, g[0][4], _payments(g, fmt if d else lambda a: 'US$0')) for i, (n, g) in enumerate(ranked)]
    known, lost = sum(r[1] or 0 for r in rows), list(dict.fromkeys(r[0] for r in rows if r[1] is None))
    left = (total or 0) - known
    if left > 0 or not total or lost:
        also = f'Includes {"other " if all(x in groups for x in lost) else ""}money from {" and ".join(lost)}, amount not found' if lost else 'Funder and country not found'
        lines.append(('nf', 'Not confirmed', fmt(left) if left > 0 else 'US$0' if not d else 'Amount not found', left if left > 0 else known or 1, also, ''))
    bar = ''.join(f'<i class="pp-c{c}" style="flex-grow:{w:.1f}"></i>' for c, _, _, w, _, _ in lines)
    items = ''.join(f'<li><div class="pp-who"><i class="pp-c{c}" aria-hidden="true"></i><h3>{n}</h3><strong>{a}</strong></div><p>{sub}</p>{more}</li>' for c, n, a, _, sub, more in lines)
    return f'''<section class="pp-money"><h2>Money</h2><p class="pp-total{" pp-none" if label == "Not found" else ""}">{label}</p><p class="pp-kind">{kind}</p>
<div class="pp-bar" aria-hidden="true">{bar}</div><ul>{items}</ul>{note}</section>'''


def _status(d):
    """The five stages. A stopped project keeps the stage it reached, and says who stopped it and why when we know."""
    st = d.get('status')
    halted = st in ('Suspended', 'Cancelled')
    reached = d.get('stage') if halted else st
    now = STEPS.index(reached) if reached in STEPS else -1
    items = ''
    for i, name in enumerate(STEPS):
        cls = ('done' if i <= now else '') + (' now' if i == now and not halted else '')
        cur = ' aria-current="step"' if i == now and not halted else ''
        items += f'<li class="{cls.strip()}"{cur}>{name}</li>'
    slug = f' st-{st.lower().replace(" ", "-")}' if st else ''
    stop = ''
    if halted:
        by = f' by {d["stopped_by"]}' if d.get('stopped_by') else ''
        when = f', {d["stopped_on"]}' if d.get('stopped_on') else ''
        why = f'<p>{d["stopped_why"]}</p>' if d.get('stopped_why') else ''
        stop = f'<div class="pp-stop{slug}"><p><b>{st}{by}</b>{when}</p>{why}</div>'
    opening = 'Expected to open in year' if not d else d.get('opening', '')
    opening = f'<b>{opening}</b>' if opening else ''
    return f'''<ol class="pp-steps{slug}" aria-label="Status">{items}</ol>
{stop}<p class="pp-small pp-dates">{opening}<span>Confirmed on {d.get('confirmed', 'date')}</span></p>'''


def _sources(items):
    """The first four sources; the others open with a button when there are more than five."""
    show = items if len(items) < 6 else items[:4]
    out = '<ol class="pp-sources">' + ''.join(f'<li>{s}</li>' for s in show) + '</ol>'
    if len(items) > len(show):
        rest = ''.join(f'<li>{s}</li>' for s in items[4:])
        out += f'<details class="pp-more"><summary><span class="shut">See all {len(items)} sources</span><span class="open">Show fewer</span></summary><ol class="pp-sources" start="5">{rest}</ol></details>'
    return out


def render(d):
    blank = not d

    def val(key, sample):  # the sample word on the empty template, "Not found" on a real page
        return sample if blank else d.get(key) or NOT_FOUND

    countries = ''.join(f'<li><p>{n}</p><span>{r}</span></li>' for n, r in (d.get('countries') or [('Country', 'Role')] * (3 if blank else 0))) or f'<li>{NOT_FOUND}</li>'
    missing = f'<p class="pp-small pp-gap">{d["missing_roles"]}: not found</p>' if d.get('missing_roles') else ''
    facts = {'Role': 'Role in the construction', 'Country': 'Country', 'Type': 'Private or state-owned', 'Legal name': 'Full legal name'}
    if len(d.get('builders', [])) > 1:
        build = '<ul class="pp-builders">' + ''.join(
            f'<li><h3>{n}</h3><p>{f.get("Role") or "Role not found"}</p><details><summary>Details</summary>{_facts([(k, v) for k, v in f.items() if k != "Role"])}</details></li>' for n, f in d['builders']) + '</ul>'
    elif blank or d.get('builder'):
        have = facts if blank else {k: d.get('builder_facts', {}).get(k) for k in facts}
        build = f'<p class="pp-big{" pp-many" if "<span>" in str(d.get("builder")) else ""}">{val("builder", "Company")}</p>{_facts(have.items())}'
    else:
        text = d.get('builder_none') or 'The sources we checked don’t name the company building it.'
        build = f'<p class="pp-big pp-mute">Not found</p><p class="pp-mute pp-ask">{text}</p>'
    sample = [(('Owner name', 'Type, country'), ('organization name', ''), '0%')] * 2
    owners = ''.join('<li>{}<div><p>{}</p><span>{}{}</span></div></li>'.format(f'<b>{sh}</b>' if sh else '<span class="pp-share">Share not found</span>', a[0], a[1], f'<br>Controlled by {b[0]}' if b else '')
                     for a, b, sh in (sample if blank else d.get('owners', []))) or f'<li><p>{NOT_FOUND}</p></li>'
    if d.get('company') is False:
        held = '<p class="pp-none">No separate company</p><span>The owners hold the project directly</span>'
    elif blank or d.get('company'):
        held = f'<p>{val("company", "Company name")}</p><span>{"From the owner down to the project" if "<span>" in str(d.get("company")) else "A company created to hold this project"}</span>'
    else:
        held = f'<p>{NOT_FOUND}</p>'
    ends = 'Concession until year, if there is one' if blank else d.get('concession')
    run = f'<p>{val("operator", "Organization name")}</p>' + (f'<span>Runs the project day to day{"<br>" + ends if ends else ""}</span>' if blank or d.get('operator') else '')
    sample = [('Organization name', 'Public', 'What it can approve, change or stop'), ('Organization name', 'Private', 'What it can approve, change or stop')]
    auth = ''.join(f'<tr><th scope="row">{_two((n, k))}</th><td>{p}</td></tr>' for n, k, p in (sample if blank else d.get('authorities', []))) or f'<tr><th scope="row">{NOT_FOUND}</th><td></td></tr>'
    sources = _sources([f'Title of the source. Publisher, date. <span class="pp-tag">{t}</span>' for t in SOURCE_TYPES] if blank else d.get('sources') or [NOT_FOUND])
    note = 'Shares on date' if blank else d.get('owners_note', '')
    where = 'Exact or approximate position.' if blank else 'Approximate route.' if d.get('route') else 'Approximate position.' if d.get('at') else ''
    return f'''<section class="pp-hero"><div class="wrap">
<div class="pp-text"><p class="pp-eyebrow">{d.get('sector', 'Sector')}, {d.get('status', 'status').lower()}</p><h1>{d.get('name', 'Project name')}</h1>
<p class="pp-lead">{d.get('summary', 'What is being built, how big it is, and how it crosses a border.')}</p></div>
<div class="pp-where">{_map(d)}<p><b>{d.get('place', 'Place, state, country')}.</b> {where}</p></div>
</div></section>
<div class="wrap pp-body">
{_status(d)}
<section class="pp-sec"><h2>Countries</h2><ul class="pp-countries">{countries}</ul>{missing}</section>
<section class="pp-sec{" pp-build" if len(d.get("builders", [])) < 2 else ""}"><h2>Build company</h2>{build}</section>
<section class="pp-sec"><h2>Owner and operator</h2><div class="pp-chain">
<div><h3>Owned by</h3><ul>{owners}</ul></div><div><h3>Held through</h3>{held}</div><div><h3>Operated by</h3>{run}</div></div>
<p class="pp-small pp-gap">{note}</p></section>
<section class="pp-sec"><h2>Authorities</h2><table class="pp-table pp-auth"><thead><tr><th scope="col">Organization</th><th scope="col">Power over the project</th></tr></thead><tbody>{auth}</tbody></table></section>
{_money(d)}
<section class="pp-sec"><h2>Sources</h2>{sources}</section>
<p class="pp-small pp-record">Record {d.get('record', 'number')}. Last checked {d.get('checked', 'date')}.</p>
</div>'''
