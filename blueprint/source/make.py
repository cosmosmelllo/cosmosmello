"""Builds the Blueprint as a PDF, in the look of the site.

Edit the words here, then run:  python3 blueprint/source/make.py
It writes blueprint/Cosmosmello Blueprint v<VERSION>.pdf (needs Google Chrome).
"""
import base64, os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '../../tools'))
import project_page

VERSION, DATE = '0.13', '31 December 2026'
FONT = base64.b64encode(open(os.path.join(HERE, 'schibsted-grotesk-latin-wght-normal.woff2'), 'rb').read()).decode()
SUN = '<svg viewBox="0 0 40 24" width="44" height="26" class="sun"><clipPath id="s"><rect width="40" height="18"/></clipPath><circle cx="20" cy="18" r="11" fill="#e8c46e" clip-path="url(#s)"/><path d="M2 18H38" stroke="#fff" stroke-width="1.6"/><rect x="12" y="21" width="16" height="2" rx="1" fill="#8cc0d8"/></svg>'

CSS = '''
@font-face{font-family:SG;font-weight:400 900;src:url(data:font/woff2;base64,FONTDATA)}
@page{size:1600px 1000px;margin:0}
:root{--river:#2a6478;--deep:#205161;--gold:#f4d58f;--sun:#e8c46e;--ink:#191e1a;--mute:#565e57;--rule:#dfe2dd;--paper:#fffefb;--on:#dce9ee}
*,::before,::after{box-sizing:border-box;margin:0;padding:0}
body{font:400 18px/26px SG;color:var(--ink);-webkit-print-color-adjust:exact;print-color-adjust:exact}
ul,ol{list-style:none}
.page{width:1600px;height:1000px;position:relative;overflow:hidden;background:var(--paper);break-after:page}
.page:last-child{break-after:auto}
.bar{height:72px;padding:0 96px;background:var(--river);color:#fff;display:flex;align-items:center;gap:14px;font-size:17px}
.bar b{font-size:22px;letter-spacing:-.01em}.bar span{color:var(--on)}.bar .n{margin-left:auto}
.in{position:absolute;inset:72px 0 0;padding:48px 96px 40px;display:flex;flex-direction:column}
h1{font-size:68px;line-height:1;letter-spacing:-.04em;font-weight:700}
.lead{margin-top:14px;font-size:22px;line-height:31px;color:var(--mute);max-width:1300px;}
h2{font-size:21px;line-height:28px;font-weight:700}
h3{font-size:18px;line-height:25px;font-weight:700}
.m{color:var(--mute)}.s{font-size:16px;line-height:23px}
.fill{flex:1;display:flex;flex-direction:column;justify-content:space-evenly;padding-top:20px}
.cols{display:grid;gap:28px 48px}
.panel{background:var(--river);color:#fff;border-radius:24px;padding:32px 40px}
.panel .m{color:var(--on)}.panel h2,.eye{color:var(--gold)}
.big{font-size:38px;line-height:1.12;letter-spacing:-.03em;font-weight:700}
.todo{display:inline-block;border:1.5px dashed #a84a28;border-radius:6px;padding:0 7px;color:#a84a28;line-height:1.35}
table{width:100%;border-collapse:collapse}th,td{text-align:left;vertical-align:top;padding:11px 20px 11px 0;border-bottom:1px solid var(--rule);font-weight:400}
thead th{font-size:16px;color:var(--mute);padding-top:0}tbody th{font-weight:700}
.tight th,.tight td{padding-top:8px;padding-bottom:8px;font-size:17px;line-height:24px}
/* chain: dots on a line, as in Owner and operator */
.chain{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr)}
.chain li{position:relative;padding:26px 18px 0 0}
.chain li::before{content:"";position:absolute;left:0;top:7px;width:100%;height:2px;background:#b9ccd3}
.chain li:last-child::before{display:none}
.chain li::after{content:"";position:absolute;left:0;top:0;width:16px;height:16px;border-radius:50%;background:var(--river)}
.chain .you::after{background:var(--sun)}.chain .auto::after{background:var(--paper);border:2.5px solid #8a918b}
.chain p{font-size:16px;line-height:22px;color:var(--mute)}
.row{display:grid;grid-template-columns:250px minmax(0,1fr);gap:30px;align-items:start;border-top:1px solid var(--rule);padding-top:20px}
.row h2+p{color:var(--mute);font-size:16px;line-height:22px}
.key{display:flex;gap:34px;font-size:16px;align-items:center}.key i{display:inline-block;width:15px;height:15px;border-radius:50%;margin-right:9px;vertical-align:-2px;background:var(--river)}
.key .you{background:var(--sun)}.key .auto{background:none;border:2.5px solid #8a918b}
.steps{display:grid;grid-template-columns:repeat(5,1fr);gap:8px}.steps li{border-top:7px solid var(--c);padding:12px 16px 0 0}
dl{display:grid;grid-template-columns:auto minmax(0,1fr);gap:0 14px;font-size:16px;line-height:27px}dt.r{font-weight:700}dd{color:var(--mute);white-space:nowrap;overflow:hidden}
.panel dd{color:var(--on)}
'''.replace('FONTDATA', FONT)


