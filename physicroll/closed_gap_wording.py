"""One wording for the trade sources' closed-gap claim (SPEC23 packages 3 and 4).

Trade sources state that in closed-gap rolling the roll load no longer sets the gauge
[V S8, S16, S17; PK-S1, PK-S4]. The Phase 3 research shows this is the limit of a long, hard
kiss, not the rule: P3-MAS83 Fig. 18 [FT] shows the load still moving the thickness at closed
gap, and the roll stack (``width.roll_stack``) computes the share of a load step that reaches
the strip for an entered mill. Every result string, product statement and note that repeats the
claim builds it here, so the copies cannot drift. Standard library only; no imports.
"""

TRADE_TAGS = '[V S8, S16, S17]'
COUNTER_EVIDENCE = ('that is the limit of a long, hard kiss, not the rule: P3-MAS83 Fig. 18 '
                    '[FT] shows the load still moving the thickness at closed gap')
STACK_POINTER = ('How much of a load step reaches the strip depends on the kiss; '
                 'width_model.roll_stack computes it for an entered mill.')


def trade_claim(claim, tags=TRADE_TAGS):
    """``'Trade sources state that <claim> <tags>; <counter-evidence>.'`` (no tags: none)."""
    tail = f' {tags}' if tags else ''
    return f'Trade sources state that {claim}{tail}; {COUNTER_EVIDENCE}.'


def stack_share_sentence(shares):
    """The pointer to a computed roll stack's load-step share: ``shares`` is a list of
    ``(level, share or None)``; a level without a share is worded as not formed (L2)."""
    parts = [f'{100 * s:.3g} % at the {name} level' if s is not None else
             f'not formed at the {name} level' for name, s in shares]
    return ('For this case the roll stack gives the share of a 1 % load step that reaches the '
            'strip: ' + ', '.join(parts) + ' (width.roll_stack, foil_regime.roll_kiss).')
