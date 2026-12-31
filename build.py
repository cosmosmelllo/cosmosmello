"""Build the cosmosmello site from the CSV files in data/.

Usage:
  python3 build.py            # production: only rows with publish = yes
  python3 build.py --preview  # preview: drafts included, with a banner

The build stops with a list of problems if any check fails.
"""
import csv, html, os, re, shutil, sys, datetime, unicodedata
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools', x) for x in ('', 'database')]
import mapsvg, project_page, read_sheet, scenes, shapes, translate, worldmap
from urllib.parse import quote

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'public')
PREVIEW = '--preview' in sys.argv
VERSION = '0.1'
TODAY = datetime.date.today().isoformat()

COUNTRIES = {'AR': 'Argentina', 'BR': 'Brazil', 'CA': 'Canada', 'CL': 'Chile', 'PY': 'Paraguay', 'US': 'United States',
             'BO': 'Bolivia', 'CO': 'Colombia', 'EC': 'Ecuador', 'MX': 'Mexico', 'PE': 'Peru', 'UY': 'Uruguay', 'VE': 'Venezuela',
             'BS': 'The Bahamas', 'DO': 'Dominican Republic', 'SR': 'Suriname', 'SV': 'El Salvador', 'GY': 'Guyana', 'PA': 'Panama',
             # outside the Americas: funders, owners and partners
             'AU': 'Australia', 'GG': 'Guernsey', 'CN': 'China', 'ES': 'Spain', 'FR': 'France', 'GB': 'United Kingdom', 'JP': 'Japan',
             'KR': 'South Korea', 'BM': 'Bermuda', 'CH': 'Switzerland', 'MY': 'Malaysia', 'NO': 'Norway', 'PT': 'Portugal', 'RU': 'Russia', 'TR': 'Turkey'}
SECTORS = {'Transport': 'river', 'Energy': 'solimoes', 'Mining': 'laterite', 'Digital': 'violet', 'Finance': 'canopy',
           'Water': 'water', 'Public works': 'works'}
# Parent groups. The data holds only the subgroup (for example Transport); the parent is worked out here.
GROUPS = {'Infrastructure': ['Transport', 'Energy', 'Digital', 'Water', 'Public works'], 'Mining': ['Mining'], 'Finance': ['Finance']}
SHOW_TIMELINE = False  # the Timeline page waits, with its data kept in agreements.csv; True brings back the page and its links
LANGUAGES = ['pt']  # translations that are live; Spanish ('es') is written and checked, and waits for a native speaker to read it
PROTOTYPE = True  # the line at the top of every page; False removes it when the checked data is in
STATUSES = ['Announced', 'In licensing', 'Licensed', 'Under construction', 'Operating', 'Suspended', 'Cancelled']
REQUIRED = {
    'projects': ['id', 'name', 'countries', 'sector', 'status', 'summary', 'last_checked', 'sources', 'publish'],
    'timeline': ['id', 'date', 'project', 'type', 'what_happened', 'sources'],
    'policies': ['id', 'name', 'country', 'type', 'status', 'date', 'projects', 'sources'],
    'agreements': ['id', 'date', 'name', 'countries', 'kind', 'promised', 'named', 'sources', 'publish'],
    'actors': ['id', 'name', 'type', 'country'],
    'funding': ['project', 'funders', 'amount', 'kind', 'paid', 'sources'],
    'sources': ['id', 'title', 'publisher', 'date', 'url', 'type', 'language'],
}

errors, warnings = [], []
e = html.escape


def load(name):
    with open(os.path.join(ROOT, 'data', name + '.csv'), newline='') as f:
        return [{k: (v or '').strip() for k, v in r.items()} for r in csv.DictReader(f)]


def ids(s):
    return [x.strip() for x in s.split(',') if x.strip()]


# ---------------------------------------------------------------- load and check
D = {n: load(n) for n in REQUIRED}
for tab, req in REQUIRED.items():
    seen = set()
    for i, row in enumerate(D[tab], start=2):
        for f in req:
            if not row.get(f):
                errors.append(f'{tab} row {i} ({row.get("id") or "no id"}): "{f}" is empty')
        if 'id' in row and row['id'] in seen:
            errors.append(f'{tab} row {i}: id "{row["id"]}" is used twice')
        seen.add(row.get('id'))
P = {r['id']: r for r in D['projects']}
S = {r['id']: r for r in D['sources']}
A = {r['id']: r for r in D['actors']}
for r in D['projects']:
    if r['status'] not in STATUSES:
        errors.append(f'projects {r["id"]}: status "{r["status"]}" is not one of {", ".join(STATUSES)}')
    for s in ids(r['sector']):
        if s not in SECTORS:
            errors.append(f'projects {r["id"]}: sector "{s}" is not one of {", ".join(SECTORS)}')
    for c in ids(r['countries']):
        if c not in COUNTRIES:
            errors.append(f'projects {r["id"]}: country code "{c}" is unknown')
    for f in ('owners', 'builders', 'funders'):
        for a in ids(r.get(f, '')):
            if a not in A:
                errors.append(f'projects {r["id"]}: {f} names actor "{a}", which is not in Actors')
    if r['publish'] not in ('yes', 'no'):
        errors.append(f'projects {r["id"]}: publish must be yes or no')
