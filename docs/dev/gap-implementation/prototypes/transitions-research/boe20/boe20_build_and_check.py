"""TR-BOE20: build boe20_tables.json from the hand transcription and check it.

Standard library only. Run:
    python3 -I boe20_build_and_check.py <thesis_text_layer.txt> <tr_checks.py> <out.json>

Checks
  A  the hand transcription against the PDF text layer (pdftotext -layout), row by row
  B  the derived columns of appendix E recomputed from the transcribed inputs
     (Eq. E.6-E.11: m/min, t_out, r, mean T, F_r) within the printed rounding
  C  roughness conversions (Eq. E.1-E.5, 2.14) and the top/bottom labels against Table 3.2
  D  numbers quoted in the thesis text that derive from the tables
  E  the repository transcription (tr_checks.py) against the thesis rows
  F  [computed, not printed] tension forces, torque per roll, drive power, lever arm,
     oil viscosity from the printed law
The thesis text and tr_checks.py are read as data only (ast.literal_eval on four list
literals; nothing is imported or executed).
"""
import ast
import json
import math
import re
import sys

G = 9.81            # m/s2, printed with Eq. E.11
R0_MM = 195.5       # work roll radius, Tab. 5.1 (diameter 391 mm, Sec. 3.1.1)

COLS = ("v_mm_s", "v_m_min", "ex_pct", "r_pct", "t_out_mm", "sig_in_MPa", "sig_out_MPa",
        "T_in_C", "T_out_C", "T_mean_C", "F_r_N_mm", "L_r_t", "s_f_pct", "M_r_kN")

