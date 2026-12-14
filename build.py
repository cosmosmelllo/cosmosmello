"""Build the cosmosmello site from the CSV files in data/.

Usage:
  python3 build.py            # production: only rows with publish = yes
  python3 build.py --preview  # preview: drafts included, with a banner

The build stops with a list of problems if any check fails.
"""
import csv, html, os, re, shutil, sys, datetime
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools'))
import mapsvg

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'public')
PREVIEW = '--preview' in sys.argv
VERSION = '0.1'
TODAY = datetime.date.today().isoformat()

COUNTRIES = {'AR': 'Argentina', 'BR': 'Brazil', 'CA': 'Canada', 'CL': 'Chile', 'PY': 'Paraguay', 'US': 'United States',
             'BO': 'Bolivia', 'CO': 'Colombia', 'EC': 'Ecuador', 'MX': 'Mexico', 'PE': 'Peru', 'UY': 'Uruguay', 'VE': 'Venezuela'}
SECTORS = {'Transport': 'river', 'Energy': 'solimoes', 'Mining': 'laterite', 'Digital': 'violet', 'Finance': 'canopy'}
STATUSES = ['Announced', 'In licensing', 'Licensed', 'Under construction', 'Operating', 'Suspended', 'Cancelled']
REQUIRED = {
    'projects': ['id', 'name', 'countries', 'sector', 'status', 'summary', 'last_checked', 'sources', 'publish'],
    'timeline': ['id', 'date', 'project', 'type', 'what_happened', 'sources'],
    'policies': ['id', 'name', 'country', 'type', 'status', 'date', 'projects', 'sources'],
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
for tab in ('projects', 'timeline', 'policies'):
    for r in D[tab]:
        for s in ids(r.get('sources', '')):
            if s not in S:
                errors.append(f'{tab} {r["id"]}: source "{s}" is not in Sources')
for r in D['timeline']:
    if r['project'] not in P:
        errors.append(f'timeline {r["id"]}: project "{r["project"]}" is not in Projects')
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', r['date']):
        errors.append(f'timeline {r["id"]}: date "{r["date"]}" must be year-month-day')
for r in D['policies']:
    for p in ids(r['projects']):
        if p not in P:
            errors.append(f'policies {r["id"]}: project "{p}" is not in Projects')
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
    return ' → '.join(country_names(p['countries']))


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


def bars(sector):
    return ''.join(f'<span class="bar bar-{SECTORS[s]}" aria-hidden="true"></span>' for s in ids(sector))


def src_links(sids):
    out = []
    for s in ids(sids):
        r = S[s]
        out.append(f'<a href="{e(r["url"])}" rel="noopener">{e(r["publisher"])}, {e(fdate(r["date"]))}</a>')
    return '; '.join(out)


SUN_MARK = '''<svg viewBox="0 0 40 24" width="34" height="20" aria-hidden="true" class="mark"><clipPath id="m{c}"><rect x="0" y="0" width="40" height="18"/></clipPath><circle cx="20" cy="18" r="11" fill="#e8c46e" clip-path="url(#m{c})"/><line x1="2" y1="18" x2="38" y2="18" stroke="{c2}" stroke-width="1.6"/><rect x="12" y="21" width="16" height="2" rx="1" fill="#8cc0d8"/></svg>'''
HERO = '''<svg viewBox="0 0 380 300" role="img" aria-label="A mustard sun rising over a horizon marked like a chart axis, reflected as coloured bars of different lengths"><defs><clipPath id="sky"><rect x="0" y="0" width="380" height="190"/></clipPath></defs><circle cx="190" cy="190" r="120" fill="#e8c46e" fill-opacity="0.9" clip-path="url(#sky)"/><line x1="0" y1="190" x2="380" y2="190" stroke="#191e1a" stroke-width="1.6"/><path d="M10 190V196 M40 190V196 M70 190V196 M100 190V196 M130 190V196 M160 190V196 M190 190V196 M220 190V196 M250 190V196 M280 190V196 M310 190V196 M340 190V196 M370 190V196" stroke="#191e1a" stroke-width="1.2" stroke-opacity="0.5"/><rect x="75" y="210" width="230" height="6" rx="3" fill="#8cc0d8"/><rect x="105" y="226" width="170" height="6" rx="3" fill="#e8c46e"/><rect x="87.5" y="242" width="205" height="6" rx="3" fill="#eb9575"/><rect x="130" y="258" width="120" height="6" rx="3" fill="#8fd0ae"/><rect x="150" y="274" width="80" height="6" rx="3" fill="#bcaee0"/></svg>'''
CITE = f'Mello, M. (2026). <em>cosmosmello: An Open Tracker of Integration in the Americas</em> (Version {VERSION}). cosmosmello.com'


def page(path, title, body, desc='An open, sourced record of the projects and money that link the countries of the Americas.', active=''):
    nav = ''.join(
        f'<a href="{href}"{" aria-current=\"page\"" if active == key else ""}>{label}</a>'
        for key, href, label in [('projects', '/projects/', 'Projects'), ('timeline', '/timeline/', 'Timeline'),
                                 ('data', '/data/', 'Data'), ('about', '/about/', 'About')])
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
<link href="https://fonts.googleapis.com/css2?family=Alegreya:ital,wght@0,400;0,500;0,700;1,400&family=Alegreya+Sans:wght@400;500;700&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/site.css">
</head>
<body>
{banner}
<header class="masthead"><div class="wrap head">
<a class="brand" href="/">{SUN_MARK.format(c='h', c2='#ffffff')}<span>cosmosmello</span></a>
<nav aria-label="Main">{nav}</nav>
</div></header>
<main id="main">
{body}
</main>
<footer class="foot"><div class="wrap">
<div class="foot-top">
<div class="foot-brand"><span class="brand dark">{SUN_MARK.format(c='f', c2='#191e1a')}<span>cosmosmello</span></span><p>Independent research project, Los Angeles and Manaus.</p></div>
<div class="foot-cols">
<div><p class="eyebrow river">Project</p><a href="/projects/">Projects</a><a href="/timeline/">Timeline</a><a href="/data/">Download data</a></div>
<div><p class="eyebrow laterite">About</p><a href="/about/">About</a><a href="/about/#methodology">Methodology</a><a href="/about/#cite">How to cite</a><a href="/about/#contact">Contact</a></div>
</div></div>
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
<th scope="row"><div class="pcell">{bars(p["sector"])}<div><a class="ptitle" href="/projects/{p["id"]}/">{e(p["name"])}</a><span class="sub">{e(route(p))}</span></div></div></th>
<td>{e(" · ".join(ids(p["sector"])))}</td><td>{e(p["status"])}</td>
<td class="arrow"><span aria-hidden="true">→</span></td></tr>'''
    return f'''<div class="tablewrap"><table class="pt"><thead><tr><th scope="col" style="width:58%">Project</th><th scope="col" style="width:18%">Sector</th><th scope="col" style="width:18%">Status</th><th scope="col" style="width:6%"><span class="vh">Open</span></th></tr></thead>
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
shutil.copy(os.path.join(ROOT, 'assets', 'site.css'), os.path.join(OUT, 'assets', 'site.css'))

latest_date = max([r['last_checked'] for r in live] or [TODAY])

# Home
home = f'''
<div class="infobar"><div class="wrap"><span>Data last updated: {e(fdate(latest_date))}</span><span>{len(live)} projects</span><span>Version {VERSION} (pilot)</span></div></div>
<section class="hero"><div class="wrap hero-in">
<div class="hero-text"><p class="eyebrow laterite">An open tracker of integration in the Americas</p>
<h1>What connects the Americas, and who it reaches.</h1>
<p class="lead">An open, sourced record of the infrastructure that links countries across the hemisphere, and the money behind it. Starting with Brazil and the United States.</p>
<div class="buttons"><a class="btn" href="/projects/">View the projects</a><a class="btn outline" href="/about/#methodology">Read the methodology</a></div></div>
<figure class="hero-fig">{HERO}</figure></div></section>
<section class="sec rule" id="latest-updates"><div class="wrap">
<div class="sechead"><div><p class="eyebrow river">Latest updates</p><h2>What changed recently</h2></div><a class="more" href="/timeline/">Full timeline →</a></div>
{event_list(events[:3])}
</div></section>
<section class="sec rule" id="projects"><div class="wrap">
<div class="sechead"><div><p class="eyebrow violet">Projects</p><h2>Launch projects</h2></div><a class="btn outline small" href="/data/">Download data (CSV)</a></div>
{project_rows(live)}
</div></section>
<section class="sec tint" id="methodology"><div class="wrap">
<p class="eyebrow river">Methodology</p><h2 class="narrow">Anything that links two or more countries of the Americas</h2>
<div class="three">
<div class="topline laterite"><h3>What is included</h3><p>Projects that cross a border, are financed from another American country, or exist to move goods, energy or data between countries.</p></div>
<div class="topline river"><h3>How it is verified</h3><p>Every figure carries a source and a date. Official documents first, then company filings, then established news outlets.</p></div>
<div class="topline canopy"><h3>How it changes</h3><p>Records are versioned. When facts change, the old value stays in the change log.</p></div>
</div>
<div class="legend">{"".join(f'<span><span class="bar bar-{c}" aria-hidden="true"></span> {s}</span>' for s, c in SECTORS.items())}</div>
<a class="more" href="/about/#methodology">Read the full methodology →</a>
</div></section>
<section class="sec" id="cite"><div class="wrap two">
<div><p class="eyebrow canopy">How to cite</p><p class="citation">{CITE}</p></div>
<div><p class="eyebrow canopy">License</p><p>Data and text are free to reuse with credit under <a href="https://creativecommons.org/licenses/by/4.0/">Creative Commons Attribution 4.0</a>.</p></div>
</div></section>
<section class="sec rule" id="about"><div class="wrap about">
<div class="portrait" aria-hidden="true"><span>Photo</span></div>
<div><p class="eyebrow laterite">About</p><h2>Started where two rivers meet</h2>
<p class="body">cosmosmello is an independent research project by Mikael Mello. He grew up in Manaus, where the Rio Negro and the Solimões run side by side before they mix, and studies Global Studies at UCLA. Brazil and the United States are his two homes.</p>
<a class="more" href="/about/">More about the project →</a></div>
</div></section>'''
page('/', 'cosmosmello: an open tracker of integration in the Americas', home)

# Projects
all_countries = sorted({c for p in live for c in ids(p['countries'])}, key=lambda c: COUNTRIES[c])
opts = lambda vals, label: f'<option value="">{label}</option>' + ''.join(f'<option value="{e(v)}">{e(t)}</option>' for v, t in vals)
projects = f'''<section class="sec"><div class="wrap">
<p class="eyebrow violet">Projects</p><h1 class="ph">Projects</h1>
<p class="lead narrow">A project is tracked when it links two or more countries of the Americas, has moved beyond an announcement, and its key facts can be sourced.</p>
<div class="chiprow" role="group" aria-label="Filter projects">
<button type="button" class="chip on" data-sector="" aria-pressed="true">All</button>{"".join(f'<button type="button" class="chip" data-sector="{s}" aria-pressed="false"><span class="bar bar-{c}" aria-hidden="true"></span>{s}</button>' for s, c in SECTORS.items())}
<span class="divider" aria-hidden="true"></span>
<label class="chip select"><span class="vh">Status</span><select id="f-status">{opts([(s, s) for s in STATUSES], "Any status")}</select></label>
<label class="chip select"><span class="vh">Country</span><select id="f-country">{opts([(c, COUNTRIES[c]) for c in all_countries], "Any country")}</select></label>
</div>
{project_rows(live)}
<p class="muted" id="none" hidden>No projects match these filters.</p>
<p class="after"><a class="btn outline small" href="/data/projects.csv" download>Download this list (CSV)</a></p>
</div></section>
<script>
(function(){{var sector='',st=document.getElementById('f-status'),co=document.getElementById('f-country');
function run(){{var shown=0;document.querySelectorAll('.pt tbody tr').forEach(function(tr){{
var ok=(!co.value||tr.dataset.countries.split(', ').indexOf(co.value)>-1)&&(!sector||tr.dataset.sector.split(', ').indexOf(sector)>-1)&&(!st.value||tr.dataset.status===st.value);
tr.hidden=!ok;if(ok)shown++;}});document.getElementById('none').hidden=shown>0;
st.parentNode.classList.toggle('on',!!st.value);co.parentNode.classList.toggle('on',!!co.value);}}
document.querySelectorAll('.chiprow button').forEach(function(b){{b.addEventListener('click',function(){{sector=b.dataset.sector;
document.querySelectorAll('.chiprow button').forEach(function(x){{var on=x===b;x.classList.toggle('on',on);x.setAttribute('aria-pressed',on)}});run();}});}});
st.addEventListener('change',run);co.addEventListener('change',run);}})();
</script>'''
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
    facts = [('Countries', e(', '.join(country_names(p['countries'])))), ('Sector', e(' · '.join(ids(p['sector'])))),
             ('Status', e(p['status'])), ('Location', e(p['location']) or '<span class="muted">Not known yet</span>'),
             ('Last checked', e(fdate(p['last_checked'])))]
    money_html = (f'<p class="figure">{e(money(p["value"], p["currency"]))}</p><p class="muted">{e(p["value_kind"])}'
                  + (f' · about {e(money(p["value_usd"], "USD"))}' if p['currency'] != 'USD' and p['value_usd'] else '') + '</p>') if p['value'] else '<p class="muted">No sourced figure yet.</p>'
    pol_html = ''.join(f'<li><b>{e(r["name"])}</b> · {e(COUNTRIES.get(r["country"], r["country"]))} · {e(r["status"])} since {e(fdate(r["date"]))}<br><span class="src">Source: {src_links(r["sources"])}</span></li>' for r in ppol) or '<li class="muted">None recorded yet.</li>'
    src_html = ''.join(f'<li id="{s}"><a href="{e(S[s]["url"])}" rel="noopener">{e(S[s]["title"])}</a>. {e(S[s]["publisher"])}, {e(fdate(S[s]["date"]))}. <span class="tag">{e(S[s]["type"])}</span>{" <a href=\"" + e(S[s]["archive_url"]) + "\">Saved copy</a>" if S[s]["archive_url"] else ""}</li>' for s in used)
    map_html = ''
    if p.get('map'):
        kinds = {it.strip().split(' ', 1)[0] for it in p['map'].split(';') if it.strip()}
        key = ('<span class="key"></span>route ' if 'route' in kinds else '') + ('<span class="key d"></span>money ' if 'money' in kinds else '')
        map_html = f'<figure class="pmap">{mapsvg.svg(300, 200, p["map"], ids(p["countries"]), p["sector"], label="Map of " + p["name"] + ": " + p["location"], zoom=True)}<figcaption>{key}· {e(p["location"])} · positions approximate</figcaption></figure>'
    cite = f'Mello, M. (2026). {e(p["name"])}. In <em>cosmosmello: An Open Tracker of Integration in the Americas</em> (Version {VERSION}). cosmosmello.com/projects/{p["id"]}/. Accessed [DATE].'
    body = f'''<section class="sec"><div class="wrap">
<p class="crumbs"><a href="/projects/">Projects</a> / {e(p["name"])}</p>
<div class="pgrid">
<div class="pmain">
<div class="ptop">{bars(p["sector"])}<div><h1 class="ph">{e(p["name"])}</h1><p class="sub big">{e(route(p))} · <b>{e(p["status"])}</b></p></div></div>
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
<div class="factsbox" id="cite-this"><p class="eyebrow canopy">Cite this project</p><p class="citation small">{cite}</p></div>
</aside>
</div></div></section>'''
    page(f'/projects/{p["id"]}/', f'{p["name"]} · cosmosmello', body, desc=p['summary'][:155], active='projects')

# Timeline
week_ago = (datetime.date.fromisoformat(TODAY) - datetime.timedelta(days=7)).isoformat()
this_week = [ev for ev in events if ev.get('approved_on') and ev['approved_on'] >= week_ago]
tl_projects = opts([(p['id'], p['name']) for p in live], 'All projects')
timeline = f'''<section class="sec"><div class="wrap">
<p class="eyebrow river">Timeline</p><h1 class="ph">Timeline</h1>
<p class="lead narrow">Every event across all projects, newest first. Each one is dated and sourced.</p>
<h2 class="h3" id="this-week">This week</h2>
{event_list(this_week) if this_week else '<p class="muted">No new events approved this week.</p>'}
<h2 class="h3" id="all-events">All events</h2>
<form class="filters" aria-label="Filter events"><label>Project <select id="f-project">{tl_projects}</select></label></form>
<div id="all">{event_list(events)}</div>
</div></section>
<script>
(function(){{var s=document.getElementById('f-project');s.addEventListener('change',function(){{
document.querySelectorAll('#all .events li').forEach(function(li){{var a=li.querySelector('.etype a');
li.hidden=!!s.value&&!(a&&a.getAttribute('href')==='/projects/'+s.value+'/');}});}});}})();
</script>'''
page('/timeline/', 'Timeline · cosmosmello', timeline, active='timeline')

# Data
os.makedirs(os.path.join(OUT, 'data'), exist_ok=True)
exports = {'projects': live, 'timeline': events, 'policies': policies,
           'actors': [a for a in D['actors'] if any(a['id'] in ids(p.get(f, '')) for p in live for f in ('owners', 'builders', 'funders'))],
           'sources': D['sources']}
for name, rows in exports.items():
    cols = [c for c in (list(D[name][0].keys()) if D[name] else []) if c not in ('publish',)]
    with open(os.path.join(OUT, 'data', name + '.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore'); w.writeheader(); w.writerows(rows)
dl = ''.join(f'<li><a href="/data/{n}.csv" download>{n}.csv</a> <span class="muted">· {len(r)} rows</span></li>' for n, r in exports.items())
data = f'''<section class="sec"><div class="wrap">
<p class="eyebrow river">Data</p><h1 class="ph">Download the data</h1>
<p class="lead narrow">Everything on this site comes from five tables. They are free to reuse with credit under Creative Commons Attribution 4.0.</p>
<div class="two">
<div><h2 class="h3" id="current">Current version: {VERSION}</h2><ul class="plain">{dl}</ul>
<p class="muted">Tables link to each other by id: each event, policy and source names the project it belongs to.</p></div>
<div><h2 class="h3" id="change-log">Change log</h2><ol class="plain"><li><b>Version {VERSION}</b> · {e(fdate(TODAY))}<br>First release: three projects.</li></ol>
<h2 class="h3" id="past">Past versions</h2><p class="muted">Each release will be archived on Zenodo with a permanent DOI, starting with the first public release.</p>
<h2 class="h3" id="license">License</h2><p><a href="https://creativecommons.org/licenses/by/4.0/">Creative Commons Attribution 4.0</a>. Please cite as: <span class="citation inline">{CITE}</span></p></div>
</div></div></section>'''
page('/data/', 'Data · cosmosmello', data, active='data')

# About
about = f'''<section class="sec"><div class="wrap">
<p class="eyebrow laterite">About</p><h1 class="ph">About the tracker</h1>
<div class="aboutgrid">
<div>
<section id="methodology"><h2>Methodology</h2>
<h3>What is included</h3><p class="body">A project is tracked when three things are true: it links two or more countries of the Americas (it crosses a border, is funded from another American country, or moves goods, energy or data between them); it is more than an announcement (there is a signed contract, a license, a loan, or works have started); and its key facts can be sourced. Large domestic projects stay out.</p>
<h3>How it is verified</h3><p class="body">Every fact carries a source and a date. Sources are ranked: official documents first, then company filings, then established news outlets, then research and NGO reports. Contested facts need two independent sources; when sources disagree, both are shown.</p>
<h3>Statuses</h3><dl class="facts wide"><dt>Announced</dt><dd>A public plan; no license or money yet</dd><dt>In licensing</dt><dd>Permits requested, studies under way</dd><dt>Licensed</dt><dd>Main permit granted</dd><dt>Under construction</dt><dd>Works started on site</dd><dt>Operating</dt><dd>In regular use</dd><dt>Suspended</dt><dd>Stopped by a court, regulator or owner</dd><dt>Cancelled</dt><dd>Officially abandoned</dd></dl>
<h3>Money</h3><p class="body">Amounts appear in the currency the source uses, with US dollars beside them, converted at the rate on the announcement date and not adjusted for inflation. Each figure says what kind of money it is: a loan, an investment, a grant or a guarantee.</p>
<h3>Corrections</h3><p class="body">Corrections are public and dated. The old value stays in the change log, so anyone who cited it can see what changed.</p>
</section>
<section id="cite"><h2>How to cite</h2><p class="citation">{CITE}</p><p class="body">Each project page has its own citation.</p></section>
</div>
<div>
<section id="mikael"><h2>Mikael Mello</h2><div class="portrait" aria-hidden="true"><span>Photo</span></div><p class="body">cosmosmello is an independent research project by Mikael Mello. He grew up in Manaus, where the Rio Negro and the Solimões run side by side before they mix, and studies Global Studies at UCLA. Brazil and the United States are his two homes.</p></section>
<section id="independence"><h2>Independence</h2><p class="body">cosmosmello takes no money from the companies or governments it covers. Any funding will be listed here. The same rules apply to every country.</p></section>
<section id="contact"><h2>Contact</h2><p class="body">Corrections, sources and questions: [YOUR EMAIL]. Every report of an error gets an answer.</p></section>
</div></div></div></section>'''
page('/about/', 'About · cosmosmello', about, active='about')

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