for tab in ('projects', 'timeline', 'policies', 'agreements'):
    for r in D[tab]:
        for s in ids(r.get('sources', '')):
            if s not in S:
                errors.append(f'{tab} {r["id"]}: source "{s}" is not in Sources')
for r in D['timeline']:
    if r['project'] not in P:
        errors.append(f'timeline {r["id"]}: project "{r["project"]}" is not in Projects')
    if not re.fullmatch(r'\d{4}-\d{2}(-\d{2})?', r['date']):
        errors.append(f'timeline {r["id"]}: date "{r["date"]}" must be year-month-day, or year-month if the day is not known')
for r in D['policies']:
    for p in ids(r['projects']):
        if p not in P:
            errors.append(f'policies {r["id"]}: project "{p}" is not in Projects')
for r in D['agreements']:
    for c in ids(r['countries']):
        if c not in COUNTRIES:
            errors.append(f'agreements {r["id"]}: country code "{c}" is unknown')
    for p in ids(r['projects']):
        if p not in P:
            errors.append(f'agreements {r["id"]}: project "{p}" is not in Projects')
    if r['projects'] and not (r['outcome'] and re.fullmatch(r'\d{4}-\d{2}-\d{2}', r['outcome_date'])):
        errors.append(f'agreements {r["id"]}: a linked project needs an outcome and an outcome_date')
    if not re.fullmatch(r'\d{4}-\d{2}(-\d{2})?', r['date']):
        errors.append(f'agreements {r["id"]}: date "{r["date"]}" must be year-month-day or year-month')
for r in D['funding']:
    if r['project'] not in P or any(x not in A for x in ids(r['funders'])) or any(x not in S for x in ids(r['sources'])):
        errors.append(f'funding {r["project"]}: unknown project, funder or source')
    elif P[r['project']]['value'] and sum(float(x['amount']) for x in D['funding'] if x['project'] == r['project']) > float(P[r['project']]['value']):
        errors.append(f'funding {r["project"]}: the funders add up to more than the project costs')
for r in D['sources']:
    if not r['url'].startswith('https://'):
        errors.append(f'sources {r["id"]}: url must start with https://')
    if not r.get('archive_url'):
        warnings.append(f'sources {r["id"]}: no archived copy yet')
# Researched projects come from the new database and replace the prototype's rows
DB = read_sheet.load_csv(os.path.join(ROOT, 'data', 'database'))
DB['codes'] = {v: k for k, v in COUNTRIES.items()}
DBP = {r['id']: r for r in DB['Projects']}
for r in DB['Projects']:
    if r['id'] not in P:
        errors.append(f'database {r["id"]}: also needs a row in projects.csv')
        continue
    P[r['id']].update(name=r['name'], summary=r.get('summary', ''), status=r['status'], location=r['place'], last_checked=r['last_checked'], currency=r.get('currency', ''),
                      value=str(r.get('total_cost', '')), value_usd='', value_kind=r.get('cost_describes', '').split('. ')[0])
org, src = {r['id'] for r in DB['Organizations']}, {r['id'] for r in DB['Sources'] if r.get('date') and r.get('url', '').startswith('https://')}
for t in ('Projects', 'Organizations', 'Roles', 'Money'):
    for r in DB[t]:
        name = f'database {t} {r.get("id") or r["project"]}'
        errors += [f'{name}: {k} "{v}" is not in Sources, or has no date or link' for k, v in r.items() if (k == 'source' or k.endswith('_source')) and v not in src]
        errors += [f'{name}: organization "{x}" is unknown' for k in ('organization', 'funder', 'controlled_by', 'stopped_by') for x in ids(r.get(k, '')) if x not in org]
        if 'project' in r and (r['project'] not in DBP or not r.get('source')):
            errors.append(f'{name}: unknown project, or no source')
for r in DB['Projects']:
    if r.get('total_cost') and sum(m.get('amount', 0) for m in DB['Money'] if m['project'] == r['id']) > r['total_cost']:
        errors.append(f'database {r["id"]}: the funders add up to more than the total')
if errors:
    print('BUILD STOPPED. Fix these rows, then publish again:\n- ' + '\n- '.join(errors))
    sys.exit(1)

# only published rows, unless preview
live = [r for r in D['projects'] if PREVIEW or r['publish'] == 'yes']
LIVE = {r['id'] for r in live}
events = sorted([r for r in D['timeline'] if r['project'] in LIVE], key=lambda r: r['date'], reverse=True)
policies = [r for r in D['policies'] if any(p in LIVE for p in ids(r['projects']))]


# ---------------------------------------------------------------- helpers
def country_names(codes):
    return [COUNTRIES[c] for c in ids(codes)]


def route(p):
    return ', '.join(country_names(p['countries']))


