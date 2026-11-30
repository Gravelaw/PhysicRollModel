"""Scan byte-range samples of the D4ASCR CSV (Zenodo 10685675) for speed changes.

Usage: python3 -I scripts/d4ascr_speed_scan.py downloads/d4ascr/part_*.csv
Each part is a byte range of data_all.csv; the first and last (partial) lines are dropped.
Standard library only. The files are read as text; nothing in them is executed.
"""
import sys

COLS = ("Export_speed,Pressure,Working_bending_force_1,Working_bending_force_2,"
        "Medium_bending_force_1,Medium_bending_force_2,Shift_position_1,Shift_position_2,"
        "Entry_thickness_deviation,Entry_tension,Medium_tension,Output_tension,"
        "Absolute_position_1,Absolute_position_2,Rolling_force_1,Rolling_force_2,"
        "Thickness_deviation_1,Thickness_deviation_2,Pre_Thickness_deviation_1,"
        "Pre_Thickness_deviation_2").split(",")


def rows(path):
    with open(path, "r", errors="replace") as fh:
        lines = fh.read().split("\n")
    for ln in lines[1:-1]:
        p = ln.split(",")
        if len(p) != len(COLS):
            continue
        try:
            yield [float(x) for x in p]
        except ValueError:
            continue


def main(paths):
    total = 0
    for path in paths:
        r = list(rows(path))
        if not r:
            print(path, "no rows")
            continue
        total += len(r)
        v = [x[0] for x in r]
        dv = [abs(v[i + 1] - v[i]) for i in range(len(v) - 1)]
        changed = sum(1 for d in dv if d > 1e-9)
        big = sum(1 for d in dv if d > 0.05)
        runs = 1 + changed
        levels = sorted(set(round(x, 3) for x in v))
        f1 = [x[14] for x in r]
        t_in = [x[9] for x in r]
        print("%s rows=%d speed min=%.3f max=%.3f distinct=%d changes=%d (%.2f %%) "
              "jumps>0.05=%d  F1 %.0f..%.0f  entry tension %.0f..%.0f"
              % (path.split("/")[-1], len(r), min(v), max(v), len(levels), changed,
                 100.0 * changed / max(1, len(dv)), big, min(f1), max(f1), min(t_in), max(t_in)))
        # longest monotone run of speed (a ramp, if rows are consecutive in time)
        best = cur = 0
        sign = 0
        for i in range(len(v) - 1):
            d = v[i + 1] - v[i]
            s = (d > 1e-9) - (d < -1e-9)
            if s != 0 and s == sign:
                cur += 1
            elif s != 0:
                sign, cur = s, 1
            else:
                sign, cur = 0, 0
            best = max(best, cur)
        print("    longest strictly monotone speed run: %d rows; lowest 5 speed levels: %s"
              % (best, levels[:5]))
    print("rows scanned:", total)


if __name__ == "__main__":
    main(sys.argv[1:])
