"""Turns the database workbook into the records that the Template (tools/project_page.py) shows."""
import csv, datetime, html, os
e = lambda s: html.escape(str(s))
OWNED = {'Private': 'Private', 'State-owned': 'Public', 'Mixed': 'Public and private'}


def load(path):
    from openpyxl import load_workbook
    wb = load_workbook(path, data_only=True)
    out = {}
    for t in ('Projects', 'Organizations', 'Roles', 'Money', 'Sources'):
        rows = list(wb[t].iter_rows(values_only=True))
        out[t] = [{k: v for k, v in zip(rows[0], r) if k and v not in (None, '')} for r in rows[2:] if any(v not in (None, '') for v in r)]
    out['codes'] = {r[0]: r[1] for r in wb['Countries'].iter_rows(min_row=2, values_only=True)}
    return out


def load_csv(folder):
    """The rows Mikael released to the site, exported from the database to data/database/*.csv."""
    number = ('latitude', 'longitude', 'opening_year', 'total_cost', 'cost_in_usd', 'amount', 'paid_so_far', 'share_percent', 'payments')
    out = {}
    for t in ('Projects', 'Organizations', 'Roles', 'Money', 'Sources'):
        with open(os.path.join(folder, t.lower() + '.csv'), newline='') as f:
            out[t] = [{k: float(v) if k in number else v for k, v in r.items() if v} for r in csv.DictReader(f)]
        for r in out[t]:
            r['approved'] = 'yes'  # a row is exported only after he releases it
    return out


def funders(m):
    return [x.strip() for x in m['funder'].split(',')]


def payment(m):
    """One payment in words: its type, when, what became of it, and how many payments the row adds up."""
    d = m.get('paid_date')
    d = datetime.date.fromisoformat(d) if isinstance(d, str) else d
    return dict(type=e(m.get('payment') or m.get('type', '')), when=e(m.get('dates') or (f'{d:%b %Y}' if d else '')), now=e(m.get('now', '')), count=int(m.get('payments', 1)))


def day(d):
    if isinstance(d, str):
        d = datetime.date.fromisoformat(d)
    return f'{d.day} {d:%b %Y}'


def big(v, cur):
    s = {'USD': 'US$', 'BRL': 'R$', 'CAD': 'C$', 'EUR': '€', 'GBP': '£'}.get(cur, cur + ' ')
    for n, w in ((1e9, 'billion'), (1e6, 'million')):
        if v >= n:
            return f'{s}{v / n:.3f}'.rstrip('0').rstrip('.') + ' ' + w
    return f'{s}{v:,.0f}'


