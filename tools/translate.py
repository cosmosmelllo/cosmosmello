"""Portuguese and Spanish pages, made from the finished English ones.

The words are in data/translations.csv, found by their exact English text: when an English sentence changes, its old
translation stops matching and the build says which one is missing. Numbers, dates, links and maps come from the English
page, so a fact can't differ between languages. Names of companies and places, and titles of sources, stay as they are.
"""
import csv, html, os, re
from urllib.parse import quote, unquote

LANGS = {'en': 'English', 'pt': 'Português', 'es': 'Español'}
HTML_LANG = {'pt': 'pt-BR', 'es': 'es-419'}
SITE = 'https://cosmosmello.com'
MONTHS = {'pt': 'jan. fev. mar. abr. mai. jun. jul. ago. set. out. nov. dez.'.split(),
          'es': 'ene feb mar abr may jun jul ago sep oct nov dic'.split()}
EN_MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
MON = f'({"|".join(EN_MONTHS)})'
DATE = rf'(?:\d{{1,2}} )?{MON} \d{{4}}'
CASH = r'(US\$|R\$|C\$|€|£)([\d,.]*\d)(?: (billion|million))?'
AND = {'pt': ' e ', 'es': ' y '}

# Short phrases built from data: {0}, {1}… are translated again on their own
PATTERNS = [
    (r'(.+) · cosmosmello', '{0} · cosmosmello', '{0} · cosmosmello'),
    (r'Confirmed on (.+)', 'Confirmado em {0}', 'Confirmado el {0}'),
    (r'Opened in (\d{4})', 'Abriu em {0}', 'Abrió en {0}'),
    (r'Expected to open in (\d{4})', 'Previsão de abertura: {0}', 'Apertura prevista: {0}'),
    (r'Shares on (.+)', 'Participação acionária em {0}', 'Participación accionaria al {0}'),
    (r'Concession until (.+)', 'Concessão até {0}', 'Concesión hasta {0}'),
    (r'Controlled by (.+)', 'Controlado por {0}', 'Controlado por {0}'),
    (r'1 payment', '1 pagamento', '1 pago'),
    (r'(\d+) payments', '{0} pagamentos', '{0} pagos'),
    (r'See all (\d+) sources', 'Ver as {0} fontes', 'Ver las {0} fuentes'),
    (r'Record (\S+)\. Last checked (.+)\.', 'Registro {0}. Última verificação: {1}.', 'Registro {0}. Última verificación: {1}.'),
    (r'About (US\$.+)', 'Cerca de {0}', 'Cerca de {0}'),
    (r'(.+) paid so far', '{0} pagos até agora', '{0} pagados hasta ahora'),
    (r'Includes other money from (.+), amount not found', 'Inclui mais dinheiro de {0}, valor não encontrado', 'Incluye más dinero de {0}, monto no encontrado'),
    (r'Includes money from (.+), amount not found', 'Inclui dinheiro de {0}, valor não encontrado', 'Incluye dinero de {0}, monto no encontrado'),
    (r'World map with (\d+) projects and lines from the countries involved in each one', 'Mapa-múndi com {0} projetos e linhas dos países envolvidos em cada um', 'Mapa del mundo con {0} proyectos y líneas desde los países involucrados en cada uno'),
    (r'Map of the Americas with the position of (\d+) projects', 'Mapa das Américas com a posição de {0} projetos', 'Mapa de las Américas con la posición de {0} proyectos'),
    (r'Map showing the position of (.+)', 'Mapa com a posição do projeto: {0}', 'Mapa con la posición del proyecto: {0}'),
    (r'Map showing the route of (.+)', 'Mapa com o trajeto do projeto: {0}', 'Mapa con el trazado del proyecto: {0}'),
    (r'(\d+)\xa0transport', '{0}\xa0de transporte', '{0}\xa0de transporte'),
    (r'(\d+)\xa0energy', '{0}\xa0de energia', '{0}\xa0de energía'),
    (r'(\d+)\xa0mining', '{0}\xa0de mineração', '{0}\xa0de minería'),
    (r'May to (Sep \d{4})', 'mai. a {0}', 'may a {0}'),
    (r'Source for (.+)', 'Fonte para: {0}', 'Fuente para: {0}'),
    (r'Project: (.+)', 'Projeto: {0}', 'Proyecto: {0}'),
    (r'Still missing: (.+)', 'Ainda falta: {0}', 'Todavía falta: {0}'),
]
PATTERNS = [(re.compile(a), {'pt': b, 'es': c}) for a, b, c in PATTERNS]
# After "Mining, " at the top of a project page, a status that describes the project needs the noun
WITH_NOUN = {'announced', 'licensed', 'suspended', 'cancelled'}
STATUS = WITH_NOUN | {'in licensing', 'under construction', 'operating'}


