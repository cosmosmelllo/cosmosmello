"""Build the cosmosmello site from the CSV files in data/.

Usage:
  python3 build.py            # production: only rows with publish = yes
  python3 build.py --preview  # preview: drafts included, with a banner

The build stops with a list of problems if any check fails.
"""
import csv, html, os, re, shutil, sys, datetime, unicodedata
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools'))
import mapsvg, project_page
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
             'AU': 'Australia', 'CN': 'China', 'ES': 'Spain', 'FR': 'France', 'GB': 'United Kingdom', 'JP': 'Japan',
             'KR': 'South Korea', 'MY': 'Malaysia', 'NO': 'Norway', 'PT': 'Portugal', 'RU': 'Russia', 'TR': 'Turkey'}
SECTORS = {'Transport': 'river', 'Energy': 'solimoes', 'Mining': 'laterite', 'Digital': 'violet', 'Finance': 'canopy',
           'Water': 'water', 'Public works': 'works'}
# Parent groups. The data holds only the subgroup (for example Transport); the parent is worked out here.
GROUPS = {'Infrastructure': ['Transport', 'Energy', 'Digital', 'Water', 'Public works'], 'Mining': ['Mining'], 'Finance': ['Finance']}
STATUSES = ['Announced', 'In licensing', 'Licensed', 'Under construction', 'Operating', 'Suspended', 'Cancelled']
REQUIRED = {
    'projects': ['id', 'name', 'countries', 'sector', 'status', 'summary', 'last_checked', 'sources', 'publish'],
    'timeline': ['id', 'date', 'project', 'type', 'what_happened', 'sources'],
    'policies': ['id', 'name', 'country', 'type', 'status', 'date', 'projects', 'sources'],
    'agreements': ['id', 'date', 'name', 'countries', 'kind', 'promised', 'named', 'sources', 'publish'],
    'actors': ['id', 'name', 'type', 'country'],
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
        if row.get('id') in seen:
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
for r in D['sources']:
    if not r['url'].startswith('https://'):
        errors.append(f'sources {r["id"]}: url must start with https://')
    if not r.get('archive_url'):
        warnings.append(f'sources {r["id"]}: no archived copy yet')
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
        return f'{sym} {v / 1e9:.1f} billion'.replace('.0 ', ' ')
    if v >= 1e6:
        return f'{sym} {v / 1e6:.0f} million'
    return f'{sym} {v:,.0f}'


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


def sector_label(sector):
    infra = [x.lower() for x in ids(sector) if x in GROUPS['Infrastructure']]
    rest = [x for x in ids(sector) if x not in GROUPS['Infrastructure']]
    return e(' · '.join(([f'Infrastructure ({", ".join(infra)})'] if infra else []) + rest))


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
    return f'<ol class="prog st-{st.lower().replace(" ", "-")}" aria-label="Status: {e(st)}">{lis}</ol>'


def src_links(sids):
    out = []
    for s in ids(sids):
        r = S[s]
        out.append(f'<a href="{e(r["url"])}" rel="noopener">{e(r["publisher"])}, {e(fdate(r["date"]))}</a>')
    return '; '.join(out)


SUN_MARK = '''<svg viewBox="0 0 40 24" width="34" height="20" aria-hidden="true" class="mark"><clipPath id="m{c}"><rect x="0" y="0" width="40" height="18"/></clipPath><circle cx="20" cy="18" r="11" fill="#e8c46e" clip-path="url(#m{c})"/><line x1="2" y1="18" x2="38" y2="18" stroke="{c2}" stroke-width="1.6"/><rect x="12" y="21" width="16" height="2" rx="1" fill="#8cc0d8"/></svg>'''
HERO = '''<svg viewBox="0 0 380 300" role="img" aria-label="A mustard sun rising over a horizon marked like a chart axis, reflected as coloured bars of different lengths"><defs><clipPath id="sky"><rect x="0" y="0" width="380" height="190"/></clipPath></defs><circle cx="190" cy="190" r="120" fill="#e8c46e" fill-opacity="0.9" clip-path="url(#sky)"/><line x1="0" y1="190" x2="380" y2="190" stroke="#191e1a" stroke-width="1.6"/><path d="M10 190V196 M40 190V196 M70 190V196 M100 190V196 M130 190V196 M160 190V196 M190 190V196 M220 190V196 M250 190V196 M280 190V196 M310 190V196 M340 190V196 M370 190V196" stroke="#191e1a" stroke-width="1.2" stroke-opacity="0.5"/><rect x="75" y="210" width="230" height="6" rx="3" fill="#8cc0d8"/><rect x="105" y="226" width="170" height="6" rx="3" fill="#e8c46e"/><rect x="87.5" y="242" width="205" height="6" rx="3" fill="#eb9575"/><rect x="130" y="258" width="120" height="6" rx="3" fill="#8fd0ae"/><rect x="150" y="274" width="80" height="6" rx="3" fill="#bcaee0"/></svg>'''
CITE = f'Mello, M. (2026). <em>cosmosmello: An Open Tracker of Integration in the Americas</em> (Version {VERSION}). cosmosmello.com'


CONTACT = 'mikaelmello.p@gmail.com'


def tell_band(about='', gaps=()):
    """The invitation to send a source, on every page."""
    subject = f'Source for {about}' if about else 'Source for cosmosmello'
    lines = ([f'Project: {about}'] if about else []) + ([f'Still missing: {", ".join(gaps)}'] if gaps else []) + ['What I found:', '', 'Link to the source:', '']
    href = f'mailto:{CONTACT}?subject={quote(subject)}&body={quote(chr(13) + chr(10)).join(quote(x) for x in lines)}'
    return f'''<aside class="tell" aria-labelledby="tell"><div class="wrap"><div><h2 id="tell">Have a source? Tell us.</h2><p>Send a document that fills a gap or corrects a mistake.</p></div><a href="{e(href)}">Send a source</a></div></aside>'''


def page(path, title, body, desc='An open, sourced repository of the projects that connect the Americas to the world, and the money behind them.', active='', project=False, about='', gaps=()):
    """project=True: the standard project page design, with its own font and header color.
    about, gaps: the project's name and what is missing in it, written into the source email."""
    nav = ''.join(
        f'<a href="{href}"{" aria-current=\"page\"" if active == key else ""}>{label}</a>'
        for key, href, label in [('projects', '/projects/', 'Projects'), ('timeline', '/timeline/', 'Timeline'),
                                 ('about', '/about/', 'About'), ('template', '/template/', 'Template')])
    fonts = '&family=Schibsted+Grotesk:wght@400;500;600;700' if project else ''
    extra = '\n<link rel="stylesheet" href="/assets/project.css">' if project else ''
    robots = '\n<meta name="robots" content="noindex">' if active == 'template' else ''
    banner = '<div class="preview">Preview · not yet approved · drafts are shown</div>' if PREVIEW else ''
    full = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Alegreya:ital,wght@0,400;0,500;0,700;1,400&family=Alegreya+Sans:wght@400;500;700&family=IBM+Plex+Mono:wght@400;500{fonts}&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/site.css">{extra}{robots}
</head>
<body{" class=" + chr(34) + "pp" + chr(34) if project else ""}>
{banner}
<header class="masthead"><div class="wrap head">
<a class="brand" href="/">{SUN_MARK.format(c='h', c2='#ffffff')}<span>cosmosmello</span></a>
<nav aria-label="Main">{nav}</nav>
</div></header>
<main id="main">
{body}
</main>
{tell_band(about, gaps)}
<footer class="foot"><div class="wrap">
<div class="foot-top">
<div class="foot-brand"><span class="brand dark">{SUN_MARK.format(c='f', c2='#191e1a')}<span>cosmosmello</span></span><p>Independent research project, Los Angeles and Manaus.</p></div>
<nav class="foot-nav" aria-label="Footer"><a href="/projects/">Projects</a><a href="/timeline/">Timeline</a><a href="/about/">About</a><a href="/about/#methodology">Methodology</a><a href="/about/#contact">Contact</a></nav>
</div>
<div class="foot-base"><span>© 2026 Mikael Mello · cosmosmello.com</span><span>Data licence: CC BY 4.0 · Version {VERSION}</span></div>
</div></footer>
</body>
</html>
'''
    dest = os.path.join(OUT, path.strip('/'), 'index.html') if path != '/' else os.path.join(OUT, 'index.html')
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, 'w') as f:
        f.write(full)


def project_rows(rows):
    out = ''
    for p in rows:
        out += f'''<tr data-countries="{e(p["countries"])}" data-sector="{e(p["sector"])}" data-status="{e(p["status"])}">
<th scope="row"><div class="pcell"><div><a class="ptitle" href="/projects/{p["id"]}/">{e(p["name"])}</a><span class="sub">{e(route(p))}</span></div></div></th>
<td>{status_dot(p["status"])}</td></tr>'''
    return f'''<div class="tablewrap"><table class="pt"><thead><tr><th scope="col" style="width:80%">Project</th><th scope="col" style="width:20%">Status</th></tr></thead>
<tbody>{out}</tbody></table></div>'''


def event_list(evs, show_project=True):
    if not evs:
        return '<p class="muted">No events yet.</p>'
    out = ''
    for ev in evs:
        p = P[ev['project']]
        proj = f'<a href="/projects/{p["id"]}/">{e(p["name"])}</a> · ' if show_project else ''
        out += f'''<li><time datetime="{ev["date"]}">{e(fdate(ev["date"]))}</time><div><p class="etype">{proj}{e(ev["type"])}</p><p>{e(ev["what_happened"])}</p><p class="src">Source: {src_links(ev["sources"])}</p></div></li>'''
    return f'<ol class="events">{out}</ol>'


# ---------------------------------------------------------------- pages
if os.path.exists(OUT):
    shutil.rmtree(OUT)
os.makedirs(os.path.join(OUT, 'assets'))
for name in ('site.css', 'project.css', 'mikael-mello.jpg'):
    shutil.copy(os.path.join(ROOT, 'assets', name), os.path.join(OUT, 'assets', name))

latest_date = max([r['last_checked'] for r in live] or [TODAY])

# Filters, shared by Home and Projects
all_countries = sorted({c for p in live for c in ids(p['countries'])}, key=lambda c: COUNTRIES[c])
opts = lambda vals, label: f'<option value="">{label}</option>' + ''.join(f'<option value="{e(v)}">{e(t)}</option>' for v, t in vals)
FILTERS = f'''<div class="chiprow" role="group" aria-label="Filter projects">
<button type="button" class="chip on" data-group="All" data-sectors="" aria-pressed="true">All</button>{"".join(f'<button type="button" class="chip" data-group="{g}" data-sectors="{", ".join(v)}" aria-pressed="false">{g}</button>' for g, v in GROUPS.items())}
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
function run(){{var shown=0;document.querySelectorAll('.pt tbody tr').forEach(function(tr){{
var has=list(tr.dataset.sector),ok=(!co.value||list(tr.dataset.countries).indexOf(co.value)>-1)&&(!pick.length||has.some(function(x){{return pick.indexOf(x)>-1}}))&&(!st.value||tr.dataset.status===st.value);
tr.hidden=!ok;if(ok)shown++;}});document.getElementById('none').hidden=shown>0;
st.parentNode.classList.toggle('on',!!st.value);co.parentNode.classList.toggle('on',!!co.value);}}
function mark(row,b){{row.querySelectorAll('button').forEach(function(x){{var on=x===b;x.classList.toggle('on',on);x.setAttribute('aria-pressed',on)}});}}
document.querySelectorAll('.chiprow button').forEach(function(b){{b.addEventListener('click',function(){{
var row=b.closest('.chiprow');mark(row,b);pick=list(b.dataset.sectors);
if(row!==sub){{sub.hidden=b.dataset.group!=='Infrastructure';mark(sub,sub.querySelector('button'));}}run();}});}});
st.addEventListener('change',run);co.addEventListener('change',run);
function open(){{var h=location.hash.slice(1);document.querySelectorAll('.chiprow button[data-group]').forEach(function(b){{if(b.dataset.group.toLowerCase()===h)b.click();}});}}
window.addEventListener('hashchange',open);open();}})();
</script>'''

# Home
def cards(rows):
    out = ''
    for p in rows:
        fig = f'<p class="cfig">{e(money(p["value"], p["currency"]))}<span>{e(p["value_kind"])}</span></p>' if p['value'] else ''
        out += f'''<li class="card" data-countries="{e(p["countries"])}" data-sector="{e(p["sector"])}" data-status="{e(p["status"])}"><h3><a href="/projects/{p["id"]}/">{e(p["name"])}</a></h3>
