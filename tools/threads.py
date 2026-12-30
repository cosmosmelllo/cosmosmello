"""Home's data picture: a thread for each country in each project, from the row of countries down into the three cards.

draw(links, kinds) -> HTML. links: [(country name, kind)], one for each country in each project; kinds: [(kind, short name)] in the order of the cards.
It is drawn again from the data at every build, so it grows as projects are added. Two drawings: wide, and tall for phones.
"""
from collections import Counter, defaultdict
from html import escape as e

W, GAP, H = 1072, 20, 300  # the width and the gap are those of the cards below


def _order(links, kinds, most):
    n = Counter(c for c, _ in links)
    top = [c for c, k in sorted(n.items(), key=lambda x: (-x[1], x[0])) if k > 2][:most]
    rest = len(n) - len(top)
    groups = [(c, [k for k, _ in kinds for x in links if x == (c, k)]) for c in top]
    if rest:
        groups.append((f'{rest} other countries' if top else f'{rest} countries', [k for k, _ in kinds for c, x in links if x == k and c not in top]))
    return groups


def _paths(groups, kinds, start, end, curve):
    """start[i]: where country i's threads begin; end[kind]: where the kind's threads arrive, both with the step between threads."""
    used, out = defaultdict(int), ''
    for i, (_, ks) in enumerate(groups):
        for j, k in enumerate(ks):
            (a, da), (b, db) = start[i], end[k]
            out += f'<path pathLength="1" class="k-{k}" data-c="{i}" data-k="{k}" d="{curve(a + j * da, b + used[k] * db)}" style="--d:{(i * 7 + j * 3) % 24 * .035:.2f}s"/>'
            used[k] += 1
    return out


def draw(links, kinds):
    slug = {k: k.lower().replace(' ', '-') for k, _ in kinds}
    links = [(c, slug[k]) for c, k in links]
    kinds = [(slug[k], t) for k, t in kinds]
    n = Counter(k for _, k in links)

    # wide: countries in a row, threads down into the cards
    groups = _order(links, kinds, 9)
    step = 7.6
    need = [max(len(ks) * step, max(len(w) for w in (c if len(c) > 11 else c.replace(' ', '\xa0')).split(' ')) * 8.6) for c, ks in groups]
    space = max(8, (W - sum(need)) / max(1, len(groups) - 1))
    step = min(step, step * W / (sum(need) + 8 * (len(groups) - 1)))
    x, start, heads = 0, [], ''
    for i, ((c, ks), w) in enumerate(zip(groups, need)):
        left = x + (w - (len(ks) - 1) * step) / 2
        start.append((left, step))
        words = c.split(' ')
        lines = [c] if len(words) == 1 or len(c) * 8.6 <= w else [words[0], ' '.join(words[1:])] if len(words) < 3 else [' '.join(words[:2]), ' '.join(words[2:])]
        heads += f'<g class="tc" data-c="{i}" tabindex="0" role="button" aria-label="{e(c)}"><rect class="hit" x="{x - space / 2:.1f}" y="0" width="{w + space:.1f}" height="74"/>' + ''.join(f'<text x="{x + w / 2:.1f}" y="{52 - 19 * (len(lines) - 1 - q)}">{e(t)}</text>' for q, t in enumerate(lines)) + f'<rect class="bar" x="{left - 3:.1f}" y="64" width="{(len(ks) - 1) * step + 6:.1f}" height="4" rx="2"/></g>'
        x += w + space
    card = (W - GAP * (len(kinds) - 1)) / len(kinds)
    end = {}
    for q, (k, _) in enumerate(kinds):
        s = min(8, (card - 60) / max(1, n[k] - 1))
        end[k] = (q * (card + GAP) + card / 2 - (n[k] - 1) * s / 2, s)
    top, mid = 74, (74 + H) / 2
    wide = f'<svg class="tw" viewBox="0 0 {W} {H}" role="group" aria-label="Threads from countries to kinds of projects">{_paths(groups, kinds, start, end, lambda a, b: f"M{a:.1f} {top}C{a:.1f} {mid + 30:.0f} {b:.1f} {mid - 20:.0f} {b:.1f} {H}")}{heads}</svg>'

    # tall: countries at the left, kinds at the right
    groups_t = _order(links, kinds, 7)
    st, gap = 4.6, 15
    y, start, heads = 6, [], ''
    for i, (c, ks) in enumerate(groups_t):
        h = max(20, (len(ks) - 1) * st)
        a = y + (h - (len(ks) - 1) * st) / 2
        start.append((a, st))
        heads += f'<g class="tc" data-c="{i}" tabindex="0" role="button" aria-label="{e(c)}"><rect class="hit" x="0" y="{y - gap / 2:.1f}" width="128" height="{h + gap:.1f}"/>'
        lines = [c] if len(c) < 15 else [' '.join(c.split(' ')[:2]), ' '.join(c.split(' ')[2:])]
        heads += ''.join(f'<text x="0" y="{y + h / 2 + 5 + 18 * (q - (len(lines) - 1) / 2):.1f}">{e(t)}</text>' for q, t in enumerate(lines)) + f'<rect class="bar" x="120" y="{a - 2.3:.1f}" width="4" height="{(len(ks) - 1) * st + 4.6:.1f}" rx="2"/></g>'
        y += h + gap
    tall = y - gap + 6
    room = (tall - sum((n[k] - 1) * st for k, _ in kinds)) / (len(kinds) + 1)
    y, end, ends = room, {}, ''
    for k, t in kinds:
        h = (n[k] - 1) * st
        end[k] = (y, st)
        ends += f'<g class="te" data-k="{k}"><rect class="k-{k}" x="250" y="{y - 2.3:.1f}" width="6" height="{h + 4.6:.1f}" rx="3"/>' + ''.join(f'<text x="264" y="{y + h / 2 + 5 + 18 * (q - (len(t.split(", ")) - 1) / 2):.1f}">{e(w)}</text>' for q, w in enumerate(t.split(', '))) + '</g>'
        y += h + room
    narrow = f'<svg class="tn" viewBox="0 0 342 {tall:.0f}" role="group" aria-label="Threads from countries to kinds of projects">{_paths(groups_t, kinds, start, end, lambda a, b: f"M126 {a:.1f}C190 {a:.1f} 186 {b:.1f} 250 {b:.1f}")}{heads}{ends}</svg>'

    def says(gs):  # what the line under the title says for each country
        out = []
        for c, ks in gs:
            m = Counter(ks)
            out.append(f'{c}: ' + ', '.join(f'{m[k]} in {k.replace("-", " ")}' for k, _ in kinds if m[k]) + '.')
        return out
    table = Counter(links)
    rows = ''.join(f'<tr><th scope="row">{e(c)}</th>' + ''.join(f'<td>{table[c, k]}</td>' for k, _ in kinds) + '</tr>' for c in sorted({c for c, _ in links}))
    data = ' '.join(f'data-{a}="{e("|".join(says(g)))}"' for a, g in (('wide', groups), ('tall', groups_t)))
    return f'''<div class="threads" {data}><p class="ts" aria-live="polite">Each thread is one country in one project. Pick a country to follow it.</p>
{narrow}{wide}
<table class="vh"><caption>Projects by country and kind</caption><thead><tr><th scope="col">Country</th>{"".join(f'<th scope="col">{e(t)}</th>' for _, t in kinds)}</tr></thead><tbody>{rows}</tbody></table></div>'''


