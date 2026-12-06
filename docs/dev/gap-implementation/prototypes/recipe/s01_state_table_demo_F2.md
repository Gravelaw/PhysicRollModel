# State table, battery-foil worked example, F2 (assembled from the committed along-coil demo result)

| state | quantity | value (per end where there are ends) | limit (origin) | status | build | source / note |
|---|---|---|---|---|---|---|
| threading | strip speed while threading | 0.3 |  | computed | TODAY | timeline.thread_speed_m_s |
| threading | time and exit length of threading | [40.0, 12.0] |  | computed | TODAY | timeline.phases[threading] |
| threading | tensions while threading | null |  | no model | NO_MODEL | the head runs without tension until it is on the reel; the roll gap at no entry AND no exit tension is not solved (the tail estimate drops the entry tension onl |
| threading | gauge of the strip head at thread speed | null |  | no model | NO_MODEL | not buildable without plant data [TR judgement]: the foil roll-gap models stop at thread-speed friction (L-BITE-11) |
| threading | draw-in of the head through a closed gap (largest draft mu^2 R) | null |  | computed | NEW | TR 1.1 (a) [from memory, textbook]; one formula; at foil drafts it never limits |
| threading | screw move from the run position that holds the gauge | {"friction_held": 0.0, "placeholder_law": "refused: the foil roll-gap model refuses the pass at a friction of 0.0537: the friction reaches the"} |  | computed | TODAY | setup_check.along_coil.passes.<F2 0.030->0.018 mm (plant pass 2, final)>.speed_states.states.<end>[u=0.3].held_gauge.screw_move_m |
| threading | expected roll force (gauge held at the run gauge) | 1843256.8799036415 | 5970000.0 (entered) | computed | TODAY | setup_check.along_coil.passes.<F2 0.030->0.018 mm (plant pass 2, final)>.speed_states.states.<end>[u=0.3].held_gauge.force_n |
| threading | exit gauge change if the screw stays at its run position | {"friction_held": {"gap_open": 0.0, "rolls_touch": 0.0}, "placeholder_law": "refused: the foil roll-gap model refuses the pass at a friction of 0.0537: the friction reaches the"} |  | computed | TODAY | setup_check.along_coil.passes.<F2 0.030->0.018 mm (plant pass 2, final)>.speed_states.states.<end>[u=0.3].held_screw.<response>.change_fraction |
| threading | strip exit temperature | {"friction_held": 339.21281022810695, "placeholder_law": "refused: the foil roll-gap model refuses the pass at a friction of 0.0537: the friction reaches the"} |  | computed | TODAY | setup_check.along_coil.passes.<F2 0.030->0.018 mm (plant pass 2, final)>.speed_states.states.<end>[u=0.3].strip_exit_temperature_k |
| threading | main drive motor power | {"friction_held": 1839.5137950618807, "placeholder_law": "refused"} | 650000.0 (entered) | computed | TODAY | setup_check.along_coil.passes.<F2 0.030->0.018 mm (plant pass 2, final)>.reels.main_drive.ends |
| threading | bending for a flat strip per chock (cold roll, cold start) | {"pointwise": 354375.6199942977, "kernel": 357442.27459059004} | [-250000.0, 400000.0] (entered) | computed | TODAY | setup_check.along_coil.passes.<F2 0.030->0.018 mm (plant pass 2, final)>.crown.by_end.friction_held.levels.<level>.rows[phase=threading, point=start] (the place |
| threading | bending for a flat strip per chock (warm roll: back-to-back coil) | null |  | needs this input | NEW | coil_crown runs one roll start per run (along_coil.roll_start); the warm column needs the crown part run a second time with roll_start 'steady' (about 27 s more |
| threading | thermal crown of the work roll (on radius) | 3.290902642948105e-08 |  | computed | TODAY | crown.by_end.friction_held.levels.pointwise.rows[threading,end] |
| threading | work rolls touching outside the strip (roll contact force) | 648079.0372081005 |  | computed | TODAY | crown...rows[threading,start].kiss_force_n |
| threading | coolant and spray setting | null |  | no model | NO_MODEL | the spray header is held as entered in every state; no model proposes a coolant setting by state (the flatness loop, opt-in, gives steady zone levels only) |
| tension_on | time with tension coming on at thread speed | 20.0 |  | computed | TODAY | timeline.phases |
| tension_on | wraps on the rewind before tension | null |  | needs this input | NO_MODEL | plant practice (1.5 wraps with a gripper, 2-3 under a belt wrapper [TR 1.1 (e)]); no model of first-wrap holding |
| tension_on | tension build-up in the spans (time) | null |  | no model | NO_MODEL | span-reel-gap transient, TR rank 7: planned later |
| tension_on | unwind reel motor torque (motor shaft, tension_on end) | 683.8589003190767 |  | computed | TODAY | reels.reels.unwind.points[tension_on,end] |
| tension_on | rewind reel motor torque (motor shaft, tension_on end) | 136.39151582432953 |  | computed | TODAY | reels.reels.rewind.points[tension_on,end] |
| tension_on | entry tension as unwind reel force (set-point reached) | 1368.0 | 1125.0 (entered) | computed | TODAY | setup_check.passes[F2 0.030->0.018 mm (plant pass 2, final)].rows[reel_tension_entry] |
| tension_on | exit tension as rewind reel force (set-point reached) | 907.2 | 1875.0 (entered) | computed | TODAY | setup_check.passes[F2 0.030->0.018 mm (plant pass 2, final)].rows[reel_tension_exit] |
| ramp_up | speed-up rate; time; exit length | [0.5, 19.4, 99.91] |  | computed | TODAY | timeline.ramps.up |
| ramp_up | screw schedule against speed (move from the run position) | {"friction_held": [[0.3, 0.0], [1.0, 0.0], [2.0, 0.0], [4.0, 0.0], [6.0, 0.0], [8.0, 0.0], [10.0, 0.0]], "placeholder_law": [[0.3, null], [1.0, null], [2.0, null], [4.0, -0.0015... |  | computed | TODAY | setup_check.along_coil.passes.<F2 0.030->0.018 mm (plant pass 2, final)>.speed_states.states |
| ramp_up | largest roll force during the ramp | {"friction_held": 1843256.8799036415, "placeholder_law": 5378809.0570078725} | 5970000.0 (entered) | computed | TODAY | setup_check.along_coil.passes.<F2 0.030->0.018 mm (plant pass 2, final)>.speed_states.states |
| ramp_up | gauge error left by the tension error (ramp only) | {"without_compensation.gap_open": 0.19006259034749656, "without_compensation.rolls_touch": 0.1300750333017231, "with_compensation.gap_open": 0.005621906102147981, "with_compensa... |  | computed | TODAY | reels.gauge_error.phases[ramp_up] |
| ramp_up | gauge loop through the ramp (delay changing with speed) | null |  | no model | NO_MODEL | TR rank 8: planned later |
| ramp_up | bending for a flat strip per chock (cold roll, cold start) | {"pointwise": 350204.9594436759, "kernel": 353283.5620319989} | [-250000.0, 400000.0] (entered) | computed | TODAY | setup_check.along_coil.passes.<F2 0.030->0.018 mm (plant pass 2, final)>.crown.by_end.friction_held.levels.<level>.rows[phase=ramp_up, point=end] (the placehold |
| ramp_up | unwind reel motor torque (motor shaft, ramp_up start) | 464.66526074185515 |  | computed | TODAY | reels.reels.unwind.points[ramp_up,start] |
| ramp_up | unwind tension error without inertia compensation (ramp_up start) | 438.4777310081525 | 1368.0 (computed) | computed | TODAY | reels.reels.unwind.points[ramp_up,start] |
| ramp_up | rewind reel motor torque (motor shaft, ramp_up start) | 302.7562509602169 |  | computed | TODAY | reels.reels.rewind.points[ramp_up,start] |
| ramp_up | rewind tension error without inertia compensation (ramp_up start) | -1106.5650733706038 | 907.2 (computed) | computed | TODAY | reels.reels.rewind.points[ramp_up,start] |
| ramp_up | unwind reel motor torque (motor shaft, ramp_up end) | 464.5038951505199 |  | computed | TODAY | reels.reels.unwind.points[ramp_up,end] |
| ramp_up | unwind tension error without inertia compensation (ramp_up end) | 437.73443194206834 | 1368.0 (computed) | computed | TODAY | reels.reels.unwind.points[ramp_up,end] |
| ramp_up | rewind reel motor torque (motor shaft, ramp_up end) | 302.84313385129775 |  | computed | TODAY | reels.reels.rewind.points[ramp_up,end] |
| ramp_up | rewind tension error without inertia compensation (ramp_up end) | -1082.1100512848948 | 907.2 (computed) | computed | TODAY | reels.reels.rewind.points[ramp_up,end] |
| reach_run | time when the run speed is reached | 79.4 |  | computed | TODAY | timeline.phases[ramp_up].end_time_s |
| reach_run | thermal crown when the run speed is reached (share of steady) | 0.0760205313622965 |  | computed | TODAY | crown.by_end.friction_held.crown.ramps[ramp_up] |
| reach_run | bending move from reaching run speed to the hot roll | -47537.26391180535 |  | computed | NEW | crown rows [ramp_up,end] and [steady,end] |
| reach_run | time until the bending has moved 90 % of the way to the hot roll | null |  | computed | NEW | read from the crown rows (interval of stack times); no new physics |
| reach_run | screw move from the run position that holds the gauge | {"friction_held": 0.0, "placeholder_law": 0.0} |  | computed | TODAY | setup_check.along_coil.passes.<F2 0.030->0.018 mm (plant pass 2, final)>.speed_states.states.<end>[u=10.0].held_gauge.screw_move_m |
| reach_run | expected roll force (gauge held at the run gauge) | 1843256.8799036415 | 5970000.0 (entered) | computed | TODAY | setup_check.along_coil.passes.<F2 0.030->0.018 mm (plant pass 2, final)>.speed_states.states.<end>[u=10.0].held_gauge.force_n |
| run | roll force | 1843256.8799036415 | 5970000.0 (entered) | computed | TODAY | setup_check.passes[F2 0.030->0.018 mm (plant pass 2, final)].rows[mill_force] |
| run | main drive power | 61317.126502062696 | 650000.0 (entered) | computed | TODAY | setup_check.passes[F2 0.030->0.018 mm (plant pass 2, final)].rows[mill_power] |
| run | roll surface speed | 7.646039858801183 | 25.0 (entered) | computed | TODAY | setup_check.passes[F2 0.030->0.018 mm (plant pass 2, final)].rows[mill_speed] |
| run | entry tension as unwind reel force | 1368.0 | 1125.0 (entered) | computed | TODAY | setup_check.passes[F2 0.030->0.018 mm (plant pass 2, final)].rows[reel_tension_entry] |
| run | exit tension as rewind reel force | 907.2 | 1875.0 (entered) | computed | TODAY | setup_check.passes[F2 0.030->0.018 mm (plant pass 2, final)].rows[reel_tension_exit] |
| run | bending for a flat strip (hot roll, steady state) | 302667.6288812338 | [-250000.0, 400000.0] (entered) | computed | TODAY | setup_check.passes[F2 0.030->0.018 mm (plant pass 2, final)].rows[bending_range] |
| run | chatter critical speed (a computed limit) | null |  | computed | TODAY | setup_check.passes[F2 0.030->0.018 mm (plant pass 2, final)].rows[chatter_marks] |
| run | gauge budget against the tolerance | 0.0663776080638735 | 0.03 (published) | computed | TODAY | setup_check.passes[F2 0.030->0.018 mm (plant pass 2, final)].rows[thickness] |
| run | reduction against the herringbone band | 0.4 | 0.4 (published) | computed | TODAY | setup_check.passes[F2 0.030->0.018 mm (plant pass 2, final)].rows[herringbone] |
| run | roll-gap model range | null |  | computed | TODAY | setup_check.passes[F2 0.030->0.018 mm (plant pass 2, final)].rows[model_domain] |
| run | run speed (set-point) | 10.0 |  | computed | TODAY | timeline.run_speed_m_s |
| run | thermal crown of the work roll (on radius) | 5.316269164314385e-06 |  | computed | TODAY | crown.by_end.friction_held.levels.pointwise.rows[steady,end] |
| run | bending for a flat strip per chock (warm roll: back-to-back coil) | null |  | needs this input | NEW | coil_crown runs one roll start per run (along_coil.roll_start); the warm column needs the crown part run a second time with roll_start 'steady' (about 27 s more |
| slow_down | slow-down trigger: entry coil radius | 0.15247450869697804 |  | computed | TODAY | timeline.slow_down_trigger |
| slow_down | time of the trigger | 4025.1696811639777 |  | computed | TODAY | timeline.slow_down_trigger.time_s |
| slow_down | bending for a flat strip per chock (hot roll, cold start) | {"pointwise": 302667.69553187053, "kernel": 305691.6269960825} | [-250000.0, 400000.0] (entered) | computed | TODAY | setup_check.along_coil.passes.<F2 0.030->0.018 mm (plant pass 2, final)>.crown.by_end.friction_held.levels.<level>.rows[phase=steady, point=end] (the placeholde |
| ramp_down | slow-down rate; time; exit length | [0.5, 19.4, 99.91] |  | computed | TODAY | timeline.ramps.down |
| ramp_down | screw schedule against speed (as the speed-up, reversed) | null |  | computed | TODAY | setup_check.along_coil.passes.<F2 0.030->0.018 mm (plant pass 2, final)>.speed_states.states |
| ramp_down | bending for a flat strip per chock (hot roll, cold start) | {"pointwise": 306247.66081158107, "kernel": 309260.60570239957} | [-250000.0, 400000.0] (entered) | computed | TODAY | setup_check.along_coil.passes.<F2 0.030->0.018 mm (plant pass 2, final)>.crown.by_end.friction_held.levels.<level>.rows[phase=deceleration, point=end] (the plac |
| ramp_down | unwind reel motor torque (motor shaft, deceleration start) | 307.3051088656977 |  | computed | TODAY | reels.reels.unwind.points[deceleration,start] |
| ramp_down | unwind tension error without inertia compensation (deceleration start) | -647.4523630990943 | 1368.0 (computed) | computed | TODAY | reels.reels.unwind.points[deceleration,start] |
| ramp_down | rewind reel motor torque (motor shaft, deceleration start) | 88.76697525004272 |  | computed | TODAY | reels.reels.rewind.points[deceleration,start] |
| ramp_down | rewind tension error without inertia compensation (deceleration start) | 729.3996915308869 | 907.2 (computed) | computed | TODAY | reels.reels.rewind.points[deceleration,start] |
| ramp_down | unwind reel motor torque (motor shaft, deceleration end) | 305.69287600861236 |  | computed | TODAY | reels.reels.unwind.points[deceleration,end] |
| ramp_down | unwind tension error without inertia compensation (deceleration end) | -662.0267993978816 | 1368.0 (computed) | computed | TODAY | reels.reels.unwind.points[deceleration,end] |
| ramp_down | rewind reel motor torque (motor shaft, deceleration end) | 88.24971574093871 |  | computed | TODAY | reels.reels.rewind.points[deceleration,end] |
| ramp_down | rewind tension error without inertia compensation (deceleration end) | 730.6383959977292 | 907.2 (computed) | computed | TODAY | reels.reels.rewind.points[deceleration,end] |
| quick_stop | stop time and the reel torque and tension error at that rate | null |  | needs this input | NEW | a foil-mill listing gives 25 / 28 / 75 s for emergency / quick / normal stops [TR-DHM VP]; the reel budget at that rate is the ramp-down code with another rate  |
| tail | tail speed; length | [0.3, 15.0] |  | computed | TODAY | timeline |
| tail | roll force at no entry tension (gauge held) | 2053447.5347379455 | 5970000.0 (entered) | computed | TODAY | tail.states.friction_held[0.0] |
| tail | screw move at no entry tension (gauge held) | -9.108261709486508e-05 |  | computed | TODAY | tail.states.friction_held[0.0] |
| tail | gauge change at no entry tension (screw held) | {"gap_open": 0.03710512924353557, "rolls_touch": 0.025357693612962827} |  | computed | TODAY | tail.states.friction_held[0.0].held_screw |
| tail | where the tail leaves the tolerance (share of the entry tension) | {"gap_open": "leaves it between 10 % and 25 % of the entry tension", "rolls_touch": "stays within it down to no entry tension"} |  | computed | TODAY | tail.tolerance.by_end |
| tail | entry-span trough threshold (share of its run value) | [[1.0, 1.0], [0.5, 0.7071067811865475], [0.25, 0.5], [0.1, 0.31622776601683794], [0.02, 0.1414213562373095], [0.0, 0.0]] |  | computed | TODAY | tail.trough_threshold.rows |
| tail | tail pinching, fold-over, tail through the gap | null |  | no model | NO_MODEL | not buildable without plant data [TR judgement] |
| tail | press board or strip press before tension is lost | null |  | no model | NO_MODEL | plant practice [TR-US580 EX, TR-SPT15 FT]; not modelled |
| tail | unwind reel motor torque (motor shaft, tailout end) | 205.6103999999999 |  | computed | TODAY | reels.reels.unwind.points[tailout,end] |
| tail | rewind reel motor torque (motor shaft, tailout end) | 453.51826298764905 |  | computed | TODAY | reels.reels.rewind.points[tailout,end] |
| heel | wraps left on the entry spool | 10.0 |  | computed | TODAY | timeline.coil.heel_wraps |
| heel | heel length (entry strip; exit-gauge equivalent) | [9.43420273873015, 15.723671231216917] |  | computed | TODAY | timeline.coil |