<p class="ctag">{e(p.get("tagline") or "")}</p>
<p class="cmeta">{e(route(p))}</p>
{fig}
<p class="cfoot">{status_dot(p["status"])}</p></li>'''
    return f'<ul class="cards">{out}</ul>'


# Home shows the 3 projects with the newest events; the rest live on the Projects page
newest = {}
for ev in events:
    newest[ev['project']] = max(newest.get(ev['project'], ''), ev['date'])
featured = sorted(live, key=lambda p: newest.get(p['id'], ''), reverse=True)[:3]
browse = f'<a class="btn" href="/projects/">All {len(live)}</a>' + ''.join(f'<a class="chip" href="/projects/#{g.lower()}">{g}</a>' for g in GROUPS)

home = f'''
<section class="hero compact"><div class="wrap hero-in">
<div class="hero-text"><h1>The projects that connect the Americas to the world.</h1>
<p class="lead">A repository of projects that reach across borders, and the money behind them.</p></div>
<figure class="hero-fig">{HERO}</figure></div></section>
<section class="sec tint" id="projects"><div class="wrap">
<div class="sechead"><h2>Recently updated</h2><span class="muted">Last checked {e(fdate(latest_date))}</span></div>
{cards(featured)}
<div class="browse">{browse}</div>
</div></section>
<section class="sec" id="about"><div class="wrap closing">
<p class="body">Every fact here carries a source and a date. cosmosmello is an independent research project by Mikael Mello.</p>
<a class="btn" href="/about/">About</a>
</div></section>'''
page('/', 'cosmosmello: the projects that connect the Americas to the world', home)

# Projects
projects = f'''<section class="sec"><div class="wrap">
<p class="eyebrow violet">Projects</p><h1 class="ph">Projects</h1>
<p class="lead narrow">Projects that involve a country of the Americas and cross a border, through money, companies or trade. Each one is past the announcement stage and sourced.</p>
{FILTERS}
{project_rows(sorted(live, key=az))}
<p class="muted" id="none" hidden>No projects match these filters.</p>
</div></section>
{FILTER_JS}'''
page('/projects/', 'Projects · cosmosmello', projects, active='projects')

# Project pages
for p in live:
    pevents = [ev for ev in events if ev['project'] == p['id']]
    ppol = [r for r in policies if p['id'] in ids(r['projects'])]
    used = []
    for s in ids(p['sources']) + [s for ev in pevents for s in ids(ev['sources'])] + [s for r in ppol for s in ids(r['sources'])]:
        if s not in used:
            used.append(s)
    def actor_list(field):
        a = ids(p.get(field, ''))
        return ', '.join(f'{e(A[x]["name"])}' for x in a) if a else '<span class="muted">Not known yet</span>'
    facts = [('Countries', e(', '.join(country_names(p['countries'])))), ('Sector', sector_label(p['sector'])),
             ('Status', status_dot(p['status'])), ('Location', e(p['location']) or '<span class="muted">Not known yet</span>'),
             ('Last checked', e(fdate(p['last_checked'])))]
    came = [r for r in D['agreements'] if p['id'] in ids(r['projects']) and (PREVIEW or r['publish'] == 'yes')]
    if came:
        facts.insert(-1, ('Came from', '<br>'.join(f'<a href="/timeline/#{r["id"]}">{e(r["name"])}</a>, {r["date"][:4]}' for r in came)))
    money_html = (f'<p class="figure">{e(money(p["value"], p["currency"]))}</p><p class="muted">{e(p["value_kind"])}'
                  + (f' · about {e(money(p["value_usd"], "USD"))}' if p['currency'] != 'USD' and p['value_usd'] else '') + '</p>') if p['value'] else '<p class="muted">No sourced figure yet.</p>'
    pol_html = ''.join(f'<li><b>{e(r["name"])}</b> · {e(COUNTRIES.get(r["country"], r["country"]))} · {e(r["status"])} since {e(fdate(r["date"]))}<br><span class="src">Source: {src_links(r["sources"])}</span></li>' for r in ppol) or '<li class="muted">None recorded yet.</li>'
    src_html = ''.join(f'<li id="{s}"><a href="{e(S[s]["url"])}" rel="noopener">{e(S[s]["title"])}</a>. {e(S[s]["publisher"])}, {e(fdate(S[s]["date"]))}. <span class="tag">{e(S[s]["type"])}</span>{" <a href=\"" + e(S[s]["archive_url"]) + "\">Saved copy</a>" if S[s]["archive_url"] else ""}</li>' for s in used)
    map_html = ''
    if p.get('map'):
        kinds = {it.strip().split(' ', 1)[0] for it in p['map'].split(';') if it.strip()}
        key = ('<span class="key"></span>route ' if 'route' in kinds else '') + ('<span class="key d"></span>money ' if 'money' in kinds else '')
        map_html = f'<figure class="pmap">{mapsvg.svg(300, 200, p["map"], ids(p["countries"]), p["sector"], label="Map of " + p["name"] + ": " + p["location"], zoom=True)}<figcaption>{key + "· " if key else ""}{e(p["location"])} · positions approximate</figcaption></figure>'
    cite = f'Mello, M. (2026). {e(p["name"])}. In <em>cosmosmello: An Open Tracker of Integration in the Americas</em> (Version {VERSION}). cosmosmello.com/projects/{p["id"]}/. Accessed [DATE].'
    body = f'''<section class="sec"><div class="wrap">