# ---------------------------------------------------------------- transcription (FT)
# (steady flag, 14 columns as printed, data file)
TESTS = {
    "5B": dict(
        section="E.7", tables=("E.19", "E.20", "E.21"), printed_page=408, pdf_page=442,
        coil=5, material="S2", t_in_mm=0.75, w_mm=75.0,
        lubricant="L3", lubrication="flexible lubrication by pure L3 (60 C)", T_oil_C=60.0,
        rough=(0.651, 0.617, 0.101, 0.732, 0.117, 0.741, 0.773, 0.123, 0.783,
               103.0, 92.0, 0.0, 97.5, 51.28),
        rough_note="rolls after coil 5, strip of coil 4",
        rows=[
            ("Yes", 8303, 498.2, 30.0, 23.1, 0.577, 113.2, 189.0, 25, 111, 68, 7061, 54.0, 3.59, 16.4, "2014-03-05_16.26.43"),
            ("Yes", 6647, 398.8, 29.9, 23.0, 0.577, 117.3, 187.3, 25, 108, 67, 7172, 54.8, 3.97, 16.6, "2014-03-05_16.26.43"),
            ("Yes", 4964, 297.8, 29.3, 22.7, 0.580, 116.7, 185.3, 25, 104, 65, 7372, 56.4, 4.56, 16.9, "2014-03-05_16.26.43"),
            ("Yes", 3291, 197.5, 28.4, 22.1, 0.584, 122.0, 184.3, 25, 94, 60, 7655, 58.5, 5.31, 17.0, "2014-03-05_16.26.43"),
            ("Yes", 1633, 98.0, 29.5, 22.8, 0.579, 119.6, 180.0, 25, 82, 54, 8801, 67.3, 6.69, 19.3, "2014-03-05_16.26.43"),
            ("Yes", 794, 47.6, 29.5, 22.8, 0.579, 117.4, 183.0, 25, 63, 44, 9836, 75.2, 7.75, 20.8, "2014-03-05_16.26.43"),
            ("Yes", 375, 22.5, 29.7, 22.9, 0.578, 120.5, 199.9, 26, 40, 33, 10713, 81.9, 8.69, 21.6, "2014-03-05_16.26.43"),
            ("Yes", 371, 22.2, 30.1, 23.2, 0.576, 120.2, 198.0, 25, 53, 39, 10753, 82.2, 8.79, 21.6, "2014-03-05_17.44.35"),
        ]),
    "10B": dict(
        section="E.13", tables=("E.37", "E.38", "E.39"), printed_page=414, pdf_page=448,
        coil=10, material="S2", t_in_mm=0.75, w_mm=75.0,
        lubricant="L1", lubrication="flexible lubrication by pure L1 (60 C)", T_oil_C=60.0,
        rough=(0.577, 0.563, 0.101, 0.658, 0.117, 0.668, 0.695, 0.123, 0.706,
               73.0, 75.0, 0.0, 74.0, 67.57),
        rough_note="rolls after coil 11, strip of coil 4",
        rows=[
            ("Yes", 8311, 498.7, 30.1, 23.1, 0.576, 113.2, 188.1, 25, 103, 64, 6756, 51.7, 2.69, 15.6, "2014-03-07_15.20.05"),
            ("Yes", 6632, 397.9, 30.0, 23.1, 0.577, 116.4, 187.2, 25, 100, 62, 6679, 51.1, 2.65, 15.5, "2014-03-07_15.20.05"),
            ("Yes", 4964, 297.8, 29.4, 22.7, 0.580, 121.0, 186.8, 25, 93, 59, 6555, 50.1, 2.62, 15.4, "2014-03-07_15.20.05"),
            ("Yes", 3297, 197.8, 29.5, 22.8, 0.579, 120.0, 184.8, 25, 82, 53, 6587, 50.4, 3.18, 15.2, "2014-03-07_15.20.05"),
            ("Yes", 1623, 97.4, 28.3, 22.0, 0.585, 116.4, 178.6, 25, 55, 40, 7034, 53.8, 4.93, 15.5, "2014-03-07_15.20.05"),
            ("Yes", 792, 47.5, 30.0, 23.1, 0.577, 118.5, 186.6, 25, 38, 32, 7885, 60.3, 6.59, 17.2, "2014-03-07_15.20.05"),
            ("Yes", 373, 22.4, 30.1, 23.1, 0.576, 122.1, 200.1, 25, 31, 28, 8768, 67.0, 7.84, 18.3, "2014-03-07_15.20.05"),
        ]),
    "6": dict(
        section="E.8", tables=("E.22", "E.23", "E.24"), printed_page=409, pdf_page=443,
        coil=6, material="S1", t_in_mm=2.8, w_mm=100.0,
        lubricant="L3", lubrication="flexible lubrication by pure L3 (60 C)", T_oil_C=60.0,
        rough=(0.651, 0.617, 1.505, 0.732, 1.738, 1.886, 0.773, 1.835, 1.991,
               103.0, 92.0, 75.0, 87.7, 57.00),
        rough_note="rolls after coil 5, strip of coil 2",
        rows=[
            ("Yes", 6643, 398.6, 29.7, 22.9, 2.158, 37.4, 119.9, 25, 86, 56, 6885, 70.2, 3.39, 22.3, "2014-03-06_11.01.26"),
            ("Yes", 4972, 298.3, 30.0, 23.1, 2.154, 37.6, 119.8, 25, 83, 54, 6816, 69.5, 3.39, 22.1, "2014-03-06_11.01.26"),
            ("Yes", 3297, 197.8, 30.5, 23.4, 2.146, 36.6, 120.3, 25, 80, 53, 6767, 69.0, 3.59, 21.5, "2014-03-06_11.01.26"),
            ("Yes", 1629, 97.7, 30.3, 23.3, 2.148, 37.9, 117.9, 25, 75, 50, 6566, 66.9, 3.73, 20.8, "2014-03-06_11.01.26"),
            ("Yes", 791, 47.5, 29.9, 23.0, 2.155, 37.3, 117.5, 25, 70, 47, 6361, 64.8, 4.24, 19.0, "2014-03-06_11.01.26"),
            ("Yes", 379, 22.7, 29.7, 22.9, 2.158, 43.7, 115.8, 25, 66, 46, 6138, 62.6, 4.29, 19.6, "2014-03-06_11.01.26"),
            ("Yes", 377, 22.6, 29.7, 22.9, 2.159, 44.5, 115.5, 25, 63, 44, 6115, 62.3, 4.32, 19.7, "2014-03-06_11.11.28"),
        ]),
    "11": dict(
        section="E.14", tables=("E.40", "E.41", "E.42"), printed_page=415, pdf_page=449,
        coil=11, material="S1", t_in_mm=2.8, w_mm=100.0,
        lubricant="L1", lubrication="flexible lubrication by pure L1 (60 C)", T_oil_C=60.0,
        rough=(0.577, 0.563, 1.505, 0.658, 1.738, 1.858, 0.695, 1.835, 1.962,
               73.0, 75.0, 75.0, 74.5, 67.11),
        rough_note="rolls after coil 11, strip of coil 2",
        rows=[
            ("No (sigma_in)", 6641, 398.4, 29.4, 22.7, 2.164, 39.4, 118.5, 25, 95, 60, 6663, 67.9, 2.40, 22.1, "2014-03-10_14.51.03"),
            ("Yes", 4974, 298.4, 30.1, 23.1, 2.153, 36.5, 119.0, 25, 94, 60, 6636, 67.6, 2.47, 21.3, "2014-03-10_14.51.03"),
            ("Yes", 3295, 197.7, 30.5, 23.4, 2.146, 37.2, 118.7, 25, 90, 58, 6555, 66.8, 2.46, 21.0, "2014-03-10_14.51.03"),
            ("Yes", 1621, 97.2, 30.4, 23.3, 2.148, 37.2, 117.9, 25, 84, 55, 6380, 65.0, 2.84, 19.9, "2014-03-10_14.51.03"),
            ("Yes", 789, 47.4, 29.9, 23.0, 2.156, 37.3, 117.5, 25, 75, 50, 6170, 62.9, 3.32, 18.3, "2014-03-10_14.51.03"),
            ("Yes", 371, 22.2, 29.5, 22.8, 2.163, 43.9, 115.4, 26, 56, 41, 5977, 60.9, 3.52, 19.0, "2014-03-10_14.51.03"),
        ]),
}

