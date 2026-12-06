# State table, mill-data scenario, F1 (live set-up path run)

| state | quantity | value (per end where there are ends) | limit (origin) | status | build | source / note |
|---|---|---|---|---|---|---|
| threading | strip speed while threading | 0.3 |  | computed | TODAY | timeline.thread_speed_m_s |
| threading | time and exit length of threading | [40.0, 12.0] |  | computed | TODAY | timeline.phases[threading] |
| threading | tensions while threading | null |  | no model | NO_MODEL | the head runs without tension until it is on the reel; the roll gap at no entry AND no exit tension is not solved (the tail estimate drops the entry tension onl |
| threading | gauge of the strip head at thread speed | null |  | no model | NO_MODEL | not buildable without plant data [TR judgement]: the foil roll-gap models stop at thread-speed friction (L-BITE-11) |
| threading | draw-in of the head through a closed gap (largest draft mu^2 R) | null |  | computed | NEW | TR 1.1 (a) [from memory, textbook]; one formula; at foil drafts it never limits |
| threading | screw move from the run position that holds the gauge | {"friction_held": 0.0, "placeholder_law": "refused: the foil roll-gap model refuses the pass at a friction of 0.0552: the friction reaches the"} |  | computed | TODAY | setup_check.along_coil.passes.<F1 0.050->0.030 mm (plant pass 1; 30 um assumed)>.speed_states.states.<end>[u=0.3].held_gauge.screw_move_m |
| threading | expected roll force (gauge held at the run gauge) | 1150325.599127737 | 5970000.0 (entered) | computed | TODAY | setup_check.along_coil.passes.<F1 0.050->0.030 mm (plant pass 1; 30 um assumed)>.speed_states.states.<end>[u=0.3].held_gauge.force_n |
| threading | exit gauge change if the screw stays at its run position | {"friction_held": {"gap_open": 0.0, "rolls_touch": 0.0}, "placeholder_law": "refused: the foil roll-gap model refuses the pass at a friction of 0.0552: the friction reaches the"} |  | computed | TODAY | setup_check.along_coil.passes.<F1 0.050->0.030 mm (plant pass 1; 30 um assumed)>.speed_states.states.<end>[u=0.3].held_screw.<response>.change_fraction |
| threading | strip exit temperature | {"friction_held": 333.4311536187264, "placeholder_law": "refused: the foil roll-gap model refuses the pass at a friction of 0.0552: the friction reaches the"} |  | computed | TODAY | setup_check.along_coil.passes.<F1 0.050->0.030 mm (plant pass 1; 30 um assumed)>.speed_states.states.<end>[u=0.3].strip_exit_temperature_k |
| threading | main drive motor power | {"friction_held": 2365.357252580389, "placeholder_law": "refused"} | 650000.0 (entered) | computed | TODAY | setup_check.along_coil.passes.<F1 0.050->0.030 mm (plant pass 1; 30 um assumed)>.reels.main_drive.ends |
| threading | bending for a flat strip per chock (cold roll, cold start) | {"pointwise": 196879.9769520682, "kernel": 200424.2166381832} | [-250000.0, 400000.0] (entered) | computed | TODAY | setup_check.along_coil.passes.<F1 0.050->0.030 mm (plant pass 1; 30 um assumed)>.crown.by_end.friction_held.levels.<level>.rows[phase=threading, point=start] (t |
| threading | bending for a flat strip per chock (warm roll: back-to-back coil) | null |  | needs this input | NEW | coil_crown runs one roll start per run (along_coil.roll_start); the warm column needs the crown part run a second time with roll_start 'steady' (about 27 s more |
| threading | thermal crown of the work roll (on radius) | 4.2681060012026143e-08 |  | computed | TODAY | crown.by_end.friction_held.levels.pointwise.rows[threading,end] |
| threading | work rolls touching outside the strip (roll contact force) | 261839.68054649126 |  | computed | TODAY | crown...rows[threading,start].kiss_force_n |
| threading | coolant and spray setting | null |  | no model | NO_MODEL | the spray header is held as entered in every state; no model proposes a coolant setting by state (the flatness loop, opt-in, gives steady zone levels only) |
| tension_on | time with tension coming on at thread speed | 20.0 |  | computed | TODAY | timeline.phases |
| tension_on | wraps on the rewind before tension | null |  | needs this input | NO_MODEL | plant practice (1.5 wraps with a gripper, 2-3 under a belt wrapper [TR 1.1 (e)]); no model of first-wrap holding |
| tension_on | tension build-up in the spans (time) | null |  | no model | NO_MODEL | span-reel-gap transient, TR rank 7: planned later |
| tension_on | unwind reel motor torque (motor shaft, tension_on end) | 1049.6389745226888 |  | computed | TODAY | reels.reels.unwind.points[tension_on,end] |
| tension_on | rewind reel motor torque (motor shaft, tension_on end) | 216.82348946826534 |  | computed | TODAY | reels.reels.rewind.points[tension_on,end] |
| tension_on | entry tension as unwind reel force (set-point reached) | 2100.0 | 4355.0 (entered) | computed | TODAY | setup_check.passes[F1 0.050->0.030 mm (plant pass 1; 30 um assumed)].rows[reel_tension_entry] |
| tension_on | exit tension as rewind reel force (set-point reached) | 1440.0 | 1875.0 (entered) | computed | TODAY | setup_check.passes[F1 0.050->0.030 mm (plant pass 1; 30 um assumed)].rows[reel_tension_exit] |
| ramp_up | speed-up rate; time; exit length | [0.5, 25.4, 168.91] |  | computed | TODAY | timeline.ramps.up |
| ramp_up | screw schedule against speed (move from the run position) | {"friction_held": [[0.3, 0.0], [1.3, 0.0], [2.6, 0.0], [5.2, 0.0], [7.8, 0.0], [10.4, 0.0], [13.0, 0.0]], "placeholder_law": [[0.3, null], [1.3, null], [2.6, -0.0007943247676181... |  | computed | TODAY | setup_check.along_coil.passes.<F1 0.050->0.030 mm (plant pass 1; 30 um assumed)>.speed_states.states |
| ramp_up | largest roll force during the ramp | {"friction_held": 1150325.599127737, "placeholder_law": 2983382.755169719} | 5970000.0 (entered) | computed | TODAY | setup_check.along_coil.passes.<F1 0.050->0.030 mm (plant pass 1; 30 um assumed)>.speed_states.states |
| ramp_up | gauge error left by the tension error (ramp only) | {"without_compensation.gap_open": 0.09807676881790377, "without_compensation.rolls_touch": 0.07118348671122975, "with_compensation.gap_open": 0.005203143837183004, "with_compens... |  | computed | TODAY | reels.gauge_error.phases[ramp_up] |
| ramp_up | gauge loop through the ramp (delay changing with speed) | null |  | no model | NO_MODEL | TR rank 8: planned later |
| ramp_up | bending for a flat strip per chock (cold roll, cold start) | {"pointwise": 189280.96349255388, "kernel": 192852.47793994928} | [-250000.0, 400000.0] (entered) | computed | TODAY | setup_check.along_coil.passes.<F1 0.050->0.030 mm (plant pass 1; 30 um assumed)>.crown.by_end.friction_held.levels.<level>.rows[phase=ramp_up, point=end] (the p |
| ramp_up | unwind reel motor torque (motor shaft, ramp_up start) | 830.5201293393548 |  | computed | TODAY | reels.reels.unwind.points[ramp_up,start] |
| ramp_up | unwind tension error without inertia compensation (ramp_up start) | 438.3884231187672 | 2100.0 (computed) | computed | TODAY | reels.reels.unwind.points[ramp_up,start] |
| ramp_up | rewind reel motor torque (motor shaft, ramp_up start) | 382.98838180823793 |  | computed | TODAY | reels.reels.rewind.points[ramp_up,start] |
| ramp_up | rewind tension error without inertia compensation (ramp_up start) | -1103.5586852529723 | 1440.0 (computed) | computed | TODAY | reels.reels.rewind.points[ramp_up,start] |
| ramp_up | unwind reel motor torque (motor shaft, ramp_up end) | 828.8773157827529 |  | computed | TODAY | reels.reels.unwind.points[ramp_up,end] |
| ramp_up | unwind tension error without inertia compensation (ramp_up end) | 436.29577522729187 | 2100.0 (computed) | computed | TODAY | reels.reels.unwind.points[ramp_up,end] |
| ramp_up | rewind reel motor torque (motor shaft, ramp_up end) | 386.192468977153 |  | computed | TODAY | reels.reels.rewind.points[ramp_up,end] |
| ramp_up | rewind tension error without inertia compensation (ramp_up end) | -1038.1980283954824 | 1440.0 (computed) | computed | TODAY | reels.reels.rewind.points[ramp_up,end] |
| reach_run | time when the run speed is reached | 85.4 |  | computed | TODAY | timeline.phases[ramp_up].end_time_s |
| reach_run | thermal crown when the run speed is reached (share of steady) | 0.09015212036037372 |  | computed | TODAY | crown.by_end.friction_held.crown.ramps[ramp_up] |
| reach_run | bending move from reaching run speed to the hot roll | -70936.65474751232 |  | computed | NEW | crown rows [ramp_up,end] and [steady,end] |
| reach_run | time until the bending has moved 90 % of the way to the hot roll | null |  | computed | NEW | read from the crown rows (interval of stack times); no new physics |
| reach_run | screw move from the run position that holds the gauge | {"friction_held": 0.0, "placeholder_law": 0.0} |  | computed | TODAY | setup_check.along_coil.passes.<F1 0.050->0.030 mm (plant pass 1; 30 um assumed)>.speed_states.states.<end>[u=13.0].held_gauge.screw_move_m |
| reach_run | expected roll force (gauge held at the run gauge) | 1150325.599127737 | 5970000.0 (entered) | computed | TODAY | setup_check.along_coil.passes.<F1 0.050->0.030 mm (plant pass 1; 30 um assumed)>.speed_states.states.<end>[u=13.0].held_gauge.force_n |
| run | roll force | 1150325.599127737 | 5970000.0 (entered) | computed | TODAY | setup_check.passes[F1 0.050->0.030 mm (plant pass 1; 30 um assumed)].rows[mill_force] |
| run | main drive power | 102498.81427848352 | 650000.0 (entered) | computed | TODAY | setup_check.passes[F1 0.050->0.030 mm (plant pass 1; 30 um assumed)].rows[mill_power] |
| run | roll surface speed | 10.927593108131608 | 25.0 (entered) | computed | TODAY | setup_check.passes[F1 0.050->0.030 mm (plant pass 1; 30 um assumed)].rows[mill_speed] |
| run | entry tension as unwind reel force | 2100.0 | 4355.0 (entered) | computed | TODAY | setup_check.passes[F1 0.050->0.030 mm (plant pass 1; 30 um assumed)].rows[reel_tension_entry] |
| run | exit tension as rewind reel force | 1440.0 | 1875.0 (entered) | computed | TODAY | setup_check.passes[F1 0.050->0.030 mm (plant pass 1; 30 um assumed)].rows[reel_tension_exit] |
| run | bending for a flat strip (hot roll, steady state) | 118131.90697133307 | [-250000.0, 400000.0] (entered) | computed | TODAY | setup_check.passes[F1 0.050->0.030 mm (plant pass 1; 30 um assumed)].rows[bending_range] |
| run | chatter critical speed (a computed limit) | null |  | computed | TODAY | setup_check.passes[F1 0.050->0.030 mm (plant pass 1; 30 um assumed)].rows[chatter_marks] |
| run | gauge budget against the tolerance | null |  | computed | TODAY | setup_check.passes[F1 0.050->0.030 mm (plant pass 1; 30 um assumed)].rows[thickness] |
| run | reduction against the herringbone band | 0.4 | 0.4 (published) | computed | TODAY | setup_check.passes[F1 0.050->0.030 mm (plant pass 1; 30 um assumed)].rows[herringbone] |
| run | roll-gap model range | null |  | computed | TODAY | setup_check.passes[F1 0.050->0.030 mm (plant pass 1; 30 um assumed)].rows[model_domain] |
| run | run speed (set-point) | 13.0 |  | computed | TODAY | timeline.run_speed_m_s |
| run | thermal crown of the work roll (on radius) | 8.934781052306347e-06 |  | computed | TODAY | crown.by_end.friction_held.levels.pointwise.rows[steady,end] |
| run | bending for a flat strip per chock (warm roll: back-to-back coil) | null |  | needs this input | NEW | coil_crown runs one roll start per run (along_coil.roll_start); the warm column needs the crown part run a second time with roll_start 'steady' (about 27 s more |
| slow_down | slow-down trigger: entry coil radius | 0.15622567373847945 |  | computed | TODAY | timeline.slow_down_trigger |
| slow_down | time of the trigger | 1888.2607805012208 |  | computed | TODAY | timeline.slow_down_trigger.time_s |
| slow_down | bending for a flat strip per chock (hot roll, cold start) | {"pointwise": 118344.30874504156, "kernel": 121510.70713801368} | [-250000.0, 400000.0] (entered) | computed | TODAY | setup_check.along_coil.passes.<F1 0.050->0.030 mm (plant pass 1; 30 um assumed)>.crown.by_end.friction_held.levels.<level>.rows[phase=steady, point=end] (the pl |
| ramp_down | slow-down rate; time; exit length | [0.5, 25.4, 168.91] |  | computed | TODAY | timeline.ramps.down |
| ramp_down | screw schedule against speed (as the speed-up, reversed) | null |  | computed | TODAY | setup_check.along_coil.passes.<F1 0.050->0.030 mm (plant pass 1; 30 um assumed)>.speed_states.states |
| ramp_down | bending for a flat strip per chock (hot roll, cold start) | {"pointwise": 124549.06621043777, "kernel": 127768.40085713634} | [-250000.0, 400000.0] (entered) | computed | TODAY | setup_check.along_coil.passes.<F1 0.050->0.030 mm (plant pass 1; 30 um assumed)>.crown.by_end.friction_held.levels.<level>.rows[phase=deceleration, point=end] ( |
| ramp_down | unwind reel motor torque (motor shaft, deceleration start) | 424.9628288771811 |  | computed | TODAY | reels.reels.unwind.points[deceleration,start] |
| ramp_down | unwind tension error without inertia compensation (deceleration start) | -620.1856052710357 | 2100.0 (computed) | computed | TODAY | reels.reels.unwind.points[deceleration,start] |
| ramp_down | rewind reel motor torque (motor shaft, deceleration start) | 355.1893906474884 |  | computed | TODAY | reels.reels.rewind.points[deceleration,start] |
| ramp_down | rewind tension error without inertia compensation (deceleration start) | 726.897008889889 | 1440.0 (computed) | computed | TODAY | reels.reels.rewind.points[deceleration,start] |
| ramp_down | unwind reel motor torque (motor shaft, deceleration end) | 416.53631707655256 |  | computed | TODAY | reels.reels.unwind.points[deceleration,end] |
| ramp_down | unwind tension error without inertia compensation (deceleration end) | -658.9730904892097 | 2100.0 (computed) | computed | TODAY | reels.reels.unwind.points[deceleration,end] |
| ramp_down | rewind reel motor torque (motor shaft, deceleration end) | 354.5995977918505 |  | computed | TODAY | reels.reels.rewind.points[deceleration,end] |
| ramp_down | rewind tension error without inertia compensation (deceleration end) | 730.3841525696486 | 1440.0 (computed) | computed | TODAY | reels.reels.rewind.points[deceleration,end] |
| quick_stop | stop time and the reel torque and tension error at that rate | null |  | needs this input | NEW | a foil-mill listing gives 25 / 28 / 75 s for emergency / quick / normal stops [TR-DHM VP]; the reel budget at that rate is the ramp-down code with another rate  |
| tail | tail speed; length | [0.3, 15.0] |  | computed | TODAY | timeline |
| tail | roll force at no entry tension (gauge held) | 1306467.4203835295 | 5970000.0 (entered) | computed | TODAY | tail.states.friction_held[0.0] |
| tail | screw move at no entry tension (gauge held) | -6.766145587751005e-05 |  | computed | TODAY | tail.states.friction_held[0.0] |
| tail | gauge change at no entry tension (screw held) | {"gap_open": 0.0531978242215479, "rolls_touch": 0.03884310905810296} |  | computed | TODAY | tail.states.friction_held[0.0].held_screw |
| tail | where the tail leaves the tolerance (share of the entry tension) | {"gap_open": "leaves it between 25 % and 50 % of the entry tension", "rolls_touch": "leaves it between 25 % and 50 % of the entry tension"} |  | computed | TODAY | tail.tolerance.by_end |
| tail | entry-span trough threshold (share of its run value) | [[1.0, 1.0], [0.5, 0.7071067811865476], [0.25, 0.5], [0.1, 0.316227766016838], [0.02, 0.1414213562373095], [0.0, 0.0]] |  | computed | TODAY | tail.trough_threshold.rows |
| tail | tail pinching, fold-over, tail through the gap | null |  | no model | NO_MODEL | not buildable without plant data [TR judgement] |
| tail | press board or strip press before tension is lost | null |  | no model | NO_MODEL | plant practice [TR-US580 EX, TR-SPT15 FT]; not modelled |
| tail | unwind reel motor torque (motor shaft, tailout end) | 316.0499999999999 |  | computed | TODAY | reels.reels.unwind.points[tailout,end] |
| tail | rewind reel motor torque (motor shaft, tailout end) | 719.7836074821377 |  | computed | TODAY | reels.reels.rewind.points[tailout,end] |
| heel | wraps left on the entry spool | 10.0 |  | computed | TODAY | timeline.coil.heel_wraps |
| heel | heel length (entry strip; exit-gauge equivalent) | [9.440485924037327, 15.734143206728879] |  | computed | TODAY | timeline.coil |
