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
    start_x = 24
    start_y = 20
    num_weeks = len(weeks)
    width = start_x * 2 + num_weeks * step
    height = 250
    ship_y = 208

    static_rects = []
    targets = []

    for w_idx, week in enumerate(weeks):
        for d_idx, day in enumerate(week["contributionDays"]):
            x = start_x + w_idx * step
            y = start_y + d_idx * step
            level = day["contributionLevel"]
            color = COLORS.get(level, "#161b22")
            count = day["contributionCount"]

            # พื้นตารางด้านบน
            static_rects.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="#161b22"/>'
            )

            if count > 0:
                targets.append({
                    "x": x,
                    "y": y,
                    "cx": x + cell / 2,
                    "color": color,
                    "w_idx": w_idx,
                    "d_idx": d_idx,
                })

    # จัดลำดับจากซ้ายไปขวา เพื่อให้ยานบินไปหยุดยิงทีละคอลัมน์ได้สมจริง
    # ถ้ามีกล่องเยอะเกินไป จะสุ่มเลือกมาเป็นกลุ่มตัวแทนไม่เกิน 18 กล่องต่อรอบ เพื่อให้จังหวะเร็วและคม
    if len(targets) > 18:
        step_pick = len(targets) / 18.0
        selected = [targets[int(i * step_pick)] for i in range(18)]
    else:
        selected = targets

    # เวลาทั้งหมดต่อ 1 รอบ (วินาที) — เร็วขึ้นและกระชับ
    total_duration = 12.0
    n = max(len(selected), 1)
    slot = 100.0 / n  # % ของเวลาต่อ 1 เป้าหมาย

    # สร้าง keyframes สำหรับยานอวกาศ: บินไปหยุดข้างใต้ -> ยิง -> บินไปตัวถัดไป
    ship_kf = []
    fall_elements = []
    bullet_elements = []
    boom_elements = []
    extra_css = []

    for i, t in enumerate(selected):
        t_start = i * slot
        t_arrive = t_start + slot * 0.40   # บินมาถึงใต้กล่อง
        t_hold = t_start + slot * 0.85     # หยุดนิ่งใต้กล่องแล้วยิง
        t_end = (i + 1) * slot

        # ตำแหน่งยาน (กึ่งกลางกล่อง)
        ship_kf.append(f"{t_start:.2f}% {{ transform: translateX({t['cx']:.1f}px); }}")
        ship_kf.append(f"{t_arrive:.2f}%, {t_hold:.2f}% {{ transform: translateX({t['cx']:.1f}px); }}")

        # ระยะร่วงของกล่อง (ร่วงลงมาเร็วๆ มาชนกับกระสุนแถวๆ y=148)
        hit_y = 148
        fall_dist = hit_y - t["y"]

        # CSS เฉพาะของแต่ละกล่อง
        cls_box = f"b{i}"
        cls_bul = f"l{i}"
        cls_bom = f"e{i}"

        # กล่องเริ่มร่วงก่อนยานมาถึงเล็กน้อย แล้วร่วงเร็วมาโดนยิงตอนยานหยุด
        p_drop_start = max(t_start, t_arrive - slot * 0.15)
        p_hit = t_arrive + slot * 0.25

        extra_css.append(f"""
        @keyframes fall_{i} {{
          0%, {p_drop_start:.2f}% {{ transform: translateY(0); opacity: 1; }}
          {p_hit:.2f}% {{ transform: translateY({fall_dist:.1f}px); opacity: 1; }}
          {p_hit + 0.5:.2f}%, {min(t_end + 15, 99):.2f}% {{ transform: translateY({fall_dist:.1f}px); opacity: 0; }}
          100% {{ transform: translateY(0); opacity: 1; }}
        }}
        .{cls_box} {{
          animation: fall_{i} {total_duration}s linear infinite;
        }}
        @keyframes shoot_{i} {{
          0%, {t_arrive:.2f}% {{ transform: translateY(0); opacity: 0; }}
          {t_arrive + 0.3:.2f}% {{ opacity: 1; }}
          {p_hit:.2f}% {{ transform: translateY(-{ship_y - hit_y - 14:.1f}px); opacity: 1; }}
          {p_hit + 0.5:.2f}%, 100% {{ transform: translateY(-{ship_y - hit_y - 14:.1f}px); opacity: 0; }}
        }}
        .{cls_bul} {{
          animation: shoot_{i} {total_duration}s linear infinite;
          opacity: 0;
        }}
        @keyframes boom_{i} {{
          0%, {p_hit - 0.1:.2f}% {{ opacity: 0; transform: scale(0.4); }}
          {p_hit + 0.4:.2f}% {{ opacity: 1; transform: scale(1.2); }}
          {p_hit + 4.0:.2f}%, 100% {{ opacity: 0; transform: scale(1.8); }}
        }}
        .{cls_bom} {{
          transform-origin: {t['cx']:.1f}px {hit_y + cell / 2:.1f}px;
          animation: boom_{i} {total_duration}s ease-out infinite;
          opacity: 0;
        }}
        """)

        fall_elements.append(
            f'<rect x="{t["x"]}" y="{t["y"]}" width="{cell}" height="{cell}" rx="2" fill="{t["color"]}" class="{cls_box}"/>'
        )
        # กระสุนเลเซอร์คู่ สีแดง-เหลือง
        bullet_elements.append(
            f'<g class="{cls_bul}">'
            f'<rect x="{t["cx"] - 4:.1f}" y="{ship_y - 18}" width="2" height="10" fill="#ff7b72"/>'
            f'<rect x="{t["cx"] + 2:.1f}" y="{ship_y - 18}" width="2" height="10" fill="#ff7b72"/>'
            f'<rect x="{t["cx"] - 1:.1f}" y="{ship_y - 20}" width="2" height="12" fill="#ffa657"/>'
            f'</g>'
        )
        # เอฟเฟกต์ระเบิดพิกเซลตอนโดนยิง
        bx, by = t["cx"], hit_y + cell / 2
        boom_elements.append(
            f'<g class="{cls_bom}">'
            f'<rect x="{bx - 8:.1f}" y="{by - 8:.1f}" width="3" height="3" fill="{t["color"]}"/>'
            f'<rect x="{bx + 5:.1f}" y="{by - 7:.1f}" width="3" height="3" fill="#ffa657"/>'
            f'<rect x="{bx - 7:.1f}" y="{by + 5:.1f}" width="3" height="3" fill="#ffa657"/>'
            f'<rect x="{bx + 6:.1f}" y="{by + 4:.1f}" width="3" height="3" fill="{t["color"]}"/>'
            f'<rect x="{bx - 2:.1f}" y="{by - 2:.1f}" width="4" height="4" fill="#ffffff"/>'
            f'</g>'
        )

    # ปิดลูปให้ยานกลับจุดเริ่มต้น smoothly
    if selected:
        ship_kf.append(f"100% {{ transform: translateX({selected[0]['cx']:.1f}px); }}")
    else:
        ship_kf.append(f"0%, 100% {{ transform: translateX({width / 2:.1f}px); }}")

    svg = f"""<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg">
  <style>
    .bg {{ fill: #0d1117; }}

    @keyframes shipMove {{
      {" ".join(ship_kf)}
    }}

    @keyframes thruster {{
      0%, 100% {{ opacity: 1; transform: scaleY(1); }}
      50% {{ opacity: 0.6; transform: scaleY(1.4); }}
    }}

    .ship {{
      animation: shipMove {total_duration}s ease-in-out infinite;
    }}

    .flame {{
      transform-origin: 0px 10px;
      animation: thruster 0.18s linear infinite;
    }}

    {"".join(extra_css)}
  </style>

  <rect width="{width}" height="{height}" rx="8" class="bg"/>

  <!-- ตารางฐาน -->
  <g>
    {"".join(static_rects)}
  </g>

  <!-- กระสุนเลเซอร์ -->
  <g>
    {"".join(bullet_elements)}
  </g>

  <!-- กล่อง Commit ที่ร่วงลงมา -->
  <g>
    {"".join(fall_elements)}
  </g>

  <!-- เอฟเฟกต์ระเบิด -->
  <g>
    {"".join(boom_elements)}
  </g>

  <!-- ยานอวกาศ Pixel Art (ใหญ่ขึ้น คมชัด มีปืนคู่ ปีก และไฟไอพ่น) -->
  <g class="ship">
    <g transform="translate(0, {ship_y})">
      <!-- ไฟไอพ่น -->
      <g class="flame">
        <rect x="-6" y="10" width="4" height="6" fill="#ff7b72"/>
        <rect x="-5" y="16" width="2" height="4" fill="#ffa657"/>
        <rect x="2" y="10" width="4" height="6" fill="#ff7b72"/>
        <rect x="3" y="16" width="2" height="4" fill="#ffa657"/>
      </g>

      <!-- ปีกนอกซ้าย-ขวา -->
      <rect x="-15" y="2" width="3" height="8" fill="#1f6feb"/>
      <rect x="12" y="2" width="3" height="8" fill="#1f6feb"/>
      <rect x="-12" y="-2" width="3" height="10" fill="#58a6ff"/>
      <rect x="9" y="-2" width="3" height="10" fill="#58a6ff"/>

      <!-- ปลายปืนคู่ -->
      <rect x="-15" y="-4" width="3" height="6" fill="#ff7b72"/>
      <rect x="12" y="-4" width="3" height="6" fill="#ff7b72"/>

      <!-- ลำตัวหลัก -->
      <rect x="-9" y="-6" width="18" height="14" fill="#e6edf3"/>
      <rect x="-6" y="-12" width="12" height="6" fill="#e6edf3"/>
      <rect x="-3" y="-16" width="6" height="4" fill="#e6edf3"/>
      <rect x="-1.5" y="-19" width="3" height="3" fill="#ff7b72"/>

      <!-- แถบสีน้ำเงินตกแต่ง -->
      <rect x="-9" y="2" width="18" height="4" fill="#1f6feb"/>
      <rect x="-3" y="6" width="6" height="4" fill="#58a6ff"/>

      <!-- ห้องนักบิน (Cockpit) -->
      <rect x="-3" y="-9" width="6" height="7" fill="#58a6ff"/>
      <rect x="-2" y="-8" width="2" height="3" fill="#a5d6ff"/>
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
