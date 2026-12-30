"""Builds the empty cosmosmello database as a workbook that Google Drive turns into a Google Sheet.
Row 1 of every table: field names (never rename). Row 2: what to write. Data starts on row 3."""
import sys
import pycountry
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import FormulaRule, CellIsRule
from openpyxl.utils import get_column_letter as L

RIVER, MIST, GOLD, INK, MUTE = '2A6478', 'E3EDF0', 'F4D58F', '191E1A', '565E57'
fill = lambda c: PatternFill('solid', fgColor=c)
F = lambda **k: Font(name='Arial', size=k.pop('size', 10), **k)
LAST = 1000

AMERICAS = 'US BR CA MX AR CO CL PE EC DO GT CR PA UY VE BO PY TT HN SV JM GY NI HT BS BB SR BZ CU LC AG GD VC KN DM'.split()
NAMES = {'BO': 'Bolivia', 'VE': 'Venezuela', 'KR': 'South Korea', 'KP': 'North Korea', 'RU': 'Russia', 'IR': 'Iran', 'SY': 'Syria', 'VN': 'Vietnam', 'LA': 'Laos', 'TZ': 'Tanzania', 'MD': 'Moldova', 'TW': 'Taiwan',
         'PS': 'Palestine', 'FM': 'Micronesia', 'CD': 'Democratic Republic of the Congo', 'CG': 'Republic of the Congo', 'TR': 'Turkey', 'BN': 'Brunei', 'CI': 'Ivory Coast', 'CV': 'Cape Verde', 'FK': 'Falkland Islands',
         'VA': 'Vatican City', 'CZ': 'Czech Republic', 'BS': 'The Bahamas', 'GM': 'The Gambia', 'MF': 'Saint Martin (French part)', 'SX': 'Sint Maarten (Dutch part)', 'VG': 'British Virgin Islands', 'VI': 'US Virgin Islands', 'SH': 'Saint Helena'}
C = [(NAMES.get(c.alpha_2, c.name), c.alpha_2, c.numeric, 'yes' if c.alpha_2 in AMERICAS else 'no') for c in pycountry.countries]
order = {c: i for i, c in enumerate(AMERICAS)}
C.sort(key=lambda r: (order.get(r[1], 99), r[0]))
C.append(('International', 'INT', '', 'no'))  # banks owned by many countries, such as the World Bank

LISTS = {
    'status': ['Announced', 'In licensing', 'Licensed', 'Under construction', 'Operating', 'Suspended', 'Cancelled'],
    'stage': ['Announced', 'In licensing', 'Licensed', 'Under construction', 'Operating'],
    'sector': ['Transport', 'Energy', 'Digital', 'Water', 'Public works', 'Mining', 'Finance'],
    'org_kind': ['Company', 'State-owned company', 'Government', 'Regulator', 'Court', 'Development bank', 'Government bank', 'Private bank', 'Investor or fund', 'Community or Indigenous organization'],
    'ownership': ['Private', 'State-owned', 'Mixed'],
    'role': ['Builder', 'Owner', 'Held through', 'Operator', 'Authority'],
    'money_type': ['Loan', 'Investment', 'Grant', 'Guarantee', 'Public budget'],
    'currency': ['USD', 'BRL', 'CAD', 'MXN', 'ARS', 'COP', 'CLP', 'PEN', 'EUR', 'GBP', 'CNY', 'JPY', 'AUD'],
    'source_kind': ['Official', 'Company', 'News', 'Research'],
    'position': ['Exact', 'Approximate'],
    'section': ['Title and map', 'Status', 'Countries', 'Build company', 'Owner and operator', 'Authorities', 'Money', 'Sources'],
    'check_state': ['Open', 'Investigating', 'Resolved'],
    'yes_no': ['yes', 'no'],
}