class Translator:
    def __init__(self, path, lang, countries, names=()):
        self.lang, self.countries, self.names = lang, sorted(countries, key=len, reverse=True), set(names)
        col = {'pt': 'portuguese', 'es': 'spanish'}[lang]
        self.words = {r['english']: r[col].strip() for r in csv.DictReader(open(path, newline='')) if r[col].strip()}
        self.low = {k.lower(): v for k, v in self.words.items()}
        self.used = set()

    # ---- pieces
    def number(self, s):
        return s.replace(',', '\0').replace('.', ',').replace('\0', '.')

    def cash(self, m):
        sign, n, big = m.groups()
        pt = self.lang == 'pt'
        if big and pt:
            word = ('bilhão', 'bilhões') if big == 'billion' else ('milhão', 'milhões')
            tail = ' ' + word[float(n.replace(',', '')) >= 2]
        elif big:  # in Spanish a billion is a thousand million
            v = float(n.replace(',', '')) * (1000 if big == 'billion' else 1)
            n, tail = f'{v:,.3f}'.rstrip('0').rstrip('.'), ' millón' if v == 1 else ' millones'
        else:
            tail = ''
        return f'{sign}{" " if pt else ""}{self.number(n)}{tail}'

    def dates(self, s):
        return re.sub(MON + r'(?= \d{4})', lambda m: MONTHS[self.lang][EN_MONTHS.index(m[1])], s)

    def place(self, s):
        """A place keeps its name; only the country in it is translated."""
        out = re.sub(r'\b(' + '|'.join(map(re.escape, self.countries)) + r')\b', lambda m: self.words[m[1]], s)
        out = out.replace(' and ', AND[self.lang]).replace(', off ', {'pt': ', na costa de ', 'es': ', frente a '}[self.lang]).replace(' to ', ' a ')
        return out

    # ---- one piece of text; None when there is no translation
    def text(self, s, first=True):
        if s in self.words:
            self.used.add(s)
            return self.words[s]
        if not re.search(r'[A-Za-zÀ-ÿ]', s) or s in ('cosmosmello', 'R$') or s.startswith('©') or '@' in s:
            return self.number(s) if re.fullmatch(r'[\d.,]+%', s) else s
        if re.fullmatch(CASH, s):
            return re.sub(CASH, self.cash, s)
        if re.fullmatch(DATE, s):
            return self.dates(s)
        if s in self.names or re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)+', s):  # names, and the ids of records
            return s
        for pat, out in PATTERNS:
            m = pat.fullmatch(s)
            if m:
                parts = [self.text(x, first=False) for x in m.groups()]
                if None not in parts:
                    text = out[self.lang].format(*parts)
                    return text[:-1] if text.endswith('..') else text
        m = re.fullmatch(r'(.+), (.+)', s)
        if m and m[2] in STATUS:
            a, b = self.text(m[1]), self.low[m[2]].lower()
            if a:
                return f'{a}, {({"pt": "projeto ", "es": "proyecto "}[self.lang]) if m[2] in WITH_NOUN and not b.startswith("con ") else ""}{b}'
        for sep in (', ', ' and '):  # lists of known words and names
            if sep in s:
                parts = [self.piece(x) for x in s.split(sep)]
                if None not in parts:
                    out = (sep if sep == ', ' else AND[self.lang]).join(parts)
                    return out[0].upper() + out[1:] if s[0].isupper() and parts[0] not in self.names else out
        return None

    def piece(self, x):
        if x in self.words or x in self.names:
            return self.text(x)
        if x.lower() in self.low:
            self.used.update(k for k in self.words if k.lower() == x.lower())
            t = self.low[x.lower()]
            return t if x[0].isupper() else t[0].lower() + t[1:]
        return self.text(x)

    def source_note(self, s):
        """The publisher, date and kind after a source's title. The publisher's own name stays."""
        s = s.replace(', filed with the US Securities and Exchange Commission', {'pt': ', entregue à comissão de valores mobiliários dos EUA (SEC)', 'es': ', presentado ante la comisión de valores de EE. UU. (SEC)'}[self.lang])
        s = s.replace('published by', {'pt': 'publicado por', 'es': 'publicado por'}[self.lang])
        s = re.sub(r', (' + '|'.join(map(re.escape, self.countries)) + r')(?=, \d)', lambda m: ', ' + self.words[m[1]], s)
        who = re.match(r'\. (.+?), ', s)  # a public body whose name is given in English
        if who and who[1] in self.words:
            self.used.add(who[1])
            s = s.replace(who[1], self.words[who[1]], 1)
        return self.dates(s).replace('..', '.')

    def mail(self, href):
        head, _, body = html.unescape(href).partition('&body=')
        to, _, subject = head.partition('?subject=')
        lines = [self.text(x) or x if x else x for x in unquote(body).split('\r\n')]
        lines = [re.sub(r': (.+)', lambda m: ': ' + ', '.join(self.piece(x) or x for x in m[1].split(', ')), x) if re.match('Ainda falta|Todavía falta', x) else x for x in lines]
        return html.escape(f'{to}?subject={quote(self.text(unquote(subject)) or unquote(subject))}&body={quote(chr(13) + chr(10)).join(map(quote, lines))}')

    # ---- a whole page
    def page(self, doc, places=(), example=False):
        """The page in this language, and the texts that have no translation yet."""
        missing, places = [], set(places)

        def words(raw, kind=''):
            s = html.unescape(raw)
            core = s.strip()
            if not core:
                return raw
            if kind == 'source':
                return html.escape(self.source_note(s), quote=False)
            if core.rstrip('.') in places:
                t = self.place(core)
            else:
                t = self.text(core)
            if t is None:
                missing.append(core)
                return f'<span lang="en">{raw}</span>'
            return html.escape(s.replace(core, t), quote=False)

        def attr(m):
            s = html.unescape(m[2])
            t = self.text(s) or next((v[:155] for k, v in self.words.items() if len(s) > 60 and k.startswith(s)), None)
            if t is None:
                missing.append(s)
                t = s
            return f'{m[1]}="{html.escape(t)}"'

        out, source, link, raw_title = [], False, False, False
        for tok in re.split(r'(<script\b.*?</script>|<[^>]+>)', doc, flags=re.S):
            if tok.startswith('<script'):
                self.used.add('Play')
                out.append(tok.replace("'Pause':'Play'", f"'{self.words['Pause']}':'{self.words['Play']}'"))
            elif tok.startswith('<'):
                source = True if tok.startswith('<ol class="pp-sources"') else False if tok.startswith('</ol') else source
                link = True if tok.startswith('<a ') else False if tok == '</a>' else link
                raw_title = tok.startswith('<title') or (raw_title and tok != '</title>')
                if tok.startswith('<meta name="description"'):
                    tok = re.sub(r'(content)="([^"]*)"', attr, tok)
                tok = re.sub(r'(?<= )(aria-label|alt)="([^"]*)"', attr, tok)
                tok = re.sub(r'href="(mailto:[^"]*\?subject=[^"]*)"', lambda m: f'href="{self.mail(m[1])}"', tok)
                tok = re.sub(r'href="/(?!assets/)', f'href="/{self.lang}/', tok)
                out.append(tok)
            elif source and link:
                out.append(tok)  # titles stay as published
            elif source and tok.strip().startswith('. '):
                out.append(words(tok, 'source'))
            else:
                t = words(tok)
                out.append(html.escape(html.unescape(re.sub('<[^>]+>', '', t)), quote=False) if raw_title else t)
        doc = ''.join(out).replace('<html lang="en">', f'<html lang="{HTML_LANG[self.lang]}">')
        if example:
            note = self.words['This project is an example for now. Its description is in English.']
            doc = re.sub(r'(<p class="pp-lead">.*?</p>)', lambda m: m[1] + f'<p class="pp-example">{html.escape(note)}</p>', doc, count=1, flags=re.S)
        return doc, missing


