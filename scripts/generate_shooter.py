import os
import json
import urllib.request

USERNAME = os.environ.get("GH_USERNAME", "HighTower-s")
TOKEN = os.environ.get("GITHUB_TOKEN")

COLORS = {
    "NONE": "#161b22",
    "FIRST_QUARTILE": "#0e4429",
    "SECOND_QUARTILE": "#006d32",
    "THIRD_QUARTILE": "#26a641",
    "FOURTH_QUARTILE": "#39d353",
}

def fetch_contributions(username, token):
    query = """
    query($userName:String!) {
      user(login: $userName){
        contributionsCollection {
          contributionCalendar {
            weeks {
              contributionDays {
                contributionCount
                contributionLevel
              }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"userName": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "contribution-shooter-bot",
        },
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]

def generate_svg(weeks):
    cell = 11
    gap = 3
    step = cell + gap
    start_x = 20
    start_y = 18
    num_weeks = len(weeks)
    width = start_x * 2 + num_weeks * step
    height = 240
    ship_y = 200

    # ดึงเฉพาะช่องที่มี commit เพื่อเลือกเป็นเป้าหมายที่ร่วงลงมา
    targets = []
    static_rects = []
    falling_rects = []
    bullets = []

    for w_idx, week in enumerate(weeks):
        for d_idx, day in enumerate(week["contributionDays"]):
            x = start_x + w_idx * step
            y = start_y + d_idx * step
            level = day["contributionLevel"]
            color = COLORS.get(level, "#161b22")
            count = day["contributionCount"]

            # พื้นตารางด้านบน (แสดงช่องว่างไว้เป็นฐาน)
            static_rects.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="#161b22"/>'
            )

            if count > 0:
                targets.append((x, y, color, w_idx, d_idx))

    # กำหนดความเร็วให้ช้าลง (1 รอบ = 28 วินาที และแต่ละช่องทยอยร่วงตามลำดับคอลัมน์)
    total_duration = 28.0
    max_fall = 120

    # สร้าง keyframes แบบ SMIL/CSS สำหรับทุกเป้าหมาย (จำกัดจังหวะให้ไม่รกเกินไป)
    for idx, (x, y, color, w_idx, d_idx) in enumerate(targets):
        # ทยอยร่วงจากซ้ายไปขวาแบบช้าๆ
        delay = round((idx / max(len(targets), 1)) * 22.0, 2)
        dist = ship_y - y - 16

        falling_rects.append(
            f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{color}" '
            f'class="commit-fall" style="--dist:{dist}px; animation-delay:{delay}s;"/>'
        )

        # กระสุนยิงเฉพาะตอนบล็อกเริ่มร่วงลงมาแล้ว
        bullet_x = x + cell // 2 - 1
        bullets.append(
            f'<rect x="{bullet_x}" y="{ship_y - 10}" width="3" height="8" rx="1" fill="#ff7b72" '
            f'class="bullet-shot" style="animation-delay:{delay}s;"/>'
        )

    # สร้างเส้นทางการเลื่อนของยาน (ซ้ายไปขวาแบบช้าๆ)
    start_ship_x = start_x
    end_ship_x = start_x + (num_weeks - 1) * step

    svg = f"""<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg">
  <style>
    .bg {{ fill: #0d1117; }}

    /* Commit อยู่บนตาราง -> ค่อยๆ ไหลลงมา -> โดนยิงหายไป */
    @keyframes fallDown {{
      0%, 10%   {{ transform: translateY(0); opacity: 1; }}
      55%       {{ transform: translateY(calc(var(--dist) * 0.65)); opacity: 1; }}
      60%       {{ transform: translateY(calc(var(--dist) * 0.65)); opacity: 0; }}
      95%, 100% {{ transform: translateY(0); opacity: 1; }}
    }}

    /* กระสุนพุ่งขึ้นไปดักตอนบล็อกร่วงลงมาถึง ~65% */
    @keyframes shootUp {{
      0%, 42%   {{ transform: translateY(0); opacity: 0; }}
      45%       {{ opacity: 1; }}
      59%       {{ transform: translateY(-95px); opacity: 1; }}
      61%, 100% {{ transform: translateY(-95px); opacity: 0; }}
    }}

    /* ยานเลื่อนซ้าย-ขวาช้าๆ สอดคล้องกับรอบ */
    @keyframes patrol {{
      0%   {{ transform: translateX({start_ship_x}px); }}
      80%  {{ transform: translateX({end_ship_x}px); }}
      100% {{ transform: translateX({start_ship_x}px); }}
    }}

    .commit-fall {{
      animation: fallDown {total_duration}s linear infinite;
    }}

    .bullet-shot {{
      animation: shootUp {total_duration}s linear infinite;
      opacity: 0;
    }}

    .ship {{
      animation: patrol {total_duration}s linear infinite;
    }}
  </style>

  <rect width="{width}" height="{height}" rx="8" class="bg"/>

  <!-- ตารางฐาน -->
  <g>
    {"".join(static_rects)}
  </g>

  <!-- กระสุน -->
  <g>
    {"".join(bullets)}
  </g>

  <!-- ช่อง Commit ที่ค่อยๆ ร่วงลงมา -->
  <g>
    {"".join(falling_rects)}
  </g>

  <!-- ยานอวกาศ Pixel Art -->
  <g class="ship">
    <g transform="translate(-5, {ship_y - 6})">
      <rect x="4" y="0" width="3" height="3" fill="#58a6ff"/>
      <rect x="2" y="3" width="7" height="3" fill="#79c0ff"/>
      <rect x="0" y="6" width="11" height="4" fill="#1f6feb"/>
      <rect x="4" y="10" width="3" height="3" fill="#ffa657"/>
    </g>
  </g>
</svg>
"""
    return svg

if __name__ == "__main__":
    if not TOKEN:
        raise ValueError("Missing GITHUB_TOKEN environment variable")
    weeks = fetch_contributions(USERNAME, TOKEN)
    svg_content = generate_svg(weeks)
    os.makedirs("dist", exist_ok=True)
    with open("dist/contribution-shooter.svg", "w", encoding="utf-8") as f:
        f.write(svg_content)
    print("Generated dist/contribution-shooter.svg successfully.")
