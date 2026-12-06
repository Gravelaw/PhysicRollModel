import csv, sys
rows = list(csv.DictReader(open(sys.argv[1])))
L = {round(float(r['pressure_mpa']), 2): float(r['radial_modulus_mpa']) for r in rows if r['series'].startswith('loading')}
U = {round(float(r['pressure_mpa']), 2): float(r['radial_modulus_mpa']) for r in rows if r['series'].startswith('unloading')}
D = [(float(r['pressure_mpa']), float(r['radial_modulus_mpa']), r['note']) for r in rows if r['series'].startswith('extenso')]
fits = {'relative fit K2 76.45 K1 0.4990': (76.45, 0.4990), 'least squares K2 73.14 K1 0.6099': (73.14, 0.6099), 'by eye K2 75 K1 0.4667': (75.0, 35 / 75)}
for p in (0.4, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 3.8):
    s = f'P {p}: digitised {L[p]:.1f}'
    for k, (k2, k1) in fits.items():
        v = k2 * (p + k1)
        s += f'; {k.split()[0]} {v:.1f} ({(v / L[p] - 1) * 100:+.1f} %)'
    print(s)
print('counts', len(L), len(U), len(D))
for p in sorted(U):
    k2, k1 = fits['relative fit K2 76.45 K1 0.4990']
    print(f'unloading {p}: {U[p]:.0f} MPa, ratio to the loading fit {U[p] / (k2 * (p + k1)):.2f}')
k2, k1 = 62.16, 0.8099
for p, e, n in D:
    if p > 1.8:
        print(f'54 mm {p:.2f}: {e:.0f}; 5.72 mm relative fit {76.45 * (p + 0.4990):.0f} ({(e / (76.45 * (p + 0.4990)) - 1) * 100:+.0f} %); own fit {k2 * (p + k1):.0f}')
