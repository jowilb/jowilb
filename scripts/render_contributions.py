"""Render the public GitHub contribution calendar as a self-contained SVG."""

from argparse import ArgumentParser
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen


USERNAME = 'jowilb'
OUTPUT = Path(__file__).resolve().parents[1] / 'assets' / 'contribution-map.svg'
COLORS = ('#172c40', '#155e63', '#167d79', '#2dd4bf', '#99f6e4')
WEEKDAYS = ('Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun')


class ContributionParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.days = {}

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag != 'td' or 'ContributionCalendar-day' not in attributes.get('class', '').split():
            return
        day = date.fromisoformat(attributes['data-date'])
        level = int(attributes['data-level'])
        if day in self.days or level not in range(len(COLORS)):
            raise ValueError('Invalid contribution calendar cell')
        self.days[day] = level


def parse_calendar(html):
    parser = ContributionParser()
    parser.feed(html)
    days = sorted(parser.days)
    # GitHub includes the leading days of the first week.
    if not 360 <= len(days) <= 53 * 7 or (days[-1] - days[0]).days != len(days) - 1:
        raise ValueError('Expected a complete rolling-year contribution calendar')
    return parser.days


def render_calendar(calendar):
    days = sorted(calendar)
    first, last = days[0], days[-1]
    sunday = first - timedelta(days=(first.weekday() + 1) % 7)
    active = sum(level > 0 for level in calendar.values())
    grid_x, grid_y, step = 90, 102, 18
    description = f'{active} active days from {first.isoformat()} through {last.isoformat()}. Colors represent the public contribution levels reported by GitHub.'
    elements = [f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 302" width="1120" height="302" role="img" aria-labelledby="title description">
  <title id="title">Contribution map</title>
  <desc id="description">{description}</desc>
  <defs>
    <linearGradient id="background" x1="0" y1="0" x2="1" y2="1">
      <stop stop-color="#0b1829"/><stop offset="1" stop-color="#112c3b"/>
    </linearGradient>
  </defs>
  <style>
    text {{ font-family: Arial, Helvetica, sans-serif; }}
    .lit {{ animation: breathe 8s ease-in-out infinite; animation-delay: var(--delay); }}
    @keyframes breathe {{ 0%, 76%, 100% {{ opacity: 1; }} 85% {{ opacity: .62; }} 92% {{ opacity: 1; }} }}
    @media (prefers-reduced-motion: reduce) {{ .lit {{ animation: none; }} }}
  </style>
  <rect width="1120" height="302" rx="16" fill="url(#background)"/>
  <text x="34" y="42" fill="#f1f5f9" font-size="24" font-weight="700">Contribution map</text>
  <text x="34" y="65" fill="#9db6c6" font-size="13">Public GitHub activity · Rolling year</text>
  <text x="1086" y="43" text-anchor="end" fill="#99f6e4" font-size="24" font-weight="700">{active} active days</text>''']
    for index, label in ((1, 'Mon'), (3, 'Wed'), (5, 'Fri')):
        elements.append(f'  <text x="34" y="{grid_y + index * step + 12}" font-size="12" fill="#9db6c6">{label}</text>')
    for day in days:
        column, row = divmod((day - sunday).days, 7)
        x = grid_x + column * step
        y = grid_y + row * step
        if day.day == 1:
            elements.append(f'  <text x="{x}" y="92" fill="#9db6c6" font-size="12">{day:%b}</text>')
        level = calendar[day]
        motion = f' class="lit" style="--delay:{column * -0.09:.2f}s"' if level else ''
        elements.append(f'  <rect x="{x}" y="{y}" width="14" height="14" rx="3" fill="{COLORS[level]}" data-date="{day}" data-level="{level}"{motion}/>')
    elements.append(f'  <text x="34" y="270" fill="#9db6c6" font-size="13">{first:%b %d, %Y} – {last:%b %d, %Y}</text>')
    elements.append('  <text x="909" y="270" fill="#9db6c6" font-size="12">Less</text>')
    for level, color in enumerate(COLORS):
        elements.append(f'  <rect x="{943 + level * 20}" y="258" width="14" height="14" rx="3" fill="{color}"/>')
    elements.append('  <text x="1086" y="270" fill="#9db6c6" font-size="12" text-anchor="end">More</text>')
    elements.append('</svg>')
    return '\n'.join(elements) + '\n'


def activity_statistics(calendar):
    active_days = 0
    active_weeks = set()
    weekdays = [0] * 7
    streak = longest_streak = 0
    for day, level in sorted(calendar.items()):
        if level > 0:
            active_days += 1
            weekday = day.weekday()
            weekdays[weekday] += 1
            active_weeks.add(day - timedelta(days=weekday))
            streak += 1
            longest_streak = max(longest_streak, streak)
        else:
            streak = 0
    return {
        'active_days': active_days,
        'active_weeks': len(active_weeks),
        'longest_streak': longest_streak,
        'weekdays': weekdays,
    }


def render_summary(calendar):
    stats = activity_statistics(calendar)
    first, last = min(calendar), max(calendar)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="520" height="225" viewBox="0 0 520 225" role="img" aria-labelledby="title desc">
  <title id="title">Contribution overview</title>
  <desc id="desc">{stats['active_days']} active days, {stats['active_weeks']} active weeks and a longest streak of {stats['longest_streak']} days. Public activity from {first} through {last}.</desc>
  <defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#0b1829"/><stop offset="1" stop-color="#123344"/></linearGradient></defs>
  <rect x="1" y="1" width="518" height="223" rx="14" fill="url(#bg)" stroke="#275466"/>
  <g font-family="Arial, Helvetica, sans-serif">
    <text x="26" y="36" font-size="21" font-weight="700" fill="#f1f5f9">Contribution overview</text>
    <text x="26" y="59" font-size="13" fill="#9db6c6">Public activity · Rolling year</text>
    <text x="25" y="146" font-size="70" font-weight="700" fill="#99f6e4">{stats['active_days']}</text>
    <text x="28" y="169" font-size="16" fill="#b5cbd7">Active days</text>
    <path d="M244 79V174" stroke="#36566a"/>
    <text x="268" y="113" font-size="30" fill="#e2e8f0" font-weight="700">{stats['active_weeks']}</text>
    <text x="340" y="111" font-size="15" fill="#b5cbd7">Active weeks</text>
    <text x="268" y="163" font-size="30" fill="#e2e8f0" font-weight="700">{stats['longest_streak']}</text>
    <text x="340" y="161" font-size="15" fill="#b5cbd7">Longest streak (days)</text>
    <text x="26" y="208" font-size="12" fill="#9db6c6">{first:%b %d, %Y} – {last:%b %d, %Y}</text>
  </g>
</svg>
'''


def render_rhythm(calendar):
    weekdays = activity_statistics(calendar)['weekdays']
    peak = max(1, *weekdays)
    first, last = min(calendar), max(calendar)
    description = ', '.join(f'{label}: {count}' for label, count in zip(WEEKDAYS, weekdays))
    elements = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="520" height="225" viewBox="0 0 520 225" role="img" aria-labelledby="title desc">
  <title id="title">Weekly rhythm</title>
  <desc id="desc">Active days by weekday, from {first} through {last}. {description}.</desc>
  <defs>
    <linearGradient id="bg" x2="1" y2="1"><stop stop-color="#0b1829"/><stop offset="1" stop-color="#123344"/></linearGradient>
    <linearGradient id="bar" x2="0" y2="1"><stop stop-color="#99f6e4"/><stop offset="1" stop-color="#167d79"/></linearGradient>
  </defs>
  <style>
    .bar {{ transform-box: fill-box; transform-origin: center bottom; animation: reveal 1.1s cubic-bezier(.2,.8,.2,1) both; animation-delay: var(--delay); }}
    @keyframes reveal {{ from {{ transform: scaleY(.08); opacity: .4; }} to {{ transform: scaleY(1); opacity: 1; }} }}
    @media (prefers-reduced-motion: reduce) {{ .bar {{ animation: none; }} }}
  </style>
  <rect x="1" y="1" width="518" height="223" rx="14" fill="url(#bg)" stroke="#275466"/>
  <g font-family="Arial, Helvetica, sans-serif">
    <text x="26" y="36" font-size="21" font-weight="700" fill="#f1f5f9">Weekly rhythm</text>
    <text x="26" y="59" font-size="13" fill="#9db6c6">Active days by weekday · Rolling year</text>
    <path d="M26 177H494" stroke="#36566a"/>''']
    for index, (label, count) in enumerate(zip(WEEKDAYS, weekdays)):
        x = 39 + index * 67
        height = max(2, round(92 * count / peak))
        y = 177 - height
        elements.extend((
            f'    <rect class="bar" style="--delay:{index * .05:.2f}s" x="{x}" y="{y}" width="40" height="{height}" rx="4" fill="url(#bar)"/>',
            f'    <text x="{x + 20}" y="{y - 7}" text-anchor="middle" font-size="14" fill="#99f6e4">{count}</text>',
            f'    <text x="{x + 20}" y="198" text-anchor="middle" font-size="12" fill="#b5cbd7">{label}</text>',
        ))
    elements.extend(('  </g>', '</svg>'))
    return '\n'.join(elements) + '\n'


def render_profile_calendar(calendar):
    days = sorted(calendar)
    start = days[0] - timedelta(days=(days[0].weekday() + 1) % 7)
    stats = activity_statistics(calendar)
    colors = ('#322426', '#90442d', '#d36136', '#ff9260', '#ffdab6')
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="218" viewBox="0 0 1120 218">',
        f'<title>Public contributions from {days[0]} to {days[-1]}</title>',
        '<rect x="1" y="1" width="1118" height="216" rx="18" fill="#141113" stroke="#49312b"/>',
        '<g font-family="Arial,sans-serif" fill="#fff6f2">',
        f'<text x="30" y="83" font-size="57" font-weight="700">{stats["active_days"]}</text>',
        '<text x="30" y="116" font-size="21">Active days</text>',
        f'<text x="30" y="161" fill="#dcada0" font-size="17">{stats["active_weeks"]} active weeks</text>',
        '<path d="M206 30V188" stroke="#533830"/>',
    ]
    for day in days:
        week, row = divmod((day - start).days, 7)
        x = 244 + week * 16
        if row == 0 and day.day <= 7 and week <= 51:
            parts.append(f'<text x="{x}" y="40" font-size="15" fill="#e6c6b9">{day:%b}</text>')
        parts.append(f'<rect x="{x}" y="{58 + row * 17}" width="13" height="14" rx="3" fill="{colors[calendar[day]]}"/>')
    return ''.join(parts) + '</g></svg>'


def main():
    arguments = ArgumentParser(description=__doc__)
    arguments.add_argument('--html-output', type=Path, help='Save the validated public calendar for other renderers.')
    options = arguments.parse_args()
    url = f'https://github.com/users/{USERNAME}/contributions'
    request = Request(url, headers={'User-Agent': 'jowilb-profile-contribution-map'})
    with urlopen(request, timeout=30) as response:
        html = response.read().decode('utf-8')
    calendar = parse_calendar(html)
    if options.html_output:
        options.html_output.write_text(html, encoding='utf-8')
    OUTPUT.with_name("activity-calendar.svg").write_text(render_profile_calendar(calendar), encoding="utf-8")
    OUTPUT.write_text(render_calendar(calendar), encoding='utf-8')
    OUTPUT.with_name('activity-summary.svg').write_text(render_summary(calendar), encoding='utf-8')
    OUTPUT.with_name('activity-rhythm.svg').write_text(render_rhythm(calendar), encoding='utf-8')
    print(f'Rendered {len(calendar)} days to the contribution map and activity cards')


if __name__ == '__main__':
    main()
