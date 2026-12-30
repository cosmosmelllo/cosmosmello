"""The moving map on Home: one project at a time, with a line from each country involved to the place where it is built.

draw(items) -> (svg, order). items: [{'id', 'at': (lat, lon), 'hosts': [codes], 'partners': [codes]}]
Everything is drawn once here; the page's script switches one project on at a time and glides the view (.wm-cam) to it.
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
        lines, seen, n = '', [(x, y)], 0
        for c in it['partners']:
            a, b = place(*CAPITAL[c])
            dx, dy = x - a, y - b
            dist = math.hypot(dx, dy)
            if dist < 8:
                continue
            seen.append((a, b))
            # an uneven curve: it lifts off steeply and lands softly, a little differently for each project
            lift, lean = .20 + .035 * ((i * 5 + n * 3) % 4), .04 * ((i + n) % 3 - 1)
            up, over = max(b + dy * .18 - dist * lift * 1.25, min(b, y) - 95), max(b + dy * .66 - dist * lift, min(b, y) - 75)
            bow = dist * .2 * max(0, 1 - abs(dx) / (dist * .6))  # north to south lines bend toward the ocean
            curve = f'M{a:g} {b:g}C{a + dx * .18 - dy * lean + bow:.1f} {up:.1f} {a + dx * .66 + dy * lean + bow:.1f} {over:.1f} {x:g} {y:g}'
            seen.append((a + dx * .4, .43 * up + .29 * over + .28 * min(b, y)))  # about the top of the curve
            wait = f' style="--d:{n * .7:g}s"'
            lines += f'<g{wait}><path class="way" pathLength="1" d="{curve}"/><path class="light" pathLength="1" d="{curve}"/><circle class="from" cx="{a:g}" cy="{b:g}" r="4"/></g>'
            n += 1
        # where the view goes: the site and the countries involved, never closer than makes sense
        x0, x1, y0, y1 = min(p[0] for p in seen), max(p[0] for p in seen), min(p[1] for p in seen), max(p[1] for p in seen)
        k = max(1.08, min(1.85, W * .66 / max(x1 - x0, 1), H * .5 / max(y1 - y0, 1)))
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        tx, ty = min(110, max(W - W * k - 60, W / 2 - cx * k)), min(90, max(H - H * k - 60, H / 2 - cy * k))  # it may slide past its edges, which fade out
        groups += f'<g class="wm-one" data-i="{i}" data-view="translate({tx:.0f}px,{ty:.0f}px) scale({k:.3f})" data-host="{" ".join(it["hosts"])}" data-from="{" ".join(it["partners"])}">{lines}<circle class="ring" cx="{x:g}" cy="{y:g}" r="8"/><circle class="at" cx="{x:g}" cy="{y:g}" r="7"/></g>'
        dots += f'<circle data-i="{i}" cx="{x:g}" cy="{y:g}" r="4.5" style="--d:-{i * 1.7 % 9:.1f}s"/>'
    return f'''<svg class="wm" viewBox="0 0 {W} {H}" role="img" aria-label="World map with {len(items)} projects and lines from the countries involved in each one"><g class="wm-cam"><path class="wm-land" d="{land}"/><g class="wm-own">{own}</g><g class="wm-dots">{dots}</g>{groups}</g></svg>'''


SCRIPT = '''<script>
(function(){var box=document.querySelector('.world'),svg=box.querySelector('svg'),caps=[].slice.call(box.querySelectorAll('.wm-cap li')),ones=[].slice.call(svg.querySelectorAll('.wm-one')),
own=[].slice.call(svg.querySelectorAll('.wm-own path')),cam=svg.querySelector('.wm-cam'),play=box.querySelector('[data-play]'),still=matchMedia('(prefers-reduced-motion:reduce)').matches,on=!still,seen=false,now=-1,timer;
function show(i){now=(i+ones.length)%ones.length;ones.forEach(function(g,k){g.classList.toggle('on',k===now)});caps.forEach(function(c,k){c.classList.toggle('on',k===now)});
cam.style.transform=ones[now].dataset.view;
var h=ones[now].dataset.host.split(' '),f=ones[now].dataset.from.split(' ');own.forEach(function(p){var c=p.dataset.c;p.setAttribute('class',h.indexOf(c)>-1?'host':f.indexOf(c)>-1?'from':'')});}
function next(){var i=now;do{i=(i+1)%ones.length}while(!ones[i].dataset.from&&i!==now);show(i)}  // projects with no other country are shown only when clicked
function run(){clearInterval(timer);if(on&&seen)timer=setInterval(function(){if(!document.hidden)next()},9500);box.classList.toggle('run',on&&seen);play.textContent=on?'Pause':'Play';}
box.classList.add('live');box.querySelector('.wm-buttons').hidden=false;show(0);
play.addEventListener('click',function(){on=!on;if(on)next();run()});
box.querySelector('[data-next]').addEventListener('click',function(){next();run()});
svg.querySelector('.wm-dots').addEventListener('click',function(e){if(e.target.dataset.i){on=false;show(+e.target.dataset.i);run()}});
if('IntersectionObserver' in window)new IntersectionObserver(function(x){seen=x[0].isIntersecting;run()},{threshold:.2}).observe(box);else{seen=true;run()}})();
</script>'''