# Table 3.2 (printed p. 55): (Ra um, Rpc peaks/cm) of the rolls, as printed there
TAB_3_2 = {  # after coil: (top Ra, top Rpc, bottom Ra, bottom Rpc)
    2: (0.618, 89, 0.614, 103), 5: (0.617, 92, 0.651, 103), 11: (0.563, 75, 0.577, 73),
    12: (0.563, 83, 0.569, 72), 14: (0.543, 67, 0.535, 71)}
ROLL_COIL = {"5B": 5, "6": 5, "10B": 11, "11": 11}
# Table 3.4 (printed p. 57): strip Ra um, Rz, Rmax, Rt, Rpc, Rsk
TAB_3_4 = {"coil 2 (S1)": (1.505, 9.653, 12.09, 12.50, 75, -0.09),
           "coil 4 (S2)": (0.101, 1.136, 1.360, 1.481, 0, -2.38)}

# Table 3.3 (printed p. 56)
STRIP = {
    "S1": dict(grade="DD14 Ti grade steel, after hot rolling (EN 10111)", t_in_mm=2.8, w_mm=100.0,
               ludwik=(263.0, 338.0, 0.356), smatch=(451.0, 152.0, 0.3, 9.13, 0.0)),
    "S2": dict(grade="DC06 aluminium-killed steel, after cold rolling (EN 10130)", t_in_mm=0.75,
               w_mm=75.0, ludwik=(776.0, 147.0, 1.52), smatch=(757.0, 156.0, 0.0, 0.0, 0.0)),
}
# Table 3.5 (printed p. 58): A1 C, A2 1/MPa, b1 1/MPa, b2, C1, C2 C, eta_g MPa.s, Tg(0) C
OIL = {"L1": (102.77, 0.000226, 0.00573, -0.547, 15.95, 26.98, 1e6, -73.16),
       "L3": (49.64, 0.000365, 0.00578, -0.565, 16.11, 26.00, 1e6, -85.96)}

# model input tables of the thesis that repeat one row of each test (t_out, sig_in, sig_out, v mm/s)
MODEL_ROWS = {"5B": ("Tab. 5.1/5.4, Test 5B-4", 0.584, 122.0, 184.3, 3291),
              "6": ("Tab. 5.7, Test 6-3", 2.146, 36.6, 120.3, 3297),
              "11": ("Tab. 5.8, Test 11-3", 2.146, 37.2, 118.7, 3295),
              "10B": ("Tab. P.1, Test 10B-4", 0.579, 120.0, 184.8, 3297)}

FAIL = []


def check(ok, msg):
    if not ok:
        FAIL.append(msg)
    return ok


def half_ulp(x):
    """Half of the last printed digit of a number given as a Python literal."""
    s = repr(x)
    return 0.5 * 10 ** (-len(s.split(".")[1])) if "." in s else 0.5


# ---------------------------------------------------------------- A: text layer
ROW = re.compile(r"^\s*(Yes|No|Almost)\s*(\([^)]*\))?\s+(.*)$")
FILE = re.compile(r"\d{4}-\d\d-\d\d_\d\d\.\d\d\.\d\d")
SEC = re.compile(r"^E\.(\d+)\s+Test (\S+) - (.*)$")


def parse_appendix(text):
    """All 'other measurements' rows of appendix E per test, from the text layer."""
    out, cur, in_e = {}, None, False
    for line in text.splitlines():
        m = SEC.match(line.strip())
        if m and "Rolling speed . ." not in line and ". . ." not in line:
            cur = m.group(2)
            out[cur] = dict(title=m.group(3).strip(), rows=[], lub=[])
            in_e = True
            continue
        if not in_e or cur is None:
            continue
        if line.startswith("Appendix F"):
            break
        m = ROW.match(line)
        if m:
            nums = re.findall(r"-?\d+(?:\.\d+)?", FILE.sub("", m.group(3)))
            if len(nums) == 14:
                out[cur]["rows"].append((m.group(1), bool(m.group(2)), [float(n) for n in nums]))
    return out


def check_text_layer(parsed):
    print("A  transcription against the PDF text layer")
    for tid, t in TESTS.items():
        got = parsed[tid]["rows"]
        check(len(got) == len(t["rows"]), f"A {tid}: row count {len(got)} vs {len(t['rows'])}")
        nbad = 0
        for mine, (flag, qual, nums) in zip(t["rows"], got):
            if not mine[0].startswith(flag) or [float(x) for x in mine[1:15]] != nums:
                nbad += 1
        check(nbad == 0, f"A {tid}: {nbad} rows differ from the text layer")
        print(f"   test {tid:3s}: {len(got)} rows in the text layer, {nbad} differ from the transcription")