def table(head, rows, widths='', cls=''):
    cols = ''.join(f'<col style="width:{w}">' for w in widths.split()) if widths else ''
    body = ''.join('<tr>' + ''.join(f'<{"td" if i else "th"}>{c}</{"td" if i else "th"}>' for i, c in enumerate(r)) + '</tr>' for r in rows)
    return f'<table class="{cls}"><colgroup>{cols}</colgroup><thead><tr>{"".join(f"<th>{h}</th>" for h in head)}</tr></thead><tbody>{body}</tbody></table>'


def chain(items, n=None):
    """items: (who, name, note). who: c Claude, y you, a automatic."""
    cls = {'c': '', 'y': 'you', 'a': 'auto'}
    lis = ''.join(f'<li class="{cls[w]}"><h3>{t}</h3><p>{s}</p></li>' for w, t, s in items)
    style = f' style="grid-auto-flow:row;grid-template-columns:repeat({n},minmax(0,1fr))"' if n else ''
    return f'<ol class="chain"{style}>{lis}</ol>'


def rows(items, n):
    return ''.join(f'<div class="row"><div><h2>{t}</h2><p>{s}</p></div>{chain(c, n)}</div>' for t, s, c in items)


def todo(t):
    return f'<span class="todo">{t}</span>'


KEY = '<p class="key"><span><i></i>Claude</span><span><i class="you"></i>You</span><span><i class="auto"></i>Automatic</span></p>'
PAGES = []


def page(title, lead, body):
    PAGES.append((title, lead, body))


page('Purpose and scope', 'An open, sourced repository of projects that connect the Americas to the world, and the money behind them. Free to use.', '''
<div class="panel"><h2>The question it answers</h2><p class="big" style="margin-top:8px">What is being built, who pays for it, and which countries are behind it?</p></div>
<div class="cols" style="grid-template-columns:1.55fr 1fr;gap:72px"><div><h2 style="margin-bottom:12px">Does a project belong?</h2>''' + table(
    ['Ask', 'If yes', 'If no'], [
        ['Is it infrastructure, mining or finance?', 'Next question', 'Out of scope'],
        ['Is a country of the Americas involved?<br><span class="m s" style="font-weight:400">It hosts, pays for, owns, operates or builds it, or has any part in its ownership or direction. The site can be anywhere in the world</span>', 'Next question', 'Out of scope'],
        ['Does it cross a border?<br><span class="m s" style="font-weight:400">Foreign money, a foreign company, or goods, energy or data</span>', 'Next question', 'Out of scope'],
        ['Is it more than an announcement, and sourced?<br><span class="m s" style="font-weight:400">Unannounced works count too, with two independent sources</span>', '<b>Track it</b>: it gets its own page', 'Hold and watch']],
    '60% 21% 19%') + '''</div>
<div style="display:grid;gap:24px;align-content:start"><div><h2>Who it is for</h2><p class="m">Researchers, journalists, students, policymakers and the communities affected.</p></div>
<div><h2>What it is not</h2><p class="m">Not advocacy, not a news site and not investment advice. It describes what is happening, shows the sources, and leaves conclusions to the reader.</p></div>
<div><h2>The order we fill it in</h2><p class="m">By country, so Mikael can check everything himself: the United States, Brazil, then the others by size of economy. Next are Canada, Mexico, Argentina, Colombia, Chile and Peru.</p><p class="s m" style="margin-top:4px">International Monetary Fund, October 2026</p></div>
<div><h2>Where it stands</h2><p class="m">A prototype with 39 projects. It becomes the real site when the new database is ready.</p></div></div></div></div>''')

