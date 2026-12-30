#!/bin/bash
# Run the band test modules in eight parallel groups plus the smoke script; print one line each.
# Every tests/test_band_*, test_setup_*, test_reject_*, test_coil_*, test_along_coil*,
# test_recipe_*, test_thin_*, test_spray_layout*, test_literature_* and test_real_* module must be named in a
# group (tests/test_setup_check.py checks it); the older v1 modules are left to CI.
# Usage (from the repository root): verify_tests.sh [extra test modules...]
S=/tmp/claude-0/-home-user-PhysicRollModel/2f99237c-57ca-5a74-a3d6-b1fb23e86cf7/scratchpad/vt
mkdir -p "$S"
python -m unittest tests.test_band_v2_sections tests.test_band_v2_process_sections tests.test_benchmarks tests.test_bite_tribology \
  tests.test_band_signatures tests.test_chatter tests.test_foil_bite tests.test_strip_shape \
  tests.test_roll_thermal tests.test_flatness_control tests.test_strip_buckling \
  tests.test_band_buckling_fe tests.test_band_width_coupling \
  tests.test_spray_header_options tests.test_wound_roll \
  tests.test_band_coil_winding tests.test_band_coil_temperature tests.test_nip_air_film tests.test_foil_gauge \
  tests.test_band_strip_coupling tests.test_coil_course tests.test_coil_states tests.test_reel_budget tests.test_coil_tail tests.test_band_friction_identification_scan > "$S/a.txt" 2>&1 &
python -m unittest tests.test_band_foil tests.test_band_plain tests.test_band_plain_partial tests.test_benchmarks_boe20 \
  tests.test_band_thermal_check tests.test_band_process_temperatures \
  tests.test_band_robustness_v2_sweep tests.test_band_diagnosis_reports \
   tests.test_mill_limits tests.test_roll_stack tests.test_roll_stack_refinement tests.test_band_roll_stack \
  tests.test_band_coil_winding_section tests.test_coil_crown_refinement tests.test_route_friction > "$S/b.txt" 2>&1 &
python -m unittest tests.test_band_lengthwise tests.test_band_diagnosis \
  tests.test_package_resources tests.test_band_products tests.test_band_extended_domain \
  tests.test_band_robustness tests.test_band_local tests.test_band_flatness_loop \
  tests.test_band_flatness_demos tests.test_band_flatness_demos_lengthwise \
  tests.test_band_stack_couplings tests.test_roll_ends tests.test_band_setup_path \
  tests.test_reject_limits tests.test_reject_register tests.test_setup_check_passes \
  tests.test_band_report_setup tests.test_along_coil tests.test_band_report_along_coil tests.test_band_report_recipe tests.test_setup_check_forces_range > "$S/c.txt" 2>&1 &
python -m unittest tests.test_band_survey tests.test_band_app tests.test_band_app_assets tests.test_band_app_drawing \
  tests.test_band_app_reopen tests.test_band_lengthwise_events tests.test_band_foil_demo \
  tests.test_band_plain_phase1 tests.test_band_local_sources tests.test_band_grinding \
  tests.test_band_step_test_demos tests.test_band_app_3d tests.test_limitations_register tests.test_band_app_issue95_output tests.test_band_plain_phase2 tests.test_band_demo_no_failures tests.test_band_edge_inputs tests.test_band_local_changes tests.test_band_coil_lane_invariance tests.test_band_supply_flow tests.test_model_cross_checks tests.test_foil_gauge_margins tests.test_spray_rows tests.test_band_app_phase3a tests.test_band_app_setup tests.test_band_app_along_coil tests.test_band_app_route_force tests.test_band_app_recipe tests.test_band_thermal_independent_sources tests.test_band_thermal_sources_checks tests.test_band_thermal_sensitivity_review tests.test_band_plain_answers tests.test_band_desktop tests.test_band_app_schema tests.test_band_app_runs tests.test_band_app_client_error tests.test_band_sheet tests.test_band_app_sheet tests.test_band_app_typed tests.test_band_app_view_pref tests.test_band_app_charts tests.test_band_app_thin tests.test_band_app_spray tests.test_band_app_gap_modulus tests.test_band_app_issue73 tests.test_band_app_issue93 tests.test_band_app_issue95_history tests.test_band_app_issue95_kinds tests.test_band_app_issue95_flatness_target tests.test_band_app_issue95_kinds2 tests.test_band_app_issue95_kinds3 tests.test_band_app_issue95_breaks tests.test_release_step tests.test_smoke_upgrade tests.test_band_app_issue99 tests.test_band_app_issue95_battery tests.test_band_app_issue100 tests.test_band_app_issue100_pitch tests.test_band_app_issue88_first_screen tests.test_band_app_issue88_rows tests.test_band_app_issue88_setup_rows tests.test_band_app_issue88_report tests.test_band_app_issue88_how_to_read tests.test_band_app_issue88_computed tests.test_band_app_issue88_moves tests.test_band_app_issue88_checks tests.test_band_app_issue88_trust tests.test_band_app_issue88_refusals tests.test_band_app_issue88_question_help tests.test_band_app_review_process tests.test_band_app_mill_modulus tests.test_band_app_plausible_mill tests.test_band_app_rules_yield_setup tests.test_seventh_exception tests.test_eighth_exception tests.test_council_findings tests.test_band_app_review_metallurgy tests.test_verify_additive tests.test_engine_text_corrections tests.test_authorship tests.test_published_cases tests.test_science_council_fixes tests.test_band_app_issue101 "$@" > "$S/d.txt" 2>&1 &
