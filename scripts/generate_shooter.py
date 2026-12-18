import os
import json
import random
import urllib.request

USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER", "HighTower-s")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_PATH = "dist/space-shooter.svg"

# =========================
# ปรับความเร็วได้ที่ 2 ค่านี้
# =========================
SHOT_INTERVAL = 0.22   # เวลาต่อ 1 เป้าหมาย (ยิ่งน้อยยิ่งเร็ว)
FALL_DURATION = 0.48   # เวลาที่กล่องใช้ร่วงลงมา (ยิ่งน้อยยิ่งตกเร็ว)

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
                contributionLevel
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
        col = [level_map.get(d["contributionLevel"], 0) for d in w["contributionDays"]]
        grid.append(col)
    return grid


def clamp_kt(val):
    return max(0.0, min(1.0, val))


def build_svg(grid):
    cell = 11
    gap = 3
    step = cell + gap
    cols = len(grid)
    rows = 7
    pad_x = 28
    pad_top = 24
    drop_zone = 90   # พื้นที่ให้กล่องร่วงลงมา
    ship_y_offset = 34

    width = pad_x * 2 + cols * step
    height = pad_top + rows * step + drop_zone + ship_y_offset
    ship_y = height - 24

    # รวบรวมกล่องทั้งหมดที่มี Contribution แล้วสุ่มลำดับการตก
    targets = []
    for c in range(cols):
        for r in range(rows):
            if r < len(grid[c]) and grid[c][r] > 0:
                targets.append((c, r, grid[c][r]))

    if not targets:
        targets = [(cols // 2, 3, 2)]

    rng = random.Random(42)
    rng.shuffle(targets)

    lead_in = 0.6
    total_dur = round(lead_in + len(targets) * SHOT_INTERVAL + 1.2, 2)

    # พื้นหลังดาว Pixel
    stars = []
    for i in range(55):
        sx = (i * 97 + 19) % width
        sy = (i * 61 + 11) % height
        ss = 2 if i % 6 == 0 else 1
        op = "0.55" if i % 3 == 0 else "0.22"
        stars.append(
            f'<rect x="{sx}" y="{sy}" width="{ss}" height="{ss}" fill="#e6edf3" opacity="{op}"/>'
        )

    # ตารางช่องว่างพื้นหลัง
    grid_bg = []
    for c in range(cols):
        for r in range(rows):
            x = pad_x + c * step
            y = pad_top + r * step
            grid_bg.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{GRID_EMPTY}" opacity="0.7"/>'
            )

    meteors_svg = []
    lasers_svg = []
    explosions_svg = []

    # สร้าง Keyframes การเคลื่อนที่ของยาน: บินไป -> หยุดนิ่งใต้เป้าหมาย -> ยิง -> บินต่อ
    ship_pos = []
    ship_kt = []

    start_x = pad_x + targets[0][0] * step + cell // 2
    ship_pos.append(f"{start_x},{ship_y}")
    ship_kt.append(0.0)

    last_kt = 0.0
    reset_t = clamp_kt((total_dur - 0.5) / total_dur)

    for idx, (c, r, lvl) in enumerate(targets):
        tx = pad_x + c * step + cell // 2
        start_y = pad_top + r * step
        # จุดที่กล่องถูกยิงระเบิดกลางอากาศ
        hit_y = ship_y - rng.randint(42, 74)

        slot_start = lead_in + idx * SHOT_INTERVAL
        t_arrive = slot_start + SHOT_INTERVAL * 0.45   # บินไปถึงและหยุด
        t_fire = t_arrive + 0.015                       # เริ่มยิงเลเซอร์
        t_hit = slot_start + SHOT_INTERVAL * 0.80       # เลเซอร์โดนกล่อง
        t_hold_end = slot_start + SHOT_INTERVAL * 0.96  # หยุดนิ่งจนยิงจบค่อยบินต่อ

        # กล่องเริ่มร่วงก่อนโดนยิงตาม FALL_DURATION
        t_drop_start = max(0.05, t_hit - FALL_DURATION)

        kt_arrive = clamp_kt(t_arrive / total_dur)
        kt_hold_end = clamp_kt(t_hold_end / total_dur)

        if kt_arrive > last_kt + 0.0005:
            ship_pos.append(f"{tx},{ship_y}")
            ship_kt.append(kt_arrive)
            last_kt = kt_arrive
        if kt_hold_end > last_kt + 0.0005:
            ship_pos.append(f"{tx},{ship_y}")
            ship_kt.append(kt_hold_end)
            last_kt = kt_hold_end

        kt_drop_s = clamp_kt(t_drop_start / total_dur)
        kt_hit = clamp_kt(t_hit / total_dur)
        kt_hit_after = clamp_kt((t_hit + 0.01) / total_dur)
        kt_fire = clamp_kt(t_fire / total_dur)
        kt_fire_end = clamp_kt((t_hit + 0.03) / total_dur)
        kt_exp_end = clamp_kt((t_hit + 0.14) / total_dur)

        color = METEOR_COLORS[lvl]
        mx = pad_x + c * step

        # กล่อง/อุกกาบาตที่ร่วงลงมาจากตำแหน่งจริงในกราฟ
        meteors_svg.append(f'''
        <g>
          <animateTransform attributeName="transform" type="translate"
            values="0,0;0,0;0,{hit_y - start_y};0,{hit_y - start_y};0,0"
            keyTimes="0;{kt_drop_s:.5f};{kt_hit:.5f};{reset_t:.5f};1"
            dur="{total_dur}s" repeatCount="indefinite"/>
          <animate attributeName="opacity"
            values="1;1;0;0;1"
            keyTimes="0;{kt_hit:.5f};{kt_hit_after:.5f};{reset_t:.5f};1"
            dur="{total_dur}s" repeatCount="indefinite"/>
          <rect x="{mx}" y="{start_y}" width="{cell}" height="{cell}" rx="2" fill="{color}"/>
          <rect x="{mx+2}" y="{start_y+2}" width="3" height="3" fill="#ffffff" opacity="0.28"/>
        </g>''')

        # ลำแสงเลเซอร์คู่ (สีฟ้า + แกนขาว)
        laser_top = hit_y + cell // 2
        laser_h = max(4, (ship_y - 16) - laser_top)
        lasers_svg.append(f'''
        <g opacity="0">
          <rect x="{tx-2}" y="{laser_top}" width="4" height="{laser_h}" fill="#38bdf8" opacity="0.75"/>
          <rect x="{tx-1}" y="{laser_top}" width="2" height="{laser_h}" fill="#ffffff"/>
          <animate attributeName="opacity"
            values="0;0;1;1;0;0"
            keyTimes="0;{max(0, kt_fire-0.001):.5f};{kt_fire:.5f};{kt_hit:.5f};{kt_fire_end:.5f};1"
            dur="{total_dur}s" repeatCount="indefinite"/>
        </g>''')

        # ระเบิด Pixel 8 ทิศทาง
        cx = tx
        cy = hit_y + cell // 2
        explosions_svg.append(f'''
        <g opacity="0">
          <rect x="{cx-7}" y="{cy-7}" width="3" height="3" fill="#fde047"/>
          <rect x="{cx+4}" y="{cy-7}" width="3" height="3" fill="#fb923c"/>
          <rect x="{cx-7}" y="{cy+4}" width="3" height="3" fill="#fb923c"/>
          <rect x="{cx+4}" y="{cy+4}" width="3" height="3" fill="#fde047"/>
          <rect x="{cx-2}" y="{cy-9}" width="4" height="3" fill="#ef4444"/>
          <rect x="{cx-2}" y="{cy+6}" width="4" height="3" fill="#ef4444"/>
          <rect x="{cx-10}" y="{cy-1}" width="3" height="3" fill="#ffffff"/>
          <rect x="{cx+7}" y="{cy-1}" width="3" height="3" fill="#ffffff"/>
          <animate attributeName="opacity"
            values="0;0;1;0;0"
            keyTimes="0;{max(0, kt_hit-0.001):.5f};{kt_hit:.5f};{kt_exp_end:.5f};1"
            dur="{total_dur}s" repeatCount="indefinite"/>
        </g>''')

    if ship_kt[-1] < 1.0:
        ship_pos.append(f"{start_x},{ship_y}")
        ship_kt.append(1.0)

    # ยานอวกาศ Pixel Art แบบละเอียด (กว้าง ~32px)
    ship_svg = f'''
    <g transform="translate({start_x}, {ship_y})">
      <animateTransform attributeName="transform" type="translate"
        values="{";".join(ship_pos)}"
        keyTimes="{";".join(f"{k:.5f}" for k in ship_kt)}"
        dur="{total_dur}s" repeatCount="indefinite"/>
      <!-- ปลายจมูก + ลำตัวหลัก -->
      <rect x="-2" y="-18" width="4" height="4" fill="#f8fafc"/>
      <rect x="-4" y="-14" width="8" height="4" fill="#e2e8f0"/>
      <rect x="-6" y="-10" width="12" height="6" fill="#cbd5e1"/>
      <rect x="-6" y="-4" width="12" height="6" fill="#94a3b8"/>
      <!-- ห้องนักบิน (Cockpit) -->
      <rect x="-2" y="-10" width="4" height="6" fill="#38bdf8"/>
      <rect x="-2" y="-10" width="2" height="3" fill="#e0f2fe"/>
      <!-- ปีกซ้าย-ขวา -->
      <rect x="-10" y="-6" width="4" height="10" fill="#64748b"/>
      <rect x="6" y="-6" width="4" height="10" fill="#64748b"/>
      <rect x="-14" y="-2" width="4" height="8" fill="#475569"/>
      <rect x="10" y="-2" width="4" height="8" fill="#475569"/>
      <!-- ปืนปีก + ลายแดง -->
      <rect x="-14" y="-8" width="2" height="6" fill="#cbd5e1"/>
      <rect x="12" y="-8" width="2" height="6" fill="#cbd5e1"/>
      <rect x="-16" y="0" width="2" height="6" fill="#ef4444"/>
      <rect x="14" y="0" width="2" height="6" fill="#ef4444"/>
      <rect x="-10" y="2" width="4" height="2" fill="#ef4444"/>
      <rect x="6" y="2" width="4" height="2" fill="#ef4444"/>
      <!-- ไอพ่นคู่กระพริบ -->
      <g>
        <rect x="-6" y="2" width="4" height="6" fill="#f97316"/>
        <rect x="2" y="2" width="4" height="6" fill="#f97316"/>
        <rect x="-5" y="4" width="2" height="6" fill="#fde047"/>
        <rect x="3" y="4" width="2" height="6" fill="#fde047"/>
        <animate attributeName="opacity" values="1;0.65;1" dur="0.16s" repeatCount="indefinite"/>
      </g>
    </g>'''

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">
  <rect width="{width}" height="{height}" rx="8" fill="{BG_COLOR}"/>
  {"".join(stars)}
  {"".join(grid_bg)}
  {"".join(meteors_svg)}
  {"".join(lasers_svg)}
  {"".join(explosions_svg)}
  {ship_svg}
</svg>'''


if __name__ == "__main__":
    os.makedirs("dist", exist_ok=True)
    grid = fetch_contributions(USERNAME, TOKEN)
    svg_content = build_svg(grid)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg_content)
    print(f"Generated {OUT_PATH} for {USERNAME}")
