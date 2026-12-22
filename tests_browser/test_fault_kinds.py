"""Issue 95 (ranks 2, 6 and 8): "What kind of fault is it?" in the browser, every kind but bands.

From the front page into "Find causes" (the typical mill): step 1 starts with one question of ten
choices under three small headings; picking "Holes" hides the band questions (the pictures, the strip drawing) and shows the
questions of holes; three answers, a run (the real engine: a hole or edge case runs no band
screening, only the published rules), and the result: the headline names the one cause that fits
best, the shortlist is rows (no score bars) with their standing, the answers for and against and
the check, "What to check next" lists the checks of the causes still open or fitting, no source
id on the page, trust Low. The same for "Edge faults". Choosing "Bands" again brings the band
questions back. The same once for each kind of rank 6 (the coil, thickness that varies,
scratches) and of rank 8 (spots, wrinkles, the matt side, after annealing), and the ten choices stay
inside the page in their groups at every laptop and desktop width. No sideways scrolling at 1366 x 900 (the laptop view, the one reviewed).
Screenshots ``i95-kinds-*``.
"""
import unittest

from physicroll import band_diagnosis as bd
from physicroll import band_faults as bf
from physicroll import band_plain as bpl
from tests_browser.base import BrowserCase

VP = 'desktop'
KIND = 'input[data-chip="fault_kind"][data-v=\'{}\']'
CHIP = 'input[data-chip="{}"][data-v=\'{}\']'
TOP = "e => { e.scrollIntoView({block: 'start'}); window.scrollBy(0, -70); }"


