"""
Generates an HTML preview of what your GitHub contribution graph will look like
with the target text rendered in it.

Text is right-aligned: the last column of text lands on the current (rightmost) week.
1 = green (commit), 0 = empty (no commit)
"""

import os
from datetime import date, timedelta

from font import load_config, text_to_columns

# ---------------------------------------------------------------------------
# GitHub graph geometry
# ---------------------------------------------------------------------------

def get_graph_geometry(today: date) -> tuple[date, int]:
    """
    Returns (graph_start_date, total_columns).
    graph_start is the Sunday ~52 weeks ago.
    total_columns includes the current partial week.
    """
    days_since_sunday = (today.weekday() + 1) % 7
    current_week_sunday = today - timedelta(days=days_since_sunday)
    graph_start = current_week_sunday - timedelta(weeks=52)
    total_cols = (current_week_sunday - graph_start).days // 7 + 1
    return graph_start, total_cols

# ---------------------------------------------------------------------------
# Build the active-dates set
# ---------------------------------------------------------------------------

def compute_commit_schedule(text: str, today: date, gap_type: str = "dynamic", gap_width: int = 0, space_width: int = 3, right_margin: int = 0) -> dict[date, int]:
    """
    Returns a dict of date -> commit count for all active cells,
    right-aligned to the last complete week column.
    """
    graph_start, total_cols = get_graph_geometry(today)
    text_cols = text_to_columns(text, gap_type=gap_type, gap_width=gap_width, space_width=space_width)
    n = len(text_cols)
    text_start_col = total_cols - 1 - n - right_margin  # right margin shifts text left

    schedule = {}
    for col_offset, col_data in enumerate(text_cols):
        graph_col = text_start_col + col_offset
        if graph_col < 0:
            continue
        for row, intensity in enumerate(col_data):
            if intensity > 0:
                d = graph_start + timedelta(days=graph_col * 7 + row)
                if d <= today:
                    schedule[d] = intensity
    return schedule

# ---------------------------------------------------------------------------
# HTML renderer
# ---------------------------------------------------------------------------

GITHUB_COLORS = {
    'empty':   '#ebedf0',  # no commits
    'active':  '#39d353',  # normal letter pixel
    'intense': '#216e39',  # high-intensity pixel (e.g. heart)
    'border': '#d0d7de',
    'bg':     '#ffffff',
    'text':   '#24292f',
}

def render_html(text: str, today: date, output_path: str, gap_type: str = "dynamic", gap_width: int = 0, space_width: int = 3, right_margin: int = 0):
    graph_start, total_cols = get_graph_geometry(today)
    schedule = compute_commit_schedule(text, today, gap_type=gap_type, gap_width=gap_width, space_width=space_width, right_margin=right_margin)

    cell_size = 11
    gap = 2
    col_w = cell_size + gap
    row_h = cell_size + gap

    grid_w = total_cols * col_w
    grid_h = 7 * row_h

    # Build SVG cells
    cells = []
    for col in range(total_cols):
        for row in range(7):
            d = graph_start + timedelta(days=col * 7 + row)
            if d > today:
                continue
            intensity = schedule.get(d, 0)
            if intensity >= 10:
                color = GITHUB_COLORS['intense']
            elif intensity > 0:
                color = GITHUB_COLORS['active']
            else:
                color = GITHUB_COLORS['empty']
            x = col * col_w
            y = row * row_h
            cells.append(
                f'<rect x="{x}" y="{y}" width="{cell_size}" height="{cell_size}" '
                f'rx="2" ry="2" fill="{color}">'
                f'<title>{d.isoformat()} {"✓" if intensity > 0 else ""}</title>'
                f'</rect>'
            )

    svg_cells = "\n        ".join(cells)

    # Month labels
    month_labels = []
    seen_months = set()
    for col in range(total_cols):
        d = graph_start + timedelta(days=col * 7)
        if d.month not in seen_months:
            seen_months.add(d.month)
            x = col * col_w
            month_labels.append(
                f'<text x="{x}" y="12" font-size="10" fill="{GITHUB_COLORS["text"]}">'
                f'{d.strftime("%b")}</text>'
            )
    month_svg = "\n        ".join(month_labels)

    # Day labels
    day_labels = []
    for row, label in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        y = 14 + row * row_h + cell_size // 2 + 3
        day_labels.append(
            f'<text x="0" y="{y}" font-size="10" fill="{GITHUB_COLORS["text"]}">{label}</text>'
        )
    day_svg = "\n        ".join(day_labels)

    total_active = len(schedule)
    past_active = len(schedule)  # schedule already filtered to <= today

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Contribution Graph Preview</title>
  <style>
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
      background: #f6f8fa;
      display: flex;
      justify-content: center;
      align-items: center;
      min-height: 100vh;
      margin: 0;
    }}
    .card {{
      background: {GITHUB_COLORS['bg']};
      border: 1px solid {GITHUB_COLORS['border']};
      border-radius: 6px;
      padding: 16px;
      max-width: 900px;
    }}
    h3 {{
      margin: 0 0 12px 0;
      font-size: 14px;
      color: {GITHUB_COLORS['text']};
    }}
    .meta {{
      margin-top: 10px;
      font-size: 12px;
      color: #57606a;
    }}
    .graph-wrap {{
      display: flex;
      gap: 4px;
      align-items: flex-start;
    }}
  </style>
</head>
<body>
  <div class="card">
    <h3>Contribution Graph Preview &mdash; &ldquo;{text}&rdquo;</h3>
    <div class="graph-wrap">
      <!-- Day labels -->
      <svg width="28" height="{grid_h + 14}" style="margin-top:0">
        {day_svg}
      </svg>
      <!-- Main grid -->
      <div>
        <svg width="{grid_w}" height="14">
          {month_svg}
        </svg>
        <svg width="{grid_w}" height="{grid_h}">
          {svg_cells}
        </svg>
      </div>
    </div>
    <div class="meta">
      Rendered on {today.isoformat()} &nbsp;|&nbsp;
      {past_active} commits needed (dates up to today) &nbsp;|&nbsp;
      {total_active} total once fully revealed &nbsp;|&nbsp;
      Text: &ldquo;{text}&rdquo; ({len(text)} chars, {len(text_to_columns(text))} columns)
    </div>
  </div>
</body>
</html>
"""

    with open(output_path, "w") as f:
        f.write(html)
    print(f"Written to {output_path}")
    print(f"Text width: {len(text_to_columns(text))} columns")
    print(f"Graph width: {total_cols} columns")
    print(f"Text start column: {total_cols - len(text_to_columns(text))}")
    print(f"Commits needed so far: {past_active}")
    print(f"Total commits when fully revealed: {total_active}")


if __name__ == "__main__":
    cfg = load_config()
    os.makedirs("outputs", exist_ok=True)
    render_html(
        cfg["target_text"],
        date.today(),
        "outputs/preview.html",
        gap_type=cfg["gap_type"],
        gap_width=cfg["gap_width"],
        space_width=cfg["space_width"],
        right_margin=cfg["right_margin"],
    )