W = '<i class="w"></i>'
OUT = [
    ('Home', '/', [('Header', 'Headline, and the moving map below it', 1), ('Who is behind what?', 'The 5 countries in the most projects, by shape and number', 1), ('Kinds of projects', '3 cards, drawn and explained, with the top countries in each', 1)]),
    ('Projects', '/projects', [('Page intro', 'What counts as a project, and a map of them all', 0), ('Filters', 'Sector, status, country', 0), ('Projects list', 'Name, countries, status', 1)]),
    ('About', '/about', [('Methodology', 'Rules, definitions', 0), ('About Mikael', 'Bio and photo', 0), ('Independence', 'Who funds this', 0), ('Contact', 'Email', 0)]),
]
cols = ''.join(f'<div class="col"><p class="big" style="font-size:27px">{n} <span class="s m" style="letter-spacing:0;font-weight:400">{u}</span></p><ul>' + ''.join(f'<li><h3>{a}{W if w else ""}</h3><p>{b}</p></li>' for a, b, w in secs) + '</ul></div>' for n, u, secs in OUT)
MAP = [('Title and map', 'Name, sector, status, short description, place, position or route'), ('Status', 'Stage, date confirmed, opening year; if stopped: who, when and why'), ('Countries', 'Each country and its role: host, owner, builder, funder, operator'), ('Build company', 'Each company and its job; behind a button, country, type and legal name'),
       ('Owner and operator', 'Owners, shares, who controls them, the company that holds the project, operator, concession'), ('Authorities', 'Each organization, public or private, and what it can approve, change or stop'), ('Money', 'Total; each funder, its country and amount; behind a button, the type, date and amount of each payment'), ('Sources', 'Title, publisher, date and kind; four show, the others open with a button')]
page('Site outline', f'3 pages, and one page for every project. {W} marks what is refreshed every week, after you approve it.', f'''
<style>.w{{display:inline-block;width:11px;height:11px;border-radius:50%;background:var(--sun);margin-left:8px;vertical-align:1px}}.lead .w{{margin:0 4px 0 0}}
.col ul{{margin-top:8px}}.col li{{border-top:1px solid var(--rule);padding:6px 0 7px;display:grid;grid-template-columns:1fr;}}.col h3{{font-size:17px;line-height:22px}}.col li p{{font-size:15px;line-height:20px;color:var(--mute)}}</style>
<div class="cols" style="grid-template-columns:repeat(3,1fr)">{cols}</div>
<div class="panel" style="padding:26px 36px"><div style="display:flex;justify-content:space-between;align-items:baseline;gap:40px"><p class="big" style="font-size:32px">Project page</p><p class="s m">The page of all 39 projects today. What the data lacks shows as “Not found”.</p></div>
<h2 style="margin:6px 0 14px">The map of the database: what to look for in each section</h2>
<div class="cols" style="grid-template-columns:repeat(4,1fr);gap:18px 36px">{"".join(f'<div style="border-top:1px solid #4a8093;padding-top:8px"><h3>{a}</h3><p class="s m">{b}</p></div>' for a, b in MAP)}</div></div>
<div class="cols" style="grid-template-columns:1fr 1.5fr 1fr;gap:40px"><p class="s m"><b style="color:var(--ink)">Top of every page:</b> “Prototype: data still being checked.”, Projects, About, and the language switch</p><p class="s m"><b style="color:var(--ink)">Bottom of every page:</b> “Every fact has a source.” in yellow, with the buttons to send one and to see how it works; links, contact, data license</p><p class="s m">Waiting: the Timeline page. Its data is kept.</p></div>''')


def fields(name, note, items, style=''):
    return f'<div><h2>{name}</h2><p class="s" style="color:var(--mute);margin-bottom:6px">{note}</p><dl{style}>' + ''.join(f'<dt class="{"r" if r else ""}">{a}</dt><dd>{b}</dd>' for r, a, b in items) + '</dl></div>'


proj = [(1, 'id', 'autazes-potash'), (1, 'name', 'Autazes Potash Project'), (1, 'countries', 'CA, BR'), (1, 'sector', 'Mining (up to two)'), (1, 'status', 'See Definitions'), (0, 'unofficial', 'Works not announced'), (0, 'tagline', 'One line for the card'),
        (1, 'summary', 'Two plain sentences'), (0, 'value', 'Amount as reported'), (0, 'currency', 'USD, BRL, CAD…'), (0, 'value_usd', 'On announcement date'), (0, 'value_kind', 'Loan, investment, grant'), (0, 'owners', 'Actor ids'), (0, 'builders', 'Actor ids'),
        (0, 'funders', 'Actor ids'), (0, 'location', 'Place, state, country'), (0, 'map', 'Positions for the map'), (0, 'announced', '2026-02-10'), (1, 'last_checked', 'Date of last review'), (1, 'sources', 'Source ids'), (1, 'publish', 'yes or no')]
