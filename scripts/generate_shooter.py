import os
import json
import urllib.request

USERNAME = os.environ.get("GH_USERNAME", "HighTower-s")
TOKEN = os.environ.get("GITHUB_TOKEN")

COLORS = {
    "NONE": "#11151c",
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
            "User-Agent": "lighthouse-contrib-bot",
        },
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]

def generate_lighthouse_svg(weeks):
    cell = 10
    gap = 3
    step = cell + gap
    start_x = 100  # เผื่อพื้นที่ด้านซ้ายให้ประภาคาร
    start_y = 20
    num_weeks = len(weeks)
    width = start_x + num_weeks * step + 20
    height = 190

    # ประภาคารตั้งอยู่ที่พิกัด (40, 150)
    lh_x, lh_y = 42, 135

    static_rects = []
    glow_rects = []

    for w_idx, week in enumerate(weeks):
        for d_idx, day in enumerate(week["contributionDays"]):
            x = start_x + w_idx * step
            y = start_y + d_idx * step
            level = day["contributionLevel"]
            color = COLORS.get(level, "#11151c")
            count = day["contributionCount"]

            # กล่อง commit ปกติ
            static_rects.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="1.5" fill="{color}" opacity="0.4"/>'
            )
            # กล่องที่จะสว่างวาบเมื่อแสงส่องผ่าน (หน่วงเวลาตามตำแหน่ง X)
            if count > 0:
                delay = round((x - start_x) / (width - start_x) * 4.5, 2)
                glow_rects.append(
                    f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="1.5" fill="{color}" '
                    f'class="lit-commit" style="animation-delay: {delay}s;"/>'
                )

    svg = f"""<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="beamGrad" x1="0%" y1="50%" x2="100%" y2="50%">
      <stop offset="0%" stop-color="#fff6cc" stop-opacity="0.9"/>
      <stop offset="25%" stop-color="#ffea88" stop-opacity="0.6"/>
      <stop offset="60%" stop-color="#ffea88" stop-opacity="0.2"/>
      <stop offset="100%" stop-color="#ffea88" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="seaGlow" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#0d1117" stop-opacity="1"/>
      <stop offset="100%" stop-color="#090d16" stop-opacity="1"/>
    </linearGradient>
  </defs>

  <style>
    .bg {{ fill: #070913; }}
    
    /* ลำแสงส่ายซ้าย-ขวาอย่างนุ่มนวล (6 วินาทีต่อรอบ) */
    @keyframes sweep {{
      0%, 100% {{ transform: rotate(-35deg); }}
      50%      {{ transform: rotate(15deg); }}
    }}
    
    /* กล่อง Commit สว่างขึ้นตอนแสงกวาดผ่าน */
    @keyframes glowUp {{
      0%, 100% {{ opacity: 0.2; filter: brightness(0.6); }}
      40%, 60% {{ opacity: 1.0; filter: brightness(1.4); }}
    }}

    /* แสงไฟกระพริบที่ยอดประภาคาร */
    @keyframes beaconFlash {{
      0%, 100% {{ opacity: 0.8; }}
      50%      {{ opacity: 1; }}
    }}

    .beam-rotate {{
      transform-origin: {lh_x}px {lh_y}px;
      animation: sweep 9s ease-in-out infinite;
    }}

    .lit-commit {{
      animation: glowUp 9s ease-in-out infinite;
    }}

    .beacon {{
      animation: beaconFlash 1.5s infinite alternate;
    }}
  </style>

  <rect width="{width}" height="{height}" rx="8" class="bg"/>

  <!-- ดาวบนท้องฟ้า -->
  <g fill="#ffffff" opacity="0.7">
    <rect x="30" y="15" width="2" height="2"/>
    <rect x="80" y="45" width="1" height="1"/>
    <rect x="150" y="12" width="2" height="2"/>
    <rect x="230" y="55" width="1" height="1"/>
    <rect x="340" y="18" width="2" height="2"/>
    <rect x="420" y="40" width="1" height="1"/>
    <rect x="530" y="14" width="2" height="2"/>
    <rect x="610" y="35" width="1" height="1"/>
    <rect x="720" y="50" width="2" height="2"/>
  </g>

  <!-- ทะเลด้านล่าง -->
  <rect x="0" y="155" width="{width}" height="35" fill="url(#seaGlow)"/>
  <path d="M 0 155 Q 50 153 100 155 T 200 155 T 300 155 T 400 155 T 500 155 T 600 155 T 700 155 T {width} 155" stroke="#1f293d" stroke-width="1.5" fill="none"/>

  <!-- ตาราง Commit -->
  <g>
    {"".join(static_rects)}
  </g>
  <g>
    {"".join(glow_rects)}
  </g>

  <!-- ลำแสงประภาคาร -->
  <g class="beam-rotate">
    <polygon points="{lh_x},{lh_y} {width + 200},{lh_y - 110} {width + 200},{lh_y + 10}" fill="url(#beamGrad)"/>
  </g>

  <!-- โขดหิน & ประภาคาร Pixel Art -->
  <g>
    <!-- หินฐาน -->
    <path d="M 10 190 L 25 150 L 55 145 L 75 160 L 85 190 Z" fill="#0d1117"/>
    <path d="M 15 155 L 35 148 L 50 148 L 65 155" stroke="#1f293d" stroke-width="1.5"/>

    <!-- ตัวประภาคาร -->
    <rect x="{lh_x - 7}" y="{lh_y}" width="14" height="42" fill="#1b2234"/>
    <rect x="{lh_x - 6}" y="{lh_y}" width="12" height="42" fill="#2d3748"/>
    <rect x="{lh_x - 2}" y="{lh_y + 8}" width="4" height="8" fill="#11151c"/>
    <rect x="{lh_x - 2}" y="{lh_y + 24}" width="4" height="8" fill="#11151c"/>

    <!-- ระเบียงและโคมไฟ -->
    <rect x="{lh_x - 9}" y="{lh_y - 3}" width="18" height="3" fill="#1a202c"/>
    <rect x="{lh_x - 6}" y="{lh_y - 12}" width="12" height="9" fill="#1a202c"/>
    <!-- ห้องกระจกไฟ -->
    <rect x="{lh_x - 4}" y="{lh_y - 11}" width="8" height="8" fill="#ffea79" class="beacon"/>
    <!-- ยอดโดม -->
    <path d="M {lh_x - 6} {lh_y - 12} L {lh_x} {lh_y - 20} L {lh_x + 6} {lh_y - 12} Z" fill="#1a202c"/>
    <rect x="{lh_x - 1}" y="{lh_y - 24}" width="2" height="4" fill="#718096"/>
  </g>
</svg>
"""
    return svg

if __name__ == "__main__":
    if not TOKEN:
        raise ValueError("Missing GITHUB_TOKEN environment variable")
    weeks = fetch_contributions(USERNAME, TOKEN)
    svg_content = generate_lighthouse_svg(weeks)
    os.makedirs("dist", exist_ok=True)
    with open("dist/contribution-shooter.svg", "w", encoding="utf-8") as f:
        f.write(svg_content)
    print("Generated lighthouse grid SVG successfully.")