def record(db, p):
    O, S = {o['id']: o for o in db['Organizations']}, {s['id']: s for s in db['Sources']}
    ok = lambda t: [r for r in db[t] if r.get('project') == p['id'] and r.get('approved') == 'yes']
    roles, money = ok('Roles'), ok('Money')
    by = lambda k: [r for r in roles if r['role'] == k]
    country = lambda o: o.get('controlling_country') if o.get('control_confirmed') == 'yes' and o.get('controlling_country') else o.get('registered_in')
    names = lambda rs: ''.join(f'<span>{e(O[r["organization"]]["name"])}</span>' for r in rs) if len(rs) > 1 else ''.join(e(O[r['organization']]['name']) for r in rs)
    join = lambda xs: ', '.join(dict.fromkeys(e(x) for x in xs if x)) or None
    cur = p.get('currency', 'USD')
    hosts = [x.strip() for x in p.get('built_in', '').split(',') if x.strip()]
    groups = [('host', set(hosts))] + [(w, {country(O[r['organization']]) for r in by(k)}) for w, k in (('owner', 'Owner'), ('builder', 'Builder'), ('operator', 'Operator'))] + [('funder', {country(O[x]) for m in money for x in funders(m)})]
    seen = list(dict.fromkeys(hosts + [c for _, g in groups for c in sorted(x for x in g if x and x != 'International')]))
    used = [p.get(k) for k in p if k.endswith('_source')] + [r.get('source') for r in roles + money] + [O[x].get('source') for x in {r['organization'] for r in roles} | {x for m in money for x in funders(m)}]
    owners = []
    for r in by('Owner'):
        o = O[r['organization']]; c = O.get(o.get('controlled_by'))
        owners.append(((e(o['name']), e(', '.join(filter(None, [o.get('kind'), country(o)])))), (e(c['name']), '') if c else None, f'{r["share_percent"]:g}%' if r.get('share_percent') is not None else None))
    d = dict(name=e(p['name']), sector=e(', '.join(filter(None, [p.get('sector'), (p.get('sector_2') or '').lower()]))), status=p['status'], summary=e(p.get('summary', '')), place=e(p.get('place', '')),
             host=[db['codes'][h] for h in hosts], confirmed=day(p['status_confirmed_on']), record=p['id'], checked=day(p['last_checked']),
             countries=[(e(c), ', '.join(w for w, g in groups if c in g).capitalize()) for c in seen],
             owners=owners, authorities=[(e(O[r['organization']]['name']), OWNED.get(O[r['organization']].get('ownership'), 'Not found'), e(r.get('detail', ''))) for r in by('Authority')],
             operator=names(by('Operator')) or None, company=False if p.get('held_directly') == 'yes' else names(by('Held through')) or None,
             funders=[(e(' and '.join(O[x]['name'].removeprefix('The ') for x in funders(m))), m.get('amount'), e(m.get('type', '')).lower(), f'{big(m["paid_so_far"], cur)} paid so far' if m.get('paid_so_far') is not None else 'Amount paid not found',
                       e(' and '.join(dict.fromkeys(country(O[x]) or 'Country not found' for x in funders(m)))), payment(m)) for m in money],
             fmt=lambda a: big(a, cur), sources=[f'<a href="{e(S[x]["url"])}" rel="noopener">{e(S[x]["title"])}</a>. {e(S[x]["publisher"])}, {day(S[x]["date"])}. <span class="pp-tag">{e(S[x]["kind"])}</span>' for x in sorted({u for u in used if u})])
    if p.get('route'):
        d['route'] = [[tuple(float(n) for n in q.split()) for q in ln.split('>')] for ln in p['route'].split(';')]
    elif p.get('latitude') is not None:
        d['at'] = (p['latitude'], p['longitude'])
    if p.get('opening_year'):
        d['opening'] = ('Opened in ' if p['status'] == 'Operating' else 'Expected to open in ') + str(int(p['opening_year']))
    if p.get('stopped_by'):
        d.update(stopped_by=e(O[p['stopped_by']]['name']))
    if p.get('stopped_on'):
        d.update(stopped_on=day(p['stopped_on']))
    if p.get('stopped_why'):
        d.update(stopped_why=e(p['stopped_why']))
    d['stage'] = p.get('stage_reached')
    b = by('Builder')
    if b:
        bo = [O[r['organization']] for r in b]
        d['builders'] = [(e(o['name']), {'Role': e(r.get('detail', '')), 'Country': e(country(o) or ''), 'Type': e(o.get('ownership', '')), 'Legal name': e(o.get('legal_name', ''))}) for r, o in zip(b, bo)]
        d['builder'], d['builder_facts'] = names(b), {'Role': join(r.get('detail') for r in b), 'Country': join(country(o) for o in bo), 'Type': join(o.get('ownership') for o in bo), 'Legal name': join(o.get('legal_name') for o in bo)}
    until = [r['concession_until'] for r in by('Operator') if r.get('concession_until')]
    if until:
        d['concession'] = f'Concession until {until[0]}'
    dates = [r['share_date'] for r in by('Owner') if r.get('share_date')]
    if dates:
        d['owners_note'] = f'Shares on {day(max(dates))}'
    if p.get('total_cost'):
        d.update(total=float(p['total_cost']), total_label=big(p['total_cost'], cur), total_kind=e(p.get('cost_describes', 'Total cost').split('. ')[0]) + (f'<br>About {big(p["cost_in_usd"], "USD")}' if p.get('cost_in_usd') else ''))
    return d