three = ''.join('<dl>' + ''.join(f'<dt class="{"r" if r else ""}">{a}</dt><dd>{b}</dd>' for r, a, b in proj[i:i + 7]) + '</dl>' for i in (0, 7, 14))
page('Data model', 'Today’s seven tables, used by the prototype. Serra Verde already comes from the new database; the other 38 projects will follow. Every row has an id that never changes once published.', f'''
<div class="panel"><div style="display:flex;justify-content:space-between;margin-bottom:12px"><div><h2>Projects</h2><p class="m">One row for each project. Every other table connects here.</p></div><p class="s m">Bold: always required</p></div><div class="cols" style="grid-template-columns:repeat(3,1fr)">{three}</div></div>
<div class="cols" style="grid-template-columns:.86fr 1fr .95fr 1.1fr 1fr 1.16fr;gap:24px">
{fields('Actors', 'Projects name them', [(1, 'id', 'dfc'), (1, 'name', 'Official name'), (1, 'type', 'Its kind'), (1, 'country', 'Country code'), (0, 'website', 'Official site')])}
{fields('Funding', 'Who pays how much', [(1, 'project', 'Project id'), (1, 'funders', 'Actor ids'), (1, 'amount', 'Full number'), (1, 'kind', 'Loan, grant…'), (1, 'paid', 'So far'), (1, 'sources', 'Source ids')])}
{fields('Sources', 'Proof for every fact', [(1, 'id', 's-0001'), (1, 'title', 'Document title'), (1, 'publisher', 'By whom'), (1, 'date', 'Published'), (1, 'url', 'Link'), (0, 'archive_url', 'Saved copy'), (1, 'type', 'Its kind'), (1, 'language', 'en, pt, es')])}
{fields('Timeline', 'Events of one project', [(1, 'id', 'e-0001'), (1, 'date', 'Of the event'), (1, 'project', 'Project id'), (1, 'type', 'Its kind'), (1, 'what_happened', '1–2 lines'), (1, 'sources', 'Source ids'), (0, 'approved_on', 'By you')])}
{fields('Policies', 'Laws that affect projects', [(1, 'id', 'p-0001'), (1, 'name', 'Official name'), (1, 'country', 'Country code'), (1, 'type', 'Law, treaty, rule'), (1, 'status', 'In force…'), (1, 'date', 'Latest change'), (1, 'projects', 'Project ids'), (1, 'sources', 'Source ids')])}
{fields('Agreements', 'For the Timeline page, later', [(1, 'id, date, name', 'The basics'), (1, 'countries, kind', 'Who, what'), (1, 'promised', 'In words'), (1, 'named', 'Projects'), (0, 'watch', 'What is next'), (0, 'projects', 'Project ids'), (0, 'outcome', 'And its date'), (1, 'sources, publish', 'Ids; yes')])}
</div>''')

st = [('Announced', 'A public plan; no license or money yet', '#8a918b'), ('In licensing', 'Permits requested, studies under way', '#e3c06a'), ('Licensed', 'Main permit granted', '#c9961a'), ('Under construction', 'Works started on site', '#c65a33'), ('Operating', 'In regular use', '#2f7d53')]
page('Definitions', '', '''
<div><h2 style="margin-bottom:14px">Status: where a project stands</h2><ol class="steps">''' + ''.join(f'<li style="--c:{c}"><h3>{a}</h3><p class="s m">{b}</p></li>' for a, b, c in st) + '''</ol>
<div class="cols" style="grid-template-columns:1fr 1fr 3fr;gap:8px;margin-top:22px"><div style="border-top:7px solid #7a68b8;padding:12px 16px 0 0"><h3>Suspended</h3><p class="s m">Stopped by a court, regulator or owner</p></div><div style="border-top:7px solid #45484a;padding:12px 16px 0 0"><h3>Cancelled</h3><p class="s m">Officially abandoned</p></div>
<p class="m" style="padding:14px 0 0 24px">These two can happen at any stage. A status changes only with a source: a permit, a court decision, a company filing or evidence of works on site. The date of the change goes in the Timeline table.</p></div></div>
<div><h2 style="margin-bottom:12px">Sectors</h2><div class="cols" style="grid-template-columns:5fr 1fr 1fr;gap:24px"><div style="background:#e3edf0;border-radius:16px;padding:14px 22px 16px"><p class="s m">Infrastructure</p><div class="cols" style="grid-template-columns:repeat(5,1fr);gap:16px">''' + ''.join(f'<div><h3>{a}</h3><p class="s m">{b}</p></div>' for a, b in [('Transport', 'Roads, rail, bridges, ports'), ('Energy', 'Power plants, lines, pipelines'), ('Digital', 'Cables, data centers'), ('Water', 'Supply, sewage, irrigation'), ('Public works', 'Hospitals, schools, housing')]) + '''</div></div><div style="padding-top:37px"><h3>Mining</h3><p class="s m">Mines and processing</p></div><div style="padding-top:37px"><h3>Finance</h3><p class="s m">Loans, investments</p></div></div>
<p class="s m" style="margin-top:10px">The data holds only the subgroup, such as Transport; the site adds Infrastructure. A project can carry two sectors. The status colors above mean status and nothing else.</p></div>
<div class="panel"><h2 style="margin-bottom:10px">Money</h2><div class="cols" style="grid-template-columns:repeat(4,1fr);gap:36px">''' + ''.join(f'<div><h3>{a}</h3><p class="s m">{b}</p></div>' for a, b in [('Original currency first', 'Exactly as the source reports it'), ('US dollars beside it', 'At the rate on the announcement date, not adjusted for inflation'), ('Say what kind', 'Loan, investment, grant or guarantee; committed or paid out'), ('No figure without a source', 'Unknown stays blank, never estimated')]) + '''</div></div>
<div><h2>Kinds of actor</h2><p class="m">Company. Government or ministry. Development bank, such as the Inter-American Development Bank. Private investor. Community or Indigenous organization.</p></div>''')

