"""Home's posters: six real projects, each drawn after its own place, with its own colors.

POSTERS: project id -> (shape in the grid, 'low' for words under the drawing, background and color of the words, drawing). The words come from the data.
"""
import math
import mapsvg

COLORS = ['#e2563a', '#f2b632', '#f6efe0', '#2f7fb8', '#d98a2b', '#5fb0c4', '#b8322a']


def _svg(view, body):
    return f'<svg viewBox="{view}" preserveAspectRatio="xMidYMid slice" aria-hidden="true">{body}</svg>'


def _box(x, y, w, h, c, r=0):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{c}"{f" rx={chr(34)}{r}{chr(34)}" if r else ""}/>'


def _crane(x, y, s, c):
    return (f'<g transform="translate({x} {y}) scale({s})" stroke="{c}" fill="none" stroke-linecap="square"><path stroke-width="9" d="M0 0V-150M58 0V-150M-4-118H62M-4-60H62"/><path stroke-width="11" d="M-150-150H104"/>'
            f'<path stroke-width="7" d="M8-150 30-212 52-150"/><path stroke-width="3" d="M30-212-140-154M30-212-70-154M30-212 98-154M0-118 58-60M58-118 0-60M-92-146V-104M-64-146V-104"/><path stroke="none" fill="#f2b632" d="M-102-104H-54V-82H-102Z"/><path stroke="none" fill="{c}" d="M62-172H98V-150H62Z"/></g>')


def _chancay():  # the big port on a desert coast, at sunset
    stack = ''
    for i, high in enumerate((2, 4, 5, 5, 4, 5, 5, 3, 4)):
        stack += ''.join(_box(52 + i * 38, 424 - 20 * (k + 1), 36, 18, COLORS[(i * 3 + k * 5 + i * k) % 7], 1.5) for k in range(high))
    return _svg('0 140 528 416', _box(0, 0, 528, 556, '#f9d3a4') + _box(0, 190, 528, 190, '#f6b27c') + '<circle cx="400" cy="262" r="74" fill="#fff3cf"/>' + _box(0, 300, 528, 90, '#f0935f')
                + '<path d="M0 306 70 262 150 300 236 246 330 312 410 284 528 330V400H0Z" fill="#c4703f"/><path d="M0 342 110 306 220 346 340 322 528 356V400H0Z" fill="#9b4f33"/>' + _box(0, 372, 528, 184, '#17495e')
                + _crane(196, 388, 1.02, '#1c3f74') + _crane(408, 388, 1.02, '#1c3f74') + _box(150, 384, 378, 12, '#5d3a32')
                + stack + _box(398, 356, 46, 70, '#fffaf0', 3) + ''.join(_box(405 + k * 12, 366, 7, 7, '#17495e') for k in range(3)) + _box(408, 338, 14, 20, '#e2563a')
                + '<path d="M22 424H470L446 484H58Z" fill="#8f2a22"/><path d="M22 424H470L464 438H30Z" fill="#c43d2d"/>'
                + '<g fill="none" stroke="#3d7d92" stroke-width="5" stroke-linecap="round"><path d="M14 502H128M168 502H300M352 502H500M60 524H210M262 524H416M8 545H96M150 545H330M390 545H520"/></g>')


