"""The moving map on Home: one project at a time, with a line from each country involved to the place where it is built.

draw(items) -> (svg, order). items: [{'id', 'at': (lat, lon), 'hosts': [codes], 'partners': [codes]}]
Everything is drawn once here; the page's script only switches one project on at a time.
"""
import math
import mapsvg

W, H = 1200, 560
# Where a country's line starts: its capital.
CAPITAL = {'CN': (39.9, 116.4), 'AU': (-35.3, 149.1), 'GB': (51.5, -0.1), 'JP': (35.7, 139.7), 'ES': (40.4, -3.7), 'PT': (38.7, -9.1), 'NO': (59.9, 10.7), 'RU': (55.8, 37.6),
           'FR': (48.9, 2.4), 'MY': (3.1, 101.7), 'KR': (37.6, 127.0), 'TR': (39.9, 32.9), 'US': (38.9, -77.0), 'CA': (45.4, -75.7), 'BR': (-15.8, -47.9), 'MX': (19.4, -99.1),
           'AR': (-34.6, -58.4), 'CL': (-33.4, -70.7), 'PE': (-12.0, -77.0), 'CO': (4.7, -74.1), 'PY': (-25.3, -57.6), 'BO': (-16.5, -68.1), 'UY': (-34.9, -56.2), 'EC': (-0.2, -78.5),
           'PA': (9.0, -79.5), 'BS': (25.1, -77.3), 'DO': (18.5, -69.9), 'SR': (5.8, -55.2), 'SV': (13.7, -89.2), 'GY': (6.8, -58.2), 'GG': (49.5, -2.5)}
ISO = {**mapsvg.ISO, 'CN': '156', 'AU': '036', 'GB': '826', 'JP': '392', 'ES': '724', 'PT': '620', 'NO': '578', 'RU': '643', 'FR': '250', 'MY': '458', 'KR': '410', 'TR': '792'}


def _ne(lon, lat):  # Natural Earth projection
    l, p = math.radians(lon), math.radians(lat)
    a, b = p * p, p ** 4
    return l * (0.8707 - 0.131979 * a + b * (-0.013791 + b * (0.003971 * a - 0.001529 * b))), -p * (1.007226 + a * (0.015085 + b * (-0.044475 + 0.028874 * a - 0.005916 * b)))


X0, X1 = _ne(-136, 0)[0], _ne(158, 0)[0]
Y0, Y1 = _ne(0, 76)[1], _ne(0, -57)[1]
SCALE = min(W / (X1 - X0), H / (Y1 - Y0))


def place(lat, lon):
    x, y = _ne(lon, lat)
    return round((x - (X0 + X1) / 2) * SCALE + W / 2, 1), round((y - (Y0 + Y1) / 2) * SCALE + H / 2, 1)


def draw(items):
    codes = {v: k for k, v in ISO.items()}
    used = {c for it in items for c in it['hosts'] + it['partners']}
    land = own = ''
    for num, rings in mapsvg._load(world=True).items():
        if num == '010':  # Antarctica
            continue
        d = ''
        for r in rings:
            line, last = [], None
            for lon, lat in r:
                if last is not None and abs(lon - last) > 180:  # keep going past the edge of the map instead of jumping across it
                    lon += 360 if lon < last else -360
                last = lon
                q = place(lat, lon)
                if not line or abs(q[0] - line[-1][0]) + abs(q[1] - line[-1][1]) > 1.2:
                    line.append(q)
            if len(line) > 3:
                d += 'M' + ' '.join(f'{x:g} {y:g}' for x, y in line) + 'Z'
        code = codes.get(num)
        if code in used:
            own += f'<path data-c="{code}" d="{d}"/>'
        else:
            land += d
    groups = dots = ''
    for i, it in enumerate(items):
        x, y = place(*it['at'])
        lines = ''
        for c in it['partners']:
            a, b = place(*CAPITAL[c])
            dist = math.hypot(x - a, y - b)
            if dist < 8:
                continue
            lines += f'<path pathLength="1" d="M{a:g} {b:g}Q{(a + x) / 2:.1f} {(b + y) / 2 - dist * .24:.1f} {x:g} {y:g}"/><circle class="from" cx="{a:g}" cy="{b:g}" r="4"/>'
        groups += f'<g class="wm-one" data-i="{i}" data-host="{" ".join(it["hosts"])}" data-from="{" ".join(it["partners"])}">{lines}<circle class="at" cx="{x:g}" cy="{y:g}" r="8"/></g>'
        dots += f'<circle data-i="{i}" cx="{x:g}" cy="{y:g}" r="4.5"/>'
    return f'''<svg class="wm" viewBox="0 0 {W} {H}" role="img" aria-label="World map with {len(items)} projects and lines from the countries involved in each one"><path class="wm-land" d="{land}"/><g class="wm-own">{own}</g><g class="wm-dots">{dots}</g>{groups}</svg>'''