rank = [('1', 'Official documents'), ('2', 'Company filings'), ('3', 'Established news outlets'), ('4', 'Research and NGO reports')]
page('Rules', 'Every fact has a source and a date.', '''
<div class="panel"><div class="cols" style="grid-template-columns:repeat(4,1fr);gap:36px">''' + ''.join(f'<div><p class="big" style="color:var(--gold)">{n}</p><h3 style="font-size:21px;margin-top:6px">{t}</h3></div>' for n, t in rank) + '''</div><p class="m" style="margin-top:16px">1 is the strongest. Use the highest one available.</p></div>
<div class="cols" style="grid-template-columns:repeat(3,1fr);gap:36px 64px">''' + ''.join(f'<div><h2>{a}</h2><p class="m" style="margin-top:4px">{b}</p></div>' for a, b in [
    ('Two sources', 'Contested facts and unannounced works need two independent sources.'),
    ('Sources disagree', 'Show both.'),
    ('Links disappear', 'Save an archived copy of every link.'),
    ('Corrections', 'Public and dated. The old value stays in the change log, so anyone who cited it can see what changed. Nothing is changed silently.'),
    ('Reports from readers', 'Through “Send a source”, at the bottom of every page. Every report of an error gets an answer.'),
    ('Languages', 'English is the reference. Portuguese is live; Spanish waits for a native reader. The site can’t be updated while a translation is missing. Names of companies and places, and source titles, stay in the original.'),
    ('Style', 'Plain words, short sentences. Describe; don’t advocate. No judging adjectives.'),
    ('Independence', 'No money from the companies or governments the site covers. All funding is listed on About. The same rules for every country.')]) + '</div>')

Y, N = '<b style="color:var(--river)">Yes</b>', '<span style="color:#767d77">No</span>'
page('People and roles', '', '''<div class="panel cols" style="grid-template-columns:1.35fr 1fr 1fr 1fr;gap:44px"><div><h2>Editor</h2><p class="big">Mikael Mello</p><p class="m" style="margin-top:8px">Sets direction, approves every change, publishes</p></div>
<div><h2>Claude</h2><p class="m" style="margin-top:6px">Researches, drafts briefs, builds pages, runs checks</p></div><div><h2>Helpers, in the future</h2><p class="m" style="margin-top:6px">Researchers and translators: propose, draft, translate</p></div><div><h2>Automatic systems</h2><p class="m" style="margin-top:6px">Checks, previews, scheduled weekly runs</p></div></div>''' + table(
    ['Who can', 'Editor', 'Claude', 'Helper'], [
        ['Research and fact-check', Y, Y, Y], ['Write briefs', Y, Y, Y], ['Edit the data', Y, 'Drafts only (publish = no)', 'Drafts only (publish = no)'], ['Approve a change', Y, N, N],
        ['Publish', Y, 'Only after approval', N], ['Change the site structure', Y, 'When asked, one section at a time', N], ['Hold account logins', Y, N, N]], '31% 17% 28% 24%'))