def _gordie():  # two towers shaped like an upside-down Y, one on each bank, at dusk
    x1, x2, top, deck = 152, 376, 22, 142
    cables = ''.join(f'<path d="M{x} {top + 6 + k * 3.4:.1f} {x + d * (16 + k * 13.6):.1f} {deck}"/>' for x in (x1, x2) for d in (1, -1) for k in range(8))
    tower = lambda x: f'<path d="M{x} {top}V{top + 62}L{x - 15} 176M{x} {top + 62}L{x + 15} 176"/>'
    city = lambda x, hs: ''.join(_box(x + i * 15, 164 - h, 13, h + 12, '#33265c') + ''.join(_box(x + i * 15 + 4, 164 - h + 6 + j * 11, 4, 5, '#ffcf6b') for j in range(h // 13)) for i, h in enumerate(hs))
    return _svg('0 10 528 186', _box(0, 0, 528, 270, '#5a4596') + _box(0, 62, 528, 110, '#9a5a9c') + _box(0, 110, 528, 70, '#e07f86') + '<circle cx="264" cy="164" r="40" fill="#ffcf6b"/>' + city(0, (30, 52, 40, 70, 34, 24)) + city(440, (22, 34, 26, 46, 30, 20))
                + _box(0, 172, 528, 98, '#251c4a') + f'<path d="M0 142Q264 126 528 142" fill="none" stroke="#fff3df" stroke-width="7"/><g stroke="#fff3df" stroke-width="1.6">{cables}</g><g fill="none" stroke="#fff3df" stroke-width="9" stroke-linejoin="round">{tower(x1)}{tower(x2)}</g>'
                + '<g stroke="#ffcf6b" stroke-width="3" stroke-linecap="round"><path d="M236 182H292M246 191H282M255 200H273"/></g>')


def _santos():  # the harbor cut open: ships above, cars below
    car = lambda x, c: f'<path d="M{x} 236V227H{x + 6}L{x + 10} 220H{x + 24}L{x + 29} 227H{x + 34}V236Z" fill="{c}"/><circle cx="{x + 8}" cy="237" r="4" fill="#111"/><circle cx="{x + 26}" cy="237" r="4" fill="#111"/><path d="M{x + 34} 229 {x + 54} 224V238Z" fill="#ffe9a8" opacity=".7"/>'
    return _svg('0 84 256 176', _box(0, 0, 256, 270, '#ffe08a') + _box(0, 132, 256, 60, '#0fa3a3') + '<path d="M58 118H190L180 142H70Z" fill="#e2563a"/>' + ''.join(_box(76 + i * 21, 104, 19, 13, COLORS[(i * 3 + 3) % 7]) for i in range(4)) + _box(164, 92, 16, 26, '#fffaf0')
                + '<path d="M0 144Q16 138 32 144T64 144T96 144T128 144T160 144T192 144T224 144T256 144" fill="none" stroke="#8fe0d8" stroke-width="4"/><path d="M0 188Q60 180 128 187T256 184V270H0Z" fill="#c9773a"/>'
                + _box(0, 204, 256, 44, '#3b2a3f') + _box(0, 200, 256, 6, '#f6efe0') + _box(0, 244, 256, 6, '#f6efe0') + ''.join(_box(12 + i * 34, 210, 16, 3, '#ffe08a') for i in range(8)) + car(24, '#2f7fb8') + car(112, '#f6efe0') + car(188, '#e2563a'))


def _thacker():  # pale clay under the pink ranges of northern Nevada
    bush = ''.join(f'<path d="M{x} {y}q-7-12 0-12q2-7 8-3q9-3 8 5q6 4 0 10Z" fill="#6f8f8a"/>' for x, y in ((12, 176), (222, 182), (30, 250), (204, 254), (236, 232)))
    return _svg('0 92 256 166', _box(0, 0, 256, 270, '#fbd0c4') + '<path d="M0 142 34 112 62 134 104 100 142 138 184 108 256 146V180H0Z" fill="#c77f9e"/><path d="M0 156 60 138 130 158 200 140 256 158V180H0Z" fill="#8f5480"/>' + _box(0, 164, 256, 106, '#e3a94f')
                + '<path d="M36 182H220L204 202H54Z" fill="#fff3dc"/><path d="M54 202H204L188 222H72Z" fill="#efd6b0"/><path d="M72 222H188L172 244H90Z" fill="#d6b185"/>'
                + '<path d="M106 218H146L139 234H112Z" fill="#e2563a"/><path d="M148 214H163V234H143Z" fill="#7a2a1e"/><circle cx="117" cy="237" r="7" fill="#33202b"/><circle cx="153" cy="237" r="7" fill="#33202b"/>' + bush)


def _humboldt(chile):  # the real Pacific; the cable goes from Chile by French Polynesia to Sydney (its record), drawn as a simple line
    route = [chile, (-17.6, -149.5), (-33.9, 151.2)]
    lon0, lat0 = math.radians(-148), math.radians(-24)

    def put(lat, lon):
        l, p = math.radians(lon) - lon0, math.radians(lat)
        c = 1 + math.sin(lat0) * math.sin(p) + math.cos(lat0) * math.cos(p) * math.cos(l)
        k = math.sqrt(2 / max(.05, c))
        return round(264 + 163 * k * math.cos(p) * math.sin(l), 1), round(116 - 163 * k * (math.cos(lat0) * math.sin(p) - math.sin(lat0) * math.cos(p) * math.cos(l)), 1), c > .3
    d = ''
    for num, rings in mapsvg._load(world=True).items():
        for r in rings if num != '010' else []:
            q = [put(b, a) for a, b in r]
            if all(n for _, _, n in q):
                d += 'M' + ' '.join(f'{x:g} {y:g}' for x, y, _ in q) + 'Z'
    pts = []
    for (a, b), (c, e) in zip(route, route[1:]):
        e += 360 if e - b < -180 else -360 if e - b > 180 else 0
        pts += [put(a + (c - a) * t / 24, b + (e - b) * t / 24)[:2] for t in range(25)]
    line = ' '.join(f'{x:g},{y:g}' for x, y in pts)
    ends = ''.join(f'<circle cx="{x:g}" cy="{y:g}" r="8" fill="#fff" stroke="#ff7a59" stroke-width="5"/>' for x, y in (pts[0], put(*route[1])[:2], pts[-1]))
    return _svg('0 46 528 186', _box(0, 0, 528, 270, '#101f4d') + f'<path d="{d}" fill="#3f5fc4"/><polyline points="{line}" fill="none" stroke="#ff7a59" stroke-width="12" opacity=".25" stroke-linejoin="round"/><polyline points="{line}" fill="none" stroke="#ff7a59" stroke-width="4" stroke-linejoin="round"/>{ends}')


def _granmorgu():  # a production ship far out at sea, under a red sky
    return _svg('0 24 528 212', _box(0, 0, 528, 270, '#c8372d') + '<circle cx="372" cy="186" r="92" fill="#f2b632"/><circle cx="372" cy="186" r="62" fill="#ffd96b"/>' + _box(0, 190, 528, 80, '#4a1230')
                + '<path d="M232 168H500L482 206H258Z" fill="#220a1c"/><path d="M462 138H490V168H462Z" fill="#220a1c"/><g fill="none" stroke="#220a1c" stroke-width="5"><path d="M268 168V132H330V168M268 150H330M344 168V120H392V168M344 144H392M404 168V136H450V168"/><path d="M284 132 294 62 304 132M287 112 301 98M301 112 287 98M290 86 298 76"/></g>'
                + '<path d="M294 62Q280 46 296 28Q310 44 303 62Z" fill="#ffd96b"/>' + _box(350, 104, 12, 18, '#220a1c') + _box(372, 98, 12, 24, '#220a1c')
                + '<g stroke="#f2b632" stroke-width="4" stroke-linecap="round"><path d="M300 220H444M328 233H416M350 246H396"/></g><g stroke="#7d2348" stroke-width="4" stroke-linecap="round"><path d="M20 214H150M60 236H220M12 254H110M470 230H520"/></g>')


POSTERS = {
    'chancay-port': ('big', '', '#f9d3a4', '#2b1420', _chancay),
    'gordie-howe-bridge': ('wide', 'low', '#251c4a', '#fff', _gordie),
    'santos-guaruja-tunnel': ('', '', '#ffe08a', '#2b1420', _santos),
    'thacker-pass': ('', '', '#fbd0c4', '#2b1420', _thacker),
    'humboldt-cable': ('wide', 'low', '#101f4d', '#fff', _humboldt),
    'granmorgu-oil': ('wide', '', '#c8372d', '#fff', _granmorgu),
}
KINDS = {'Mining': 'Mines', 'Energy': 'Energy', 'Transport': 'Roads, ports and trains', 'Digital': 'Internet and data', 'Water': 'Water', 'Public works': 'Hospitals and public works'}
ONE = {'Mining': 'mine', 'Energy': 'energy project', 'Transport': 'transport project', 'Digital': 'internet project', 'Water': 'water project', 'Public works': 'public work'}
