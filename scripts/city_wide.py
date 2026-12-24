"""Keep the animated city and trim its redundant statistics panel."""
from pathlib import Path
import re
import xml.etree.ElementTree as ET

assets = Path(__file__).resolve().parents[1] / 'assets'
source = (assets / 'contribution-city.svg').read_text(encoding='utf-8')
# Keep the original animation CSS and coordinate system.
scene = source[source.index('<g class="float">'):]
polygons = re.findall(r'points="([^"]+)"', scene)
highest = min(float(pair.split(',')[1]) for polygon in polygons for pair in polygon.split())
top = max(0, int(highest) - 35)
height = 420 - top
header = source[:source.index('<text x="40"')]
header = header.replace('height="420" viewBox="0 0 900 420"', f'height="{height}" viewBox="0 {top} 900 {height}"')
header = header.replace('<clipPath id="frame"><rect width="900" height="420"',
                        f'<clipPath id="frame"><rect y="{top}" width="900" height="{height}"')
result = header + scene
if ET.fromstring(result).get('viewBox') != f'0 {top} 900 {height}':
    raise ValueError('Unexpected city dimensions')
(assets / 'city-wide.svg').write_text(result, encoding='utf-8')
