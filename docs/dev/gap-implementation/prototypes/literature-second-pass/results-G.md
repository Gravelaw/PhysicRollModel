# Second literature pass, results for family G: Measurement and control

Working file of `literature-second-pass.md`. Read tags: FT full text read, EX extract or part, AB abstract only, REC data-base record or agent digest only, CIT seen as a citation, `[computed]`, `[derived]`. Source ids with `L2-` are new and listed in the note; other ids are the repository's.

## G-MC-01. Zone influence and valve timing: **still open**

- Only TM-LA10 and recent vendor conference papers on selective cooling (closed).

Still missing: Unchanged.

Use in the tool: None.

Results returned: OpenAlex keyword 50 (4 queries); Crossref 40; citations both ways from 1 seeds 1; J-STAGE 25; OSTI 30; HAL 0; DOAJ 0. 142 unique records, 7 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-MC-01_all.csv`, column `how`; plan in `harness/gaps.py`.

## G-MC-02. Foil pass schedule with forces; set-up models: **narrowed**

- L2-WAN97 (FT, mirror): the structure of a set-up force model for a foil mill, fitted to 90 measured passes: `P = B l' K Q N`, with the flattened arc from Hitchcock's formula (constant 2.11e-5 mm²/N), `K = 1.15 sigma` with the rate law of G-MAT-01, a tension factor `N = 1 - (lambda sigma_back + (1 - lambda) sigma_front)/K` with lambda 0.5 to 0.7, and a regression `Q = 0.539 + 9.603 mu eps sqrt(R'/h) - 0.897 eps` (printed once as 8.603). Friction is the quantity the mill adapts from pass to pass. Stated rule: front and back tension 25 to 35 % of the flow stress. Stated error under 5 % on its three printed passes (0.40 to 0.11 mm).
- No published schedule for battery foil with forces was found.

Still missing: A schedule at foil gauge with force, tensions and power per pass.

Use in the tool: A small benchmark: run the three printed passes of L2-WAN97 through the sheet model with its flow law, with the roll radius as the one unknown.

Results returned: OpenAlex keyword 75 (6 queries); Crossref 40; J-STAGE 36; arXiv 1; OSTI 15; HAL 0; DOAJ 0; Zenodo 25; Figshare 14; DataCite 2. 198 unique records, 24 passed the keyword screen and their titles were read (the top 120 by score where there were more). Terms: `raw/G-MC-02_all.csv`, column `how`; plan in `harness/gaps.py`.