python -m unittest tests.test_band_absent_inputs tests.test_band_sensors \
  tests.test_band_sensors_gauge tests.test_band_strip_temperature \
  tests.test_band_friction_stripes tests.test_band_roll_profile tests.test_halfspace_bite \
  tests.test_halfspace_bite_cases tests.test_halfspace_bite_branch \
  tests.test_halfspace_bite_sensitivity tests.test_halfspace_bite_modes \
  tests.test_band_halfspace tests.test_band_halfspace_default tests.test_band_halfspace_digits \
  tests.test_asperity_contact tests.test_band_friction_identification \
  tests.test_band_rate_temperature tests.test_band_heat_partition tests.test_roll_skin \
  tests.test_band_spray_calibration \
  tests.test_roll_stack_full tests.test_roll_stack_full_refinement tests.test_band_roll_stack_full \
  tests.test_recipe_rules tests.test_recipe_nominal tests.test_recipe_search tests.test_recipe_check tests.test_recipe_record tests.test_recipe_verify tests.test_coil_crown > "$S/e.txt" 2>&1 &
python -m unittest tests.test_band_event_position tests.test_band_material_selection \
  tests.test_band_operating_bite_missing tests.test_band_pass_identity tests.test_band_single_source \
  tests.test_band_survey_chatter tests.test_band_survey_guards tests.test_band_survey_own_mill \
  tests.test_band_survey_template_all tests.test_band_survey_template_mill \
  tests.test_band_thermal_buildup tests.test_band_thermal_case_identity tests.test_band_thermal_rows \
  tests.test_band_thermal_sensitivity tests.test_mill_dynamics \
  tests.test_band_stack_operating_state tests.test_setup_check tests.test_setup_check_targets \
  tests.test_setup_check_sensitivity tests.test_setup_check_speed tests.test_speed_law tests.test_setup_check_forces tests.test_route_friction_closure tests.test_setup_check_off_centre > "$S/f.txt" 2>&1 &
(python -m unittest tests.test_thin_floors tests.test_thin_force_records tests.test_literature_records tests.test_literature_material tests.test_spray_layout tests.test_spray_layout_typical tests.test_spray_layout_blocks_checked tests.test_literature_stack_law tests.test_thin_roll_gap tests.test_thin_roll_gap_not_used tests.test_thin_doubled tests.test_thin_below_8 tests.test_thin_doubled_rules tests.test_thin_gauge_noise tests.test_thin_anneal tests.test_literature_spray_band tests.test_literature_wan97 > "$S/g.txt" 2>&1; echo "group g (SPEC29): $(tail -n 3 "$S/g.txt" | tr '\n' ' ')") &
# group h (SPEC30, group 8): the tests/test_real_* modules, filled by the SPEC30 packages
(python -m unittest tests.test_real_flat_rolls tests.test_real_packing tests.test_real_idle_rolls tests.test_real_standstill tests.test_real_between_passes tests.test_real_header_feed tests.test_real_full_length_rows tests.test_real_roll_set tests.test_band_app_roll_set tests.test_band_app_between_passes tests.test_band_app_header_feed tests.test_band_app_machine_today > "$S/h.txt" 2>&1; echo "group h (SPEC30): $(tail -n 3 "$S/h.txt" | tr '\n' ' ')") &
wait
for f in a b c d e f; do echo "group $f: $(tail -n 3 "$S/$f.txt" | tr '\n' ' ')"; grep -h "^FAIL:\|^ERROR:" "$S/$f.txt"; done
python scripts/smoke.py > "$S/smoke.txt" 2>&1; echo "smoke exit $?"