# ---------------------------------------------------------------- B: derived columns
def check_derived():
    print("B  derived columns of appendix E recomputed (Eq. E.6-E.11)")
    for tid, t in TESTS.items():
        worst = dict(v=0.0, t=0.0, r=0.0, T=0.0, F=0.0)
        for row in t["rows"]:
            d = dict(zip(COLS, row[1:15]))
            # m/min from mm/s
            dv = abs(d["v_mm_s"] * 0.06 - d["v_m_min"])
            check(dv <= 0.05 + 0.5 * 0.06 + 1e-9, f"B {tid} v {d['v_m_min']}: {dv:.3f}")
            # t_out = t_in / (1 + e_x)   (E.7), interval from rounding of e_x
            lo = t["t_in_mm"] / (1 + (d["ex_pct"] + 0.05) / 100)
            hi = t["t_in_mm"] / (1 + (d["ex_pct"] - 0.05) / 100)
            dt = max(0.0, lo - 0.0005 - d["t_out_mm"], d["t_out_mm"] - hi - 0.0005)
            check(dt <= 1e-9, f"B {tid} t_out {d['t_out_mm']} outside [{lo:.4f},{hi:.4f}]")
            # r = (t_in - t_out)/t_in  (E.8) = e_x/(1+e_x)
            r_calc = 100 * (1 - 1 / (1 + d["ex_pct"] / 100))
            dr = abs(r_calc - d["r_pct"])
            check(dr <= 0.05 + 0.04, f"B {tid} r {d['r_pct']} vs {r_calc:.2f}")
            # mean T (E.10)
            dT = abs((d["T_in_C"] + d["T_out_C"]) / 2 - d["T_mean_C"])
            check(dT <= 1.0, f"B {tid} T_mean {d['T_mean_C']}")
            # F_r = g L_r / w (E.11), L_r in t
            F_calc = G * d["L_r_t"] * 1000 / t["w_mm"]
            dF = abs(F_calc - d["F_r_N_mm"])
            check(dF <= 0.5 + G * 0.05 * 1000 / t["w_mm"], f"B {tid} F_r {d['F_r_N_mm']} vs {F_calc:.0f}")
            for k, v in zip("vtrTF", (dv, abs(d["t_out_mm"] - t["t_in_mm"] / (1 + d["ex_pct"] / 100)),
                                      dr, dT, dF)):
                worst[k] = max(worst[k], v)
        print(f"   test {tid:3s}: max |dev|  v {worst['v']:.3f} m/min   t_out {worst['t']:.4f} mm   "
              f"r {worst['r']:.3f} %-pt   T_mean {worst['T']:.1f} C   F_r {worst['F']:.1f} N/mm")


# ---------------------------------------------------------------- C: roughness
def check_roughness():
    print("C  roughness conversions (Eq. E.1-E.5, 2.14) and Table 3.2 labels")
    for tid, t in TESTS.items():
        ra_t, ra_b, ra_s, rq_rT, rq_sT, rqT, rq_rC, rq_sC, rqC, pc_t, pc_b, pc_s, pc, l = t["rough"]
        ra_r = (ra_t + ra_b) / 2
        kT, kC = 2 / math.sqrt(3), 128 / 105
        calc = (kT * ra_r, kT * ra_s, math.hypot(kT * ra_r, kT * ra_s),
                kC * ra_r, kC * ra_s, math.hypot(kC * ra_r, kC * ra_s))
        for c, p, name in zip(calc, (rq_rT, rq_sT, rqT, rq_rC, rq_sC, rqC),
                              ("Rq_r(T)", "Rq_s(T)", "Rq(T)", "Rq_r(C)", "Rq_s(C)", "Rq(C)")):
            check(abs(c - p) <= 0.0015, f"C {tid} {name}: printed {p}, computed {c:.4f}")
        pc_r = (pc_t + pc_b) / 2
        pc_calc = (pc_r ** 2 + pc_s ** 2) / (pc_r + pc_s)
        check(abs(pc_calc - pc) <= 0.06, f"C {tid} Rpc: printed {pc}, computed {pc_calc:.2f}")
        l_calc = 1e4 / (2 * pc_calc)          # um, Rpc in peaks/cm
        check(abs(l_calc - l) <= 0.02, f"C {tid} l: printed {l}, computed {l_calc:.2f}")
        top_ra, top_pc, bot_ra, bot_pc = TAB_3_2[ROLL_COIL[tid]]
        same = (top_ra, top_pc, bot_ra, bot_pc) == (ra_t, pc_t, ra_b, pc_b)
        swapped = (top_ra, top_pc, bot_ra, bot_pc) == (ra_b, pc_b, ra_t, pc_t)
        print(f"   test {tid:3s}: conversions reproduce the printed values; top/bottom labels against "
              f"Table 3.2 (after coil {ROLL_COIL[tid]}): {'same' if same else 'SWAPPED' if swapped else 'DIFFERENT'}")
        check(same or swapped, f"C {tid}: roll roughness not found in Table 3.2")
        coil = "coil 2 (S1)" if t["material"] == "S1" else "coil 4 (S2)"
        check(TAB_3_4[coil][0] == ra_s and TAB_3_4[coil][4] == pc_s, f"C {tid}: strip roughness vs Table 3.4")