# field, what to write, width, list or table it picks from
P, O, S = 'Projects', 'Organizations', 'Sources'
TABLES = {
    'Projects': [
        ('id', 'Short name for web address. Never change it. Example: thacker-pass', 24, None), ('name', 'Name shown as the title', 28, None), ('sector', 'Pick one', 14, 'sector'), ('sector_2', 'Only if it has a second one', 14, 'sector'),
        ('summary', 'Two or three plain sentences: what is being built, how big, how it crosses a border', 50, None), ('summary_source', 'Source id', 14, S),
        ('place', 'Town or county, state, country', 32, None), ('built_in', 'Country. If several, separate with commas', 22, None), ('latitude', 'Example: 41.70', 11, None), ('longitude', 'Example: -118.07', 11, None),
        ('route', 'Only for roads, lines and pipelines. Points: 41.7 -118.1 > 42.0 -117.5. Second line after a ;', 30, None), ('position', 'Exact or approximate', 13, 'position'), ('place_source', 'Source id', 14, S),
        ('status', 'Where it stands now', 18, 'status'), ('status_confirmed_on', 'Date of the source. Year-month-day', 18, None), ('status_source', 'Source id', 14, S),
        ('opening_year', 'Expected, or real if operating. Blank if unknown', 13, None), ('opening_source', 'Source id', 14, S),
        ('stage_reached', 'Only if suspended or cancelled: last stage it reached', 18, 'stage'), ('stopped_by', 'Organization id', 20, O), ('stopped_on', 'Year-month-day', 14, None), ('stopped_why', 'One sentence', 36, None), ('stopped_source', 'Source id', 14, S),
        ('total_cost', 'Full number, no commas. Blank if unknown', 18, None), ('currency', 'As the source says', 11, 'currency'), ('cost_in_usd', 'Only if not in USD', 16, None), ('cost_describes', 'Example: Estimated cost of the first phase', 30, None), ('cost_source', 'Source id', 14, S),
        ('held_directly', 'yes if the owners use no separate company', 14, 'yes_no'), ('last_checked', 'Year-month-day', 14, None), ('approved', 'Only yes goes to the website', 12, 'yes_no')],
    'Organizations': [
        ('id', 'Short name. Never change it. Example: bechtel', 24, None), ('name', 'Name people know', 30, None), ('legal_name', 'Full legal name', 34, None), ('kind', 'Pick one', 24, 'org_kind'), ('ownership', 'Private or state-owned', 14, 'ownership'),
        ('registered_in', 'Country where it is registered', 20, 'country'), ('controlled_by', 'Organization id of whoever controls it', 22, O), ('controlling_country', 'Country of whoever really controls it', 20, 'country'), ('control_confirmed', 'yes only after you investigate', 16, 'yes_no'),
        ('website', 'Official site', 28, None), ('source', 'Source id', 14, S)],
    'Roles': [
        ('project', 'Project id', 24, P), ('organization', 'Organization id', 24, O), ('role', 'One row for each role', 15, 'role'), ('detail', 'Builder: what it does. Authority: what it can approve, change or stop', 46, None),
        ('share_percent', 'Owners only. Example: 62', 13, None), ('share_date', 'Owners only. Year-month-day', 14, None), ('concession_until', 'Operator only: year', 15, None), ('source', 'Source id', 14, S), ('approved', 'Only yes goes to the website', 12, 'yes_no')],
    'Money': [
        ('project', 'Project id', 24, P), ('funder', 'Organization id', 24, O), ('amount', 'Full number, in the project’s currency. Blank if unknown', 20, None), ('type', 'Pick one', 15, 'money_type'), ('paid_so_far', 'Full number. Blank if unknown', 18, None),
        ('paid_date', 'Year-month-day', 14, None), ('source', 'Source id', 14, S), ('approved', 'Only yes goes to the website', 12, 'yes_no')],
    'Sources': [
        ('id', 'Number them: s-0001, s-0002', 12, None), ('title', 'Title of the document', 50, None), ('publisher', 'Who published it', 28, None), ('date', 'Year-month-day', 13, None), ('kind', 'Who is speaking', 12, 'source_kind'),
        ('url', 'Link', 44, None), ('saved_copy', 'Link to an archived copy', 34, None), ('language', 'en, pt, es', 11, None)],
    'Checks': [
        ('opened_on', 'Year-month-day', 13, None), ('project', 'Project id', 24, P), ('section', 'Part of the page', 20, 'section'), ('problem', 'What looks wrong or needs a person to investigate', 46, None), ('source_a', 'Source id', 13, S), ('says_a', 'What it says', 24, None),
        ('source_b', 'Source id', 13, S), ('says_b', 'What it says', 24, None), ('state', 'Pick one', 14, 'check_state'), ('decision', 'What you decided and why', 46, None), ('decided_on', 'Year-month-day', 13, None)],
}
DATES = {'status_confirmed_on', 'stopped_on', 'last_checked', 'share_date', 'paid_date', 'date', 'opened_on', 'decided_on'}
NUMBERS = {'total_cost': '#,##0', 'cost_in_usd': '#,##0', 'amount': '#,##0', 'paid_so_far': '#,##0', 'share_percent': '0.##', 'latitude': '0.00##', 'longitude': '0.00##'}