def money(amount, currency):
    if not amount:
        return ''
    v = float(amount)
    sym = {'USD': 'US$', 'BRL': 'R$', 'CAD': 'C$'}.get(currency, currency + ' ')
    if v >= 1e9:
        return f'{sym}{v / 1e9:.3f}'.rstrip('0').rstrip('.') + ' billion'
    if v >= 1e6:
        return f'{sym}{v / 1e6:.0f} million'
    return f'{sym}{v:,.0f}'


def fdate(d):
    try:
        if len(d) == 7:
            return datetime.datetime.strptime(d, '%Y-%m').strftime('%b %Y')
        return datetime.datetime.strptime(d, '%Y-%m-%d').strftime('%-d %b %Y')
    except ValueError:
        return d


def elapsed(a, b):
    # plain words for the time between two dates, for example "10 years, 7 months"
    x, y = (datetime.date.fromisoformat(d if len(d) == 10 else d + '-01') for d in (a, b))
    m = (y.year - x.year) * 12 + y.month - x.month - (y.day < x.day)
    if m < 1:
        n = (y - x).days
        return f'{n} day' + ('' if n == 1 else 's')
    parts = [(m // 12, 'year'), (m % 12, 'month')]
    return ', '.join(f'{n} {w}' + ('' if n == 1 else 's') for n, w in parts if n)


def az(p):
    return unicodedata.normalize('NFD', p['name']).encode('ascii', 'ignore').decode().lower()


def status_dot(st):
    return f'<span class="status st-{st.lower().replace(" ", "-")}">{e(st)}</span>'


def progress(st, unofficial=''):
    """Five steps from plan to operation. Suspended and cancelled left the path, so they show only the dot."""
    steps = ['Announced', 'In licensing', 'Licensed', 'Under construction', 'Operating']
    if unofficial == 'yes':
        return f'<p class="prog-off">{status_dot(st)} <span class="muted">· unofficial, see the summary</span></p>'
    if st not in steps:
        return f'<p class="prog-off">{status_dot(st)}</p>'
    n = steps.index(st)
    lis = ''.join(f'<li class="{"done" if i <= n else ""}{" now" if i == n else ""}"{" aria-current=\'step\'" if i == n else ""}>{x}</li>' for i, x in enumerate(steps))
    return f'<ol class="pp-steps st-{st.lower().replace(" ", "-")}" aria-label="Status: {e(st)}">{lis}</ol>'


def src_links(sids):
    out = []
    for s in ids(sids):
        r = S[s]
        out.append(f'<a href="{e(r["url"])}" rel="noopener">{e(r["publisher"])}, {e(fdate(r["date"]))}</a>')
    return '; '.join(out)


SUN_MARK = '''<svg viewBox="0 0 40 24" width="34" height="20" aria-hidden="true" class="mark"><clipPath id="m{c}"><rect x="0" y="0" width="40" height="18"/></clipPath><circle cx="20" cy="18" r="11" fill="#e8c46e" clip-path="url(#m{c})"/><line x1="2" y1="18" x2="38" y2="18" stroke="{c2}" stroke-width="1.6"/><rect x="12" y="21" width="16" height="2" rx="1" fill="#8cc0d8"/></svg>'''
CITE = f'Mello, M. (2026). <em>cosmosmello: An Open Tracker of Integration in the Americas</em> (Version {VERSION}). cosmosmello.com'


CONTACT = 'mikaelmello.p@gmail.com'


def source_link(about='', gaps=()):
    """An email with the project and its gaps already written in it."""
    subject = f'Source for {about}' if about else 'Source for cosmosmello'
    lines = ([f'Project: {about}'] if about else []) + ([f'Still missing: {", ".join(gaps)}'] if gaps else []) + ['What I found:', '', 'Link to the source:', '']
    href = f'mailto:{CONTACT}?subject={quote(subject)}&body={quote(chr(13) + chr(10)).join(quote(x) for x in lines)}'
    return e(href)


def source_row(about='', gaps=()):
    """The yellow row at the bottom of every page: the promise, and the button to send a source."""
    return f'''<aside class="plain" aria-labelledby="source-row"><div class="wrap"><div><h2 id="source-row">Every fact has a source.</h2><p>When we can’t find one, we say so. If you have it, tell us.</p></div><div class="browse"><a class="btn" href="{source_link(about, gaps)}">Send a source</a><a class="btn line" href="/about/#methodology">How it works</a></div></div></aside>'''


ORGS = [o for o in DB['Organizations']] + D['actors']
NAMES = {n.removeprefix(x) for o in ORGS for n in (o['name'], o.get('legal_name') or '') if n for x in ('', 'The ')}
NAMES.add('Mikael Mello')
PLACES = {p.get('location') or p.get('place') for p in live} | {p['place'] for p in DBP.values()}
TRANSLATORS = {k: translate.Translator(os.path.join(ROOT, 'data', 'translations.csv'), k, COUNTRIES.values(), NAMES) for k in ('pt', 'es')}
untranslated = []


def write(path, lang, doc):
    path = path if lang == 'en' else f'/{lang}{path}'
    dest = os.path.join(OUT, *path.strip('/').split('/'), 'index.html')
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, 'w') as f:
        f.write(doc.replace('<!--alternates-->', translate.head_links(PATHS[-1], LANGUAGES)).replace('<!--switch-->', translate.switch(PATHS[-1], lang, LANGUAGES)))


PATHS = []


def by_name(doc):
    """The projects and the countries, in the order of their translated names."""
    key = lambda x: unicodedata.normalize('NFD', re.search(r'>([^<]+)<', re.sub(r'^<tr.*?class="ptitle"', '', x, flags=re.S))[1]).encode('ascii', 'ignore').decode().lower()
    doc = re.sub(r'(<tbody>)(.*?)(</tbody>)', lambda m: m[1] + ''.join(sorted(re.findall(r'<tr .*?</tr>', m[2], re.S), key=key)) + m[3], doc, flags=re.S)
    return re.sub(r'(<select id="f-country"><option.*?</option>)(.*?)(</select>)', lambda m: m[1] + ''.join(sorted(re.findall(r'<option.*?</option>', m[2]), key=key)) + m[3], doc, flags=re.S)


def page(path, title, body, desc='An open, sourced repository of the projects that connect the Americas to the world, and the money behind them.', active='', about='', gaps=(), about_text=''):
    """about, gaps: the project's name and what is missing in it, written into the source email. about_text: its description."""
    nav = ''.join(
        f'<a href="{href}"{" aria-current=\"page\"" if active == key else ""}>{label}</a>'
        for key, href, label in [('projects', '/projects/', 'Projects')] + [('timeline', '/timeline/', 'Timeline')] * SHOW_TIMELINE + [('about', '/about/', 'About')])
    banner = '<div class="preview">Preview · not yet approved · drafts are shown</div>' if PREVIEW else '<div class="preview">Prototype: data still being checked.</div>' if PROTOTYPE else ''
    full = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<!--alternates-->
{translate.greet(LANGUAGES) if path == '/' else ''}<link rel="preload" href="/assets/schibsted-grotesk.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/site.css">
<link rel="stylesheet" href="/assets/{'home' if path == '/' else 'project'}.css">
</head>
<body class="{'home' if path == '/' else 'list' if path == '/projects/' else 'about' if path == '/about/' else 'project'}">
{banner}
<header class="masthead"><div class="wrap head">
<a class="brand" href="/">{SUN_MARK.format(c='h', c2='#111111')}<span>cosmosmello</span></a>
<div class="head-right"><nav aria-label="Main">{nav}</nav>
<!--switch--></div>
</div></header>
<main id="main">
{body}
</main>
{source_row(about, gaps)}
<footer class="foot"><div class="wrap">
<div class="foot-top">
<div class="foot-brand"><span class="brand dark">{SUN_MARK.format(c='f', c2='#191e1a')}<span>cosmosmello</span></span><p>Independent research project, Los Angeles and Manaus.</p></div>
<nav class="foot-nav" aria-label="Footer"><a href="/projects/">Projects</a>{"<a href='/timeline/'>Timeline</a>" if SHOW_TIMELINE else ""}<a href="/about/">About</a><a href="/about/#methodology">Methodology</a><a href="/about/#contact">Contact</a></nav>
</div>
<div class="foot-base"><span>© 2026 Mikael Mello · cosmosmello.com</span><span>Data license: CC BY 4.0 · Version {VERSION}</span></div>
</div></footer>
{translate.REMEMBER}
</body>
</html>
'''
    PATHS.append(path)
    write(path, 'en', full)
    example = path.startswith('/projects/') and path != '/projects/' and path.split('/')[2] not in DBP
    for lang, t in TRANSLATORS.items():
        doc, gaps_ = t.page(full.replace(translate.greet(LANGUAGES), ''), PLACES, example)
        if lang in LANGUAGES:
            write(path, lang, by_name(doc) if path == '/projects/' else doc)
        # The description of an example project may stay in English; everything else needs its translation
        untranslated.extend((lang, path, x) for x in gaps_ if not (example and x in (about_text, desc)))


def filter_data(p):
    return f'data-countries="{e(p["countries"])}" data-sector="{e(p["sector"])}" data-status="{e(p["status"])}"'


def subsector(p):
    return e(', '.join(ids(p['sector'])).capitalize())


def places(p):
    """Positions from the map column: single points, and routes as lists of points."""
    points, lines = [], []
    for item in filter(None, (x.strip() for x in p.get('map', '').split(';'))):
        kind, rest = item.split(' ', 1)
        line = [tuple(float(n) for n in pair.split()) for pair in rest.split('>')]
        if kind == 'dot':
            points += line
        elif kind == 'route':
            lines.append(line)
    return points, lines


def hosts(p):
    """The countries the project is built in: named in the location, or crossed by the route."""
    land = mapsvg._load()
    steps = [(a[1] + (b[1] - a[1]) * t / 20, a[0] + (b[0] - a[0]) * t / 20) for ln in places(p)[1] for a, b in zip(ln, ln[1:]) for t in range(21)]
    return [c for c in ids(p['countries']) if c in mapsvg.ISO and (COUNTRIES[c] in p['location'] or any(project_page._inside(x, y, land[mapsvg.ISO[c]]) for x, y in steps))]


def project_rows(rows):
    out = ''.join(f'''<tr {filter_data(p)}><th scope="row"><a class="ptitle" href="/projects/{p["id"]}/">{e(p["name"])}</a><span class="sub">{e(route(p))}</span></th>
<td>{subsector(p)}</td><td>{status_dot(p["status"])}</td></tr>''' for p in rows)
    return f'<table class="pt"><thead><tr><th scope="col">Project</th><th scope="col">Sector</th><th scope="col">Status</th></tr></thead><tbody>{out}</tbody></table>'


def event_list(evs, show_project=True):
    if not evs:
        return '<p class="muted">No events yet.</p>'
    out = ''
    for ev in evs:
        p = P[ev['project']]
        proj = f'<a href="/projects/{p["id"]}/">{e(p["name"])}</a> · ' if show_project else ''
        out += f'''<li><time datetime="{ev["date"]}">{e(fdate(ev["date"]))}</time><div><p><b>{proj}{e(ev["type"])}</b></p><p>{e(ev["what_happened"])}</p><p class="src">Source: {src_links(ev["sources"])}</p></div></li>'''
    return f'<ol class="pp-list pp-events">{out}</ol>'


# ---------------------------------------------------------------- pages
if os.path.exists(OUT):
    shutil.rmtree(OUT)
os.makedirs(os.path.join(OUT, 'assets'))
for name in ('site.css', 'home.css', 'project.css', 'schibsted-grotesk.woff2', 'mikael-mello.jpg'):
    shutil.copy(os.path.join(ROOT, 'assets', name), os.path.join(OUT, 'assets', name))

latest_date = max([r['last_checked'] for r in live] or [TODAY])

# Filters, shared by Home and Projects
all_countries = sorted({c for p in live for c in ids(p['countries'])}, key=lambda c: COUNTRIES[c])
opts = lambda vals, label: f'<option value="">{label}</option>' + ''.join(f'<option value="{e(v)}">{e(t)}</option>' for v, t in vals)
FILTERS = f'''<div class="chiprow" role="group" aria-label="Filter projects">
<button type="button" class="chip on" data-group="All" data-sectors="" aria-pressed="true">All</button>{"".join(f'<button type="button" class="chip" data-group="{g}" data-sectors="{", ".join(v)}" aria-pressed="false">{g}</button>' for g, v in GROUPS.items() if any(x in v for p in live for x in ids(p["sector"])))}
<span class="divider" aria-hidden="true"></span>
<label class="chip select"><span class="vh">Status</span><select id="f-status">{opts([(s, s) for s in STATUSES], "Any status")}</select></label>
<label class="chip select"><span class="vh">Country</span><select id="f-country">{opts([(c, COUNTRIES[c]) for c in all_countries], "Any country")}</select></label>
</div>
<div class="chiprow sub" id="infra" role="group" aria-label="Kinds of infrastructure" hidden>
<button type="button" class="chip on" data-sectors="{", ".join(GROUPS["Infrastructure"])}" aria-pressed="true">All infrastructure</button>{"".join(f'<button type="button" class="chip" data-sectors="{x}" aria-pressed="false">{x}</button>' for x in GROUPS["Infrastructure"])}
</div>'''
FILTER_JS = f'''<script>
(function(){{var pick=[],st=document.getElementById('f-status'),co=document.getElementById('f-country'),sub=document.getElementById('infra');
var list=function(v){{return v?v.split(', '):[]}};
function run(){{var shown=0;document.querySelectorAll('.pt tbody tr,.pp-dot').forEach(function(tr){{
var has=list(tr.dataset.sector),ok=(!co.value||list(tr.dataset.countries).indexOf(co.value)>-1)&&(!pick.length||has.some(function(x){{return pick.indexOf(x)>-1}}))&&(!st.value||tr.dataset.status===st.value);
if(tr.tagName==='TR'){{tr.hidden=!ok;if(ok)shown++;}}else tr.style.display=ok?'':'none';}});document.getElementById('none').hidden=shown>0;
st.parentNode.classList.toggle('on',!!st.value);co.parentNode.classList.toggle('on',!!co.value);}}
function mark(row,b){{row.querySelectorAll('button').forEach(function(x){{var on=x===b;x.classList.toggle('on',on);x.setAttribute('aria-pressed',on)}});}}
document.querySelectorAll('.chiprow button').forEach(function(b){{b.addEventListener('click',function(){{
var row=b.closest('.chiprow');mark(row,b);pick=list(b.dataset.sectors);
if(row!==sub){{sub.hidden=b.dataset.group!=='Infrastructure';mark(sub,sub.querySelector('button'));}}run();}});}});
st.addEventListener('change',run);co.addEventListener('change',run);
function open(){{var h=location.hash.slice(1);document.querySelectorAll('.chiprow button[data-group]').forEach(function(b){{if(b.dataset.group.toLowerCase()===h)b.click();}});
sub.querySelectorAll('button').forEach(function(b){{if(b.dataset.sectors.toLowerCase().replace(' ','-')===h){{document.querySelector('[data-group=Infrastructure]').click();b.click();}}}});}}
window.addEventListener('hashchange',open);open();}})();
</script>'''

# Projects
project_page.NAMES.update(COUNTRIES)
dots = []
for p in live:
    points, lines = places(p)
    dots += [(*pt, filter_data(p), e(p['name'])) for pt in points or [ln[len(ln) // 2] for ln in lines]]
projects = f'''<section class="hero"><div class="wrap"><div class="hero-text"><h1>Projects</h1>
<p class="lead">Projects that involve a country of the Americas and cross a border, through money, companies or trade. Each one is past the announcement stage and sourced.</p></div>
<figure>{project_page._map({}, 520, 400, dots)}</figure></div></section>
<section class="sec"><div class="wrap">
{FILTERS}
{project_rows(sorted(live, key=az))}
<p class="muted" id="none" hidden>No projects match these filters.</p>
</div></section>
{FILTER_JS}'''
page('/projects/', 'Projects · cosmosmello', projects, active='projects')

# Project pages: every one is the standard page in tools/project_page.py, section by section
def named(codes):
    """Country names from codes; banks owned by many countries say International."""
    return ' and '.join(COUNTRIES.get(c, c) for c in ids(codes))


def record(p):
    """Turns a project's rows into the record that the standard page shows. What the data lacks stays out, and shows as Not found."""
    if p['id'] in DBP:
        return read_sheet.record(DB, DBP[p['id']])
    who = lambda field: [A[x] for x in ids(p.get(field, ''))]
    owners, builders, funders = who('owners'), who('builders'), who('funders')
    points, lines = places(p)
    host = hosts(p)
    in_country = lambda c, group: any(c in ids(x['country']) for x in group)
    roles = lambda c: ', '.join(w for w, yes in (('host', c in host), ('owner', in_country(c, owners)), ('builder', in_country(c, builders)), ('funder', in_country(c, funders))) if yes)
    rows = [r for r in D['funding'] if r['project'] == p['id']]
    counted = {x for r in rows for x in ids(r['funders'])}
    money_rows = [(', '.join(e(A[x]['name']) for x in ids(r['funders'])), float(r['amount']), e(r['kind']), e(r['paid']),
                   e(' and '.join(dict.fromkeys(named(A[x]['country']) for x in ids(r['funders']))))) for r in rows]
    money_rows += [(e(x['name']), None, '', '', e(named(x['country']))) for x in funders if x['id'] not in counted]
    used = list(dict.fromkeys(ids(p['sources']) + [x for r in rows for x in ids(r['sources'])]))
    d = dict(name=e(p['name']), sector=subsector(p), status=p['status'], summary=e(p['summary']), place=e(p['location']), host=host, at=points, route=lines,
             confirmed=e(fdate(p['last_checked'])), checked=e(fdate(p['last_checked'])), record=p['id'],
             countries=[(e(COUNTRIES[c]), (roles(c) or 'role not found').capitalize()) for c in ids(p['countries'])],
             owners=[((e(x['name']), e(f'{x["type"]}, {named(x["country"])}')), None, None) for x in owners],
             funders=money_rows, fmt=lambda a: money(a, p['currency']),
             sources=[f'<a href="{e(S[x]["url"])}" rel="noopener">{e(S[x]["title"])}</a>. {e(S[x]["publisher"])}, {e(fdate(S[x]["date"]))}. <span class="pp-tag">{e(S[x]["type"])}</span>' for x in used])
    if builders:
        d['builder'] = '<br>'.join(e(x['name']) for x in builders) if len(builders) == 1 else ''.join(f'<span>{e(x["name"])}</span>' for x in builders)
        d['builder_facts'] = {'Country': e(', '.join(dict.fromkeys(named(x['country']) for x in builders))), 'Type': e(', '.join(dict.fromkeys(x['type'] for x in builders)))}
    if p['value']:
        d['total'], d['total_label'], d['total_kind'] = float(p['value']), e(money(p['value'], p['currency'])), e(p['value_kind'])
        if p['currency'] != 'USD' and p['value_usd']:
            d['total_kind'] += f'<br>About {e(money(p["value_usd"], "USD"))}'
    return d


for p in live:
    d = record(p)
    page(f'/projects/{p["id"]}/', f'{p["name"]} · cosmosmello', project_page.render(d), desc=p['summary'][:155], active='projects', about=p['name'], gaps=project_page.missing(d), about_text=p['summary'])

# Home
# The moving map: every project with the countries involved in it, spread so that neighbors don't follow each other
order = sorted(live, key=lambda p: p['id'])
order = [order[i * 8 % len(order)] for i in range(len(order))] if len(order) % 2 else order
items, caps = [], ''
for p in order:
    points, lines = places(p)
    host = hosts(p)
    items.append({'id': p['id'], 'at': points[0] if points else lines[0][len(lines[0]) // 2], 'hosts': host, 'partners': [c for c in ids(p['countries']) if c not in host]})
    caps += f'<li><h3><a href="/projects/{p["id"]}/">{e(p["name"])}</a></h3><p>{e(p.get("tagline") or route(p))}</p></li>'

# The countries in the most projects, and three kinds of projects, explained
KINDS = [('Transport', 'transport'), ('Energy', 'energy'), ('Mining', 'mining')]
shown = [p for p in live if ids(p['sector'])[0] in dict(KINDS)]
links = [(n, ids(p['sector'])[0]) for p in shown for n, _ in record(p)['countries']]
picture = shapes.draw(links, KINDS, {n: c for c, n in COUNTRIES.items()})
cards = ''.join(f'<li data-k="{kind}"><a href="/projects/#{kind}" style="background:{back};color:{ink}"><span><b>{title}</b><small>{text}</small>{shapes.bars(links, kind.capitalize())}</span>{draw()}</a></li>' for kind, title, text, back, ink, draw in scenes.CARDS)

home = f'''
<section class="hero world" id="map"><div class="wrap">
<div class="hero-text"><h1>The projects that connect the Americas to the world.</h1>
<p class="lead">Mines, ports, railways and power lines across borders: who builds them, who owns them, and who pays.</p></div>
<div class="wm-side">{worldmap.draw(items)}
<div class="wm-bottom"><ul class="wm-cap">{caps}</ul><div class="wm-buttons" hidden><button type="button" data-play>Pause</button><button type="button" data-next>Next</button></div></div></div></div></section>
<section class="sec" id="projects"><div class="wrap"><h2>Who is behind what?</h2>
{picture}
<ul class="posters">{cards}</ul>
<div class="browse"><a class="btn" href="/projects/">See all projects</a>{'<span class="muted">Example data for now. It changes as real projects are added.</span>' if PROTOTYPE else ''}</div></div></section>
{worldmap.SCRIPT}'''
page('/', 'cosmosmello: the projects that connect the Americas to the world', home)

# Timeline: partnerships that could lead to projects, and the ones that did
agreements = sorted([r for r in D['agreements'] if PREVIEW or r['publish'] == 'yes'], key=lambda r: r['date'], reverse=True)


def promise_list(rows):
    out = ''
    for r in rows:
        built = [f'<a href="/projects/{p}/">{e(P[p]["name"])}</a>' for p in ids(r['projects']) if p in LIVE]
        if built:
            result = f'<b>{e(r["outcome"])} {elapsed(r["date"], r["outcome_date"])} later.</b> Project: {", ".join(built)}'
        else:
            result = f'<b>{elapsed(r["date"], TODAY)}, no project yet.</b>'
        out += f'''<li id="{r["id"]}" class="{"has" if built else "none"}"><time datetime="{r["date"]}">{e(fdate(r["date"]))}</time>
<h2>{e(r["name"])}</h2>
<p>{e(r["promised"])}</p>
<p>{result}</p>
{f'<p class="muted">Next: {e(r["watch"])}</p>' if r["watch"] else ""}
<p class="src">Sources: {src_links(r["sources"])}</p></li>'''
    return f'<ol class="annc">{out}</ol>' if rows else '<p class="muted">No entries yet.</p>'


body = f'''<section class="hero"><div class="wrap"><div class="hero-text"><h1>Timeline</h1>
<p class="lead">Partnerships that could lead to projects, and the ones that did.</p>
<p class="small">A first selection, not a complete list.</p></div></div></section>
<section class="sec"><div class="wrap">
<p class="akey"><span><i class="has"></i>Became a project</span><span><i></i>No project yet</span></p>
{promise_list(agreements)}
</div></section>'''
if SHOW_TIMELINE:
    page('/timeline/', 'Timeline · cosmosmello', body, active='timeline')

# About
TIMELINE_RULE = '''<h3>What goes on the Timeline</h3><p class="body">A partnership between at least two countries, or state companies from two countries, with a promise that could lead to something being built. It becomes a project when it meets the four rules above.</p>''' if SHOW_TIMELINE else ''
about = f'''<section class="hero"><div class="wrap"><div class="hero-text"><h1>About</h1>
<p class="lead">How projects are chosen, how facts are checked, and who is behind the work.</p></div></div></section>
<section class="sec"><div class="wrap">
<div class="aboutgrid">
<div>
<section id="methodology"><h2>Methodology</h2>
<h3>What is included</h3><p class="body">A project is tracked when it meets all four rules:</p>
<ol class="rules"><li><b>The Americas.</b> At least one country of the Americas hosts, pays for, owns, operates or builds it, or has any part in its ownership or direction. The site can be anywhere in the world.</li>
<li><b>Sector.</b> It is infrastructure, mining or finance. Infrastructure means transport, energy, digital, water, and public works such as hospitals, schools and housing.</li>
<li><b>Border.</b> It crosses a border: it uses foreign money or a foreign company, or moves goods, energy or data across a border.</li>
<li><b>Evidence.</b> It is more than an announcement, and its key facts can be sourced. This includes works that were never announced and are being built outside government control. Those need two independent sources.</li></ol>
{TIMELINE_RULE}
<h3>How it is verified</h3><p class="body">Every fact carries a source and a date. Sources are ranked: official documents first, then company filings, then established news outlets, then research and NGO reports. Contested facts need two independent sources; when sources disagree, both are shown.</p>
<h3>Statuses</h3><dl class="facts"><dt><span class="status st-announced">Announced</span></dt><dd>A public plan; no license or money yet</dd><dt><span class="status st-in-licensing">In licensing</span></dt><dd>Permits requested, studies under way</dd><dt><span class="status st-licensed">Licensed</span></dt><dd>Main permit granted</dd><dt><span class="status st-under-construction">Under construction</span></dt><dd>Works started on site</dd><dt><span class="status st-operating">Operating</span></dt><dd>In regular use</dd><dt><span class="status st-suspended">Suspended</span></dt><dd>Stopped by a court, regulator or owner</dd><dt><span class="status st-cancelled">Cancelled</span></dt><dd>Officially abandoned</dd></dl>
<h3>Money</h3><p class="body">Amounts appear in the currency the source uses, with US dollars beside them, converted at the rate on the announcement date and not adjusted for inflation. Each figure says what kind of money it is: a loan, an investment, a grant or a guarantee.</p>
<h3>Corrections</h3><p class="body">Corrections are public and dated. The old value stays in the change log, so anyone who cited it can see what changed.</p>
</section>
</div>
<div>
<section id="mikael"><h2>Mikael Mello</h2><img class="portrait" src="/assets/mikael-mello.jpg" width="640" height="640" alt="Mikael Mello"><p class="body">cosmosmello is an independent research project by Mikael Mello. He grew up in Manaus, where the Rio Negro and the Solimões run side by side before they mix, and studies Global Studies at UCLA. Brazil and the United States are his two homes.</p></section>
<section id="independence"><h2>Independence</h2><p class="body">cosmosmello takes no money from the companies or governments it covers. Any funding will be listed here. The same rules apply to every country.</p></section>
<section id="contact"><h2>Contact</h2><p class="body">Corrections, sources and questions: <a href="mailto:mikaelmello.p@gmail.com">mikaelmello.p@gmail.com</a>. Every report of an error gets an answer.</p></section>
</div></div></div></section>'''
page('/about/', 'About · cosmosmello', about, active='about')

# ---------------------------------------------------------------- translation check
if untranslated:
    seen = {}
    for lang, path, x in untranslated:
        seen.setdefault((lang, x), path)
    print(f'BUILD STOPPED. {len(seen)} texts have no translation in data/translations.csv:\n- ' + '\n- '.join(f'{lang}, {path}: {x}' for (lang, x), path in seen.items()))
    sys.exit(1)

stale = [w for w in TRANSLATORS['pt'].words if w not in TRANSLATORS['pt'].used]
if stale:
    warnings.append(f'{len(stale)} translations are not used by any page: ' + '; '.join(x[:60] for x in stale[:8]))

# ---------------------------------------------------------------- old addresses
# Pages that were public once send their visitors to Projects.
for old in ['template'] + ['timeline'] * (not SHOW_TIMELINE):
    os.makedirs(os.path.join(OUT, old))
    with open(os.path.join(OUT, old, 'index.html'), 'w') as f:
        f.write('<!doctype html><html lang="en"><meta charset="utf-8"><title>cosmosmello</title><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0;url=/projects/"><p><a href="/projects/">Projects</a></p></html>')

# ---------------------------------------------------------------- link check
bad = []
for dirpath, _, files in os.walk(OUT):
    for fn in files:
        if not fn.endswith('.html'):
            continue
        txt = open(os.path.join(dirpath, fn)).read()
        for href in re.findall(r'href="(/[^"#]*)', txt):
            target = os.path.join(OUT, href.strip('/'))
            if not (os.path.isfile(target) or os.path.isfile(os.path.join(target, 'index.html'))):
                bad.append(f'{os.path.relpath(os.path.join(dirpath, fn), OUT)} links to {href}, which does not exist')
if bad:
    print('BUILD STOPPED. Broken links:\n- ' + '\n- '.join(sorted(set(bad))))
    sys.exit(1)

pages = sum(1 for _, _, fs in os.walk(OUT) for f in fs if f.endswith('.html'))
print(f'Built {pages} pages ({"preview, drafts included" if PREVIEW else "production"}): {len(live)} projects, {len(events)} events.')
if warnings:
    print(f'{len(warnings)} warnings (the build continues):\n- ' + '\n- '.join(warnings))
