"""TR-BOE20 tests 5B, 10B, 6 and 11 as numbers (SI, standard library only): the inputs and the
measured signals of the steel pilot-mill speed benchmark of ``physicroll.benchmarks``.

Source: Boemer D. (2020) Numerical modeling of friction in lubricated cold rolling, PhD thesis,
University of Liege, appendix E [TR-BOE20 FT]. Copied from the repository's transcription
``docs/dev/gap-implementation/prototypes/transitions-research/boe20/boe20_tables.json`` (read
from the text layer of the thesis PDF; 0 mismatches against the thesis's own derived
quantities); ``tests/test_benchmarks.py`` checks that every number here equals that file when
the file is present. The benchmark module never reads a file under ``docs/``.

Frames, as the thesis defines them [TR-BOE20 FT, appendix E, Eq. E.6 to E.11, Eq. 2.5]:

- roll speed: the mean peripheral speed of top and bottom roll, m/s (and m/min as printed);
- exit thickness: NOT gauged; the thesis computes it from the recorded elongation by volume
  constancy, ``t_out = t_in/(1 + e_x)``, printed to 0.001 mm;
- tensions: stresses, the tension load over ``t_in w`` at entry and over ``t_out w`` at exit;
- roll force: per metre of strip width (the rolling load in tonnes times 9.81 over the width);
- forward slip: ``(v_out - v_r)/v_r``, a channel recorded by the mill control system; how it was
  measured and its uncertainty are not printed;
- torque: the mean of the top-roll and bottom-roll torques (sign corrected) over the strip
  width: per ONE work roll and per metre of strip width (N m/m = N); where it is sensed (spindle
  or motor) is not printed.

Not printed in the thesis, so not here: a strain-rate term of the flow stress ("not measured"),
the roll material (the author assumes E 210 GPa and nu 0.3 as "classical values of steel"), the
method and uncertainty of the forward-slip measurement, motor power, the mill modulus.
"""

SOURCE = ('Boemer D. (2020) Numerical modeling of friction in lubricated cold rolling, PhD '
          'thesis, University of Liege, appendix E')
SOURCE_ID = 'TR-BOE20'
READ_STATUS = 'FT'
WORK_ROLL_RADIUS_M = 0.1955        # 391 mm diameter [TR-BOE20 FT, Tab. 3.1; R0 in Tab. 5.1]
# the author's own model inputs, "classical values of steel since no other values could be
# found in the experimental data" [TR-BOE20 FT, Sec. 5.2.1]: an assumption, not a measurement
ROLL_YOUNGS_MODULUS_PA = 210e9
ROLL_POISSON_RATIO = 0.3
# strips [TR-BOE20 FT, Sec. 3.1.2, Tab. 3.3b]: Ludwik law sigma_Y = A + B eps_p^n (effective
# von Mises yield stress from plane-strain compression at about 0.02 1/s; no rate term)
STRIPS = {
    'S1': {'grade': 'DD14 Ti grade steel after hot rolling', 'entry_thickness_m': 0.0028,
           'width_m': 0.1, 'ludwik_a_pa': 263e6, 'ludwik_b_pa': 338e6, 'ludwik_n': 0.356},
    'S2': {'grade': 'DC06 grade aluminium-killed steel after cold rolling',
           'entry_thickness_m': 0.00075, 'width_m': 0.075, 'ludwik_a_pa': 776e6,
           'ludwik_b_pa': 147e6, 'ludwik_n': 1.52},
}
# tests [TR-BOE20 FT, appendix E]: strip, lubricant (pure oil by direct application at 60 degC)
TESTS = {
    '5B': {'strip': 'S2', 'lubricant': 'L3', 'oil_temperature_degc': 60.0,
           'where': 'appendix E.7, Tables E.19 to E.21, p. 408'},
    '10B': {'strip': 'S2', 'lubricant': 'L1', 'oil_temperature_degc': 60.0,
            'where': 'appendix E.13, Tables E.37 to E.39, p. 414'},
    '6': {'strip': 'S1', 'lubricant': 'L3', 'oil_temperature_degc': 60.0,
          'where': 'appendix E.8, Tables E.22 to E.24, p. 409'},
    '11': {'strip': 'S1', 'lubricant': 'L1', 'oil_temperature_degc': 60.0,
           'where': 'appendix E.14, Tables E.40 to E.42, p. 415'},
}
ROW_FIELDS = ('steady_flag_as_printed', 'data_file', 'roll_speed_m_s', 'roll_speed_m_min',
              'elongation', 'exit_thickness_m', 'entry_tension_pa', 'exit_tension_pa',
              'force_per_width_n_m', 'forward_slip', 'torque_per_roll_per_width_n')