# ---------------------------------------------------------------- D: numbers in the text
def check_text_numbers():
    print("D  numbers quoted in the thesis text")
    r5 = [dict(zip(COLS, r[1:15])) for r in TESTS["5B"]["rows"][:7]]
    m_in = sum(r["sig_in_MPa"] for r in r5) / 7
    m_out = sum(r["sig_out_MPa"] for r in r5) / 7
    t30 = 0.75 / 1.30
    print(f"   Sec. 5.3.2.1 (5B, first data file, 7 rows): mean sigma_in {m_in:.1f} (printed 118.1), "
          f"mean sigma_out {m_out:.1f} (printed 187.0), t_out at 30 % {t30:.3f} (printed 0.577)")
    check(abs(m_in - 118.1) < 0.06 and abs(m_out - 187.0) < 0.06 and abs(t30 - 0.577) < 0.0006, "D means 5B")
    for tid, (where, t_out, s_in, s_out, v) in MODEL_ROWS.items():
        hit = [r for r in TESTS[tid]["rows"] if r[1] == v]
        ok = len(hit) == 1 and (hit[0][5], hit[0][6], hit[0][7]) == (t_out, s_in, s_out)
        check(ok, f"D {where}")
        print(f"   {where}: t_out {t_out} mm, sigma_in {s_in}, sigma_out {s_out} MPa, v {v} mm/s "
              f"-> {'equal to the appendix row' if ok else 'MISMATCH'}")
    print(f"   Chap. 5 footnote 1: (7511-7281)/7511 = {(7511 - 7281) / 7511 * 100:.1f} % (printed 3 %), "
          f"(4.59-4.22)/4.59 = {(4.59 - 4.22) / 4.59 * 100:.1f} % (printed 8 %)")
    print(f"   R0 = 391/2 = {391 / 2} mm (Tab. 5.1 prints 195.5)")


# ---------------------------------------------------------------- E: repository transcription
def check_repo(path):
    print("E  repository transcription (tr_checks.py) against the thesis rows")
    src = open(path, encoding="utf-8").read()
    for name, tid in (("T5B", "5B"), ("T10B", "10B"), ("T6", "6"), ("T11", "11")):
        m = re.search(r"^" + name + r"\s*=\s*(\[.*?\])\s*$", src, re.S | re.M)
        repo = ast.literal_eval(m.group(1))
        thesis = {(r[2], r[11], r[13]): r for r in TESTS[tid]["rows"]}
        missing = [p for p in repo if tuple(p) not in thesis]
        extra = [r for k, r in thesis.items() if list(k) not in [list(p) for p in repo]]
        print(f"   {name}: {len(repo)} points in the repository, {len(missing)} not found in the thesis; "
              f"{len(extra)} thesis rows not in the repository")
        for r in extra:
            print(f"        thesis row not in repository: {r[0]}, {r[2]} m/min, {r[11]} N/mm, {r[13]} %, "
                  f"file {r[15]}")
        check(not missing, f"E {name}: repository points not in the thesis: {missing}")


# ---------------------------------------------------------------- F: computed quantities
def wlf_eta_Pa_s(oil, p_MPa, T_C):
    """Eq. 3.4 with Table 3.5; eta_g = 1e6 MPa.s = 1e12 Pa.s (Eq. 4.195)."""
    A1, A2, b1, b2, C1, C2, eta_g, Tg0 = OIL[oil]
    Tg = Tg0 + A1 * math.log(1 + A2 * p_MPa)
    F = (1 + b1 * p_MPa) ** b2
    x = (T_C - Tg) * F
    return eta_g * 1e6 * 10 ** (-C1 * x / (C2 + x))


def ludwik_mean_MPa(mat, t_in, t_out):
    """Mean of sigma_Y = A + B eps^n over the pass, eps = 2/sqrt(3) ln(t_in/t) (Eq. 3.1, 3.3)."""
    A, B, n = STRIP[mat]["ludwik"]
    e1 = 2 / math.sqrt(3) * math.log(t_in / t_out)
    return A + B * e1 ** n / (n + 1), A + B * e1 ** n, e1


def point_record(t, row):
    d = dict(zip(COLS, row[1:15]))
    w, t_in, R = t["w_mm"] * 1e-3, t["t_in_mm"] * 1e-3, R0_MM * 1e-3
    v = d["v_mm_s"] * 1e-3
    t_out = d["t_out_mm"] * 1e-3
    s_in, s_out = d["sig_in_MPa"] * 1e6, d["sig_out_MPa"] * 1e6
    M_w = d["M_r_kN"] * 1e3                    # N.m per m of strip width, per roll
    F_w = d["F_r_N_mm"] * 1e3                  # N/m
    T_in_force, T_out_force = s_in * t_in * w, s_out * t_out * w
    lever = (M_w + R * (s_out * t_out - s_in * t_in) / 2) / F_w
    L_arc = math.sqrt(R * (t_in - t_out))
    return {
        "steady_flag_as_printed": row[0],
        "data_file": row[15],
        "roll_speed_m_s": round(v, 6),
        "roll_speed_m_min_as_printed": d["v_m_min"],
        "elongation": round(d["ex_pct"] / 100, 6),
        "reduction": round(d["r_pct"] / 100, 6),
        "exit_thickness_m": round(t_out, 9),
        "entry_tension_stress_Pa": round(s_in),
        "exit_tension_stress_Pa": round(s_out),
        "strip_entry_temperature_degC": d["T_in_C"],
        "strip_exit_temperature_degC": d["T_out_C"],
        "strip_mean_temperature_degC": d["T_mean_C"],
        "roll_force_per_width_N_per_m": round(F_w),
        "rolling_load_mass_kg": round(d["L_r_t"] * 1000),
        "forward_slip": round(d["s_f_pct"] / 100, 6),
        "torque_per_roll_per_strip_width_N": round(M_w),
        "computed_not_printed": {
            "entry_tension_force_N": round(T_in_force, 1),
            "exit_tension_force_N": round(T_out_force, 1),
            "rolling_load_N": round(G * d["L_r_t"] * 1000),
            "torque_per_roll_N_m": round(M_w * w, 1),
            "torque_both_rolls_N_m": round(2 * M_w * w, 1),
            "roll_drive_power_both_rolls_W": round(2 * M_w * w * v / R),
            "lever_arm_m": round(lever, 6),
            "lever_arm_over_undeformed_arc": round(lever / L_arc, 3),
        },
    }


