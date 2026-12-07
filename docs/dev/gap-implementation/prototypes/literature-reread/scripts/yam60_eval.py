"""L2-YAM60: evaluate the printed correlations (eq. 5, eq. 13 with table 2.2) for water and white kerosene
with the properties of table 2.1. Units as printed: cal, cm, s, degC. 1 cal/cm2 s degC = 41 868 W/m2K."""
import math
CAL = 41868.0
d0 = 0.245                      # cm
fluids = {                      # specific gravity, c cal/g degC, K cal/cm s degC, nu cm2/s, Pr printed
    'water 27.5 C': (0.996, 0.999, 14.6e-4, 0.852e-2, 5.80),
    'white kerosene 25.5 C': (0.783, 0.476, 3.50e-4, 1.16e-2, 12.5),
    'D spindle oil 27.5 C': (0.858, 0.457, 3.19e-4, 8.43e-2, 104),
    '60 spindle oil 27.0 C': (0.847, 0.459, 3.23e-4, 15.6e-2, 190),
}
tab = {'0 (stagnation)': (1.25, 0.45), '10 A': (0.21, 0.61), '20 A': (0.051, 0.74), '10 r': (0.27, 0.59), '20 r': (0.127, 0.65)}
for name, (g, c, K, nu, Pr) in fluids.items():
    print(f'{name}: Pr from the printed properties {nu / (K / (g * c)):.2f} (printed {Pr})')
res = {}
for Q in (300.0, 1000.0, 2000.0):      # cc/min
    u = Q / 60 / (math.pi * d0 ** 2 / 4)
    print(f'Q = {Q:.0f} cc/min, nozzle 2.45 mm: u = {u / 100:.2f} m/s; mean impact density within x = 10 (r 12.25 mm): {Q / 60 / (math.pi * 1.225 ** 2) * 10:.1f} l/m2 s, within x = 20: {Q / 60 / (math.pi * 2.45 ** 2) * 10:.1f} l/m2 s')
    for name, (g, c, K, nu, Pr) in fluids.items():
        Re = u * d0 / nu
        row = []
        for key, (a, b) in tab.items():
            al = a * Re ** b * Pr ** 0.45 * K / d0
            res[(Q, name, key)] = al
            row.append(f'{key}: {al:.3f} = {al * CAL / 1e3:.1f} kW/m2K')
        print(f'   {name}: Re0 {Re:.0f}; ' + '; '.join(row))
    for key in tab:
        print(f'   water / kerosene, {key}: {res[(Q, "water 27.5 C", key)] / res[(Q, "white kerosene 25.5 C", key)]:.2f}; water / D spindle: {res[(Q, "water 27.5 C", key)] / res[(Q, "D spindle oil 27.5 C", key)]:.2f}; water / 60 spindle: {res[(Q, "water 27.5 C", key)] / res[(Q, "60 spindle oil 27.0 C", key)]:.2f}')
print('table 2.3 printed, 60 spindle oil at Q = 1000 cc/min: alpha_0 0.28, alpha_10 0.1 cal/cm2 s degC =', round(0.28 * CAL / 1e3, 1), 'and', round(0.1 * CAL / 1e3, 1), 'kW/m2K; eq. 5 gives', round(res[(1000.0, '60 spindle oil 27.0 C', '0 (stagnation)')], 3))
