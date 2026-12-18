import os
import json
import math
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
            "User-Agent": "lighthouse-contrib-bot",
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
    start_x = 120  # เว้นพื้นที่ริมซ้ายไว้ให้ประภาคาร
    start_y = 32
    num_weeks = len(weeks)
    width = start_x + num_weeks * step + 24
    height = 195

    # พิกัดโคมไฟยอดประภาคาร (จุดหมุนลำแสง)
    lh_x = 58
    lh_y = 85

    total_duration = 10.0  # 1 รอบกวาดขึ้น-ลง ใช้เวลา 10 วินาที
    angle_min = -14.0      # มุมกวาดขึ้นแถวบนสุดของตาราง
    angle_max = 12.0       # มุมกวาดลงมาแตะผิวน้ำทะเล

    static_rects = []
    glow_rects = []

    for w_idx, week in enumerate(weeks):
        for d_idx, day in enumerate(week["contributionDays"]):
            x = start_x + w_idx * step
            y = start_y + d_idx * step
            cx = x + cell / 2
            cy = y + cell / 2
            level = day["contributionLevel"]
            color = COLORS.get(level, "#161b22")
            count = day["contributionCount"]

            # พื้นตารางมืดๆ ตอนแสงยังไม่ส่องผ่าน
            static_rects.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{color}" opacity="0.22"/>'
            )

            # คำนวณมุมจากยอดประภาคารไปยังกล่อง Commit นั้นๆ
            if count > 0:
                deg = math.degrees(math.atan2(cy - lh_y, cx - lh_x))
                ratio = (deg - angle_min) / (angle_max - angle_min)
                ratio = max(0.0, min(1.0, ratio))
                delay = round(ratio * (total_duration / 2.0), 2)

                glow_rects.append(
                    f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{color}" '
                    f'class="lit-box" style="animation-delay: -{total_duration - delay:.2f}s;"/>'
                )

    svg = f"""<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="beamGrad" x1="0%" y1="50%" x2="100%" y2="50%">
      <stop offset="0%" stop-color="#fff8cc" stop-opacity="0.75"/>
      <stop offset="20%" stop-color="#ffe57f" stop-opacity="0.38"/>
      <stop offset="65%" stop-color="#ffd54f" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="#ffd54f" stop-opacity="0"/>
    </linearGradient>

    <radialGradient id="lampGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff9db" stop-opacity="1"/>
      <stop offset="50%" stop-color="#ffe066" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#ffe066" stop-opacity="0"/>
    </radialGradient>

    <linearGradient id="seaGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#0b1020"/>
      <stop offset="100%" stop-color="#05070e"/>
    </linearGradient>

    <clipPath id="seaClip">
      <rect x="0" y="148" width="{width}" height="47" rx="0"/>
    </clipPath>
  </defs>

  <style>
    .bg {{ fill: #070912; }}

    /* ลำแสงประภาคารหมุนกวาดขึ้น-ลง */
    @keyframes sweep {{
      0%, 100% {{ transform: rotate({angle_min}deg); }}
      50%      {{ transform: rotate({angle_max}deg); }}
    }}

    /* กล่อง Commit เรืองแสงสว่างวาบตอนลำแสงกวาดผ่าน */
    @keyframes glowCommit {{
      0%, 12%   {{ opacity: 1; filter: brightness(1.6); }}
      28%, 100% {{ opacity: 0; }}
    }}

    @keyframes starTwinkle {{
      0%, 100% {{ opacity: 0.25; }}
      50%      {{ opacity: 0.9; }}
    }}

    /* คลื่นทะเลชั้นหลังไหลช้าไปทางซ้าย */
    @keyframes waveFlowBack {{
      0%   {{ transform: translateX(0px); }}
      100% {{ transform: translateX(-120px); }}
    }}

    /* คลื่นทะเลชั้นหน้าไหลสวนไปทางขวา */
    @keyframes waveFlowFront {{
      0%   {{ transform: translateX(-120px); }}
      100% {{ transform: translateX(0px); }}
    }}

    /* แสงสะท้อนวิ่งและสว่างขึ้นตามจังหวะที่ลำแสงกวาดลงมาแตะผิวน้ำ */
    @keyframes seaReflect {{
      0%, 22%   {{ opacity: 0; transform: translateX(-60px) scaleX(0.6); }}
      40%       {{ opacity: 0.7; transform: translateX(0px) scaleX(1.0); }}
      50%       {{ opacity: 0.95; transform: translateX(120px) scaleX(1.4); }}
      60%       {{ opacity: 0.65; transform: translateX(20px) scaleX(1.0); }}
      78%, 100% {{ opacity: 0; transform: translateX(-60px) scaleX(0.6); }}
    }}

    .beam {{
      transform-origin: {lh_x}px {lh_y}px;
      animation: sweep {total_duration}s ease-in-out infinite;
    }}

    .lit-box {{
      opacity: 0;
      animation: glowCommit {total_duration / 2.0}s linear infinite;
    }}

    .star-a {{ animation: starTwinkle 3.2s ease-in-out infinite; }}
    .star-b {{ animation: starTwinkle 4.8s ease-in-out infinite 1.2s; }}

    .wave-back {{
      animation: waveFlowBack 8s linear infinite;
    }}

    .wave-front {{
      animation: waveFlowFront 5.5s linear infinite;
    }}

    .sea-reflect {{
      transform-origin: 260px 168px;
      animation: seaReflect {total_duration}s ease-in-out infinite;
    }}
  </style>

  <!-- พื้นหลังท้องฟ้ากลางคืน -->
  <rect width="{width}" height="{height}" rx="8" class="bg"/>

  <!-- ดาวพิกเซล -->
  <g fill="#d8e2ff">
    <rect x="24" y="20" width="2" height="2" class="star-a"/>
    <rect x="85" y="14" width="2" height="2" class="star-b"/>
    <rect x="190" y="16" width="2" height="2" class="star-a"/>
    <rect x="340" y="12" width="2" height="2" class="star-b"/>
    <rect x="520" y="18" width="2" height="2" class="star-a"/>
    <rect x="680" y="14" width="2" height="2" class="star-b"/>
    <rect x="800" y="20" width="2" height="2" class="star-a"/>
  </g>

  <!-- ตาราง Commit (ฐานมืด) -->
  <g>{"".join(static_rects)}</g>

  <!-- กล่อง Commit ที่เรืองแสงตามลำแสง -->
  <g>{"".join(glow_rects)}</g>

  <!-- ลำแสงกวาดผ่านตาราง -->
  <g class="beam">
    <polygon points="{lh_x},{lh_y - 3} {width + 40},{lh_y - 72} {width + 40},{lh_y + 72} {lh_x},{lh_y + 3}" fill="url(#beamGrad)"/>
  </g>

  <!-- พื้นหลังทะเลและคลื่นหลายชั้นแบบไหลต่อเนื่อง -->
  <g clip-path="url(#seaClip)">
    <!-- น้ำทะเลฐานลึก -->
    <rect x="0" y="158" width="{width}" height="37" fill="url(#seaGrad)"/>

    <!-- คลื่นชั้นที่ 1 (หลังสุด - สีน้ำเงินเข้มมืด) -->
    <path class="wave-back" fill="#10182b" d="
      M 0,162 Q 30,155 60,162 T 120,162 T 180,162 T 240,162 T 300,162 T 360,162
      T 420,162 T 480,162 T 540,162 T 600,162 T 660,162 T 720,162 T 780,162
      T 840,162 T 900,162 T 960,162 T 1020,162 T 1080,162 T 1140,162 T 1200,162
      L 1200,195 L 0,195 Z" />

    <!-- คลื่นชั้นที่ 2 (กลาง - สีน้ำเงินอมเทา ชัดขึ้น) -->
    <path class="wave-front" fill="#16223d" d="
      M 0,170 Q 30,163 60,170 T 120,170 T 180,170 T 240,170 T 300,170 T 360,170
      T 420,170 T 480,170 T 540,170 T 600,170 T 660,170 T 720,170 T 780,170
      T 840,170 T 900,170 T 960,170 T 1020,170 T 1080,170 T 1140,170 T 1200,170
      L 1200,195 L 0,195 Z" />

    <!-- แสงสะท้อนบนผิวน้ำ (ขยับกว้างตามจุดที่ลำแสงตกกระทบ) -->
    <g class="sea-reflect" fill="#ffe066">
      <rect x="140" y="159" width="68" height="2" opacity="0.85"/>
      <rect x="195" y="164" width="90" height="2" opacity="0.7"/>
      <rect x="260" y="169" width="76" height="2" opacity="0.6"/>
      <rect x="170" y="175" width="54" height="2" opacity="0.5"/>
      <rect x="310" y="179" width="64" height="2" opacity="0.45"/>
      <rect x="240" y="185" width="48" height="2" opacity="0.35"/>
    </g>

    <!-- คลื่นชั้นที่ 3 (หน้าสุด - มีเส้นขอบฟองคลื่นสีฟ้าจางๆ) -->
    <path class="wave-back" fill="#0d1426" stroke="#283d66" stroke-width="1.5" d="
      M 0,179 Q 30,173 60,179 T 120,179 T 180,179 T 240,179 T 300,179 T 360,179
      T 420,179 T 480,179 T 540,179 T 600,179 T 660,179 T 720,179 T 780,179
      T 840,179 T 900,179 T 960,179 T 1020,179 T 1080,179 T 1140,179 T 1200,179
      L 1200,195 L 0,195 Z" />
  </g>

  <!-- โขดหินและประภาคาร Pixel Art (ริมซ้าย) -->
  <g>
    <!-- โขดหินมืด -->
    <polygon points="0,195 0,152 28,144 62,140 88,154 106,195" fill="#0b0d14"/>
    <rect x="28" y="144" width="34" height="3" fill="#182032"/>

    <!-- หอประภาคาร -->
    <rect x="46" y="92" width="24" height="52" fill="#1c2333"/>
    <rect x="49" y="92" width="18" height="52" fill="#283147"/>
    <!-- แถบเข้มสไตล์ประภาคาร -->
    <rect x="48" y="106" width="20" height="8" fill="#161b29"/>
    <rect x="48" y="124" width="20" height="8" fill="#161b29"/>
    <!-- ช่องหน้าต่างเล็ก -->
    <rect x="56" y="115" width="4" height="6" fill="#0b0d14"/>

    <!-- ระเบียงและโคมไฟ -->
    <rect x="43" y="89" width="30" height="3" fill="#121622"/>
    <rect x="49" y="78" width="18" height="11" fill="#121622"/>
    <!-- แสงฟุ้งรอบโคมไฟ -->
    <circle cx="{lh_x}" cy="{lh_y}" r="18" fill="url(#lampGlow)"/>
    <!-- แกนไฟ -->
    <rect x="53" y="80" width="10" height="8" fill="#fff3bf"/>
    <!-- โดมยอดประภาคาร -->
    <polygon points="48,78 58,66 68,78" fill="#121622"/>
    <rect x="57" y="61" width="2" height="5" fill="#5b6782"/>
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
    print("Generated lighthouse SVG successfully.")