def build(out_path):
    na = lambda reason: {"value": None, "reason": reason}
    doc = {
        "source_id": "TR-BOE20",
        "reference": "Boemer D. (2020) Numerical modeling of friction in lubricated cold rolling, "
                     "PhD thesis, University of Liege; Sec. 3.1, appendix E, Tab. 5.1/5.4/5.7/5.8/P.1",
        "url": "https://orbi.uliege.be/handle/2268/245441",
        "read_status": "FT (text layer of the repository PDF; page 408 also checked as an image)",
        "units": "SI; temperatures in degC; field names carry the unit",
        "frames": {
            "roll_speed": "mean peripheral speed of top and bottom roll (Eq. E.6)",
            "exit_thickness": "NOT gauged: t_in/(1+elongation), Eq. E.7; elongation is the recorded channel",
            "tension_stress": "tension load / (thickness x width), Eq. E.9; entry on t_in, exit on t_out; "
                              "one width per coil is printed",
            "roll_force_per_width": "g x rolling load [t] / strip width, Eq. E.11, g = 9.81",
            "forward_slip": "(v_out - v_r)/v_r, Eq. 2.5; recorded channel of the mill control system",
            "torque": "mean of top-roll and bottom-roll torque (sign corrected) divided by strip width: "
                      "per ONE roll, per metre of STRIP width; N.m/m = N. Sensor position (spindle or "
                      "motor) not printed",
            "computed_not_printed": "derived here from the printed values, nominal roll radius 0.1955 m",
        },
        "mill": {
            "type": "semi-industrial pilot mill, single stand, two-high configuration",
            "work_roll_diameter_m": 0.391,
            "work_roll_radius_m": 0.1955,
            "barrel_width_m": 0.300,
            "load_capacity_N": 1.96e6,
            "max_rolling_speed_m_s": 25.0,
            "roll_gap_range_m": [0.05e-3, 4e-3],
            "strip_width_range_m": [0.050, 0.200],
            "mill_drive_power_W": 300e3,
            "coiler_power_each_W": 110e3,
            "tension_bridle_power_each_W": 70e3,
            "strip_angle_at_entry_deg": 0.7,
            "tension_by": "tension bridles between coiler/uncoiler and stand; load by hydraulic screw",
            "roll_youngs_modulus_Pa": {"value": 210e9, "reason": "NOT measured: 'classical values of "
                                       "steel' assumed by the author in the model tables (Sec. 5.2.1)"},
            "roll_poisson_ratio": {"value": 0.3, "reason": "assumed by the author, as above"},
            "roll_material": na("not printed"),
            "mill_modulus": na("not printed"),
        },
        "strip_materials": {},
        "lubricants": {},
        "measurement": {
            "channels_recorded": ["time s", "front tension load t", "back tension load t",
                                  "elongation %", "forward slip %", "rolling load t",
                                  "top roll peripheral speed m/min", "bottom roll peripheral speed m/min",
                                  "top roll torque N.m", "bottom roll torque N.m",
                                  "strip entry temperature degC", "strip exit temperature degC"],
            "forward_slip_method": na("not printed: listed only as a recorded channel of the mill "
                                      "control system; sensor and method are in the cited campaign "
                                      "documents (thesis refs [150], [188]), not read"),
            "stated_uncertainties": na("none printed for any channel"),
            "reproducibility_as_printed": "Chap. 5 footnote 1: Test 4B against Test 5A at 400 m/min, "
                                          "nominally identical: 3 % in force, 8 % in forward slip",
            "steady_flag": "judged by eye from the time plots; 'subjective and debatable' (app. E)",
        },
        "tests": [],
    }
    for name, s in STRIP.items():
        A, B, n = s["ludwik"]
        sA, sB, sC, sD, sE = s["smatch"]
        doc["strip_materials"][name] = {
            "grade_as_printed": s["grade"],
            "entry_thickness_m": s["t_in_mm"] * 1e-3,
            "width_m": s["w_mm"] * 1e-3,
            "flow_curve_ludwik": {"equation": "sigma_Y = A + B * eps_p**n   (Eq. 3.3)",
                                  "A_Pa": A * 1e6, "B_Pa": B * 1e6, "n": n},
            "flow_curve_smatch": {"equation": "sigma_Y = (A + B*eps_p)*(1 - C*exp(-D*eps_p)) + E   (Eq. 3.2)",
                                  "A_Pa": sA * 1e6, "B_Pa": sB * 1e6, "C": sC, "D": sD, "E_Pa": sE * 1e6},
            "strain_definition": "eps = 2/sqrt(3) * ln(t_in/t_s)   (Eq. 3.1), from the coil thickness as "
                                 "delivered to the pilot mill; prior strain 0 in the model tables",
            "flow_curve_test": "plane-strain compression at about 0.02 1/s",
            "strain_rate_term": na("not measured ('Thermo-viscoplastic effects were unfortunately not "
                                   "measured'); the author's fitted model values are under "
                                   "author_model_calibration"),
            "youngs_modulus_Pa": {"value": 210e9, "reason": "assumed by the author (classical steel values)"},
            "poisson_ratio": {"value": 0.3, "reason": "assumed by the author"},
            "density_kg_m3": {"value": 7850.0, "reason": "standard value chosen by the author"},
            "specific_heat_J_kg_K": {"value": 500.0, "reason": "standard value chosen by the author"},
            "temper_or_prior_strain": na("not printed beyond 'after hot rolling' (S1) / 'after cold "
                                         "rolling' (S2); yield values 'measured during the rolling "
                                         "process and not after the final heat treatment'"),
        }
    for name, c in OIL.items():
        doc["lubricants"][name] = {
            "product_name": na("not printed (oils are called L1, L2, L3)"),
            "viscosity_law": "log10(eta) = log10(eta_g) - C1*(T - Tg(p))*F(p) / (C2 + (T - Tg(p))*F(p)); "
                             "Tg(p) = Tg0 + A1*ln(1 + A2*p); F(p) = (1 + b1*p)**b2   (Eq. 3.4), p in MPa, T in degC",
            "A1_degC": c[0], "A2_per_Pa": c[1] * 1e-6, "b1_per_Pa": c[2] * 1e-6, "b2": c[3],
            "C1": c[4], "C2_degC": c[5], "eta_g_Pa_s": 1e12, "Tg0_degC": c[7],
            "viscosity_at_stated_temperatures": na("no single values printed; only the law and Fig. 3.5"),
            "pressure_viscosity_coefficient": na("not printed; only the law"),
            "density_kg_m3_at_20degC": 910.0,
            "solidification_as_printed": {"L1": "above 200 MPa at 40 C, above 600 MPa at 75 C",
                                          "L3": "above 200 MPa at 40 C, above 500 MPa at 75 C"}[name],
            "computed_not_printed": {
                "eta_Pa_s_at_p0": {f"{T}degC": round(wlf_eta_Pa_s(name, 0.0, T), 5) for T in (40, 60, 75, 110)},
                "tangent_pressure_coefficient_per_Pa_at_p0": {
                    f"{T}degC": float(f"{(math.log(wlf_eta_Pa_s(name, 1.0, T)) - math.log(wlf_eta_Pa_s(name, 0.0, T))) / 1e6:.3e}")
                    for T in (40, 60, 75)},
            },
        }
    calib = {
        "5B": {"where": "Tab. 5.4 (Test 5B-4)", "mu_C_boundary": 0.11, "thermal_softening_m": 0.65,
               "viscoplasticity": "off", "oil_temperature_degC": 65},
        "10B": {"where": "Tab. P.1 (Test 10B-4)", "mu_C_boundary": 0.11, "thermal_softening_m": 0.65,
                "viscoplasticity": "off", "oil_temperature_degC": 65},
        "6": {"where": "Sec. 5.4.3 text (Tab. 5.7 prints the start set: mu_C 0.11, both off)",
              "mu_C_boundary": 0.08, "thermal_softening_m": 0.48, "viscoplasticity_eta_s": 0.06,
              "oil_temperature_degC": 60},
        "11": {"where": "Tab. 5.8 (Test 11-3)", "mu_C_boundary": 0.08, "thermal_softening_m": 0.48,
               "viscoplasticity_eta_s": 0.06, "oil_temperature_degC": 60},
    }
    for tid, t in TESTS.items():
        ra_t, ra_b, ra_s, rq_rT, rq_sT, rqT, rq_rC, rq_sC, rqC, pc_t, pc_b, pc_s, pc, l = t["rough"]
        rec = {
            "test_id": tid,
            "source": f"appendix {t['section']}, Tables {', '.join(t['tables'])}, printed page "
                      f"{t['printed_page']} (PDF page {t['pdf_page']})",
            "coil_number": t["coil"],
            "strip_material": t["material"],
            "entry_thickness_m": t["t_in_mm"] * 1e-3,
            "strip_width_m": t["w_mm"] * 1e-3,
            "work_roll_radius_m": R0_MM * 1e-3,
            "lubricant": t["lubricant"],
            "lubrication_as_printed": t["lubrication"],
            "application": "pure (neat) oil by the direct-application ('flexible lubrication') nozzles; "
                           "no recirculated emulsion",
            "oil_temperature_degC": t["T_oil_C"],
            "oil_flow_rate": na("not printed"),
            "roughness": {
                "note": t["rough_note"] + "; assigned from the nearest measurement, not measured in this test",
                "Ra_roll_top_m_as_printed": ra_t * 1e-6, "Ra_roll_bottom_m_as_printed": ra_b * 1e-6,
                "Ra_strip_m": ra_s * 1e-6,
                "Rq_roll_m_triangular": rq_rT * 1e-6, "Rq_strip_m_triangular": rq_sT * 1e-6,
                "Rq_composite_m_triangular": rqT * 1e-6,
                "Rq_roll_m_christensen": rq_rC * 1e-6, "Rq_strip_m_christensen": rq_sC * 1e-6,
                "Rq_composite_m_christensen": rqC * 1e-6,
                "peak_count_roll_top_per_m": pc_t * 100, "peak_count_roll_bottom_per_m": pc_b * 100,
                "peak_count_strip_per_m": pc_s * 100, "peak_count_composite_per_m": pc * 100,
                "asperity_half_spacing_m": l * 1e-6,
                "top_bottom_labels": "as printed in appendix E; Table 3.2 prints the same pair with top "
                                     "and bottom exchanged for this roll measurement",
            },
            "exit_gauge_measured": na("not measured; exit thickness is computed from the elongation"),
            "motor_power": na("not printed; only roll torque"),
            "roll_temperature": na("not printed"),
            "author_model_calibration": dict(calib[tid], note="fitted by the thesis author to these "
                                             "tests with his mixed-lubrication model; NOT measured"),
            "points": [point_record(t, r) for r in t["rows"]],
        }
        doc["tests"].append(rec)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1, ensure_ascii=True)
        f.write("\n")
    return doc