SCRIPT = '''<script>
(function(){var b=document.querySelector('.threads');if(!b)return;var s=b.querySelector('.ts'),plain=s.textContent,kept=null,cards=[].slice.call(document.querySelectorAll('.posters li'));
function light(svg,c,k){b.classList.toggle('pick',c!==null||k!==null);b.querySelectorAll('svg path').forEach(function(p){p.classList.toggle('lit',svg?p.closest('svg')===svg&&p.dataset.c===c:p.dataset.k===k)});
b.querySelectorAll('.tc').forEach(function(g){g.classList.toggle('lit',svg===g.closest('svg')&&g.dataset.c===c)});s.textContent=c!==null?(svg.classList.contains('tw')?b.dataset.wide:b.dataset.tall).split('|')[+c]:plain;}
function off(){kept?light(kept.closest('svg'),kept.dataset.c,null):light(null,null,null)}
b.querySelectorAll('.tc').forEach(function(g){var on=function(){light(g.closest('svg'),g.dataset.c,null)};
g.addEventListener('pointerenter',function(e){if(e.pointerType==='mouse')on()});g.addEventListener('pointerleave',function(e){if(e.pointerType==='mouse')off()});g.addEventListener('focus',on);g.addEventListener('blur',function(){kept=null;off()});
g.addEventListener('click',function(){kept=kept===g?null:g;off()});g.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();kept=kept===g?null:g;off()}})});
cards.forEach(function(li){var k=li.dataset.k;li.addEventListener('pointerenter',function(e){if(e.pointerType==='mouse')light(null,null,k)});li.addEventListener('pointerleave',off)});
if('IntersectionObserver' in window&&!matchMedia('(prefers-reduced-motion:reduce)').matches){b.classList.add('wait');new IntersectionObserver(function(x,o){if(x[0].isIntersecting){b.classList.remove('wait');b.classList.add('go');o.disconnect()}},{threshold:.35}).observe(b)}})();
</script>'''
