"""The strip exit temperature limit of each pass of a route (SPEC29 A14).

One rule for the pass search (``recipe_search``), the thermal check (``band_thermal``) and, through
it, the set-up table. Two limits, because the published ones differ by pass:

- passes before the last: 110 °C for a route that ends at foil gauge (0.2 mm or thinner),
  ``band_products.COIL_OUT_EARLIER_LIMIT`` [PT-T40]: one patent on Al-Fe foil holds the coil to 70
  to 110 °C on every pass and reports more strip breaks above it. Applying it to other foil alloys
  is the tool's own step;
- the last pass: 80 °C for battery collector foil (``COIL_OUT_FINAL_LIMIT`` [PT-T1, PT-T2], the
  strength and elongation of the coil afterwards); any other product has the limit of the other
  passes.

A limit entered in ``setup_check.recipe`` replaces the published one of its passes, whatever the
product or gauge. A route that ends thicker than foil has no limit unless one is entered. The
limits are for the coil; the tool compares the modelled strip exit temperature with them, an
indicator only. A doubled last pass is not compared here (the tool's strip temperature is that of a
single sheet): every single-sheet pass before it is a pass before the last.

Units: ``limit_c`` in °C (the published values are), the entered keys in K."""
from . import band_products as bpr

EARLIER, LAST = 'earlier', 'last'
KEYS = {EARLIER: 'exit_temperature_limit_k', LAST: 'last_pass_exit_temperature_limit_k'}
RANGE_K = (313.15, 473.15)      # 40 to 200 °C [D, SPEC29 A14: analyst choice of what is accepted]
FOIL_GAUGE_M = 0.2e-3           # foil: this gauge or thinner (thin-foil-lowest-gauge.md, LG-HY)
C_TO_K = 273.15
ENTERED, PUBLISHED = 'entered', 'published'
LAST_PUBLISHED_C = bpr.COIL_OUT_FINAL_LIMIT.high
COOLED_BETWEEN = ('Every pass is taken to enter at the strip entry temperature you gave: the coil '
                  'has cooled to it since the pass before.')
# the flash point of foil-rolling oils is 74 to 110 °C (setup_check.FLASH_POINT_PUBLISHED)
NOT_FIRE = ('These limits are not fire limits: enter the flash point of your oil and the set-up '
            'check compares each pass with it.')


def entered_k(case):
    """{'earlier': K or None, 'last': K or None} of ``setup_check.recipe``."""
    rc = ((case or {}).get('setup_check') or {}).get('recipe') or {}
    return {w: rc.get(k) for w, k in KEYS.items()}


def is_foil(final_gauge_m):
    return final_gauge_m is not None and final_gauge_m <= FOIL_GAUGE_M * (1 + 1e-9)


def limits(product_id, final_gauge_m, entered=None):
    """{'earlier': record or None, 'last': record or None} for a route that ends at
    ``final_gauge_m``; ``entered`` as ``entered_k`` gives it. A record: ``limit_c``, ``origin``
    ('entered' | 'published'), ``which`` pass, ``basis``, ``sources``, ``read_status``, ``note``."""
    ent = entered or {}
    out = {}
    if ent.get(EARLIER) is not None:
        out[EARLIER] = _entered(EARLIER, ent[EARLIER])
    elif is_foil(final_gauge_m):
        out[EARLIER] = _published(EARLIER, bpr.COIL_OUT_EARLIER_LIMIT,
                                  'foil: coil off any pass before the last ≤110 °C [PT-T40]')
    else:
        out[EARLIER] = None
    if ent.get(LAST) is not None:
        out[LAST] = _entered(LAST, ent[LAST])
    elif product_id in bpr.THERMAL_COLLECTOR_PRODUCTS:
        out[LAST] = _published(LAST, bpr.COIL_OUT_FINAL_LIMIT,
                               'battery collector foil: coil off the final pass ≤80 °C '
                               '[PT-T1, PT-T2]')
    else:
        out[LAST] = out[EARLIER]
    return out


def _published(which, rng, basis):
    return {'which': which, 'limit_c': rng.high, 'origin': PUBLISHED, 'range': rng,
            'basis': basis + ' (a published limit)', 'sources': list(rng.sources),
            'read_status': rng.effective_read_status(), 'note': rng.note}


def _entered(which, k):
    return {'which': which, 'limit_c': k - C_TO_K, 'origin': ENTERED, 'range': None,
            'basis': 'the exit temperature limit you entered', 'sources': [],
            'read_status': 'entered', 'note': ''}


def exceeds(value_c, limit):
    """Whether a temperature is above a limit record (the one strict rule,
    ``band_products.exceeds_published_maximum``)."""
    return bpr.exceeds_published_maximum(value_c, limit['limit_c'])


def words(limit, value_words):
    """How a limit is named: ``value_words`` is the limit with its unit."""
    if limit['origin'] == ENTERED:
        return ('your exit temperature limit '
                + ('for the last pass ' if limit['which'] == LAST else '')
                + f'({value_words}, entered)')
    if limit['which'] == LAST:
        return f'the coil limit ({value_words}, published)'
    return f'the exit temperature limit ({value_words}, published)'


def finding(value_c, limit, product_id=None):
    """One row of the thermal check: shaped as ``band_products.check_thermal``. An entered limit
    stands in ``entered_high``, never in ``published_high``."""
    if limit is None:
        return {'item': 'modelled_strip_exit_temperature', 'value': value_c,
                'published_low': None, 'published_high': None, 'unit': 'degC',
                'verdict': 'NO_PUBLISHED_RANGE',
                'basis': 'no coil temperature limit published for this product', 'sources': [],
                'read_status': None, 'note': ''}
    if limit['origin'] == PUBLISHED and limit['which'] == LAST:
        return dict(bpr.check_thermal(product_id, coil_temperature_leaving_final_pass_c=value_c)[0],
                    item='modelled_strip_exit_temperature')
    above = exceeds(value_c, limit)
    pub = limit['origin'] == PUBLISHED
    f = {'item': 'modelled_strip_exit_temperature', 'value': value_c, 'published_low': None,
         'published_high': limit['limit_c'] if pub else None, 'unit': 'degC',
         'verdict': ('ABOVE' if above else 'WITHIN') + (
             '_ENTERED_LIMIT' if not pub else '_PUBLISHED_LIMIT' if above else
             '_PUBLISHED_RANGE'),
         'basis': limit['basis'], 'sources': list(limit['sources']),
         'read_status': limit['read_status'], 'note': limit['note']}
    if not pub:
        f.update(entered_high=limit['limit_c'], last_pass_limit=limit['which'] == LAST)
    return f


def row_limit(row):
    """(limit °C or None, origin or None) of a row of
    ``thermal_check.strip_exit_temperatures``."""
    if (row or {}).get('entered_high') is not None:
        return row['entered_high'], ENTERED
    hi = (row or {}).get('published_high')
    return hi, None if hi is None else PUBLISHED


def row_words(row, value_words):
    """The name of the limit of a row of the thermal check."""
    hi, origin = row_limit(row)
    last = hi == LAST_PUBLISHED_C if origin == PUBLISHED else \
        bool(row.get('last_pass_limit'))
    return words({'origin': origin, 'which': LAST if last else EARLIER}, value_words)