page('Workflows', 'Nothing reaches cosmosmello.com without passing through you twice.', '<div style="display:grid;gap:13px">' + rows([
    ('Weekly update', 'Mondays', [('c', 'Research', 'In 3 languages'), ('c', 'Fact-check', 'Source and date'), ('c', 'Brief', 'Drive, To review'), ('y', 'You review', 'Edit or reject'), ('a', 'Publish', 'See the last row')]),
    ('New project', 'On request', [('y', 'You propose', 'A project to track'), ('c', 'Scope check', 'Does it belong?'), ('c', 'Research', 'Money, actors, route'), ('c', 'Draft row', 'publish = no'), ('y', 'You review', 'Edit or reject'), ('a', 'Publish', 'See the last row')]),
    ('Site changes', 'On request', [('y', 'Name a section', 'Home → Intro'), ('c', 'Edit only it', 'Nothing else'), ('a', 'Changed files', 'List to check'), ('y', 'You review', 'Spot anything extra'), ('a', 'Publish', 'See the last row')]),
    ('Data release', 'Every 3 months', [('c', 'Change log', 'What changed, why'), ('y', 'You approve', 'Version and notes'), ('a', 'New version', '0.2, 0.3…'), ('a', 'Zenodo', 'Permanent DOI'), ('c', 'Blueprint check', 'Still accurate?')]),
    ('Yearly upkeep', 'Every January', [('y', 'Renew domain', 'cosmosmello.com'), ('c', 'Update software', 'Keeps it secure'), ('c', 'Check links', 'Dead sources'), ('y', 'Review access', 'Who has what'), ('a', 'Back up', 'Data and Drive')]),
    ('Publish', 'After any approval', [('a', 'Build', 'Takes approved rows'), ('a', 'Checks', 'Stop bad rows'), ('a', 'Preview', 'Private link'), ('y', 'You approve', 'On your phone'), ('a', 'Live', 'cosmosmello.com'), ('a', 'Snapshot', 'Saved in GitHub')])], 6) + '</div>' + KEY)

page('Where things live', '', '''<div class="panel"><h2 style="margin-bottom:18px">From the data to the site</h2><style>.dark li::before{background:#6d9dae}.dark li::after{background:var(--sun)!important;border:0!important}.dark p{color:var(--on)}.dark h3{font-size:24px;line-height:30px;margin-top:4px}</style>''' + chain([
    ('c', 'Google Drive', 'The Sheet, briefs, Blueprint'), ('c', 'GitHub', 'Site code, approved data, every version'), ('c', 'Vercel', 'Checks, previews, hosting'), ('c', 'cosmosmello.com', 'The public site')]).replace('class="chain"', 'class="chain dark"') + '''<p class="m" style="margin-top:20px">Claude works on the first three. Each data release will also be archived on Zenodo.</p></div>''' + table(
    ['Account', 'Holds', 'Owner', 'Notes'], [
        ['Google Drive', 'The Sheet, briefs, Blueprint', 'Mikael', 'Helpers edit the shared folder'],
        ['GitHub', 'cosmosmelllo/cosmosmello: code, data, Blueprint', 'Mikael', 'Public; Claude through its connector'],
        ['Vercel', 'Builds, previews, hosting', 'Mikael', 'Serves cosmosmello.com; builds from GitHub'],
        ['Domain', 'cosmosmello.com', 'Mikael', 'At ' + todo('registrar to fill in') + ', renews every year'],
        ['Zenodo', 'Archived versions', 'Mikael', 'Created at the first release'],
        ['Password manager', 'Every login, never in documents', 'Mikael', 'Recovery contact: ' + todo('name to fill in')]], '19% 36% 10% 35%') +
     '<p class="m"><b style="color:var(--ink)">For now:</b> the prototype’s data is in GitHub. The Google Sheet has not been updated since 14 December 2026, so don’t build from it.</p>')


def folders(name, items):
    return f'<div><h2 style="margin-bottom:8px">{name}</h2>' + ''.join(f'<p style="border-top:1px solid var(--rule);padding:8px 0"><b>{a}</b> <span class="m s">{b}</span></p>' for a, b in items) + '</div>'


page('Naming and versions', '', table(['Thing', 'Rule', 'Example'], [
    ['Sections', 'Page → Section', 'Home → Intro'], ['Project ids', 'Lowercase English, hyphens; never change', 'serra-verde'], ['Web addresses', 'Never move once published', '/projects/serra-verde'],
    ['Dates', 'Year-month-day, everywhere', '2026-12-13'], ['Briefs in Drive', 'Date, project id, “brief”', '2026-12-14 serra-verde brief'],
    ['Data versions', '0.1, 0.2… one for each release; 1.0 at ' + todo('milestone to fill in'), '0.1'], ['Blueprint', 'New version when the structure or the look changes', 'Blueprint v' + VERSION]], '22% 48% 30%', 'tight') +
     '<div class="cols" style="grid-template-columns:1fr 1fr 1fr;gap:72px">' + folders('Google Drive', [('00 Blueprint', 'every version'), ('01 Data', 'the Sheet'), ('02 To review', 'new briefs'), ('03 Approved', ''), ('04 Published', ''), ('05 Brand book', ''), ('06 Instructions', '')]) +
     folders('GitHub', [('data/', 'approved rows, translations'), ('build.py', 'checks the data, builds the pages'), ('tools/', 'maps and the project page'), ('assets/', 'styles, fonts, photo'), ('public/', 'the finished site'), ('blueprint/', 'every version')]) +
     '<div class="panel" style="align-self:start"><h2>Why the numbers</h2><p class="big" style="font-size:30px;margin-top:8px">Same order everywhere.</p><p class="m" style="margin-top:10px">Numbers keep the Drive folders in place.</p></div></div>')