def head_links(path, live):
    """Tells search engines that these pages are the same one in different languages."""
    at = {'en': SITE + path, **{HTML_LANG[k]: f'{SITE}/{k}{path}' for k in live}, 'x-default': SITE + path}
    return '\n'.join(f'<link rel="alternate" hreflang="{k}" href="{v}">' for k, v in at.items())


def switch(path, lang, live):
    """EN | PT | ES in the top bar: the same page in the other languages that are live."""
    links = ''.join(f'<a href="{"" if k == "en" else "/" + k}{path}" lang="{k}" hreflang="{k}" title="{v}" data-lang="{k}"{" aria-current=\"true\"" if k == lang else ""}>{k.upper()}</a>' for k, v in LANGS.items() if k == 'en' or k in live)
    return f'<div class="langs" role="group" aria-label="{"Language" if lang == "en" else "Idioma"}">{links}</div>'


# Remembers the language chosen with the switch. Only the English front page sends a returning visitor on; shared links open as shared.
REMEMBER = '''<script>document.querySelector('.langs').addEventListener('click',function(e){var l=e.target.dataset.lang;if(l){try{localStorage.setItem('lang',l)}catch(x){}e.target.href=e.target.href.split('#')[0]+location.hash}})</script>'''


def greet(live):
    return f"""<script>try{{var l=localStorage.getItem('lang');if({list(live)}.indexOf(l)>-1&&document.referrer.indexOf(location.origin)!==0)location.replace('/'+l+'/')}}catch(x){{}}</script>"""