# every row of the four tables as printed, fastest first [TR-BOE20 FT, the tables named]
ROWS = {
    '5B': (   # appendix E.7, Tables E.19, E.20, E.21, p. 408 [TR-BOE20 FT]
        ('Yes', '2014-03-05_16.26.43', 8.303, 498.2, 0.3, 0.000577,
         113200000.0, 189000000.0, 7061000.0, 0.0359, 16400.0),
        ('Yes', '2014-03-05_16.26.43', 6.647, 398.8, 0.299, 0.000577,
         117300000.0, 187300000.0, 7172000.0, 0.0397, 16600.0),
        ('Yes', '2014-03-05_16.26.43', 4.964, 297.8, 0.293, 0.00058,
         116700000.0, 185300000.0, 7372000.0, 0.0456, 16900.0),
        ('Yes', '2014-03-05_16.26.43', 3.291, 197.5, 0.284, 0.000584,
         122000000.0, 184300000.0, 7655000.0, 0.0531, 17000.0),
        ('Yes', '2014-03-05_16.26.43', 1.633, 98.0, 0.295, 0.000579,
         119600000.0, 180000000.0, 8801000.0, 0.0669, 19300.0),
        ('Yes', '2014-03-05_16.26.43', 0.794, 47.6, 0.295, 0.000579,
         117400000.0, 183000000.0, 9836000.0, 0.0775, 20800.0),
        ('Yes', '2014-03-05_16.26.43', 0.375, 22.5, 0.297, 0.000578,
         120500000.0, 199900000.0, 10713000.0, 0.0869, 21600.0),
        ('Yes', '2014-03-05_17.44.35', 0.371, 22.2, 0.301, 0.000576,
         120200000.0, 198000000.0, 10753000.0, 0.0879, 21600.0),
    ),
    '10B': (   # appendix E.13, Tables E.37, E.38, E.39, p. 414 [TR-BOE20 FT]
        ('Yes', '2014-03-07_15.20.05', 8.311, 498.7, 0.301, 0.000576,
         113200000.0, 188100000.0, 6756000.0, 0.0269, 15600.0),
        ('Yes', '2014-03-07_15.20.05', 6.632, 397.9, 0.3, 0.000577,
         116400000.0, 187200000.0, 6679000.0, 0.0265, 15500.0),
        ('Yes', '2014-03-07_15.20.05', 4.964, 297.8, 0.294, 0.00058,
         121000000.0, 186800000.0, 6555000.0, 0.0262, 15400.0),
        ('Yes', '2014-03-07_15.20.05', 3.297, 197.8, 0.295, 0.000579,
         120000000.0, 184800000.0, 6587000.0, 0.0318, 15200.0),
        ('Yes', '2014-03-07_15.20.05', 1.623, 97.4, 0.283, 0.000585,
         116400000.0, 178600000.0, 7034000.0, 0.0493, 15500.0),
        ('Yes', '2014-03-07_15.20.05', 0.792, 47.5, 0.3, 0.000577,
         118500000.0, 186600000.0, 7885000.0, 0.0659, 17200.0),
        ('Yes', '2014-03-07_15.20.05', 0.373, 22.4, 0.301, 0.000576,
         122100000.0, 200100000.0, 8768000.0, 0.0784, 18300.0),
    ),
    '6': (   # appendix E.8, Tables E.22, E.23, E.24, p. 409 [TR-BOE20 FT]
        ('Yes', '2014-03-06_11.01.26', 6.643, 398.6, 0.297, 0.002158,
         37400000.0, 119900000.0, 6885000.0, 0.0339, 22300.0),
        ('Yes', '2014-03-06_11.01.26', 4.972, 298.3, 0.3, 0.002154,
         37600000.0, 119800000.0, 6816000.0, 0.0339, 22100.0),
        ('Yes', '2014-03-06_11.01.26', 3.297, 197.8, 0.305, 0.002146,
         36600000.0, 120300000.0, 6767000.0, 0.0359, 21500.0),
        ('Yes', '2014-03-06_11.01.26', 1.629, 97.7, 0.303, 0.002148,
         37900000.0, 117900000.0, 6566000.0, 0.0373, 20800.0),
        ('Yes', '2014-03-06_11.01.26', 0.791, 47.5, 0.299, 0.002155,
         37300000.0, 117500000.0, 6361000.0, 0.0424, 19000.0),
        ('Yes', '2014-03-06_11.01.26', 0.379, 22.7, 0.297, 0.002158,
         43700000.0, 115800000.0, 6138000.0, 0.0429, 19600.0),
        ('Yes', '2014-03-06_11.11.28', 0.377, 22.6, 0.297, 0.002159,
         44500000.0, 115500000.0, 6115000.0, 0.0432, 19700.0),
    ),
    '11': (   # appendix E.14, Tables E.40, E.41, E.42, p. 415 [TR-BOE20 FT]
        ('No (sigma_in)', '2014-03-10_14.51.03', 6.641, 398.4, 0.294, 0.002164,
         39400000.0, 118500000.0, 6663000.0, 0.024, 22100.0),
        ('Yes', '2014-03-10_14.51.03', 4.974, 298.4, 0.301, 0.002153,
         36500000.0, 119000000.0, 6636000.0, 0.0247, 21300.0),
        ('Yes', '2014-03-10_14.51.03', 3.295, 197.7, 0.305, 0.002146,
         37200000.0, 118700000.0, 6555000.0, 0.0246, 21000.0),
        ('Yes', '2014-03-10_14.51.03', 1.621, 97.2, 0.304, 0.002148,
         37200000.0, 117900000.0, 6380000.0, 0.0284, 19900.0),
        ('Yes', '2014-03-10_14.51.03', 0.789, 47.4, 0.299, 0.002156,
         37300000.0, 117500000.0, 6170000.0, 0.0332, 18300.0),
        ('Yes', '2014-03-10_14.51.03', 0.371, 22.2, 0.295, 0.002163,
         43900000.0, 115400000.0, 5977000.0, 0.0352, 19000.0),
    ),
}