<p class="crumbs"><a href="/projects/">Projects</a> / {e(p["name"])}</p>
<div class="pgrid">
<div class="pmain">
<div class="ptop"><div><h1 class="ph">{e(p["name"])}</h1><p class="sub big">{e(route(p))}</p></div></div>
{progress(p["status"], p.get("unofficial", ""))}
{map_html.replace('class="pmap"', 'class="pmap mob"').replace('mc300200', 'mm300200')}
<section id="summary"><h2 class="h3">Summary</h2><p class="body">{e(p["summary"])}</p><p class="src">Sources: {src_links(p["sources"])}</p></section>
<section id="money"><h2 class="h3">Money</h2>{money_html}</section>
<section id="actors"><h2 class="h3">Actors</h2><dl class="facts"><dt>Owners</dt><dd>{actor_list("owners")}</dd><dt>Builders</dt><dd>{actor_list("builders")}</dd><dt>Funders</dt><dd>{actor_list("funders")}</dd></dl></section>
<section id="timeline"><h2 class="h3">Timeline</h2>{event_list(pevents, show_project=False)}</section>
<section id="policies"><h2 class="h3">Policies</h2><ul class="plain">{pol_html}</ul></section>
<section id="sources"><h2 class="h3">Sources</h2><ol class="sources">{src_html}</ol></section>
</div>
<aside class="pside">
{map_html}
<div class="factsbox"><p class="eyebrow river">Facts</p><dl class="facts">{"".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in facts)}</dl></div>
</aside>
</div></div></section>'''
    page(f'/projects/{p["id"]}/', f'{p["name"]} · cosmosmello', body, desc=p['summary'][:155], active='projects', about=p['name'],
         gaps=[word for key, word in (('builders', 'build company'), ('owners', 'owners'), ('value', 'total cost'), ('funders', 'funders')) if not p[key]])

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


body = f'''<section class="sec"><div class="wrap">
<h1 class="ph">Timeline</h1>
<p class="lead narrow">Partnerships that could lead to projects, and the ones that did.</p>
<p class="muted">A first selection, not a complete list.</p>
<p class="akey"><span><i class="has"></i>Became a project</span><span><i></i>No project yet</span></p>
{promise_list(agreements)}
</div></section>'''
page('/timeline/', 'Timeline · cosmosmello', body, active='timeline')

# About
about = f'''<section class="sec"><div class="wrap">
<p class="eyebrow laterite">About</p><h1 class="ph">About the tracker</h1>
<div class="aboutgrid">
<div>
<section id="methodology"><h2>Methodology</h2>
<h3>What is included</h3><p class="body">A project is tracked when it meets all four rules:</p>
<ol class="rules"><li><b>The Americas.</b> At least one country of the Americas hosts, pays for, owns, operates or builds it, or has any part in its ownership or direction. The site can be anywhere in the world.</li>
<li><b>Sector.</b> It is infrastructure, mining or finance. Infrastructure means transport, energy, digital, water, and public works such as hospitals, schools and housing.</li>
<li><b>Border.</b> It crosses a border: it uses foreign money or a foreign company, or moves goods, energy or data across a border.</li>
<li><b>Evidence.</b> It is more than an announcement, and its key facts can be sourced. This includes works that were never announced and are being built outside government control. Those need two independent sources.</li></ol>
<h3>What goes on the Timeline</h3><p class="body">A partnership between at least two countries, or state companies from two countries, with a promise that could lead to something being built. It becomes a project when it meets the four rules above.</p>
<h3>How it is verified</h3><p class="body">Every fact carries a source and a date. Sources are ranked: official documents first, then company filings, then established news outlets, then research and NGO reports. Contested facts need two independent sources; when sources disagree, both are shown.</p>
<h3>Statuses</h3><dl class="facts wide"><dt><span class="status st-announced">Announced</span></dt><dd>A public plan; no license or money yet</dd><dt><span class="status st-in-licensing">In licensing</span></dt><dd>Permits requested, studies under way</dd><dt><span class="status st-licensed">Licensed</span></dt><dd>Main permit granted</dd><dt><span class="status st-under-construction">Under construction</span></dt><dd>Works started on site</dd><dt><span class="status st-operating">Operating</span></dt><dd>In regular use</dd><dt><span class="status st-suspended">Suspended</span></dt><dd>Stopped by a court, regulator or owner</dd><dt><span class="status st-cancelled">Cancelled</span></dt><dd>Officially abandoned</dd></dl>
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

# ---------------------------------------------------------------- template
# The standard project page with no record: every field shows its blank value.
project_page.NAMES.update(COUNTRIES)
page('/template/', 'Template · cosmosmello', project_page.render({}), desc='The standard cosmosmello project page, with blank values.', active='template', project=True)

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
