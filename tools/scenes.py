"""Small pictures for the kinds of projects on Home. Every one has the sun of the logo over a horizon."""
SUN, SEA, DEEP, SKY, SAND, CLAY, RUST = '#e8c46e', '#2a6478', '#205161', '#cfe0e6', '#f0dcae', '#c65a33', '#a84a28'


def _scene(sky, sun, body):
    return f'<svg viewBox="0 0 320 190" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><rect width="320" height="190" fill="{sky}"/><circle cx="{sun[0]}" cy="{sun[1]}" r="{sun[2]}" fill="{SUN}"/>{body}</svg>'


def _pylon(x, y, s):
    return f'<g transform="translate({x} {y}) scale({s})" fill="none" stroke="{DEEP}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"><path d="M-22 110-7 0H7L22 110M-7 0 0-14 7 0M-34 18H34M-28 42H28M-10 18 13 42M10 18-13 42M-13 42 17 76M13 42-17 76M-17 76 22 110M17 76-22 110"/></g>'


_cables = lambda x: ''.join(f'<path d="M{x} 52 {x + k} 122"/>' for k in (-78, -58, -38, -18, 18, 38, 58))
_windows = ''.join(f'<rect x="{x}" y="{y}" width="13" height="13" rx="2" fill="{SUN if (x + y) % 3 else SKY}"/>' for x in (98, 122, 185, 209) for y in (88, 112, 136))

SCENES = {
    'Mining': _scene(SKY, (246, 56, 28), f'<path d="M0 92 52 62 96 84 150 40 214 92 262 74 320 100V190H0Z" fill="#8fb4c0"/><path d="M0 104H320V190H0Z" fill="{SAND}"/><path d="M34 104H286L264 126H56Z" fill="{CLAY}"/><path d="M62 126H258L236 148H84Z" fill="{RUST}"/><path d="M92 148H228L206 170H114Z" fill="#7d3520"/>'
                      f'<g transform="translate(10 56)"><path d="M118 86H164L156 104H124Z" fill="{SUN}" stroke="{DEEP}" stroke-width="3" stroke-linejoin="round"/><path d="M166 82H184V104H160Z" fill="{SKY}"/><circle cx="130" cy="106" r="8" fill="{DEEP}"/><circle cx="172" cy="106" r="8" fill="{DEEP}"/></g>'),
    'Energy': _scene(SAND, (92, 92, 42), f'<path d="M0 142Q90 112 180 138T320 126V190H0Z" fill="{SEA}"/><g fill="none" stroke="{DEEP}" stroke-width="2"><path d="M0 40Q20 58 46 56Q120 92 196 48M0 52Q30 84 66 56M80 56Q150 100 216 48M264 48Q300 70 320 58M244 48Q290 84 320 72"/></g>' + _pylon(63, 44, .85) + _pylon(230, 30, 1.05)),
    'Transport': _scene(SKY, (160, 118, 48), f'<path d="M0 126H320V190H0Z" fill="{SEA}"/><g stroke="{DEEP}" stroke-width="2" fill="none">{_cables(88)}{_cables(232)}</g><path d="M0 118H320V127H0Z" fill="{DEEP}"/><path d="M84 40H92V150H84ZM228 40H236V150H228Z" fill="{DEEP}"/>'
                         f'<path d="M116 156H212L200 174H128Z" fill="{RUST}"/><path d="M134 142H150V156H134ZM152 142H168V156H152Z" fill="{SUN}"/><path d="M170 142H186V156H170ZM143 132H159V142H143Z" fill="#fffefb"/><path d="M190 136H202V156H190Z" fill="{SKY}"/>'),
    'Digital': _scene('#b9d3dc', (232, 60, 30), f'<path d="M0 78Q40 68 80 78T160 78T240 78T320 78V190H0Z" fill="{SEA}"/><path d="M0 60H34Q52 84 58 190H0ZM320 66H292Q272 92 266 190H320Z" fill="{SAND}"/><path d="M26 92C70 92 62 152 116 152S172 118 210 146 252 112 296 98" fill="none" stroke="{SUN}" stroke-width="7" stroke-linecap="round"/><circle cx="26" cy="92" r="9" fill="{RUST}" stroke="#fff" stroke-width="3"/><circle cx="296" cy="98" r="9" fill="{RUST}" stroke="#fff" stroke-width="3"/>'),
    'Water': _scene(SKY, (70, 52, 28), f'<path d="M0 96 60 70 110 96 180 58 250 92 320 66V190H0Z" fill="#8fb4c0"/><path d="M0 98H196V190H0Z" fill="{SEA}"/><path d="M0 116Q24 108 48 116T96 116T144 116T196 116M0 138Q24 130 48 138T96 138T144 138T196 138" fill="none" stroke="#6ba6ba" stroke-width="4"/><path d="M188 84H212L244 190H188Z" fill="#f3f4f2"/><path d="M188 84H212L216 97H188Z" fill="{DEEP}"/><path d="M226 150Q262 150 272 190H238Z" fill="#6ba6ba"/><path d="M238 170H320V190H238Z" fill="{SEA}"/>'),
    'Public works': _scene(SAND, (264, 62, 30), f'<path d="M0 158H320V190H0Z" fill="#8fd0ae"/><path d="M84 74H236V160H84Z" fill="#fffefb"/><path d="M136 46H184V160H136Z" fill="{SEA}"/><path d="M154 60H166V72H178V84H166V96H154V84H142V72H154Z" fill="#fff"/><path d="M148 126H172V160H148Z" fill="{DEEP}"/>{_windows}<circle cx="46" cy="132" r="22" fill="#4f9a78"/><path d="M43 140H49V160H43Z" fill="{RUST}"/>'),
}
NAMES = {'Mining': 'Mines', 'Energy': 'Energy', 'Transport': 'Roads, ports and trains', 'Digital': 'Internet and data', 'Water': 'Water', 'Public works': 'Hospitals and public works'}
ONE = {'Mining': 'mine', 'Energy': 'energy project', 'Transport': 'transport project', 'Digital': 'internet project', 'Water': 'water project', 'Public works': 'public work'}
