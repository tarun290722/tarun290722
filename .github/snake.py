"""Render a GitHub contributionCalendar JSON object from stdin as an animated SVG."""
import json
import sys

LEVELS = ("NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE")
STEP = 18


def route(food, width):
    # Alternate down and up. Leave each active week on a row that also
    # allows a complete sweep of the next week, without retracing a step.
    columns = sorted({x for x, _ in food})
    spans = []
    for x in columns:
        rows = [y for col, y in food if col == x]
        spans.append((min(rows), max(rows)))
    y = spans[0][0] if spans else 3
    path = [(-2, y)]
    for i, x in enumerate(columns):
        low, high = spans[i]
        next_low, next_high = spans[i + 1] if i + 1 < len(spans) else spans[i]
        path.append((x, y))
        y = min(low, next_low) if i % 2 else max(high, next_high)
        path.append((x, y))
    path.append((width + 10, y))
    return path


def render(calendar):
    width = len(calendar["weeks"])
    cells = {(x, day["weekday"]): LEVELS.index(day["contributionLevel"])
             for x, week in enumerate(calendar["weeks"]) for day in week["contributionDays"]}
    if not cells:
        raise ValueError("Missing calendar data")
    food = {point for point, level in cells.items() if level}
    path = route(food, width)
    distance = 0
    eaten = {}
    for (x, y), (nx, ny) in zip(path, path[1:]):
        if x == nx:
            for row in range(min(y, ny), max(y, ny) + 1):
                if (x, row) in food:
                    eaten[x, row] = distance + abs(row - y)
        distance += abs(nx - x) + abs(ny - y)
    assert eaten.keys() == food
    track = "M" + " ".join(f"{x*STEP+18:g},{y*STEP+18}" for x, y in path)
    duration = distance * .09
    # Start with the head just inside the frame, including on static previews.
    offset = .18
    print(f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width*STEP+18} 144">
<title>GitHub contribution snake</title>
<style>
.bg {{ fill:#101525 }}
.cell {{ fill:#262e46 }}
.l1 {{ fill:#45769a }} .l2 {{ fill:#47b7b4 }} .l3 {{ fill:#67eaca }} .l4 {{ fill:#c5ffe5 }}
@media (prefers-reduced-motion: reduce) {{
  .snake {{ display:none }}
  .meal {{ animation:none !important }}
}}
</style>
<rect class="bg" width="100%" height="100%" rx="14"/>''')
    for (x, y), level in cells.items():
        box = f'x="{x*STEP+11}" y="{y*STEP+11}" width="14" height="14" rx="3"'
        print(f'<rect class="cell" {box}/>')
        if level:
            name = f'd{x}_{y}'
            hit = eaten[x, y] * 100 / distance
            print(f'<style>@keyframes {name} {{0%,{hit:.3f}% {{opacity:1}} '
                  f'{hit+.05:.3f}%,96% {{opacity:0}} 100% {{opacity:1}}}}</style>')
            print(f'<rect class="meal l{level}" {box} style="animation:{name} {duration:.3f}s linear -{offset}s infinite"/>')
    print('<g class="snake">')
    for i in reversed(range(8)):
        size = 8 - i * .5
        color = "#ffbf72" if i == 0 else "#a496ff"
        print(f'<g><animateMotion path="{track}" dur="{duration:.3f}s" begin="{-duration-offset+i*.09:.3f}s" '
              f'rotate="auto" repeatCount="indefinite"/>'
              f'<rect x="{-size}" y="{-size}" width="{2*size}" height="{2*size}" rx="3" fill="{color}"/>')
        if i == 0:
            print('<path fill="#101525" d="M2 -5h3v3H2zM2 2h3v3H2z"/>')
        print('</g>')
    print('</g></svg>')


if __name__ == "__main__":
    render(json.load(sys.stdin))