page('Rhythm and upkeep', '', '<div style="display:grid;gap:34px">' + rows([
    ('Every week', 'About 1–2 hours of your time', [('c', 'Monday', 'Research runs; the brief lands in To review'), ('y', 'Tuesday to Thursday', 'You review and approve'), ('a', 'When approved', 'Checks, preview, live'), ('a', 'Rest of the week', 'Nothing due')]),
    ('Every 3 months', 'About half a day', [('c', 'Change log', 'What changed and why'), ('y', 'Approve', 'The new version'), ('a', 'Release', 'Zenodo DOI'), ('c', 'Blueprint check', 'Still accurate?')]),
    ('Every January', 'About half a day', [('y', 'Renew domain', 'cosmosmello.com'), ('c', 'Update software', 'Keeps the site secure'), ('c', 'Check links', 'Replace dead sources'), ('y', 'Review access', 'Who has what'), ('a', 'Back up', 'Data and Drive')])], 5) + '</div>' + KEY +
     '<div class="panel"><h2 style="margin-bottom:12px">Running costs</h2><div class="cols" style="grid-template-columns:repeat(6,1fr);gap:28px">' + ''.join(f'<div><p class="big" style="font-size:28px">{b}</p><h3 style="margin-top:6px">{a}</h3><p class="s m">{c}</p></div>' for a, b, c in [
         ('Domain', 'To fill in', 'Per year'), ('Vercel', 'Free', 'Paid plan if the site earns money'), ('GitHub', 'Free', ''), ('Zenodo', 'Free', ''), ('Google Drive', 'Existing', 'Your account'), ('Claude', 'Existing', 'Your plan')]) + '</div></div>')

page('If something breaks', '', table(['What happened', 'First', 'Then', 'Last'], [[f'<span style="font-size:22px;line-height:30px">{a}</span>'] + [f'<h3>{t}</h3><p class="s m">{s}</p>' for t, s in r] for a, r in [
    ('The site is down or broken', [('Roll back in Vercel', 'One click to the last good version'), ('Find the cause', 'In a preview, not on the live site'), ('Fix and publish', 'Through the normal checks')]),
    ('A wrong fact is live', [('Fix it in the data', 'With the right source'), ('Publish', 'Checks, preview, live'), ('Note the correction', 'Dated, in the change log')]),
    ('A publish check failed', [('Read which row', 'The check names it'), ('Fix the row', 'Usually a missing source'), ('Publish again', 'The live site was never affected')]),
    ('The weekly brief didn’t arrive', [('Check the scheduled task', 'Did it run?'), ('Run it by hand', 'Ask Claude for this week’s update'), ('Note why', 'If it repeats, fix the task')]),
    ('A source link died', [('Use the saved copy', 'From archive_url'), ('Update the link', 'In the Sources table'), ('Publish', 'Like any change')]),
    ('Locked out of an account', [('Password manager', 'Recovery codes are there'), ('Contact support', 'Of that service'), ('Tell your recovery contact', todo('name to fill in'))])]], '31% 23% 23% 23%', 'breaks') + '<style>.breaks th,.breaks td{padding-top:19px;padding-bottom:19px}.breaks thead th{padding-top:0;padding-bottom:12px}</style>')

