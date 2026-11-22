"""SPEC23 package 9 prototype: cooling weight of a two-row header (basic row that stays on with a
share b of the header flow, selective row 1 - b) when one selective zone closes, against the
single-row header of today: weight(z) = b*w_basic(z) + (1 - b)*w_sel(z) [derived: weights add
because each row's coefficient adds to h; shares as fractions of the header flow, P3-WEN EX
20-30 % basic]. With htc_flow_exponent n the per-row weight is level**n (row level = 1 here)."""
for b in (0.0, 0.2, 0.25, 0.3):
    closed = b * 1.0 + (1 - b) * 0.0
    print('basic share %.2f: weight under a closed selective zone %.2f (single row: 0.00); deficit %.2f of the single-row deficit' % (b, closed, 1 - closed))