class FaultKinds(BrowserCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.server.store.engine = bd.diagnose      # the rules run in milliseconds

    def _step1(self):
        page = self.open_page(VP)
        self.goto(page)
        page.click('[data-way="causes"]')
        page.wait_for_selector('.progress [data-step="see"][aria-current="step"]')
        page.wait_for_load_state('networkidle')
        page.wait_for_selector('#f-q-fault_kind')
        words = dict(bf.KINDS)
        self.assertEqual(page.locator('#f-q-fault_kind label.chip').all_inner_texts(),
                         [words[k] for _, ks in bf.KIND_GROUPS for k in ks])
        self.assertEqual(page.locator('#f-q-fault_kind .kindhead').all_inner_texts(),
                         [t for t, _ in bf.KIND_GROUPS])
        self.assertTrue(page.locator(KIND.format('null')).is_checked())      # bands
        self.assertEqual(page.locator('.picks').count(), 1)
        return page

    def _pick(self, page, kind):
        page.check(KIND.format(f'"{kind}"'))
        page.wait_for_selector(f'{KIND.format(chr(34) + kind + chr(34))}:checked')
        page.wait_for_load_state('networkidle')
        self.assertEqual(page.locator('.picks').count(), 0, 'band pictures hidden')
        self.assertEqual(page.locator('[data-q="band_positions"]').count(), 0)
        self.assertEqual(page.locator('[data-q="orientation"]').count(), 0)

    def _answer(self, page, qid, value):
        if len(bpl.QUESTION_BY_ID[qid].choices or ()) > 6:         # a list, not chips
            page.select_option(f'#f-q-{qid} select', label=dict(
                bpl.QUESTION_BY_ID[qid].choices)[value.strip('"')])
        else:
            page.check(CHIP.format(qid, value))
        page.wait_for_load_state('networkidle')

    def _run(self, page):
        page.click('#runbtn')
        page.wait_for_selector('.result.faultres #shortlist')
        page.wait_for_load_state('networkidle')
        return page.url.split('run=')[1].split('&')[0]

    def _check_result(self, page, rid, best):
        s = self.summary_of(rid)
        rows = s['fault_view']['rows']
        self.assertEqual(s['fault_view']['best_id'], best)
        head = page.inner_text('.result .headline .text')
        self.assertEqual(head, f'What you entered fits best with: {bf.RULE_BY_ID[best].name}.')
        self.assertIn('not a model and not a finding', page.inner_text('.result .headline'))
        self.assertIn('Trust level: Low', page.inner_text('.result .headline'))
        card = page.locator('.result #shortlist')
        items = card.locator('li[data-fault]')
        self.assertEqual(items.count(), len(rows))
        self.assertEqual(card.locator('.fill, .bar').count(), 0, 'no score bars')
        for i, r in enumerate(rows):
            li = items.nth(i)
            self.assertEqual(li.get_attribute('data-fault'), r['id'])
            self.assertEqual(li.get_attribute('data-standing'), r['standing'])
            # issue 88: the row shows the short check, the fold beside it the full texts
            shown = li.inner_text()
            for part in [r['name'], r['standing_words'], r['short_check'], r['basis_words']]:
                self.assertIn(part, shown)
            li.locator('details.rowmore > summary').click()
            text = li.inner_text()
            for part in [r['name'], r['standing_words'], r['check'], 'published source']:
                self.assertIn(part, text)
            for x in r['speaks_for'] + r['speaks_against']:
                self.assertIn(x, text)
        page_text = page.inner_text('#app')
        for r in bf.rules_of(s['fault_kind']):
            for sid, _ in r.sources:
                self.assertNotIn(sid, page_text)
        # issue 88: the full list is one click away (its first five are on the first screen)
        self.assertEqual(page.inner_text('.result #checknext details > summary'),
                         f'All checks ({len(s["next_checks"])}), in full')
        page.click('.result .firstchecks [data-jump="checknext"]')
        page.wait_for_selector('.result #checknext details[open]')
        checks = page.inner_text('.result #checknext')
        for r in rows:
            self.assertEqual(checks.count(r['check']), 0 if r['standing'] == 'does_not_fit'
                             else 1, r['check'])
        for absent in ('#where', '.stripcard', '#sec-coil'):
            self.assertEqual(page.locator(absent).count(), 0, absent)
        self.assertEqual(self.sideways_overflow(page), 0)

    def test_holes(self):
        page = self._step1()
        self.screenshot(page, 'i95-kinds-step1-bands', full_page=False)
        self._pick(page, 'holes')
        for qid in ('pitch_observations', 'gone_after_wr_change', 'worse_at_thinner_gauge',
                    'particle_at_hole', 'holes_larger'):
            self.assertEqual(page.locator(f'#f-q-{qid}').count(), 1, qid)
        self.assertEqual(page.locator('#f-q-holes_both_sheets').count(), 0)   # not doubled
        self.assertEqual(page.inner_text('#f-q-gone_after_wr_change label.w'),
                         'Did the holes disappear after a work-roll change?')
        self._answer(page, 'particle_at_hole', 'true')
        self._answer(page, 'holes_larger', 'false')
        self._answer(page, 'gone_after_wr_change', 'false')
        self.assertIn('questions about holes still unknown', page.inner_text('#side'))
        self.assertEqual(page.locator('#app .q.bad').count(), 0)
        self.assertEqual(self.sideways_overflow(page), 0)
        page.locator('#f-q-fault_kind').evaluate(TOP)
        self.screenshot(page, 'i95-kinds-step1-holes', full_page=False)
        rid = self._run(page)
        self._check_result(page, rid, 'inclusion')
        self.screenshot(page, 'i95-kinds-result-holes', full_page=False)
        page.locator('.result #shortlist').evaluate(TOP)
        self.screenshot(page, 'i95-kinds-result-holes-rows', full_page=False)
        page.locator('.result #checknext').evaluate(TOP)
        self.screenshot(page, 'i95-kinds-result-holes-checks', full_page=False)
        self.screenshot(page, 'i95-kinds-result-holes-full', full_page=True)
        # the runs drawer names the kind; "Change the answers" keeps it, and bands brings the
        # band questions back
        page.click('[data-drawer="1"]')
        page.wait_for_selector('#drawer [data-open-run]')
        self.assertIn('holes ·', page.inner_text('#drawer'))
        page.click('#drawer [data-drawer="0"]')
        page.click('.resbar [data-back-input="1"]')
        page.wait_for_selector('#f-q-particle_at_hole')
        self.assertTrue(page.locator(CHIP.format('particle_at_hole', 'true')).is_checked())
        if page.locator('.progress [data-step="see"][aria-current="step"]').count() == 0:
            page.click('.progress [data-step="see"]')
        page.check(KIND.format('null'))
        page.wait_for_selector('.picks')
        self.assertEqual(page.locator('#f-q-particle_at_hole').count(), 0)

    def test_edge_faults(self):
        page = self._step1()
        self._pick(page, 'edge')
        for qid in ('edge_fault_type', 'edge_sides', 'edge_trimmed', 'only_after_release'):
            self.assertEqual(page.locator(f'#f-q-{qid}').count(), 1, qid)
        self.assertEqual(page.locator('#f-q-burr_same_face').count(), 0)     # burr not chosen
        self._answer(page, 'edge_fault_type', '"burr"')
        page.wait_for_selector('#f-q-burr_same_face')
        self._answer(page, 'burr_same_face', 'true')
        self._answer(page, 'edge_sides', '"one"')
        self.assertEqual(self.sideways_overflow(page), 0)
        page.locator('#f-q-fault_kind').evaluate(TOP)
        self.screenshot(page, 'i95-kinds-step1-edge', full_page=False)
        rid = self._run(page)
        self._check_result(page, rid, 'burr_knife')
        self.screenshot(page, 'i95-kinds-result-edge', full_page=False)
        page.locator('.result #shortlist').evaluate(TOP)
        self.screenshot(page, 'i95-kinds-result-edge-rows', full_page=False)
        self.screenshot(page, 'i95-kinds-result-edge-full', full_page=True)

    def test_kind_question_fits(self):
        page = self._step1()
        chips = page.locator('#f-q-fault_kind label.chip')
        self.assertEqual(chips.count(), 11)
        for w, h in ((1366, 900), (1920, 1080), (2560, 1440)):
            page.set_viewport_size({'width': w, 'height': h})
            # measured in one step: the page may draw itself again between two readings
            box, boxes, heads = page.evaluate('''() => {
                const at = e => { const r = e.getBoundingClientRect();
                                  return {x: r.x, y: r.y, width: r.width, height: r.height}; };
                const all = s => [...document.querySelectorAll('#f-q-fault_kind ' + s)].map(at);
                return [at(document.querySelector('.kindq')), all('label.chip'),
                        all('.kindgroup .kindhead')]; }''')
            self.assertEqual(len(boxes), 11)
            with self.subTest(width=w):
                for b in boxes:
                    self.assertGreaterEqual(b['x'], box['x'])
                    self.assertLessEqual(b['x'] + b['width'], box['x'] + box['width'] + .5)
                    self.assertLess(b['height'], 40, 'one line of text per choice')
                # each group under its own heading, in order: pairs on a laptop, one row wider
                self.assertEqual(len(heads), len(bf.KIND_GROUPS))
                at, last = 0, 0
                for i, (_, ks) in enumerate(bf.KIND_GROUPS):
                    head = heads[i]
                    row = boxes[at:at + len(ks)]
                    at += len(ks)
                    self.assertGreaterEqual(head['y'], last)
                    self.assertEqual(len({round(b['y']) for b in row}),
                                     1 if w > 1366 or len(ks) == 2 else 2)
                    self.assertGreaterEqual(row[0]['y'], head['y'] + head['height'] - .5)
                    last = row[-1]['y'] + row[-1]['height']
                self.assertLess(last, h, 'the whole question is on the first screen')
                over = page.locator('#f-q-fault_kind').evaluate(
                    'e => [...e.querySelectorAll("*")].filter('
                    'x => x.clientWidth && !x.matches(".sr") && x.scrollWidth > x.clientWidth + 1).length')
                self.assertEqual(over, 0)
                self.assertEqual(self.sideways_overflow(page), 0)
                page.evaluate('window.scrollTo(0, 0)')
                self.screenshot(page, f'i95-kinds3-step1-{w}', full_page=False)

    def _new_kind(self, kind, qids, picks, best, more=None, shots='i95-kinds2'):
        page = self._step1()
        self._pick(page, kind)
        for qid in qids:
            self.assertEqual(page.locator(f'#f-q-{qid}').count(), 1, qid)
        for qid, v in picks:
            page.wait_for_selector(f'#f-q-{qid}')
            self._answer(page, qid, v)
        if more:
            more(page)
        self.assertIn(f'questions about {bf.KIND_SHORT[kind]} still unknown',
                      page.inner_text('#side'))
        self.assertEqual(page.locator('#app .q.bad').count(), 0)
        for w, h in ((1366, 900), (1920, 1080)):
            page.set_viewport_size({'width': w, 'height': h})
            self.assertEqual(self.sideways_overflow(page), 0)
            page.locator('#f-q-fault_kind').evaluate(TOP)
            self.screenshot(page, f'{shots}-step1-{kind}-{w}', full_page=False)
        page.set_viewport_size({'width': 1366, 'height': 900})
        rid = self._run(page)
        self._check_result(page, rid, best)
        for w, h in ((1366, 900), (1920, 1080)):
            page.set_viewport_size({'width': w, 'height': h})
            self.assertEqual(self.sideways_overflow(page), 0)
            page.evaluate('window.scrollTo(0, 0)')
            self.screenshot(page, f'{shots}-result-{kind}-{w}', full_page=False)
            page.locator('.result #shortlist').evaluate(TOP)
            self.screenshot(page, f'{shots}-result-{kind}-rows-{w}', full_page=False)
        self.screenshot(page, f'{shots}-result-{kind}-full', full_page=True)
        page.click('[data-drawer="1"]')
        page.wait_for_selector('#drawer [data-open-run]')
        self.assertIn(f'{bf.KIND_SHORT[kind]} ·', page.inner_text('#drawer'))
        return page, self.summary_of(rid)

    def test_coil(self):
        page, s = self._new_kind(
            'coil', ('coil_look', 'coil_when', 'ironing_roll', 'worse_at_higher_speed',
                     'followed_stop', 'near_core'),
            (('coil_look', '"soft_loose"'), ('worse_at_higher_speed', 'true')), 'air_wound_in')
        # the typical foil mill has the coil's radii, tension and speed: the two bounds of the air
        line = s['fault_view']['rows'][0]['computed_lines'][0]
        self.assertIn('Air per lap', line)
        self.assertIn(line, page.inner_text('.result #shortlist'))

    def test_thickness(self):
        def pitch(page):
            page.click('#f-q-pitch_observations [data-list-add]')
            page.wait_for_selector('#f-q-pitch_observations input[data-row="0"]')
            f = page.locator('#f-q-pitch_observations input[data-row="0"]')
            self.assertEqual(f.count(), 2)
            table = page.inner_text('#f-q-pitch_observations')
            self.assertIn('Repeat length', table)            # its own label, not the bands'
            self.assertNotIn('Mark spacing', table)
            f.nth(0).fill('600')
            f.nth(1).fill('785')
            f.nth(1).press('Tab')
            page.wait_for_load_state('networkidle')

        page, s = self._new_kind(
            'thickness', ('thickness_pattern', 'pitch_observations', 'in_entry_trace',
                          'followed_stop'),
            (('thickness_pattern', '"regular"'), ('repeat_changes', 'false')),
            'roll_eccentricity', pitch)
        line = s['fault_view']['rows'][0]['computed_lines'][0]
        self.assertIn('fits one turn of a deflector roll', line)
        self.assertIn('neither the work roll nor the backup roll', line)
        self.assertIn(line, page.inner_text('.result #shortlist'))

    def test_scratches(self):
        self._new_kind(
            'scratch', ('line_felt', 'scratch_look', 'gone_after_wr_change', 'first_seen', 'mirror_image', 'ladder_inside',
                        'near_core', 'pitch_observations'),
            (('scratch_look', '"short_dashes"'), ('mirror_image', 'true')), 'lap_slip')

    def _rank8(self, kind, picks, best):
        qids = [q for q in bpl.FAULT_KIND_ORDER[kind] if None in dict(
            (k, vs) for k, _, vs in bpl.QUESTION_BY_ID[q].kind_show).get(kind, (None,))]
        return self._new_kind(kind, qids, picks, best, shots='i95-kinds3')

    def test_spots(self):
        page, _ = self._rank8('spots', (('spot_look', '"black_spots"'),
                                        ('wiper_cleaning', 'true')), 'machine_debris')
        self.assertIn('published for spots, dirt or stains', page.inner_text('.result'))

    def test_wrinkles(self):
        page, s = self._rank8('wrinkle', (('fold_direction', '"at_angle"'),
                                          ('fold_ironed', 'true')), 'rolled_over')
        line = next(r for r in s['fault_view']['rows']
                    if r['id'] == 'span_troughs')['computed_lines'][0]
        self.assertIn('Troughs start at a sideways stress of', line)
        self.assertIn(line, page.inner_text('.result #shortlist'))

    def test_matt_side(self):
        self._rank8('matt_side', (('matt_look', '"two_gloss"'),
                                  ('follows_oil_applicator', 'true')), 'gloss_oil')

    def test_after_annealing(self):
        page = self._rank8('after_anneal', (('anneal_look', '"stuck_laps"'),
                                            ('anneal_place', '"in_lane"')), 'wound_hard')[0]
        self.assertIn('published for faults after annealing', page.inner_text('.result'))

    # ---------------------------------------------------------------- issue 101
    def _also_once(self, page, line, word):
        """The word that names the fault stands once, above the rows."""
        self.assertEqual(page.inner_text('.result #shortlist > .alsoc'), line)
        self.assertEqual(page.inner_text('.result').count(word), 1)

    def test_laps_that_stick(self):
        page, s = self._new_kind(
            'stuck_laps', ('doubled', 'stuck_where', 'parts_cleanly', 'under_drip', 'mirror_image',
                           'coil_tightness', 'ironing_roll', 'near_core'),
            (('stuck_where', '"in_lane"'), ('coil_tightness', '"hard_wound"')),
            'wound_too_tight', shots='i101')
        self._also_once(page, 'Also called: sticky coil, blocking.', 'sticky coil')
        self.assertIn('published for laps that stick before annealing', page.inner_text('.result'))
        # the pack question waits for "doubled"
        page.click('#drawer [data-drawer="0"]')
        page.click('.resbar [data-back-input="1"]')
        page.wait_for_selector('#f-q-doubled')
        self.assertEqual(page.locator('#f-q-stuck_what').count(), 0)
        page.check(CHIP.format('doubled', 'true'))
        page.wait_for_selector('#f-q-stuck_what')
        self.assertEqual(page.locator('#f-q-follows_oil_applicator').count(), 0)
        page.check(CHIP.format('stuck_what', '"pack_sheets"'))
        page.wait_for_selector('#f-q-follows_oil_applicator')

    def test_bright_spots(self):
        def own(page):
            for qid in ('spot_is_dent', 'pitch_observations', 'gone_after_wr_change',
                        'tracks_speed', 'warm_oil', 'wipes_off', 'follows_mother'):
                self.assertEqual(page.locator(f'#f-q-{qid}').count(), 1, qid)
            for qid in ('wiper_cleaning', 'faces', 'under_drip'):
                self.assertEqual(page.locator(f'#f-q-{qid}').count(), 0, qid)
        page, _ = self._new_kind('spots', ('spot_look', 'wiper_cleaning', 'faces'),
                                 (('spot_look', '"bright_spots"'), ('mirror_image', 'true')),
                                 'bright_lap_contact', own, shots='i101')
        self._also_once(page, 'Also called: bright spots.', 'called: bright spots')

    def test_a_line_mark_goes_to_the_bands(self):
        page = self._step1()
        self._pick(page, 'scratch')
        first = page.locator('#app .q[data-q]').evaluate_all(
            'es => es.map(e => e.dataset.q).filter(q => q !== "fault_kind")[0]')
        self.assertEqual(first, 'line_felt')
        self._answer(page, 'line_felt', 'true')
        self.assertEqual(page.locator('.kindroute').count(), 0)
        self._answer(page, 'line_felt', 'false')
        page.wait_for_selector('.kindroute')
        self.assertIn(bf.ROUTES['scratch'][2], page.inner_text('.kindroute'))
        page.locator('#f-q-fault_kind').evaluate(TOP)
        self.screenshot(page, 'i101-line-mark-route', full_page=False)
        for w, h in ((1920, 1080), (1366, 900)):
            page.set_viewport_size({'width': w, 'height': h})
            self.assertEqual(self.sideways_overflow(page), 0)
        page.click('.kindroute [data-way-kind="bands"]')
        page.wait_for_selector('.picks')
        self.assertTrue(page.locator(KIND.format('null')).is_checked())

    def test_the_front_page_has_the_plants_words(self):
        page = self.open_page(VP)
        self.goto(page)
        page.wait_for_selector('[data-way-kind]')
        for kind, words in (('bands', ('line mark', 'bright line', 'mill line')),
                            ('thickness', ('off-gauge',)), ('spots', ('bright spots',)),
                            ('stuck_laps', ('sticky coil', 'blocking'))):
            text = page.inner_text(f'[data-way-kind="{kind}"]').lower()
            for w in words:
                self.assertIn(w, text)
        for w, h in ((1920, 1080), (1366, 900)):
            page.set_viewport_size({'width': w, 'height': h})
            self.assertEqual(self.sideways_overflow(page), 0)
        self.screenshot(page, 'i101-front', full_page=False)

    def test_irregular_thickness(self):
        page, s = self._new_kind('thickness', ('thickness_pattern', 'doubled'),
                                 (('thickness_pattern', '"irregular"'),), 'gauge_or_control',
                                 shots='i101')
        line = next(r for r in s['fault_view']['rows'] if r['id'] == 'incoming')['computed_lines']
        self.assertIn(line[0], page.inner_text('.result #shortlist'))
        self._also_once(page, 'Also called: off-gauge.', 'off-gauge')


if __name__ == '__main__':
    unittest.main()
