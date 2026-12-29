"""The standard project page. One design; every value comes from the record passed to render().

A field that is missing from the record shows its standard blank value, so render({}) is the empty template.
Values are trusted HTML prepared by build.py (already escaped, with source links added there).

Record: name, sector, status, summary, place, host (country code), at (lat, lon), confirmed,
  countries [(name, roles)], missing_roles, builder, builder_facts {label: value},
  operator, concession, company, owners [((name, kind), (controller, kind), share)], owners_note,
  authorities [(name, public or private, power)], total_label, total_kind, total (number, millions of US dollars),
  funders [(name, amount in millions, kind, paid)], money_note, sources [html], record, checked
"""
import math
import mapsvg

STEPS = ['Announced', 'In licensing', 'Licensed', 'Under construction', 'Operating']
NOT_FOUND = '<span class="pp-mute">Not found</span>'
W, H = 520, 330


def _map(d):
    """The host country with its neighbours and the project's position; all the Americas when the record is blank."""
    shapes = mapsvg._load()
    host = mapsvg.ISO.get(d.get('host', ''))
    at = d.get('at')
    if host:
        rings = shapes[host]
        if d['host'] == 'US':  # frame the contiguous states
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
    s = min((W - 56) / (x1 - x0), (H - 44) / (y1 - y0))

    def place(lon, lat):
        x, y = proj(lon, lat)
        return round(W / 2 + (x - (x0 + x1) / 2) * s, 1), round(H / 2 + (y - (y0 + y1) / 2) * s, 1)

    def path(rs):
        out = ''
        for r in rs:
            line = []
            for p in r:
                x, y = place(*p)
                q = (max(-40, min(W + 40, x)), max(-40, min(H + 40, y)))
                if not line or abs(q[0] - line[-1][0]) + abs(q[1] - line[-1][1]) > 1.5:
                    line.append(q)
            if len(line) > 3:
                out += 'M' + ' '.join(f'{x:g} {y:g}' for x, y in line) + 'Z'
        return out

    near = path([r for c, rs in shapes.items() if c != host for r in rs])
    own = f'<path class="pp-host" d="{path(shapes[host])}"/>' if host else ''
    dot = '<circle cx="{}" cy="{}" r="8"/>'.format(*place(at[1], at[0])) if at else ''
    label = f'Map showing the position of {d["name"]}' if at and d.get('name') else 'Map of the Americas, with no project marked'
    return f'<svg class="pp-map" viewBox="0 0 {W} {H}" role="img" aria-label="{label}"><path class="pp-near" d="{near}"/>{own}{dot}</svg>'


def _facts(rows):
    return '<dl class="pp-facts">' + ''.join(f'<dt>{a}</dt><dd>{b or NOT_FOUND}</dd>' for a, b in rows) + '</dl>'


def _two(pair):
    return f'{pair[0]}<br><span class="pp-small">{pair[1]}</span>' if pair else NOT_FOUND


def _money(d):
    total = d.get('total')
    funders = d.get('funders', [])
    if total is None:  # blank: equal, empty parts
        parts = [('0%', 'Funder name', 'US$0, type', 'US$0 paid so far', 25, 'e')] * 3 + [('0%', 'Not found', 'US$0', 'Funder not traced', 25, 'nf')]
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
    countries = ''.join(f'<li><p>{n}</p><span>{r}</span></li>' for n, r in d.get('countries', [('Country', 'Host'), ('Country', 'Owner, operator'), ('Country', 'Builder, funder')]))
    missing = f'<p class="pp-small pp-gap">{d["missing_roles"]}: not found</p>' if d.get('missing_roles') else ''
    facts = d.get('builder_facts', {'Role': 'Role in the construction', 'Country': 'Country', 'Type': 'Private or state-owned', 'Legal name': 'Full legal name'})
    builder = d.get('builder', 'Company')
    build = f'<p class="pp-big">{builder}</p>{_facts(facts.items())}' if builder else '<p class="pp-big pp-mute">Not found</p><p class="pp-mute">The sources we checked don’t name the company that built it.</p>'
    run = [('Operated by', d.get('operator', 'Organization name'))]
    if d.get('concession', 'Year it ends, if there is one'):
        run.append(('Concession', d.get('concession', 'Year it ends, if there is one')))
    run.append(('Project company', d.get('company', 'Company name')))
    blank_owner = (('Owner name', 'Type, country'), ('Controlling organization', 'Type, country'), '0%')
    owners = ''.join(f'<tr><th scope="row">{_two(a)}</th><td>{_two(b)}</td><td class="r">{s}</td></tr>' for a, b, s in d.get('owners', [blank_owner, blank_owner]))
    blank_auth = [('Organization name', 'Public', 'What it can approve, change or stop'), ('Organization name', 'Private', 'What it can approve, change or stop')]
    auth = ''.join(f'<tr><th scope="row">{_two((n, k))}</th><td>{p}</td></tr>' for n, k, p in d.get('authorities', blank_auth))
    sources = ''.join(f'<li>{s}</li>' for s in d.get('sources', ['Title of the source. Publisher, date. <span class="pp-tag">Type</span>'] * 2))
    return f'''<section class="pp-hero"><div class="wrap">
<div class="pp-text"><p class="pp-eyebrow">{d.get('sector', 'Sector')}, {(st or 'status').lower()}</p><h1>{d.get('name', 'Project name')}</h1>
<p class="pp-lead">{d.get('summary', 'What is being built, how big it is, and how it crosses a border.')}</p></div>
<div class="pp-where">{_map(d)}<p><b>{d.get('place', 'Place, state, country')}.</b> {'Approximate position.' if d.get('at') else 'Exact or approximate position.'}</p></div>
</div></section>
<div class="wrap pp-body">
<ol class="pp-steps{slug}" aria-label="Status">{steps}</ol>
<p class="pp-small">Confirmed on {d.get('confirmed', 'date')}</p>
<section class="pp-sec"><h2>Countries</h2><ul class="pp-countries">{countries}</ul>{missing}</section>
<div class="pp-row"><section class="pp-build"><h2>Build company</h2>{build}</section>
<section class="pp-own"><h2>Owner and operator</h2>{_facts(run)}
<table class="pp-table pp-owners"><thead><tr><th scope="col">Owned by</th><th scope="col">Who controls it</th><th scope="col" class="r">Share</th></tr></thead><tbody>{owners}</tbody></table>
<p class="pp-small">{d.get('owners_note', 'Shares on date')}</p></section></div>
<section class="pp-sec"><h2>Authorities</h2><table class="pp-table pp-auth"><thead><tr><th scope="col">Organization</th><th scope="col">Power over the project</th></tr></thead><tbody>{auth}</tbody></table></section>
{_money(d)}
<section class="pp-sec"><h2>Sources</h2><ol class="pp-sources">{sources}</ol></section>
<p class="pp-small pp-record">Record {d.get('record', 'number')}. Last checked {d.get('checked', 'date')}.</p>
</div>'''