page('Decisions and history', '', table(['Decision, all in December 2026', 'Why'], [
    ['Name: cosmosmello, for now', 'You already own the domain; a final name can come later'], ['Launch with 3 projects', 'Three excellent pages beat thirty thin ones'],
    ['Data in a Google Sheet, site on Vercel, master copy in GitHub', 'Easy to edit, free to run, every version kept'], ['Weekly research, published only after approval', 'Speed from automation, trust from your review'],
    ['Location map on each project page; corridors, compare, email and videos come later', 'The map helps now; the rest needs dozens of projects'], ['Data free under CC BY 4.0; no paywall, no ads', 'Citations are the point; ads cheapen research'],
    ['English is the reference; Portuguese is live; Spanish, How to cite and data downloads wait', 'Each returns when it is checked'], ['New Blueprint version only when the structure or the look changes', 'Weekly data updates leave both alone'],
    ['Scope: any project, anywhere, that involves a country of the Americas and crosses a border', 'Replaces “projects in the Americas”; purely domestic projects stay out'],
    ['Fill the site country by country: United States, Brazil, then by size of economy', 'One person checks everything, so it grows at a pace that can be trusted'], ['Cards are projects, pills are buttons, color means status', 'People see at once where to click'],
    ['The standard project page (the Template) is the page of every project; the database is built from it', 'Show what matters first, then look for exactly that data'],
    ['No Timeline page yet, no Template page; a “Prototype” line on every page', 'Fewer pages until the checked data is in']], '60% 40%', 'dec') + '''<style>.dec th,.dec td{font-size:16px;line-height:22px;padding-top:4px;padding-bottom:4px}.dec tbody th{font-weight:600}.hist{display:grid;grid-template-columns:repeat(7,1fr);gap:12px 20px}.hist p{font-size:14px;line-height:19px}</style>
<div class="panel"><h2 style="margin-bottom:12px">Version history</h2><ol class="hist">''' + ''.join(f'<li><p class="big" style="font-size:28px;line-height:32px">{v}</p><p class="m" style="margin-bottom:6px">{d} December</p><p>{t}</p></li>' for v, d, t in [
    ('0.1 to 0.7', '13 to 29', 'From 3 projects to 39; maps, status colors, the Template and its look'), ('0.8', 29, 'New scope and headline; Template is the project page'), ('0.9', 30, 'New look; new Home with a moving map; every project uses the Template'), ('0.10', 30, 'Money: one line for each funder, its payments behind a button'), ('0.11', 30, 'Simpler Home: country shapes and three drawn cards'), ('0.12', 30, 'White look with thin lines on every page; yellow source row everywhere; maps without borders'), ('0.13', 31, 'Portuguese, with a switch in the top bar; fewer lines on Home')]) + '''</ol></div>
<p><b>To update it:</b> <span class="m">change the site and the Blueprint in the same step, give it a new version number, and save a copy in Drive and in GitHub.</span></p>''')


def build():
    total = len(PAGES) + 1
    toc = ''.join(f'<li><b>{i}</b>{t}</li>' for i, (t, _, _) in enumerate(PAGES, 2))
    css = '''.cover{background:var(--river);color:#fff;padding:72px 96px}.cover h1{font-size:116px;line-height:.98;margin:18px 0 26px}.eye{font-size:22px;font-weight:600}.cover .map svg{display:block;width:100%;height:auto;border-radius:24px;background:var(--deep)}
.pp-near,.pp-host{fill:#37758a;stroke:#205161;stroke-width:1}.toc{display:grid;grid-template-columns:repeat(4,1fr);grid-template-rows:repeat(3,auto);grid-auto-flow:column;gap:0 40px;position:absolute;left:96px;right:96px;bottom:64px}.toc li{border-top:1px solid #4a8093;padding:15px 0;font-size:20px}.toc b{color:var(--gold);display:inline-block;width:44px}'''
    out = [f'''<section class="page cover"><div style="display:flex;align-items:center;gap:14px;font-size:26px;font-weight:700">{SUN}cosmosmello</div>
<div style="display:grid;grid-template-columns:1.12fr 1fr;gap:72px;align-items:center;margin-top:52px"><div><p class="eye">The projects that connect the Americas to the world</p><h1>Cosmosmello Blueprint</h1><p style="font-size:25px;line-height:35px;color:var(--on);max-width:600px">How the website is built, fed and run. For anyone who joins the project, and for the record.</p><p style="margin-top:22px;font-size:18px;color:var(--on)">Version {VERSION}, {DATE}. Mikael Mello, Los Angeles and Manaus.</p></div><div class="map">{re.sub(r'<defs>.*?</defs>|<path fill="url.*?/>', '', project_page._map({}))}</div></div><ol class="toc">{toc}</ol></section>''']
    for i, (t, lead, body) in enumerate(PAGES, 2):
        out.append(f'<section class="page"><div class="bar">{SUN}<b>cosmosmello</b><span>Blueprint {VERSION}</span><span class="n">{i} of {total}</span></div><div class="in"><h1>{t}</h1>{f"<p class=lead>{lead}</p>" if lead else ""}<div class="fill">{body}</div></div></section>')
    html = f'<!doctype html><html lang="en"><meta charset="utf-8"><title>Cosmosmello Blueprint v{VERSION}</title><style>{CSS}{css}</style><body>{"".join(out)}</body></html>'
    target = os.path.join(HERE, '..', f'Cosmosmello Blueprint v{VERSION}.pdf')
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, 'b.html')
        open(src, 'w').write(html)
        if len(sys.argv) > 1:
            shutil.copy(src, sys.argv[1])
        subprocess.run(['google-chrome', '--headless=new', '--no-sandbox', '--disable-gpu', '--no-pdf-header-footer', f'--print-to-pdf={target}', 'file://' + src], check=True, capture_output=True, timeout=120)
    print('Wrote', os.path.normpath(target))


if __name__ == '__main__':
    build()
