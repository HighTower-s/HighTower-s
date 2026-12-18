import os
import json
import urllib.request
from datetime import datetime

USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER", "HighTower-s")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_PATH = "dist/space-shooter.svg"

# สีพื้นหลังและสีอุกกาบาตตามระดับ Contribution (ธีมอวกาศ + GitHub Dark)
BG_COLOR = "#0d1117"
GRID_EMPTY = "#161b22"
METEOR_COLORS = {
    1: "#0e4429",
    2: "#006d32",
    3: "#26a641",
    4: "#39d353",
}

def fetch_contributions(username, token):
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            weeks {
              contributionDays {
                contributionCount
                contributionLevel
                date
              }
            }
          }
        }
      }
    }
    """
    level_map = {
        "NONE": 0,
        "FIRST_QUARTILE": 1,
        "SECOND_QUARTILE": 2,
        "THIRD_QUARTILE": 3,
        "FOURTH_QUARTILE": 4,
    }
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8"),
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "space-shooter-generator",
        },
    )
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    grid = []
    for w in weeks:
        col = []
        for d in w["contributionDays"]:
            lvl = level_map.get(d["contributionLevel"], 0)
            col.append(lvl)
        grid.append(col)
    return grid

def build_svg(grid):
    cell = 12
    gap = 3
    step = cell + gap
    cols = len(grid)
    rows = 7
    pad_x = 24
    pad_top = 24
    pad_bottom = 52

    width = pad_x * 2 + cols * step
    height = pad_top + rows * step + pad_bottom
    ship_y = height - 26

    # รวบรวมเป้าหมาย (อุกกาบาต) เรียงตามคอลัมน์จากล่างขึ้นบน
    targets = []
    for c in range(cols):
        for r in range(rows - 1, -1, -1):
            if r < len(grid[c]) and grid[c][r] > 0:
                targets.append((c, r, grid[c][r]))

    if not targets:
        targets = [(cols // 2, 3, 2)]

    # เวลาแอนิเมชันรวม (แต่ละเป้าหมายใช้เวลา ~0.22 วินาที)
    shot_dur = 0.22
    total_dur = max(6.0, round(len(targets) * shot_dur + 1.5, 2))

    # ดาวพื้นหลังแบบ Pixel
    stars = []
    for i in range(45):
        sx = (i * 97 + 13) % width
        sy = (i * 53 + 7) % height
        ss = 2 if i % 5 == 0 else 1
        op = "0.6" if i % 3 == 0 else "0.25"
        stars.append(f'<rect x="{sx}" y="{sy}" width="{ss}" height="{ss}" fill="#ffffff" opacity="{op}"/>')

    # วาดตารางช่องว่าง + อุกกาบาต + แอนิเมชันหายเมื่อโดนยิง
    cells_svg = []
    target_idx_map = {(c, r): idx for idx, (c, r, _) in enumerate(targets)}

    for c in range(cols):
        for r in range(rows):
            x = pad_x + c * step
            y = pad_top + r * step
            lvl = grid[c][r] if r < len(grid[c]) else 0

            # ช่องพื้นหลัง
            cells_svg.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{GRID_EMPTY}" opacity="0.65"/>')

            if lvl > 0:
                color = METEOR_COLORS[lvl]
                idx = target_idx_map[(c, r)]
                hit_t = round((idx * shot_dur + 0.14) / total_dur, 4)
                hit_end = round(min(0.99, hit_t + 0.005), 4)
                reset_t = round(min(0.995, (total_dur - 0.6) / total_dur), 4)

                # วาดอุกกาบาต Pixel Art (สี่เหลี่ยมตัดมุม)
                meteor_id = f"m-{c}-{r}"
                cells_svg.append(f'''
                <g id="{meteor_id}">
                  <rect x="{x+2}" y="{y}" width="{cell-4}" height="{cell}" fill="{color}"/>
                  <rect x="{x}" y="{y+2}" width="{cell}" height="{cell-4}" fill="{color}"/>
                  <rect x="{x+2}" y="{y+2}" width="3" height="3" fill="#ffffff" opacity="0.25"/>
                  <animate attributeName="opacity"
                    values="1;1;0;0;1"
                    keyTimes="0;{hit_t};{hit_end};{reset_t};1"
                    dur="{total_dur}s"
                    repeatCount="indefinite"/>
                </g>''')

                # เอฟเฟกต์ระเบิด Pixel (4 จุดกระจายออกตอนโดนยิง)
                exp_end = round(min(0.99, hit_t + 0.025), 4)
                cx, cy = x + cell // 2, y + cell // 2
                cells_svg.append(f'''
                <g opacity="0">
                  <rect x="{cx-5}" y="{cy-5}" width="3" height="3" fill="#ffbe0b"/>
                  <rect x="{cx+2}" y="{cy-5}" width="3" height="3" fill="#fb5607"/>
                  <rect x="{cx-5}" y="{cy+2}" width="3" height="3" fill="#fb5607"/>
                  <rect x="{cx+2}" y="{cy+2}" width="3" height="3" fill="#ffbe0b"/>
                  <animate attributeName="opacity"
                    values="0;0;1;0;0"
                    keyTimes="0;{hit_t};{hit_end};{exp_end};1"
                    dur="{total_dur}s"
                    repeatCount="indefinite"/>
                </g>''')

    # แอนิเมชันการขยับของยานอวกาศ + เส้นเลเซอร์
    ship_x_vals = []
    ship_kt = []
    lasers_svg = []

    for idx, (c, r, _) in enumerate(targets):
        tx = pad_x + c * step + cell // 2
        ty = pad_top + r * step + cell // 2
        t_start = round((idx * shot_dur) / total_dur, 4)
        t_fire = round((idx * shot_dur + 0.08) / total_dur, 4)
        t_hit = round((idx * shot_dur + 0.14) / total_dur, 4)
        t_end = round(min(0.99, (idx * shot_dur + 0.18) / total_dur), 4)

        ship_x_vals.extend([str(tx), str(tx)])
        ship_kt.extend([str(t_start), str(t_end)])

        # ลำแสงเลเซอร์พุ่งจากยานไปยังอุกกาบาต
        lasers_svg.append(f'''
        <rect x="{tx-1}" y="{ty}" width="2" height="{ship_y - ty}" fill="#58a6ff" opacity="0">
          <animate attributeName="opacity"
            values="0;0;1;1;0;0"
            keyTimes="0;{t_fire};{round(min(0.99, t_fire+0.002),4)};{t_hit};{t_end};1"
            dur="{total_dur}s"
            repeatCount="indefinite"/>
        </rect>''')

    # ปิดท้าย keyTimes ที่ 1
    first_x = ship_x_vals[0]
    ship_x_vals = [first_x] + ship_x_vals + [first_x]
    ship_kt = ["0"] + ship_kt + ["1"]

    # วาดยานอวกาศ Pixel Art (Centered ที่ x=0, y=0)
    ship_svg = f'''
    <g transform="translate({first_x}, {ship_y})">
      <animateTransform attributeName="transform" type="translate"
        values="{";".join(f"{x},{ship_y}" for x in ship_x_vals)}"
        keyTimes="{";".join(ship_kt)}"
        dur="{total_dur}s"
        repeatCount="indefinite"/>
      <!-- ลำตัวยาน -->
      <rect x="-2" y="-12" width="4" height="4" fill="#e6edf3"/>
      <rect x="-4" y="-8" width="8" height="4" fill="#e6edf3"/>
      <rect x="-6" y="-4" width="12" height="6" fill="#58a6ff"/>
      <rect x="-10" y="0" width="4" height="4" fill="#58a6ff"/>
      <rect x="6" y="0" width="4" height="4" fill="#58a6ff"/>
      <rect x="-2" y="-4" width="4" height="4" fill="#0d1117"/>
      <!-- ไอพ่น -->
      <rect x="-4" y="4" width="2" height="4" fill="#ffbe0b"/>
      <rect x="2" y="4" width="2" height="4" fill="#ffbe0b"/>
      <rect x="-2" y="4" width="4" height="6" fill="#fb5607"/>
    </g>'''

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">
  <rect width="{width}" height="{height}" rx="8" fill="{BG_COLOR}"/>
  {"".join(stars)}
  {"".join(cells_svg)}
  {"".join(lasers_svg)}
  {ship_svg}
</svg>'''
    return svg

if __name__ == "__main__":
    os.makedirs("dist", exist_ok=True)
    grid = fetch_contributions(USERNAME, TOKEN)
    svg_content = build_svg(grid)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg_content)
    print(f"Generated {OUT_PATH} for {USERNAME}")
