"""Arithmetic behind the [computed] values of product-requirements-strip.md."""
import math

def red(a, b):
    return 100.0 * (1.0 - b / a)

def mean_per_pass(a, b, n):
    return 100.0 * (1.0 - (b / a) ** (1.0 / n))

def i_units(h_mm, l_mm):
    # sinusoidal wave: I = (pi*H/(2L))^2 * 1e5
    return (math.pi * h_mm / (2.0 * l_mm)) ** 2 * 1e5

print("can end route (PQS-MOR13): 2.7->0.77 %.1f %%, mean of 2 passes %.1f %%" % (red(2.7, 0.77), mean_per_pass(2.7, 0.77, 2)))
print("  0.77->0.27 %.1f %%, mean of 2 passes %.1f %%, of 3 passes %.1f %%" % (red(0.77, 0.27), mean_per_pass(0.77, 0.27, 2), mean_per_pass(0.77, 0.27, 3)))
print("  total 2.7->0.27 %.1f %%; true strain %.2f" % (red(2.7, 0.27), math.log(2.7 / 0.27)))
print("can body (PQS-HUM04): 2.5->0.3 %.1f %%; mean of 3 stands %.1f %%; 87 %% from 0.3 mm gives hot band %.2f mm" % (red(2.5, 0.3), mean_per_pass(2.5, 0.3, 3), 0.3 / 0.13))
print("can body (PQS-WIN99): 0.25 mm final, 3 stands at 60 %% max: thickest entry %.2f mm" % (0.25 / 0.4 ** 3))
print("brazing sheet (PQS-KRO24): 6->0.3 %.1f %%, mean of 6 passes %.1f %%; 6->0.8 %.1f %%; 0.8->0.3 %.1f %%" % (red(6, 0.3), mean_per_pass(6, 0.3, 6), red(6, 0.8), red(0.8, 0.3)))
for a, b in ((7.07, 4.2), (4.2, 2.8), (2.8, 1.9)):
    print("transformer (PQS-TRV): %.2f->%.2f %.1f %%" % (a, b, red(a, b)))
print("closure (PQS-CLV): 0.43->0.21 %.1f %%; 6.25->3.8 %.1f %%; 3.8->0.43 %.1f %%" % (red(0.43, 0.21), red(6.25, 3.8), red(3.8, 0.43)))
print("fin (PQS-JIN18): final 0.07 mm at 20/30/40/50 %%: entry", ["%.4f" % (0.07 / (1 - r)) for r in (0.2, 0.3, 0.4, 0.5)])
print("Kaiser: 0.0002 in = %.2f um; 0.0003 in = %.2f um; 0.125 in = %.2f mm; 0.002 in = %.3f mm" % (0.0002 * 25400, 0.0003 * 25400, 0.125 * 25.4, 0.002 * 25.4))
print("  reoil 16, 25 mg/ft2 = %.0f, %.0f mg/m2; DOS 0.8+-0.4 mg/ft2 = %.1f +- %.1f mg/m2; A272 5-20 mg/ft2 = %.0f-%.0f mg/m2" % (16 * 10.764, 25 * 10.764, 0.8 * 10.764, 0.4 * 10.764, 5 * 10.764, 20 * 10.764))
print("  YS 37-43 ksi = %.0f-%.0f MPa; baked 35 ksi = %.0f MPa; 40 ksi = %.0f MPa" % (37 * 6.895, 43 * 6.895, 35 * 6.895, 40 * 6.895))
print("  closure 3105-H19 34-37.5 ksi = %.0f-%.0f MPa; 3105-H25 24-32 = %.0f-%.0f; 5352-H26 38-43 = %.0f-%.0f" % (34 * 6.895, 37.5 * 6.895, 24 * 6.895, 32 * 6.895, 38 * 6.895, 43 * 6.895))
print("  end 5182-H19 bare UTS 49 ksi = %.0f MPa; TYS 42.5-49.5 = %.0f-%.0f" % (49 * 6.895, 42.5 * 6.895, 49.5 * 6.895))
for ms in (34.0, 34.5, 35.4, 35.8, 34.7):
    print("EN 14121: %.1f MS/m = %.1f %% IACS" % (ms, ms / 58.0 * 100))
print("I-units, sinusoid:")
print("  litho GB/T 32183: H 2 mm, 3 waves/m (L 333 mm): %.1f I" % i_units(2, 1000 / 3))
print("  can end GB/T 40319: H 3 mm, 3 waves/m: %.1f I" % i_units(3, 1000 / 3))
print("  can body GB/T 40319: edge H 6 mm, 6 waves/m (L 167 mm): %.0f I; centre H 12 mm: %.0f I" % (i_units(6, 1000 / 6), i_units(12, 1000 / 6)))
print("  Kaiser buckle height/length 1 %%: %.1f I" % i_units(1, 100))
print("  closure YS/T 91: H 2 mm, 3 waves/m: %.1f I; H 3 mm, 4 waves/m (L 250): %.1f I" % (i_units(2, 1000 / 3), i_units(3, 250)))
print("  10 I as wave height at L 333 mm: %.2f mm; 6 I: %.2f mm" % (2 * (1000 / 3) / math.pi * math.sqrt(10e-5), 2 * (1000 / 3) / math.pi * math.sqrt(6e-5)))
print("thickness tolerance as %%: +-5 um on 0.265 mm = %.1f %%; +-3 um = %.1f %%; +-5 um on 0.20 = %.1f %%; +-4 um on 0.095 = %.1f %%; +-6 um on 0.27 = %.1f %%; +-0.03 mm on 0.25 = %.0f %%" % (0.5 / 0.265, 0.3 / 0.265, 0.5 / 0.2, 0.4 / 0.095, 0.6 / 0.27, 3 / 0.25))
print("clad: 10 %% +-2 points on 0.25 mm = %.0f +- %.0f um; 10 %% +-2 on 0.08 mm = %.0f +- %.1f um" % (25, 5, 8, 1.6))
print("can end hot finishing (PQS-MOR13): 23->2.7 %.1f %%" % red(23, 2.7))
