"""Home's three pictures: ports, energy and mines. Kinds of projects, not real ones.

CARDS: (filter on the Projects page, title, explanation, background and color of the words, drawing).
"""
COLORS = ['#e2563a', '#f2b632', '#f6efe0', '#2f7fb8', '#d98a2b', '#5fb0c4', '#b8322a']


def _svg(view, body):
    return f'<svg viewBox="{view}" preserveAspectRatio="xMidYMid slice" aria-hidden="true">{body}</svg>'


def _box(x, y, w, h, c, r=0):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{c}"{f" rx={chr(34)}{r}{chr(34)}" if r else ""}/>'


def _crane(x, y, s, c):
    return (f'<g transform="translate({x} {y}) scale({s})" stroke="{c}" fill="none" stroke-linecap="square"><path stroke-width="9" d="M0 0V-150M58 0V-150M-4-118H62M-4-60H62"/><path stroke-width="11" d="M-150-150H104"/>'
            f'<path stroke-width="7" d="M8-150 30-212 52-150"/><path stroke-width="3" d="M30-212-140-154M30-212-70-154M30-212 98-154M0-118 58-60M58-118 0-60M-92-146V-104M-64-146V-104"/><path stroke="none" fill="#f2b632" d="M-102-104H-54V-82H-102Z"/><path stroke="none" fill="{c}" d="M62-172H98V-150H62Z"/></g>')


def _port():  # a container port on a desert coast, at sunset
    stack = ''
    for i, high in enumerate((2, 4, 5, 5, 4, 5, 5, 3, 4)):
        stack += ''.join(_box(52 + i * 38, 424 - 20 * (k + 1), 36, 18, COLORS[(i * 3 + k * 5 + i * k) % 7], 1.5) for k in range(high))
    return _svg('0 140 528 416', _box(0, 0, 528, 556, '#f9d3a4') + _box(0, 190, 528, 190, '#f6b27c') + '<circle cx="400" cy="262" r="74" fill="#fff3cf"/>' + _box(0, 300, 528, 90, '#f0935f')
                + '<path d="M0 306 70 262 150 300 236 246 330 312 410 284 528 330V400H0Z" fill="#c4703f"/><path d="M0 342 110 306 220 346 340 322 528 356V400H0Z" fill="#9b4f33"/>' + _box(0, 372, 528, 184, '#17495e')
                + _crane(196, 388, 1.02, '#1c3f74') + _crane(408, 388, 1.02, '#1c3f74') + _box(150, 384, 378, 12, '#5d3a32')
                + stack + _box(398, 356, 46, 70, '#fffaf0', 3) + ''.join(_box(405 + k * 12, 366, 7, 7, '#17495e') for k in range(3)) + _box(408, 338, 14, 20, '#e2563a')
                + '<path d="M22 424H470L446 484H58Z" fill="#8f2a22"/><path d="M22 424H470L464 438H30Z" fill="#c43d2d"/>'
                + '<g fill="none" stroke="#3d7d92" stroke-width="5" stroke-linecap="round"><path d="M14 502H128M168 502H300M352 502H500M60 524H210M262 524H416M8 545H96M150 545H330M390 545H520"/></g>')


def _energy():  # power lines and wind turbines at dusk
    def pylon(x, y, s):
        return (f'<g transform="translate({x} {y}) scale({s})" fill="none" stroke="#fff3df" stroke-width="4.5" stroke-linejoin="round" stroke-linecap="round">'
                '<path d="M-24 150-7 0H7L24 150M-7 0 0-16 7 0M-42 20H42M-34 50H34M-10 20 14 50M10 20-14 50M-14 50 17 90M14 50-17 90M-17 90 21 126M17 90-21 126"/></g>')

    def turbine(x, y, s, turn):
        blades = ''.join(f'<path d="M0 0C6-14 5-46 0-62C-5-46-4-14 0 0Z" transform="rotate({turn + k * 120})"/>' for k in range(3))
        return f'<g transform="translate({x} {y}) scale({s})" fill="#33265c"><path d="M-3 0H3L5 130H-5Z"/>{blades}<circle r="5"/></g>'
    wires = 'M-10 128Q40 158 88 142Q200 190 336 98Q430 150 540 120M-10 150Q46 186 94 163Q206 214 344 128Q440 178 540 146M170 142Q290 176 440 98M160 163Q290 206 432 128'
    return _svg('0 140 528 416', _box(0, 0, 528, 556, '#5a4596') + '<g transform="translate(0 150)">' + _box(0, 78, 528, 90, '#7d4f9c') + _box(0, 150, 528, 90, '#b8659a') + _box(0, 214, 528, 80, '#e88a83')
                + '<circle cx="250" cy="244" r="74" fill="#ffcf6b"/><path d="M0 268 90 236 190 270 300 240 410 268 528 232V420H0Z" fill="#4d3580"/>' + turbine(222, 150, .82, 10) + turbine(296, 178, .6, 50)
                + '<path d="M0 306Q130 262 270 300T528 282V420H0Z" fill="#33265c"/>' + pylon(128, 122, 1.04) + pylon(392, 72, 1.42) + f'<path d="{wires}" fill="none" stroke="#fff3df" stroke-width="2"/>'
                + '<path d="M0 352Q160 312 330 350T528 336V420H0Z" fill="#251c4a"/></g>')


def _mine():  # an open pit in red earth
    bush = ''.join(f'<path d="M{x} {y}q-14-24 0-24q4-14 16-6q18-6 16 10q12 8 0 20Z" fill="#7a5a8c"/>' for x, y in ((14, 330), (470, 338), (30, 500), (440, 520), (492, 468)))
    truck = lambda x, y, s: (f'<g transform="translate({x} {y}) scale({s})"><path d="M-66-60H18L4-20H-52Z" fill="#fff3dc"/><path d="M24-62H52L64-38V-14H12Z" fill="#2f7fb8"/><path d="M34-54H49L58-38H30Z" fill="#cfe9f2"/>'
                             '<path d="M-58-20H16V-10H-58Z" fill="#2f7fb8"/><circle cx="-32" cy="-8" r="15" fill="#3a1a1c"/><circle cx="34" cy="-8" r="15" fill="#3a1a1c"/><circle cx="-32" cy="-8" r="6" fill="#fff3dc"/><circle cx="34" cy="-8" r="6" fill="#fff3dc"/></g>')
    return _svg('0 140 528 416', _box(0, 0, 528, 556, '#ffe08a') + '<circle cx="404" cy="226" r="54" fill="#fff6d6"/><path d="M0 282 76 214 136 262 224 186 306 268 396 214 528 290V340H0Z" fill="#c77f9e"/><path d="M0 306 130 268 270 306 420 270 528 306V360H0Z" fill="#8f5480"/>' + _box(0, 318, 528, 240, '#e39a45')
                + '<path d="M52 344H476L440 392H88Z" fill="#e2683f"/><path d="M88 392H440L404 440H124Z" fill="#c24a2c"/><path d="M124 440H404L366 496H162Z" fill="#93301f"/><path d="M88 392H440M124 440H404" stroke="#ffb47f" stroke-width="4"/>'
                + truck(262, 490, 1.12) + truck(196, 392, .5) + bush)


CARDS = [
    ('transport', 'Ports, roads and railways', 'They carry goods and people from one country to another.', '#f9d3a4', '#2b1420', _port),
    ('energy', 'Energy', 'Oil, gas and electricity. Produced in one country, they can power homes in another.', '#5a4596', '#fff', _energy),
    ('mining', 'Mines', 'The metals inside phones, cars and batteries start here, and travel the world.', '#ffe08a', '#2b1420', _mine),
]