def build(path, rows=None):
    """rows: {table: [dict]} for a test copy; the real database is built empty."""
    wb = Workbook()
    st = wb.active
    st.title = 'Start here'
    lists = wb.create_sheet('Lists')
    ref = {}
    for i, (k, vals) in enumerate(LISTS.items(), 1):
        lists.cell(1, i, k)
        for j, v in enumerate(vals, 2):
            lists.cell(j, i, v)
        ref[k] = f'Lists!${L(i)}$2:${L(i)}${len(vals) + 1}'
        lists.column_dimensions[L(i)].width = 22
    ct = wb.create_sheet('Countries')
    for i, h in enumerate(['country', 'code', 'map_number', 'in_the_americas'], 1):
        ct.cell(1, i, h); ct.column_dimensions[L(i)].width = [36, 9, 13, 17][i - 1]
    for r, row in enumerate(C, 2):
        for i, v in enumerate(row, 1):
            ct.cell(r, i, v).number_format = '@'
    ref['country'] = f'Countries!$A$2:$A${len(C) + 1}'
    for t in (P, O, S):
        ref[t] = f'{t}!$A$3:$A${LAST}'
    col = {}
    for t, fields in TABLES.items():
        ws = wb.create_sheet(t)
        for i, (f, note, width, pick) in enumerate(fields, 1):
            a = L(i); col[t, f] = a
            ws.cell(1, i, f); ws.cell(2, i, note)
            ws.column_dimensions[a].width = max(width, len(f) + 5)
            for r in range(3, 203):  # formats beyond this follow Sheets' own fill-down
                c = ws.cell(r, i); c.font = F(); c.alignment = Alignment(horizontal='left', vertical='top', wrap_text=width >= 30)
                c.number_format = 'yyyy-mm-dd' if f in DATES else NUMBERS.get(f, '@' if f in ('id', 'route') else 'General')
            rng = f'{a}3:{a}{LAST}'
            if pick:
                dv = DataValidation(type='list', formula1=ref[pick], allow_blank=True, showErrorMessage=True, errorTitle='Not in the list', error='Pick a value from the menu. New projects, organizations and sources are added in their own tables first.')
                ws.add_data_validation(dv); dv.add(rng)
            if f == 'id':
                dv = DataValidation(type='custom', formula1=f'COUNTIF(${a}$3:${a}${LAST},{a}3)=1', allow_blank=True, showErrorMessage=True, errorTitle='Already used', error='Every id must be different.')
                ws.add_data_validation(dv); dv.add(rng)
            if f in ('share_percent', 'latitude', 'longitude'):
                lo, hi = {'share_percent': (0, 100), 'latitude': (-90, 90), 'longitude': (-180, 180)}[f]
                dv = DataValidation(type='decimal', operator='between', formula1=str(lo), formula2=str(hi), allow_blank=True, showErrorMessage=True, error=f'Must be between {lo} and {hi}.')
                ws.add_data_validation(dv); dv.add(rng)
            if f == 'approved':
                ws.conditional_formatting.add(rng, CellIsRule(operator='equal', formula=['"yes"'], fill=fill('D9EDDF')))
        ws.freeze_panes = 'C3' if t in ('Projects', 'Roles', 'Money') else 'B3'
        ws.row_dimensions[2].height = 54
        for r, d in enumerate((rows or {}).get(t, []), 3):
            for i, (f, *_) in enumerate(fields, 1):
                if d.get(f) is not None:
                    ws.cell(r, i, d[f])
    # Progress: what each project still lacks, worked out from the tables
    pr = wb.create_sheet('Progress')
    k = lambda t, f: f'{t}!${col[t, f]}$3:${col[t, f]}${LAST}'
    own = lambda r, f: f'{P}!${col[P, f]}{r}'
    role = lambda r, x: f'COUNTIFS({k("Roles", "project")},$A{r},{k("Roles", "role")},"{x}")'
    parts = [('Title and map', lambda r: f'IF(AND({own(r, "summary")}<>"",{own(r, "place")}<>"",{own(r, "built_in")}<>"",OR({own(r, "latitude")}<>"",{own(r, "route")}<>"")),1,0)'),
             ('Status', lambda r: f'IF(AND({own(r, "status")}<>"",{own(r, "status_confirmed_on")}<>"",{own(r, "status_source")}<>""),1,0)'),
             ('Build company', lambda r: f'IF({role(r, "Builder")}>0,1,0)'), ('Owners', lambda r: f'IF({role(r, "Owner")}>0,1,0)'),
             ('Held through', lambda r: f'IF(OR({own(r, "held_directly")}="yes",{role(r, "Held through")}>0),1,0)'), ('Operator', lambda r: f'IF({role(r, "Operator")}>0,1,0)'),
             ('Authorities', lambda r: f'IF({role(r, "Authority")}>0,1,0)'), ('Total cost', lambda r: f'IF({own(r, "total_cost")}<>"",1,0)'),
             ('Funders', lambda r: f'IF(COUNTIFS({k("Money", "project")},$A{r})>0,1,0)')]
    heads = ['Project'] + [n for n, _ in parts] + ['Complete', 'Owners add up to', 'Money traced', 'Open checks', 'Warning']
    for i, h in enumerate(heads, 1):
        pr.cell(1, i, h); pr.column_dimensions[L(i)].width = 28 if i == 1 else 46 if h == 'Warning' else 15
    pr.cell(2, 1, 'Fills itself. Don’t type here.')
    for r in range(3, 303):
        pr.cell(r, 1, f'=IF({P}!$A{r}="","",{P}!$A{r})')
        for i, (_, fn) in enumerate(parts, 2):
            pr.cell(r, i, f'=IF($A{r}="","",IF({fn(r)}=1,"Yes","Not found"))')
        a, z = L(2), L(len(parts) + 1)
        n = len(parts) + 2
        sh = f'SUMIFS({k("Roles", "share_percent")},{k("Roles", "project")},$A{r},{k("Roles", "role")},"Owner")'
        mo = f'SUMIFS({k("Money", "amount")},{k("Money", "project")},$A{r})'
        pr.cell(r, n, f'=IF($A{r}="","",COUNTIF({a}{r}:{z}{r},"Yes")/{len(parts)})').number_format = '0%'
        pr.cell(r, n + 1, f'=IF($A{r}="","",{sh}/100)').number_format = '0.##%'
        pr.cell(r, n + 2, f'=IF($A{r}="","",IF(N({own(r, "total_cost")})=0,"",{mo}/{own(r, "total_cost")}))').number_format = '0%'
        pr.cell(r, n + 3, f'=IF($A{r}="","",COUNTIFS({k("Checks", "project")},$A{r},{k("Checks", "state")},"<>Resolved"))')
        pr.cell(r, n + 4, f'=IF($A{r}="","",IF({sh}>100.01,"Owners add up to more than 100%",IF(AND(N({own(r, "total_cost")})>0,{mo}>N({own(r, "total_cost")})),"Funders add up to more than the total cost",IF({L(n + 3)}{r}>0,"Needs your investigation",""))))')
        for i in range(1, len(heads) + 1):
            pr.cell(r, i).font = F(); pr.cell(r, i).alignment = Alignment(horizontal='left')
    body = f'B3:{L(len(parts) + 1)}302'
    pr.conditional_formatting.add(body, CellIsRule(operator='equal', formula=['"Yes"'], fill=fill('D9EDDF')))
    pr.conditional_formatting.add(body, CellIsRule(operator='equal', formula=['"Not found"'], fill=fill('FBE9DF')))
    w = L(len(heads)); pr.conditional_formatting.add(f'{w}3:{w}302', FormulaRule(formula=[f'LEN({w}3)>0'], fill=fill(GOLD)))
    pr.freeze_panes = 'B3'
    # looks
    for ws in wb.worksheets:
        ws.sheet_view.showGridLines = ws.title != 'Start here'
        if ws.title == 'Start here':
            continue
        for c in ws[1]:
            c.font = F(bold=True, color='FFFFFF'); c.fill = fill(RIVER); c.alignment = Alignment(vertical='center')
        ws.row_dimensions[1].height = 24
        if ws.title in ('Lists', 'Countries'):
            ws.freeze_panes = 'A2'
            for row in ws.iter_rows(min_row=2):
                for c in row: c.font = F()
        else:
            for c in ws[2]:
                c.font = F(italic=True, color=MUTE, size=9); c.fill = fill(MIST); c.alignment = Alignment(wrap_text=True, vertical='top')
    # Start here
    st.column_dimensions['A'].width = 4; st.column_dimensions['B'].width = 24; st.column_dimensions['C'].width = 92
    lines = [('t', 'cosmosmello database', ''), ('', 'The facts behind cosmosmello.com. The website only shows what is here and approved.', ''), ('', '', ''),
             ('h', 'Fill it in this order', ''),
             ('', '1. Sources', 'Add the document first. Every fact points to it by its id, such as s-0001.'), ('', '2. Organizations', 'Add each company, bank or government body once, and reuse it in every project.'),
             ('', '3. Projects', 'One row for each project: title, place, status and total cost.'), ('', '4. Roles', 'One row for each part an organization plays: Builder, Owner, Held through, Operator, Authority.'), ('', '5. Money', 'One row for each funder.'), ('', '', ''),
             ('h', 'Then look at', ''), ('', 'Progress', 'Shows what each project still lacks, section by section. It fills itself.'), ('', 'Checks', 'Private. Write here when sources disagree or an owner looks hidden. Never shown on the website.'), ('', '', ''),
             ('h', 'Rules', ''), ('', 'Unknown', 'Leave it blank. The website writes “Not found”. Never guess.'), ('', 'approved', 'Only rows marked yes go to the website. Leave it blank while you check.'), ('', 'ids', 'Never change one after it is published. Lowercase, with hyphens.'),
             ('', 'Hidden owners', 'The website shows the controlling country only when control_confirmed is yes. Until then it shows where the company is registered.'), ('', 'Rows 1 and 2', 'Don’t rename or delete them. Row 1 is what the website reads; row 2 explains what to write.'), ('', '', ''),
             ('h', 'Example of one owner', ''), ('', 'In Sources', 's-0001 | title of the filing | publisher | 2026-11-12 | Company'), ('', 'In Organizations', 'example-mining | Example Mining | Example Mining Corp. | Company | Private | Canada'), ('', 'In Roles', 'example-mine | example-mining | Owner | 62 | 2026-06-30 | s-0001 | yes'), ('', '', ''),
             ('h', 'Order of countries', ''), ('', 'United States, Brazil', 'Then by size of economy: Canada, Mexico, Argentina, Colombia, Chile, Peru.')]
    for r, (kind, a, b) in enumerate(lines, 2):
        x, y = st.cell(r, 2, a or None), st.cell(r, 3, b or None)
        x.font = F(bold=True, size=20, color=RIVER) if kind == 't' else F(bold=True, size=13, color=RIVER) if kind == 'h' else F(bold=bool(b)); y.font = F()
        y.alignment = Alignment(wrap_text=True, vertical='top'); x.alignment = Alignment(vertical='top')
    tabs = ['Start here', 'Projects', 'Organizations', 'Roles', 'Money', 'Sources', 'Progress', 'Checks', 'Lists', 'Countries']
    wb._sheets = [wb[t] for t in tabs]
    for t, c in zip(tabs, [GOLD, RIVER, RIVER, RIVER, RIVER, RIVER, '2F7D53', 'A84A28', 'BBBBBB', 'BBBBBB']):
        wb[t].sheet_properties.tabColor = c
    wb.active = 0
    wb.save(path)


if __name__ == '__main__':
    build(sys.argv[1])