def story(hosts, partners, at):
    """One project: the country it is in, the other countries we can draw, and a line from each of them to the site."""
    land = mapsvg._load(world=True)
    drawn = [c for c in hosts + partners if ISO.get(c) in land]
    main = [r for c in drawn for r in land[ISO[c]] if len(r) > 12 and -130 < sum(p[0] for p in r) / len(r)]
    lons, lats = [p[0] for r in main for p in r], [p[1] for r in main for p in r]
    lon0, lat0 = math.radians((min(lons) + max(lons)) / 2), math.radians((min(lats) + max(lats)) / 2)

    def proj(lon, lat):  # Lambert azimuthal equal-area
        l, p = math.radians(lon) - lon0, math.radians(lat)
        c = 1 + math.sin(lat0) * math.sin(p) + math.cos(lat0) * math.cos(p) * math.cos(l)
        k = math.sqrt(2 / max(.05, c))
        return k * math.cos(p) * math.sin(l), -k * (math.cos(lat0) * math.sin(p) - math.sin(lat0) * math.cos(p) * math.cos(l)), c > .35
    pts = [proj(*p) for r in main for p in r]
    x0, x1, y0, y1 = min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts)
    w, h = 600, 560
    s = min((w - 60) / (x1 - x0), (h - 60) / (y1 - y0))

    def put(lon, lat):
        x, y, near = proj(lon, lat)
        return round(w / 2 + (x - (x0 + x1) / 2) * s, 1), round(h / 2 + (y - (y0 + y1) / 2) * s, 1), near

    def path(rings):
        out = ''
        for r in rings:
            q = [put(*p) for p in r]
            if all(n for _, _, n in q) and any(-160 < x < w + 160 and -160 < y < h + 160 for x, y, _ in q):
                out += 'M' + ' '.join(f'{x:g} {y:g}' for x, y, _ in q) + 'Z'
        return out
    rest = path([r for c, rs in land.items() if c != '010' and c not in [ISO[d] for d in drawn] for r in rs])
    own = ''.join(f'<path class="{"host" if c in hosts else f"n{drawn.index(c) - len(hosts)}"}" d="{path(land[ISO[c]])}"/>' for c in drawn)
    x, y, _ = put(at[1], at[0])
    lines = ''
    for c in drawn:
        if c not in hosts:
            a, b, _ = put(CAPITAL[c][1], CAPITAL[c][0])
            lines += f'<path class="line" pathLength="1" d="M{a:g} {b:g}Q{(a + x) / 2 + 25:.1f} {(b + y) / 2 - 25:.1f} {x:g} {y:g}"/><circle class="end" cx="{a:g}" cy="{b:g}" r="6"/>'
    for i, c in enumerate(partners):  # too small to draw: its line comes in from its direction
        if c not in drawn and c in CAPITAL:
            a, b, _ = put(CAPITAL[c][1], CAPITAL[c][0])
            lines += f'<path class="line from{i}" d="M{a:g} {b:g}Q{(a + x) / 2 + 40:.1f} {y - 110:.1f} {x:g} {y:g}"/><circle class="n{i}" cx="{a:g}" cy="{b:g}" r="8"/>'
    return f'<svg viewBox="-90 -50 760 690" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><path class="rest" d="{rest}"/>{own}{lines}<circle class="site" cx="{x:g}" cy="{y:g}" r="12"/></svg>'


SCRIPT = '''<script>
(function(){var box=document.querySelector('.world'),svg=box.querySelector('svg'),caps=[].slice.call(box.querySelectorAll('.wm-cap li')),ones=[].slice.call(svg.querySelectorAll('.wm-one')),
own=[].slice.call(svg.querySelectorAll('.wm-own path')),play=box.querySelector('[data-play]'),still=matchMedia('(prefers-reduced-motion:reduce)').matches,on=!still,seen=false,now=-1,timer;
function show(i){now=(i+ones.length)%ones.length;ones.forEach(function(g,k){g.classList.toggle('on',k===now)});caps.forEach(function(c,k){c.classList.toggle('on',k===now)});
var h=ones[now].dataset.host.split(' '),f=ones[now].dataset.from.split(' ');own.forEach(function(p){var c=p.dataset.c;p.setAttribute('class',h.indexOf(c)>-1?'host':f.indexOf(c)>-1?'from':'')});}
function next(){var i=now;do{i=(i+1)%ones.length}while(!ones[i].dataset.from&&i!==now);show(i)}  // projects with no other country are shown only when clicked
function run(){clearInterval(timer);if(on&&seen)timer=setInterval(function(){if(!document.hidden)next()},9000);play.textContent=on?'Pause':'Play';}
box.classList.add('live');box.querySelector('.wm-buttons').hidden=false;show(0);
play.addEventListener('click',function(){on=!on;if(on)next();run()});
box.querySelector('[data-next]').addEventListener('click',function(){next();run()});
svg.querySelector('.wm-dots').addEventListener('click',function(e){if(e.target.dataset.i){on=false;show(+e.target.dataset.i);run()}});
if('IntersectionObserver' in window)new IntersectionObserver(function(x){seen=x[0].isIntersecting;run()},{threshold:.2}).observe(box);else{seen=true;run()}})();
</script>'''