def print_computed(doc):
    print("F  [computed, not printed]")
    for rec in doc["tests"]:
        pts = rec["points"]
        t_in = rec["entry_thickness_m"]
        si = [p["entry_tension_stress_Pa"] / 1e6 for p in pts]
        so = [p["exit_tension_stress_Pa"] / 1e6 for p in pts]
        print(f"   test {rec['test_id']:3s}: sigma_in {min(si):.1f}-{max(si):.1f} MPa (mean {sum(si)/len(si):.1f}), "
              f"sigma_out {min(so):.1f}-{max(so):.1f} MPa (mean {sum(so)/len(so):.1f}), "
              f"t_out {min(p['exit_thickness_m'] for p in pts)*1e3:.3f}-{max(p['exit_thickness_m'] for p in pts)*1e3:.3f} mm")
        for p in pts:
            c = p["computed_not_printed"]
            sm, se, e1 = ludwik_mean_MPa(rec["strip_material"], t_in * 1e3, p["exit_thickness_m"] * 1e3)
            print(f"        {p['roll_speed_m_min_as_printed']:6.1f} m/min  T_in {c['entry_tension_force_N']:7.0f} N  "
                  f"T_out {c['exit_tension_force_N']:7.0f} N  M/roll {c['torque_per_roll_N_m']:6.0f} N.m  "
                  f"P(2 rolls) {c['roll_drive_power_both_rolls_W']/1e3:6.1f} kW  lever/arc {c['lever_arm_over_undeformed_arc']:.2f}  "
                  f"mean Ludwik {sm:5.1f} MPa (eps1 {e1:.3f})")
        check(max(p["computed_not_printed"]["roll_drive_power_both_rolls_W"] for p in pts) < 300e3,
              f"F {rec['test_id']}: drive power above the printed 300 kW")
    for name, lub in doc["lubricants"].items():
        c = lub["computed_not_printed"]
        print(f"   oil {name}: eta(p=0) Pa.s {c['eta_Pa_s_at_p0']}; tangent pressure coefficient 1/Pa "
              f"{c['tangent_pressure_coefficient_per_Pa_at_p0']}")


def test_overview(parsed):
    print("G  all tests of appendix E (from the text layer): rows, speed range, elongation range")
    for tid, t in parsed.items():
        rows = t["rows"]
        v = [r[2][1] for r in rows]
        e = [r[2][2] for r in rows]
        steady = sum(1 for r in rows if r[0] == "Yes" and not r[1])
        print(f"   {tid:4s} {t['title'][:44]:44s} rows {len(rows):2d} (steady {steady:2d})  "
              f"v {min(v):7.1f}-{max(v):7.1f} m/min  e_x {min(e):4.1f}-{max(e):4.1f} %")


def main():
    text_path, repo_path, out_path = sys.argv[1:4]
    parsed = parse_appendix(open(text_path, encoding="utf-8").read())
    check_text_layer(parsed)
    check_derived()
    check_roughness()
    check_text_numbers()
    check_repo(repo_path)
    doc = build(out_path)
    print_computed(doc)
    test_overview(parsed)
    print()
    print("MISMATCHES:", len(FAIL))
    for f in FAIL:
        print("  ", f)
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
