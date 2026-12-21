"""Build the profile's static toolkit panels from public icon assets."""

from base64 import b64encode
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree


ASSETS = Path(__file__).resolve().parents[1] / 'assets'
SECURITY = (
    ('burpsuite', 'Burp Suite'), ('nmap', 'Nmap'), ('wireshark', 'Wireshark'),
    ('kalilinux', 'Kali Linux'), ('metasploit', 'Metasploit'), ('jwt', 'JWT'),
)
ENGINEERING = (
    'ts,js,py,php,html,css,react,vite,tailwind,bootstrap,materialui,'
    'express,flask,laravel,mongodb,mysql,linux,docker,git,github,gitlab'
)


def fetch_svg(url):
    request = Request(url, headers={'User-Agent': 'jowilb-profile-toolkit'})
    with urlopen(request, timeout=30) as response:
        data = response.read()
    root = ElementTree.fromstring(data)
    if root.tag != '{http://www.w3.org/2000/svg}svg':
        raise ValueError('Expected a valid SVG icon')
    for node in root.iter():
        if node.tag.endswith(('script', 'foreignObject')):
            raise ValueError('Unexpected active content in SVG icon')
        for key, value in node.attrib.items():
            if key.lower().startswith('on') or (key.endswith('href') and not value.startswith(('#', 'data:'))):
                raise ValueError('Unexpected external content in SVG icon')
    return b64encode(data).decode('ascii')


def panel(title, description, accent, body):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="520" height="305" viewBox="0 0 520 305" role="img" aria-labelledby="title desc">
  <title id="title">{title}</title>
  <desc id="desc">{description}</desc>
  <defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#121c2c"/><stop offset="1" stop-color="#0c1320"/></linearGradient></defs>
  <rect x="1" y="1" width="518" height="303" rx="15" fill="url(#bg)" stroke="#34475e"/>
  <rect x="25" y="25" width="5" height="25" rx="2.5" fill="{accent}"/>
  <g font-family="Arial, Helvetica, sans-serif">
    <text x="42" y="46" font-size="24" font-weight="700" fill="#eef5ff">{title}</text>
    {body}
  </g>
</svg>
'''


def render_security(icons):
    items = [('zap', 'ZAP'), *SECURITY, ('dns', 'DNS filtering')]
    body = ['<text x="25" y="70" font-size="14" fill="#9eb3c9">Security testing, network tooling and protocols</text>']
    for index, (key, label) in enumerate(items):
        row, col = divmod(index, 4)
        x, y = 26 + col * 120, 88 + row * 98
        if key == 'zap':
            body.append(f'<g transform="translate({x + 28} {y})"><rect width="54" height="54" rx="11" fill="#12364b"/><path d="M31 5L12 31H25L21 49L43 21H30Z" fill="#a4f7e7" stroke="#efffff" stroke-width="1.5" stroke-linejoin="round"/></g>')
        elif key == 'dns':
            body.append(f'<g transform="translate({x + 28} {y})"><rect width="54" height="54" rx="11" fill="#12364b"/><g stroke="#a4f7e7" stroke-width="2" fill="none" stroke-linecap="round"><path d="M13 14H41M13 27H41M13 40H41M20 9V45M34 9V45"/><circle cx="20" cy="27" r="6" fill="#12364b"/><path d="M16 27L19 30L24 24"/></g></g>')
        else:
            body.append(f'<image x="{x + 28}" y="{y}" width="54" height="54" xlink:href="data:image/svg+xml;base64,{icons[key]}"/>')
        body.append(f'<text x="{x + 55}" y="{y + 73}" font-size="14" text-anchor="middle" fill="#c4d4e7">{label}</text>')
    return panel('Cybersecurity toolkit', 'Examples: ZAP, Burp Suite, Nmap, Wireshark, Kali Linux, Metasploit, JWT and DNS filtering.', '#71f4d6', '\n    '.join(body))


def render_engineering(grid):
    body = f'''<text x="25" y="70" font-size="14" fill="#9eb3c9">Languages, frameworks, data, systems and tooling</text>
    <image x="25" y="88" width="470" height="190" xlink:href="data:image/svg+xml;base64,{grid}"/>'''
    return panel('Engineering toolkit', 'Selected examples: TypeScript, JavaScript, Python, PHP, HTML, CSS, React, Vite, Tailwind CSS, Bootstrap, Material UI, Express, Flask, Laravel, MongoDB, MySQL, Linux, Docker, Git, GitHub and GitLab.', '#a6b3ff', body)


def main():
    urls = {key: f'https://skills.syvixor.com/api/icons?i={key}&radius=40' for key, _ in SECURITY}
    urls['engineering'] = f'https://skillicons.dev/icons?i={ENGINEERING}&theme=dark&perline=7'
    with ThreadPoolExecutor() as executor:
        icons = dict(zip(urls, executor.map(fetch_svg, urls.values())))
    (ASSETS / 'toolkit-security.svg').write_text(render_security(icons), encoding='utf-8')
    (ASSETS / 'toolkit-engineering.svg').write_text(render_engineering(icons['engineering']), encoding='utf-8')
    print('Rendered both toolkit panels')


if __name__ == '__main__':
    main()
