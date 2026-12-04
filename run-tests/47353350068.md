# Run tests — run 47353350068

- Title: chore: training diagnosis for dioceseofkerry [push_recipe]
- Event: push · branch main · commit dfdcf09b
- Started: 2026-12-04T14:23:04Z · updated: 2026-12-04T14:25:21Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/47353350068

## Jobs

- test: failure
    - step 'Run tests': failure

## Warnings and errors (1)

- **failure**: Process completed with exit code 1.

## Failed step log (last 600 lines)

```
test	Run tests	2026-12-04T14:24:47.6793033Z tests/test_ocr_speed.py::test_drawn_rule_still_found ^[[32mPASSED^[[0m^[[33m              [ 62%]^[[0m
test	Run tests	2026-12-04T14:24:47.6823070Z tests/test_ocr_speed.py::test_collapse_ocr_spacing_cache_gives_same_text ^[[32mPASSED^[[0m^[[33m [ 62%]^[[0m
test	Run tests	2026-12-04T14:24:47.6879842Z tests/test_ocr_speed.py::test_page_cache_off_by_default ^[[32mPASSED^[[0m^[[33m           [ 62%]^[[0m
test	Run tests	2026-12-04T14:24:47.6929438Z tests/test_ocr_speed.py::test_page_cache_reuses_and_follows_content ^[[32mPASSED^[[0m^[[33m [ 62%]^[[0m
test	Run tests	2026-12-04T14:24:47.7178341Z tests/test_ocr_speed.py::test_unchanged_mega_is_skipped_until_content_changes ^[[32mPASSED^[[0m^[[33m [ 62%]^[[0m
test	Run tests	2026-12-04T14:24:47.7196495Z tests/test_ocr_speed.py::test_ocr_workflow_skips_unchanged_and_can_force ^[[32mPASSED^[[0m^[[33m [ 62%]^[[0m
test	Run tests	2026-12-04T14:24:47.7233177Z tests/test_ocr_speed.py::test_groq_text_skips_retired_model_then_remembers ^[[32mPASSED^[[0m^[[33m [ 62%]^[[0m
test	Run tests	2026-12-04T14:24:47.7253298Z tests/test_ocr_speed.py::test_groq_switched_off_when_every_model_missing ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:24:47.7307485Z tests/test_ocr_speed.py::test_events_reused_for_same_text_and_kept_on_outage ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:24:47.7333604Z tests/test_ocr_speed.py::test_prefetch_runs_pages_in_parallel_only_when_asked ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:24:47.7354060Z tests/test_ocr_speed.py::test_groq_busy_model_hands_call_to_next_then_rests ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:24:47.7370664Z tests/test_ocr_speed.py::test_events_reply_shapes[[{"title": "Bingo"}]-titles0] ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:24:47.7387027Z tests/test_ocr_speed.py::test_events_reply_shapes[{"events": [{"title": "Bingo"}]}-titles1] ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:24:47.7403269Z tests/test_ocr_speed.py::test_events_reply_shapes[<think>hmm [x]</think>\n```json\n[{"title": "Bingo"}]\n```-titles2] ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:24:47.7419910Z tests/test_ocr_speed.py::test_events_reply_shapes[[{"title": "Bingo"}, {"title": "Quiz"}, {"title": "Cut-titles3] ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:24:47.7436307Z tests/test_ocr_speed.py::test_events_reply_shapes[{"events": []}-titles4] ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:24:47.7452228Z tests/test_ocr_speed.py::test_events_reply_shapes[No events here.-None] ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:24:47.7470957Z tests/test_ocr_speed.py::test_groq_empty_answer_tries_next_model ^[[32mPASSED^[[0m^[[33m  [ 63%]^[[0m
test	Run tests	2026-12-04T14:24:47.7507332Z tests/test_offload_pdfs.py::test_stage_then_apply_moves_small_pdfs_and_links ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:24:47.7528295Z tests/test_offload_pdfs.py::test_files_address_must_be_https ^[[32mPASSED^[[0m^[[33m      [ 63%]^[[0m
test	Run tests	2026-12-04T14:24:47.7546242Z tests/test_oneweb_newsletter.py::OnewebNewsletterUrlTests::test_generates_filename_variants ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:24:47.7563766Z tests/test_oneweb_newsletter.py::OnewebNewsletterUrlTests::test_rewrite_claudy_example_to_sunday ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:24:47.7584303Z tests/test_page_renderer.py::PageRendererTests::test_render_diocese_raphoe_page_down_and_connor_ampersand ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:24:47.7604802Z tests/test_page_renderer.py::PageRendererTests::test_render_diocese_raphoe_page_escapes_user_content ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:24:47.7625564Z tests/test_page_renderer.py::PageRendererTests::test_render_diocese_raphoe_page_links_to_internal_parish_pages ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:24:47.7649737Z tests/test_page_renderer.py::PageRendererTests::test_render_diocese_raphoe_page_uses_canonical_viewer_shell ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:24:47.7669939Z tests/test_page_renderer.py::PageRendererTests::test_render_diocese_raphoe_page_uses_placeholder_when_ocr_missing ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:24:47.7687397Z tests/test_parish_aliases.py::ParishAliasTests::test_armoy_and_ballintoy_are_ballycastle ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:24:47.7702894Z tests/test_parish_aliases.py::ParishAliasTests::test_ballintra_is_drumholm ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:24:47.7719560Z tests/test_parish_aliases.py::ParishAliasTests::test_bruckless_harvest_input_is_not_a_skip_alias ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:24:47.7735254Z tests/test_parish_aliases.py::ParishAliasTests::test_collapse_drops_duplicate_ballintra_row ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:24:47.7750795Z tests/test_parish_aliases.py::ParishAliasTests::test_drive_folder_listing_never_stays_ok ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:24:47.7766603Z tests/test_parish_aliases.py::ParishAliasTests::test_grid_uses_one_drumholm_ballintra_name ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:24:47.7782965Z tests/test_parish_aliases.py::ParishAliasTests::test_kilmacrenan_shares_gartan_termon_drive_file ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:24:47.7799315Z tests/test_parish_aliases.py::ParishAliasTests::test_legan_shares_ardagh_and_moydow ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:24:47.7814710Z tests/test_parish_aliases.py::ParishAliasTests::test_only_proved_aliases ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:24:47.7831418Z tests/test_parish_aliases.py::ParishAliasTests::test_proved_clogher_and_derry_shared_bulletins ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:24:47.7847787Z tests/test_parish_aliases.py::ParishAliasTests::test_recipes_keep_drumholm_pdf_and_mark_ballintra_alias ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:24:47.7864835Z tests/test_parish_aliases.py::ParishAliasTests::test_shared_url_doubles_collapse ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:24:47.7882793Z tests/test_parish_aliases.py::ParishAliasTests::test_st_carlo_twins_alias_ardfinnan_same_html_pin ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:24:47.7900915Z tests/test_parish_pages.py::LoadOkParishesTests::test_filters_by_diocese_and_outcome ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:24:47.7917075Z tests/test_parish_pages.py::LoadOkParishesTests::test_missing_file_returns_empty ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:24:47.7952327Z tests/test_parish_pages.py::SlicePdfPagesTests::test_clamps_out_of_range_pages ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:24:47.7968654Z tests/test_parish_pages.py::SlicePdfPagesTests::test_missing_pdf_returns_none ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:24:47.8005463Z tests/test_parish_pages.py::SlicePdfPagesTests::test_slices_expected_page_range ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:24:47.8033933Z tests/test_parish_pages.py::LoadMegaPageIndexTests::test_falls_back_to_docs_copy_of_the_same_pdf ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:24:47.8070631Z tests/test_parish_pages.py::LoadMegaPageIndexTests::test_ignores_docs_index_for_a_different_pdf ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:24:47.8139263Z tests/test_parish_pages.py::WriteParishPagesForDioceseTests::test_falls_back_gracefully_when_parish_not_found_in_ocr ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:24:47.8157990Z tests/test_parish_pages.py::WriteParishPagesForDioceseTests::test_no_ok_parishes_writes_nothing ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:24:47.8258327Z tests/test_parish_pages.py::WriteParishPagesForDioceseTests::test_page_index_writes_non_empty_parish_pdf ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:24:47.8276919Z tests/test_parish_pages.py::WriteParishPagesForDioceseTests::test_skips_holy_cross_even_when_marked_ok ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:24:47.8369808Z tests/test_parish_pages.py::WriteParishPagesForDioceseTests::test_writes_pages_with_sliced_pdf_and_ocr_html ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:24:47.8468376Z tests/test_parish_pages.py::PreferEmbeddedParishPagesTests::test_filename_sunday_does_not_caption_a_november_body ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:24:47.8627439Z tests/test_parish_pages.py::PreferEmbeddedParishPagesTests::test_prefers_embedded_slice_text_over_incomplete_vision ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:24:47.8647637Z tests/test_parish_pages.py::PreferEmbeddedParishPagesTests::test_write_text_strips_nuls_and_leaves_no_tmp ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:24:47.8664647Z tests/test_parish_pages.py::StaleParishCaptionTests::test_blank_date_does_not_invent_harvest_sunday ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:24:47.8681167Z tests/test_parish_pages.py::StaleParishCaptionTests::test_caption_uses_real_date_not_harvest_sunday ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:24:47.8696817Z tests/test_parish_pages.py::StaleParishCaptionTests::test_caption_without_date_does_not_invent_one ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:24:47.8721352Z tests/test_parish_pages.py::StaleParishCaptionTests::test_leftover_page_loses_this_week_caption ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:24:47.8745998Z tests/test_parish_pages.py::StaleParishCaptionTests::test_november_body_is_not_rendered_as_this_weeks_bulletin_text ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:24:47.8762079Z tests/test_parish_pages.py::StaleParishCaptionTests::test_ok_page_does_not_call_last_sunday_this_week ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:24:47.8778169Z tests/test_parish_pages.py::StaleParishCaptionTests::test_ok_page_keeps_this_sunday_caption ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:24:47.8817512Z tests/test_parish_pages.py::SliceMissingTests::test_apply_preserves_ok_and_homepage_ready_excludes_flag ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:24:47.8835064Z tests/test_parish_pickers.py::ParishPickerInferenceTests::test_junk_pdf_slug_keys_rejected ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:24:47.8853060Z tests/test_parish_pickers.py::ParishPickerInferenceTests::test_mcn_holy_cross ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:24:47.8869027Z tests/test_parish_pickers.py::ParishPickerInferenceTests::test_mcn_killybegs ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:24:47.8885702Z tests/test_parish_pickers.py::ParishPickerInferenceTests::test_normal_parish_site ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-04T14:24:47.8901830Z tests/test_parish_press_uploader_plugin.py::TestParishPressUploaderPlugin::test_main_plugin_file_exists ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-04T14:24:47.8921272Z tests/test_parish_press_uploader_plugin.py::TestParishPressUploaderPlugin::test_plugin_header_and_version ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-04T14:24:47.8938028Z tests/test_parish_press_uploader_plugin.py::TestParishPressUploaderPlugin::test_public_and_upload_routes_are_wired ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-04T14:24:47.8954974Z tests/test_parish_press_uploader_plugin.py::TestParishPressUploaderPlugin::test_service_worker_does_not_own_wp_admin ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-04T14:24:47.8971938Z tests/test_parish_press_uploader_plugin.py::TestParishPressUploaderPlugin::test_settings_link_and_side_menu_are_registered ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-04T14:24:47.8989458Z tests/test_parish_press_uploader_plugin.py::TestParishPressUploaderPlugin::test_upload_does_not_wipe_options_on_activate ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-04T14:24:47.9005131Z tests/test_parish_scan.py::test_facebook_and_no_website_are_left_out ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-04T14:24:47.9028471Z tests/test_parish_scan.py::test_fast_tries_the_page_that_worked_before ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-04T14:24:47.9054662Z tests/test_parish_scan.py::test_fast_scan_teaches_a_missed_week ^[[32mPASSED^[[0m^[[33m   [ 67%]^[[0m
test	Run tests	2026-12-04T14:24:47.9079969Z tests/test_parish_scan.py::test_deep_pass_finds_what_the_fast_pass_missed ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-04T14:24:47.9103299Z tests/test_parish_scan.py::test_active_recipe_is_not_rewritten ^[[32mPASSED^[[0m^[[33m    [ 67%]^[[0m
test	Run tests	2026-12-04T14:24:47.9120519Z tests/test_parish_splitter.py::SplitOcrByParishTests::test_split_ocr_by_parish_basic ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-04T14:24:47.9136817Z tests/test_parish_splitter.py::SplitOcrByParishTests::test_split_ocr_by_parish_no_markers_returns_empty ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-04T14:24:47.9162523Z tests/test_parish_splitter.py::SplitOcrHtmlByParishTests::test_chunk_html_does_not_leak_into_neighbour ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:24:47.9178671Z tests/test_parish_splitter.py::SplitOcrHtmlByParishTests::test_empty_fragment_returns_empty_chunks ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:24:47.9197547Z tests/test_parish_splitter.py::SplitOcrHtmlByParishTests::test_finds_page_aligned_ranges ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:24:47.9226062Z tests/test_parish_splitter.py::SplitOcrHtmlByParishTests::test_live_shaped_banner_same_paragraph_newline_no_br ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:24:47.9242568Z tests/test_parish_splitter.py::SplitOcrHtmlByParishTests::test_no_markers_returns_empty_with_none_pages ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:24:47.9270730Z tests/test_parish_splitter.py::SplitOcrHtmlByPageRangesTests::test_irish_alias_matches_gort_a_choirce_banner ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:24:47.9297298Z tests/test_parish_splitter.py::SplitOcrHtmlByPageRangesTests::test_page_ranges_match_plain_page_markers ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:24:47.9316056Z tests/test_parish_splitter.py::SplitOcrHtmlByPageRangesTests::test_slices_by_authoritative_page_index ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:24:47.9970762Z tests/test_parish_status.py::ParishStatusTests::test_builds_actionable_from_failed_and_stale ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:24:48.0750772Z tests/test_parish_status.py::ParishStatusTests::test_drive_folder_listing_is_failed_not_ok ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:24:48.0907248Z tests/test_parish_status.py::ParishStatusTests::test_harvest_note_copies_into_diagnosis_and_error ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:24:48.1531761Z tests/test_parish_status.py::ParishStatusTests::test_last_tested_at_keeps_previous_row_when_item_has_no_stamp ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:24:48.1561496Z tests/test_parish_status.py::ParishStatusTests::test_live_recipe_without_evidence_row_is_no_evidence ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:24:48.2085227Z tests/test_parish_status.py::ParishStatusTests::test_ok_and_stale_rows_record_bulletin_date ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:24:48.2121353Z tests/test_parish_status.py::ParishStatusTests::test_write_after_patch ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:24:48.2139213Z tests/test_parish_uploader_pdf.py::TestIsParishUploaderBulletinUrl::test_case_insensitive_extension ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:24:48.2155791Z tests/test_parish_uploader_pdf.py::TestIsParishUploaderBulletinUrl::test_recognises_every_supported_extension ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:24:48.2171717Z tests/test_parish_uploader_pdf.py::TestIsParishUploaderBulletinUrl::test_recognises_url_with_cache_bust_query ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:24:48.2187763Z tests/test_parish_uploader_pdf.py::TestIsParishUploaderBulletinUrl::test_rejects_non_uploader_urls ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:24:48.2204157Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_docx_url_still_tries_pdf_first ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:24:48.2219858Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_empty_url_returns_empty ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:24:48.2235827Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_every_candidate_starts_with_same_base_and_has_cache_bust ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:24:48.2251396Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_non_uploader_url_returns_empty ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:24:48.2267473Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_pdf_url_tries_pdf_first_then_all_other_extensions ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:24:48.2285767Z tests/test_parish_uploader_pdf.py::TestResolveDownloadCandidatesForUploaderUrls::test_non_uploader_url_still_gets_date_rewritten ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:24:48.2301578Z tests/test_parish_uploader_pdf.py::TestResolveDownloadCandidatesForUploaderUrls::test_non_uploader_url_unaffected_by_use_captured_url ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:24:48.2318490Z tests/test_parish_uploader_pdf.py::TestResolveDownloadCandidatesForUploaderUrls::test_uploader_url_expands_to_all_extensions_even_with_use_captured_url ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:24:48.2338091Z tests/test_parish_uploads.py::test_parse_upload_name ^[[32mPASSED^[[0m^[[33m              [ 69%]^[[0m
test	Run tests	2026-12-04T14:24:48.2368263Z tests/test_parish_uploads.py::test_newest_upload_inside_the_week_wins ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:24:48.2398868Z tests/test_parish_uploads.py::test_uploads_replace_the_recipe_and_bad_files_fall_back ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:24:48.2415391Z tests/test_parish_uploads.py::test_no_upload_folder_means_nothing_changes ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-04T14:24:48.2432278Z tests/test_parish_uploads.py::test_pickup_finds_new_uploads_once ^[[32mPASSED^[[0m^[[33m  [ 70%]^[[0m
test	Run tests	2026-12-04T14:24:48.2449878Z tests/test_parish_uploads.py::test_pickup_state_drops_old_names ^[[32mPASSED^[[0m^[[33m   [ 70%]^[[0m
test	Run tests	2026-12-04T14:24:48.2502209Z tests/test_parish_uploads.py::test_pickup_maps_every_harvest_diocese ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-04T14:24:48.2521537Z tests/test_parish_uploads.py::test_upload_parish_list_leaves_out_aliases ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-04T14:24:48.2543962Z tests/test_parish_uploads.py::test_upload_page_is_private_and_not_in_search ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-04T14:24:48.2561716Z tests/test_parishofardstraweast_recipe.py::ArdstrawEastRecipeTests::test_recipe_prints_latest_on_parishnews_page ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-04T14:24:48.2578876Z tests/test_parishofardstraweast_recipe.py::ArdstrawEastSkipNameTests::test_form_gdpr_privacy_and_parishioner_are_non_bulletin ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-04T14:24:48.2595644Z tests/test_parishofardstraweast_recipe.py::ArdstrawEastSkipNameTests::test_href_skip_list_blocks_form_and_keeps_july_article ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-04T14:24:48.2875292Z tests/test_parishofardstraweast_recipe.py::ArdstrawEastFreshnessTests::test_form_url_has_no_date_and_july_heading_is_stale ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-04T14:24:48.2895227Z tests/test_parishofmaghera_recipe.py::ParishOfMagheraRecipeTests::test_recipe_stacks_two_images_on_permanent_bulletin_page ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-04T14:24:48.2923156Z tests/test_patch_report.py::PatchReportTests::test_creates_report_when_missing ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-04T14:24:48.2959334Z tests/test_patch_report.py::PatchReportTests::test_patches_existing_failed_parish_to_downloaded ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-04T14:24:48.2981244Z tests/test_patch_report.py::PatchReportTests::test_reconcile_moves_inactive_failed_parishes_to_skipped ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-04T14:24:48.3007233Z tests/test_patch_report.py::PatchReportTests::test_stale_result_goes_to_stale_rejected_with_timestamp ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:24:48.3024237Z tests/test_pdf_compress.py::PdfCompressTests::test_ghostscript_cmd_downsamples_and_linearizes ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:24:48.3040240Z tests/test_pdf_compress.py::PdfCompressTests::test_missing_file_returns_false ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:24:48.3357890Z tests/test_pdf_compress.py::PdfCompressTests::test_two_page_reportlab_stays_valid ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:24:48.3378521Z tests/test_permanent_bulletin_fingerprints.py::test_same_url_same_size_changed_pdf_bytes_are_detectable ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:24:48.3396961Z tests/test_permanent_bulletin_fingerprints.py::test_identical_downloaded_pdf_has_same_fingerprint ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:24:48.3414180Z tests/test_permanent_bulletin_fingerprints.py::test_missing_file_does_not_produce_fingerprint ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:24:48.3590948Z tests/test_permanent_weekly_url_freshness.py::PermanentWeeklyUrlTests::test_current_masthead_overrides_old_wp_upload_directory ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:24:48.3889714Z tests/test_permanent_weekly_url_freshness.py::PermanentWeeklyUrlTests::test_outdated_masthead_does_not_override_old_wp_directory ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:24:48.3934089Z tests/test_permanent_weekly_url_freshness.py::PermanentWeeklyUrlTests::test_report_uses_proved_week_not_original_folder_year ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:24:48.3951670Z tests/test_pick_strategy.py::test_best_newsletter_link_index_picks_highest_number ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:24:48.3968606Z tests/test_pick_strategy.py::test_best_newsletter_link_index_bottom_tiebreak ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:24:48.3986192Z tests/test_pick_strategy.py::test_best_newsletter_link_index_portglenone_bulletins_folder ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:24:48.4260053Z tests/test_pick_strategy.py::test_best_scored_link_index_prefers_newer_slug_date ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:24:48.4537311Z tests/test_pick_strategy.py::test_best_scored_link_index_ignores_garbled_future_year_filename ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:24:48.4815943Z tests/test_pick_strategy.py::test_best_scored_link_index_ignores_two_digit_year_archive_slug ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:24:48.5094025Z tests/test_pick_strategy.py::test_best_scored_link_index_ignores_garbled_future_year_in_label_text ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:24:48.5113966Z tests/test_picker_challenge.py::PickerChallengeTests::test_empty_listing_keeps_pin ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:24:48.5133293Z tests/test_picker_challenge.py::PickerChallengeTests::test_equal_or_older_listing_keeps_pin ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:24:48.5151182Z tests/test_picker_challenge.py::PickerChallengeTests::test_far_ahead_listing_does_not_beat_pin ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:24:48.5169135Z tests/test_picker_challenge.py::PickerChallengeTests::test_newer_listing_beats_stale_pin ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:24:48.5187043Z tests/test_picker_challenge.py::PickerChallengeTests::test_next_sunday_on_the_list_does_not_replace_this_sunday ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:24:48.5460335Z tests/test_picker_challenge.py::PickerChallengeTests::test_undated_pin_beaten_by_this_week_listing ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:24:48.5479111Z tests/test_pipeline_modules.py::TextExtractTests::test_banner_only_page_is_sparse ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:24:48.5510588Z tests/test_pipeline_modules.py::TextExtractTests::test_extract_returns_none_for_empty_pdf ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:24:48.5528682Z tests/test_pipeline_modules.py::TextExtractTests::test_extract_returns_none_for_missing_file ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:24:48.5547144Z tests/test_pipeline_modules.py::ParishSplitterTests::test_split_finds_parish_sections ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:24:48.5565015Z tests/test_pipeline_modules.py::SiteHealthTests::test_hostname_from_url ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:24:48.5590492Z tests/test_pipeline_modules.py::SiteHealthTests::test_ok_resets_strikes ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:24:48.5610301Z tests/test_pipeline_modules.py::SiteHealthTests::test_probe_dns_localhost_ok ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:24:48.5637777Z tests/test_pipeline_modules.py::SiteHealthTests::test_record_probe_nxdomain_strikes ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:24:48.5663253Z tests/test_previous_sunday_schedule_ocr.py::test_previous_sunday_scanned_bulletin_can_prove_current_sunday_schedule ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:24:48.5690443Z tests/test_previous_sunday_schedule_ocr.py::test_previous_sunday_scan_without_target_schedule_stays_stale ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:24:48.5709439Z tests/test_previous_sunday_schedule_ocr.py::test_two_week_old_issue_is_not_accepted_by_schedule_ocr ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:24:48.5730274Z tests/test_previous_sunday_schedule_ocr.py::test_bulletin_dated_at_week_end_can_prove_target_sunday_schedule ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:24:48.5750175Z tests/test_previous_sunday_schedule_ocr.py::test_week_end_date_without_target_schedule_stays_rejected ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:24:48.5774854Z tests/test_previous_sunday_schedule_ocr.py::test_future_dated_weekly_issue_is_accepted_only_when_schedule_covers_target ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:24:48.5899386Z tests/test_previous_sunday_schedule_ocr.py::test_masthead_website_and_previous_issue_do_not_hide_current_schedule ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:24:48.5923895Z tests/test_priority_queue.py::OneParishDioceseTests::test_cloyne_is_not_fetched_in_every_diocese ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:24:48.5943852Z tests/test_priority_queue.py::PriorityQueueTests::test_escape_hatch_env_var_disables_priority_reordering ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:24:48.5963598Z tests/test_priority_queue.py::PriorityQueueTests::test_prioritise_keeps_unseen_parishes_in_original_order ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:24:48.5984046Z tests/test_priority_queue.py::PriorityQueueTests::test_prioritise_orders_highest_failures_then_alphabetical ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:24:48.6002029Z tests/test_raphoe_assets.py::RaphoeAssetsTests::test_drumholm_recipe_is_static_pdf ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:24:48.6020197Z tests/test_raphoe_assets.py::RaphoeAssetsTests::test_raphoe_bruckless_recipe_uses_cloud_folder ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:24:48.6038007Z tests/test_raphoe_assets.py::RaphoeAssetsTests::test_raphoe_contacts_file_contains_placeholder_entries ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:24:48.6056989Z tests/test_raphoe_assets.py::RaphoeAssetsTests::test_renamed_raphoe_evidence_file_is_structured ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-04T14:24:48.6074047Z tests/test_reader_count.py::test_page_counts_split_pdf_text_and_sparse_reader ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-04T14:24:48.6098069Z tests/test_reader_count.py::test_record_replaces_a_reread_and_summarises_the_week ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-04T14:24:48.6139829Z tests/test_reader_count.py::test_only_eight_weeks_are_kept ^[[32mPASSED^[[0m^[[33m        [ 74%]^[[0m
test	Run tests	2026-12-04T14:24:48.6157592Z tests/test_reader_count.py::test_diocese_from_mega_pdf_name ^[[32mPASSED^[[0m^[[33m       [ 74%]^[[0m
test	Run tests	2026-12-04T14:24:48.6176658Z tests/test_recipe_bom.py::test_kiltubrid_html_capture_is_visible_to_replay_and_fetcher ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-04T14:24:48.6195186Z tests/test_recipe_brain.py::test_mcn_camera_url_is_mcn_live ^[[32mPASSED^[[0m^[[33m       [ 74%]^[[0m
test	Run tests	2026-12-04T14:24:48.6212193Z tests/test_recipe_brain.py::test_mayo_listing_is_scrape_not_guid_pin ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-04T14:24:48.6229671Z tests/test_recipe_brain.py::test_theparishioner_listing_is_joomla_pdf ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-04T14:24:48.6246716Z tests/test_recipe_brain.py::test_arklow_homepage_date_is_in_brackets ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-04T14:24:48.6263728Z tests/test_recipe_brain.py::test_armagh_predicted_pdf_skips_listing_challenge ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-04T14:24:48.6280632Z tests/test_recipe_brain.py::test_adamstown_listing_stays_stale ^[[32mPASSED^[[0m^[[33m    [ 74%]^[[0m
test	Run tests	2026-12-04T14:24:48.6297641Z tests/test_recipe_brain.py::test_ashbourne_403_is_not_a_missing_file ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-04T14:24:48.6314933Z tests/test_recipe_brain.py::test_birr_bodyke_and_kerry_listings ^[[32mPASSED^[[0m^[[33m   [ 74%]^[[0m
test	Run tests	2026-12-04T14:24:48.6331983Z tests/test_recipe_brain.py::test_bree_and_booterstown_use_the_media_library ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-04T14:24:48.6350228Z tests/test_recipe_brain.py::test_listing_pdfs_proved_31_october ^[[32mPASSED^[[0m^[[33m   [ 75%]^[[0m
test	Run tests	2026-12-04T14:24:48.6367148Z tests/test_recipe_brain.py::test_churchmedia_is_api_newsletter ^[[32mPASSED^[[0m^[[33m    [ 75%]^[[0m
test	Run tests	2026-12-04T14:24:48.6384201Z tests/test_recipe_brain.py::test_churchservices_is_pointer_only ^[[32mPASSED^[[0m^[[33m   [ 75%]^[[0m
test	Run tests	2026-12-04T14:24:48.6401049Z tests/test_recipe_brain.py::test_current_newsletter_is_permanent_redirect ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-04T14:24:48.6420400Z tests/test_recipe_brain.py::test_unskip_permanent_redirect_disables_homepage_rescrape ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-04T14:24:48.6437112Z tests/test_recipe_brain.py::test_unknown_host_has_no_invented_hint ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-04T14:24:48.6454238Z tests/test_recipe_brain.py::test_cloyne_upload_is_the_forbidden_page_trick ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-04T14:24:48.6471122Z tests/test_recipe_brain.py::test_longford_pdf_folder_is_a_stored_step ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-04T14:24:48.6488288Z tests/test_recipe_brain.py::test_brain_steps_hold_the_hunt_lessons ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-04T14:24:48.6505253Z tests/test_recipe_brain.py::test_facebook_is_not_probed ^[[32mPASSED^[[0m^[[33m           [ 75%]^[[0m
test	Run tests	2026-12-04T14:24:48.6524155Z tests/test_recipe_brain.py::test_parish_site_gets_current_newsletter_and_wp_json_probes ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-04T14:24:48.6541364Z tests/test_recipe_brain.py::test_sunday_guess_includes_cloyne_and_longford_names ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-04T14:24:48.6561372Z tests/test_recipe_brain.py::test_bree_weekend_name_is_18_october_not_2018 ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-04T14:24:48.6580403Z tests/test_recipe_brain.py::test_bree_page_photo_is_this_sunday_once_the_week_rolls ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-04T14:24:48.6635301Z tests/test_recipe_brain.py::test_horeswood_thirtieth_sunday_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:24:48.6655247Z tests/test_recipe_brain.py::test_ferns_parish_weekend_file_is_this_sunday_not_2018 ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:24:48.6674099Z tests/test_recipe_brain.py::test_blanchardstown_iso_and_day_span_takes_sunday ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:24:48.6691983Z tests/test_recipe_brain.py::test_anspideal_irish_october_name_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:24:48.6709625Z tests/test_recipe_brain.py::test_anspideal_samhain_name_is_1_november ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:24:48.6988542Z tests/test_recipe_brain.py::test_salthill_october_page_name_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:24:48.7010146Z tests/test_recipe_brain.py::test_annagry_251025_in_the_2026_folder_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:24:48.7031256Z tests/test_recipe_brain.py::test_tawnawilly_dot_after_oct_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:24:48.7057150Z tests/test_recipe_brain.py::test_week_audit_stops_the_book_when_last_week_was_kept ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:24:48.7077129Z tests/test_recipe_brain.py::test_kilmyshall_october_name_keeps_the_th ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:24:48.7097727Z tests/test_recipe_brain.py::test_clonard_keeps_the_scan_on_or_before_this_sunday ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:24:48.7117221Z tests/test_recipe_brain.py::test_st_senan_glued_name_is_18_october_and_rolls ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:24:48.7136628Z tests/test_recipe_brain.py::test_remember_win_writes_parish_into_site_patterns ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:24:48.7158401Z tests/test_recipe_brain.py::test_scan_skips_aliases_and_does_not_unskip_without_proof ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:24:48.7175875Z tests/test_recipe_brain.py::test_missed_week_is_tried_again_and_facebook_stays_skipped ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:24:48.7193100Z tests/test_recipe_brain.py::test_recipe_is_inactive_missed_week_stays_runnable ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-04T14:24:48.7210776Z tests/test_recipe_brain.py::test_cookstown_html_bulletin_recipe_is_active ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-04T14:24:48.7229186Z tests/test_recipe_brain.py::test_undated_pdf_name_uses_the_date_inside_the_file ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-04T14:24:48.7247370Z tests/test_recipe_brain.py::test_saved_pdf_with_no_date_in_the_name_gets_the_heading_date ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-04T14:24:48.7265744Z tests/test_recipe_brain.py::test_front_page_date_does_not_need_the_word_newsletter ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-04T14:24:48.7284953Z tests/test_recipe_brain.py::test_do_not_reenable_keeps_the_recipe_skipped ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-04T14:24:48.7304271Z tests/test_recipe_brain_skip_duplicates.py::SkipDuplicatesTests::test_achonry_cloghan_copy_stays_skipped ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-04T14:24:48.7326554Z tests/test_recipe_brain_skip_duplicates.py::SkipDuplicatesTests::test_duplicate_of_recipes_are_not_rescanned ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-04T14:24:48.7937022Z tests/test_recipe_dated_pins.py::DatedPinRatchetTests::test_no_new_dated_pins ^[[31mFAILED^[[0m^[[31m [ 77%]^[[0m
test	Run tests	2026-12-04T14:24:48.7958107Z tests/test_recipe_health.py::test_recipe_paths_finds_recipes_in_diocese_subfolders ^[[32mPASSED^[[0m^[[31m [ 77%]^[[0m
test	Run tests	2026-12-04T14:24:48.7980569Z tests/test_recipe_health.py::test_apply_dns_inactive_flags_checks_nested_recipes ^[[32mPASSED^[[0m^[[31m [ 77%]^[[0m
test	Run tests	2026-12-04T14:24:48.7998617Z tests/test_recipe_timeouts.py::RecipeTimeoutTests::test_diagnosis_includes_budget_fields ^[[32mPASSED^[[0m^[[31m [ 77%]^[[0m
test	Run tests	2026-12-04T14:24:48.8016178Z tests/test_recipe_timeouts.py::RecipeTimeoutTests::test_low_saved_total_timeout_is_not_used_alone ^[[32mPASSED^[[0m^[[31m [ 77%]^[[0m
test	Run tests	2026-12-04T14:24:48.8033504Z tests/test_recipe_timeouts.py::RecipeTimeoutTests::test_observed_load_ms_still_wins_when_present ^[[32mPASSED^[[0m^[[31m [ 77%]^[[0m
test	Run tests	2026-12-04T14:24:48.8051804Z tests/test_recipe_timeouts.py::RecipeTimeoutTests::test_timeout_field_derives_total_budget_not_60s_default ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:24:48.8331146Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_ballymoney_yy_mm_dd_filename_this_week_beats_last_week ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:24:48.8350036Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_bishops_pastoral_letter_is_non_bulletin ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:24:48.8632311Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_dd_mm_yy_dot_filename_outscores_yy_mm_dd_misreading ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:24:48.8783673Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_pdfemb_url_prefers_pdf_embedder_links ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:24:48.8805055Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_stacked_bulletin_image_urls_falls_back_for_lazy_loaded_images ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:24:48.8826056Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_stacked_bulletin_image_urls_keeps_dom_order ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:24:48.8847695Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_stacked_bulletin_image_urls_keeps_wix_1x_page_scans ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:24:48.8868222Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_stacked_bulletin_image_urls_supports_last_position ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:24:48.8886474Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_gdpr_pdf_is_non_bulletin ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:24:48.8960294Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_glenariffe_august_feast_outscores_july ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:24:48.9241731Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_godaddy_uuid_path_does_not_fake_a_date ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:24:48.9520281Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_kincasslagh_app_uploads_august_beats_july_yyyymmdd ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:24:48.9796122Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_newer_newsletter_scores_higher ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:24:48.9814237Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_newsletter_docx_is_bulletin ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:24:48.9964106Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_opaque_hash_does_not_inflate_bulletin_score ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:24:51.5023326Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_print_to_pdf_honours_skip_listing_nav ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:24:51.5198455Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_recent_undated_slug_outscores_old_dated_slug ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:24:51.5229388Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_auto_goto_start_url_before_click ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:24:51.5260107Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_crop_screenshot_step ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:24:56.5345999Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_html_step ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:24:58.5403675Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_image_stack_step ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:24:58.5866887Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_image_step ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:25:03.5955997Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_print_to_pdf_step ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:25:08.6050031Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_uses_recipe_timeout_field ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:25:08.6584393Z tests/test_replay_recipe_steps.py::TestNavigationWaitUntil::test_find_mdocs_pdf_urls_includes_mdocs_file_query ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:25:08.7137582Z tests/test_replay_recipe_steps.py::TestNavigationWaitUntil::test_find_mdocs_pdf_urls_prefers_newest_dated_pdf ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:25:08.7156868Z tests/test_replay_recipe_steps.py::TestNavigationWaitUntil::test_recipe_navigation_wait_until_reads_recipe_field ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:25:10.7214145Z tests/test_replay_recipe_steps.py::TestNavigationWaitUntil::test_replay_goto_uses_commit_when_recipe_requests_it ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:25:10.7233427Z tests/test_replay_timeouts.py::ReplayTimeoutTests::test_antrim_recipe_uses_host_profile_timeout_and_commit ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:25:10.7250866Z tests/test_replay_timeouts.py::ReplayTimeoutTests::test_recipe_explicit_navigation_overrides_host ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:25:10.7268444Z tests/test_replay_timeouts.py::ReplayTimeoutTests::test_recipe_timeout_ms_respected ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:25:10.7286401Z tests/test_replay_timeouts.py::ReplayTimeoutTests::test_start_url_from_goto_step ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:25:10.7451279Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_accepts_genuinely_current_long_html_bulletin ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:25:10.7479064Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_accepts_pdf_within_page_limit ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:25:10.7511255Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_rejects_and_deletes_pdf_over_page_limit ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:25:10.7817034Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_rejects_long_html_bulletin_with_previous_week_heading ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:25:10.7840123Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_unreadable_file_does_not_raise ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:25:10.7990256Z tests/test_report_alias_stale_conflict.py::test_canonical_stale_file_not_counted_again_as_undated_alias_success ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:25:10.8008383Z tests/test_report_alias_stale_conflict.py::test_current_dated_alias_not_erased_even_if_canonical_was_stale ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:25:10.8026222Z tests/test_report_alias_stale_conflict.py::test_unrelated_source_maintained_even_if_parish_alias ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:25:10.8045798Z tests/test_report_alias_stale_conflict.py::test_same_document_detected_across_google_drive_url_formats ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:25:10.8063148Z tests/test_report_alias_stale_conflict.py::test_unrelated_failed_canonical_does_not_suppress_alias_download ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:25:10.8341392Z tests/test_report_alias_stale_conflict.py::test_merged_reports_do_not_restore_undated_false_success ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:25:10.8493095Z tests/test_report_alias_stale_conflict.py::test_other_parish_untouched ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:25:10.8534634Z tests/test_report_error_pages.py::PdfErrorPageTests::test_502_and_500_internal_server_error_are_flagged ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:25:10.8563422Z tests/test_report_error_pages.py::PdfErrorPageTests::test_apache_503_service_unavailable_is_flagged ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:25:10.9468761Z tests/test_report_error_pages.py::PdfErrorPageTests::test_blank_no_text_pdf_is_not_flagged ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:25:10.9503173Z tests/test_report_error_pages.py::PdfErrorPageTests::test_collection_500_number_is_not_flagged ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:25:10.9534909Z tests/test_report_error_pages.py::PdfErrorPageTests::test_error_page_text_is_flagged ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:25:10.9574259Z tests/test_report_error_pages.py::PdfErrorPageTests::test_generate_report_routes_error_page_to_failed ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:25:11.0003192Z tests/test_report_error_pages.py::PdfErrorPageTests::test_ok_download_writes_proof_pdf_not_zip ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:25:11.0033395Z tests/test_report_error_pages.py::PdfErrorPageTests::test_real_short_bulletin_text_is_not_flagged ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:25:11.0062455Z tests/test_report_error_pages.py::PdfErrorPageTests::test_result_to_report_entry_routes_error_page_to_failed ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:25:11.0085880Z tests/test_report_error_pages.py::PdfErrorPageTests::test_unreadable_file_is_not_flagged ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:25:11.0105525Z tests/test_report_quality_directory.py::ReportQualityTests::test_directory_html_capture_rejected_for_major_dioceses ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:25:11.0124937Z tests/test_report_quality_directory.py::ReportQualityTests::test_future_edition_rejected_from_prior_sunday ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:25:11.0149508Z tests/test_report_quality_directory.py::ReportQualityTests::test_future_weekly_range_with_target_mass_schedule_is_kept ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:25:11.0167765Z tests/test_report_quality_directory.py::ReportQualityTests::test_historical_kincasslagh_pdf_is_not_counted_as_current ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:25:11.0185721Z tests/test_report_quality_directory.py::ReportQualityTests::test_real_downloadable_diocesan_pdf_is_not_blocked ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:25:11.0203674Z tests/test_report_quality_directory.py::ReportQualityTests::test_real_parish_news_article_is_not_blocked ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:25:11.0221689Z tests/test_report_quality_directory.py::ReportQualityTests::test_reclassify_without_counting_fake_as_success ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:25:11.0239632Z tests/test_report_quality_directory.py::ReportQualityTests::test_repeated_diocesan_safeguarding_pdf_rejected ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:25:11.0527166Z tests/test_report_quality_directory.py::ReportQualityTests::test_status_rejects_saved_false_successes_without_rewriting_report ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:25:11.0553441Z tests/test_retention.py::RetentionDryRunTests::test_dry_run_makes_no_changes ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:25:11.0575260Z tests/test_retention.py::RetentionOldFilesTests::test_default_policy_disables_archives ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:25:11.0601951Z tests/test_retention.py::RetentionOldFilesTests::test_mega_pdfs_never_deleted ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:25:11.0627296Z tests/test_retention.py::RetentionOldFilesTests::test_old_archives_deleted ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:25:11.0652879Z tests/test_retention.py::RetentionOldFilesTests::test_old_individual_pdfs_deleted_without_zip ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:25:11.0677422Z tests/test_retention.py::RetentionOldFilesTests::test_recent_pdfs_not_touched ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:25:11.0699778Z tests/test_retention.py::RetentionOldFilesTests::test_report_keys_present ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:25:11.0720098Z tests/test_retention.py::RetentionHardCapTests::test_default_policy_loaded_when_no_file ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:25:11.0745325Z tests/test_retention.py::RetentionHardCapTests::test_hard_cap_triggers_warning ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:25:11.0770185Z tests/test_retention.py::RetentionPolicyTests::test_custom_policy_respected ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:25:11.0789193Z tests/test_retention.py::RetentionWorkflowTests::test_harvest_workflow_has_no_disabled_pdf_cleanup ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:25:11.0808620Z tests/test_retention.py::RetentionWorkflowTests::test_workflow_does_not_auto_run_after_harvest ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:25:11.0829194Z tests/test_roslea_weekly_prediction.py::test_roslea_predicted_weekly_finds_verified_15_november_pdf ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:25:11.0850113Z tests/test_roslea_weekly_prediction.py::test_roslea_rolls_forward_to_next_sunday_without_manual_repin ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:25:11.0870001Z tests/test_saved_bulletin_dates.py::test_later_sunday_line_without_the_word_newsletter ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:25:11.0891462Z tests/test_saved_bulletin_dates.py::test_october_front_page_is_not_replaced_by_a_later_mass_time ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:25:11.0910147Z tests/test_saved_bulletin_dates.py::test_a_later_full_sunday_does_not_override_an_october_front_page ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:25:11.0928032Z tests/test_saved_bulletin_dates.py::test_death_date_is_not_the_issue_date ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:25:11.0984630Z tests/test_saved_bulletin_dates.py::test_thirty_second_sunday_and_2026_is_this_sunday ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:25:11.1004206Z tests/test_saved_bulletin_dates.py::test_thirty_second_sunday_with_no_year_stays_blank ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:25:11.1061164Z tests/test_saved_bulletin_dates.py::test_thirty_second_sunday_in_another_year_is_not_this_sunday ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:25:11.1091732Z tests/test_saved_bulletin_dates.py::test_row_url_fills_a_blank_pdf_when_the_parser_reads_this_week ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:25:11.1124810Z tests/test_saved_bulletin_dates.py::test_09_11_08_filename_is_not_this_sunday ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:25:11.1156390Z tests/test_saved_bulletin_dates.py::test_later_page_is_read_from_the_pdf_itself ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:25:11.1188313Z tests/test_saved_bulletin_dates.py::test_ocr_text_counts_only_inside_this_week ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:25:11.1214340Z tests/test_saved_bulletin_dates.py::test_missing_tesseract_leaves_a_photo_blank ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:25:11.1272421Z tests/test_saved_bulletin_dates.py::test_script_writes_only_a_date_inside_the_week ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:25:11.1692371Z tests/test_saved_bulletin_dates.py::test_blank_pdf_keeps_an_in_week_filename_and_not_09_11_08 ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:25:11.1725155Z tests/test_saved_bulletin_dates.py::test_in_week_url_is_kept_when_pdf_heading_is_empty ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:25:11.1746024Z tests/test_saved_bulletin_dates.py::test_october_front_page_this_week_url_uses_leftover_filename_win ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:25:11.1765523Z tests/test_saved_bulletin_dates.py::test_all_saints_front_page_this_week_url_stays_out ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:25:11.1784559Z tests/test_saved_bulletin_dates.py::test_irish_in_week_date_is_this_sunday ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:25:11.1803009Z tests/test_saved_bulletin_dates.py::test_irish_outside_week_is_not_this_sunday ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:25:11.1821297Z tests/test_saved_bulletin_dates.py::test_irish_death_line_is_not_the_issue_date ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:25:11.2107299Z tests/test_saved_bulletin_dates.py::test_blank_pdf_never_invents_harvest_sunday ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:25:11.2145114Z tests/test_saved_bulletin_dates.py::test_script_reads_a_pdf_from_current ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:25:11.2190161Z tests/test_saved_bulletin_dates.py::test_script_fills_report_downloaded_rows ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:25:11.3138325Z tests/test_scan_pasted_sites.py::test_missing_parish_gets_brain_probe_urls_and_saved_sunday_is_skipped ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:25:11.3163169Z tests/test_scoreboard.py::test_build_scoreboard_counts_and_watchlist ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:25:11.3185951Z tests/test_send_test_comms.py::SendTestCommsTests::test_back_room_fetches_fresh_parish_status ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:25:11.3206029Z tests/test_send_test_comms.py::SendTestCommsTests::test_ballinascreen_uses_wix_predictor_then_print_to_pdf ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:25:11.3232300Z tests/test_send_test_comms.py::SendTestCommsTests::test_c3_rate_limit_one_poller_locate_errors ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:25:11.3259976Z tests/test_send_test_comms.py::SendTestCommsTests::test_c4_dead_extension_symbols_removed ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:25:11.3279017Z tests/test_send_test_comms.py::SendTestCommsTests::test_dispatch_explains_404 ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:25:11.3304024Z tests/test_send_test_comms.py::SendTestCommsTests::test_failed_dispatch_is_not_treated_as_pending ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:25:11.3324568Z tests/test_send_test_comms.py::SendTestCommsTests::test_harvest_commits_parish_status_after_single_parish ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:25:11.3347042Z tests/test_send_test_comms.py::SendTestCommsTests::test_harvest_run_name_and_single_parish_queue ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:25:11.3372525Z tests/test_send_test_comms.py::SendTestCommsTests::test_harvest_yml_options_cover_every_recipe_folder ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:25:11.3401417Z tests/test_send_test_comms.py::SendTestCommsTests::test_manifest_bumped_for_extension_js ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:25:11.3420687Z tests/test_send_test_comms.py::SendTestCommsTests::test_poll_finishes_on_fresh_parish_status ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:25:11.3442081Z tests/test_send_test_comms.py::SendTestCommsTests::test_problems_console_queue_labels ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:25:11.3473352Z tests/test_send_test_comms.py::SendTestCommsTests::test_send_test_uses_saved_recipe_when_local_steps_incomplete ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:25:11.3493258Z tests/test_send_test_comms.py::SendTestCommsTests::test_stteresas_uses_wp_json_post_images ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:25:11.3512821Z tests/test_shared_bulletin_single_publication.py::test_one_shared_drive_bulletin_downloaded_once_with_coverage_retained ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:25:11.3531946Z tests/test_shared_bulletin_single_publication.py::test_shared_parish_same_drive_file_id_without_hash_collapses ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:25:11.3550744Z tests/test_shared_bulletin_single_publication.py::test_two_different_pdfs_from_shared_parish_are_never_silently_erased ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:25:11.3569400Z tests/test_shared_bulletin_single_publication.py::test_conflicting_hashes_veto_even_identical_permanent_url ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:25:11.3587747Z tests/test_shared_bulletin_single_publication.py::test_conflicting_issue_dates_veto_duplicate_even_same_drive_id ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:25:11.3606028Z tests/test_shared_bulletin_single_publication.py::test_identical_pdf_from_unrelated_parishes_is_not_automatically_collapsed ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:25:11.3624575Z tests/test_shared_bulletin_single_publication.py::test_alias_download_with_missing_canonical_is_flagged_not_invented ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:25:11.3643323Z tests/test_shared_bulletin_single_publication.py::test_previous_week_shared_metadata_does_not_survive_new_harvest ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:25:11.3662887Z tests/test_shared_bulletin_single_publication.py::test_parallel_diocese_reports_are_deduplicated_after_merge ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:25:11.3682918Z tests/test_since_6_nov_a.py::Since6NovRecipeTests::test_balally_uses_wp_json_not_a_pinned_pdf ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:25:11.3702295Z tests/test_since_6_nov_a.py::Since6NovRecipeTests::test_cappoquin_uses_wp_json_not_the_july_listing ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:25:11.3724186Z tests/test_since_6_nov_a.py::Since6NovRecipeTests::test_confey_pattern_keeps_both_full_pages ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:25:11.3744385Z tests/test_since_6_nov_a.py::Since6NovRecipeTests::test_confey_stacks_two_listing_images ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:25:11.3777028Z tests/test_site_builder.py::SiteBuilderTests::test_disabled_parishes_have_no_external_az_href ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:25:11.3796162Z tests/test_site_builder.py::SiteBuilderTests::test_mega_pdf_url_stamps_harvest_clock ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:25:11.3821425Z tests/test_site_builder.py::SiteBuilderTests::test_ocr_links_only_use_the_requested_bulletin_week ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:25:11.3919467Z tests/test_site_builder.py::SiteBuilderTests::test_run_writes_live_and_placeholder_pages ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:25:11.3943175Z tests/test_site_builder.py::SiteBuilderTests::test_short_ocr_filename_is_used_when_the_folder_name_is_longer ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:25:11.3963426Z tests/test_site_chrome.py::ScrollTopInnerBoxTests::test_scroll_top_js_watches_inner_pdf_and_ocr_boxes ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:25:11.3984207Z tests/test_site_discovery.py::DateTests::test_day_month_without_year_uses_harvest_year ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:25:11.4003091Z tests/test_site_discovery.py::DateTests::test_full_dates ^[[32mPASSED^[[0m^[[31m          [ 87%]^[[0m
test	Run tests	2026-12-04T14:25:11.4021734Z tests/test_site_discovery.py::DateTests::test_window_is_friday_to_saturday_after ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:25:11.4040385Z tests/test_site_discovery.py::EligibilityTests::test_placeholder_detection ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:25:11.4059258Z tests/test_site_discovery.py::EligibilityTests::test_shared_and_facebook_recipes_are_not_searched ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:25:11.4078246Z tests/test_site_discovery.py::EligibilityTests::test_social_and_directory_hosts_are_not_searched ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:25:11.4097840Z tests/test_site_discovery.py::LinkTests::test_bulletin_pages_are_same_site_only ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:25:11.4118805Z tests/test_site_discovery.py::LinkTests::test_document_candidates_skip_policies_and_logos ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:25:11.4139038Z tests/test_site_discovery.py::LinkTests::test_wordpress_upload_date_only_counts_for_named_newsletters ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:25:11.4162305Z tests/test_site_discovery.py::DiscoverTests::test_follows_newsletter_page_and_saves_this_weeks_pdf ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:25:11.4183607Z tests/test_site_discovery.py::DiscoverTests::test_last_weeks_file_only_means_no_file ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:25:11.4203957Z tests/test_site_discovery.py::DiscoverTests::test_never_searches_a_diocese_card ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:25:11.4261745Z tests/test_site_discovery.py::FetchEntrySkipTests::test_placeholder_without_file_is_skipped_not_failed ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:25:11.4313158Z tests/test_site_discovery.py::FetchEntrySkipTests::test_skipped_real_site_found_by_discovery ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:25:11.4348305Z tests/test_site_discovery.py::LatePickupTests::test_harvest_choice_names_match_harvest_yml ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:25:11.4368451Z tests/test_site_discovery.py::UploadFolderYearTests::test_december_folder_january_issue ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:25:11.4397795Z tests/test_site_discovery.py::UploadFolderYearTests::test_explicit_year_beats_an_old_upload_folder ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:25:11.4411470Z tests/test_site_discovery.py::UploadFolderYearTests::test_yearless_name_takes_the_upload_folder_year ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:25:11.4430662Z tests/test_site_discovery.py::BrainMemoryTests::test_memory_file_cannot_block_the_harvest_push ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:25:11.4456560Z tests/test_site_discovery.py::BrainMemoryTests::test_win_is_remembered_and_the_page_is_read_first_next_time ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:25:11.4511701Z tests/test_site_discovery.py::MeathHubRegressionTests::test_placeholder_on_a_diocesan_hub_still_gets_the_missed_week_probe ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:25:11.4568294Z tests/test_site_discovery.py::MeathHubRegressionTests::test_placeholder_without_file_is_skipped_not_failed ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:25:11.4619429Z tests/test_site_discovery.py::MeathHubRegressionTests::test_skipped_real_site_found_by_discovery ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:25:11.4882033Z tests/test_site_memory_generated.py::test_site_memory_js_matches_site_patterns ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:25:11.5288640Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_annagry_pdf_has_sidebar_gutter ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:25:11.5314614Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_annagry_vision_looks_smashed_irish_does_not ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:25:11.5341038Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_clean_column_read_beats_smashed_even_with_ordinals ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:25:11.5477599Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_column_gutter_finds_sidebar_not_midpage ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:25:11.5500453Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_irish_body_is_not_sparse ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:25:11.5558136Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_prefer_embedded_pages_restores_church_car_park ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:25:11.5735749Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_printed_column_rule_is_a_gutter ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:25:11.5764179Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_repair_leaves_born_digital_page ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:25:11.5845501Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_repair_replaces_smashed_image_page ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:25:11.5867033Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_scan_speckle_dropped_but_short_notices_kept ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:25:11.5892876Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_smashed_embedded_text_is_sent_to_vision ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:25:11.5912894Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_split_and_join_plain_page_markers ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:25:11.5954998Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_vision_page_cap_keeps_sparse_first ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:25:11.5977529Z tests/test_sparse_page_ocr.py::OcrTierOrderTests::test_all_embedded_sends_zero_pages_to_vision ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:25:11.5999192Z tests/test_sparse_page_ocr.py::OcrTierOrderTests::test_mixed_mega_sends_only_sparse_pages_to_vision ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:25:11.6019255Z tests/test_stagnesbelfast_bulletin_recipe.py::test_st_agnes_recipe_reenabled_for_html_bulletin ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:25:11.6041188Z tests/test_stagnesbelfast_bulletin_recipe.py::test_st_agnes_picks_current_15_nov_post_not_prior_sunday ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:25:11.6061752Z tests/test_stagnesbelfast_bulletin_recipe.py::test_st_agnes_picks_22_nov_when_published_without_manual_repin ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:25:11.6096960Z tests/test_stale_discovery_rescue.py::StaleDiscoveryRescueTests::test_no_scanner_row_keeps_stale_path ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:25:11.6130107Z tests/test_stale_discovery_rescue.py::StaleDiscoveryRescueTests::test_rescue_that_is_itself_stale_is_refused ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:25:11.6165812Z tests/test_stale_discovery_rescue.py::StaleDiscoveryRescueTests::test_scanner_file_replaces_stale_file ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:25:11.6351772Z tests/test_stale_mega_gate.py::ReclassifyStaleDownloadedTests::test_dated_last_week_url_leaves_downloaded ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:25:11.6464267Z tests/test_stale_mega_gate.py::BuildMegaStitchResultsTests::test_empty_url_old_heading_rejected_from_stitch ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:25:11.6578904Z tests/test_stale_mega_gate.py::BuildMegaStitchResultsTests::test_orphan_pdf_on_disk_is_not_stitched ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:25:11.6684822Z tests/test_stale_mega_gate.py::SafetyNetEmptyUrlTests::test_empty_url_with_old_pdf_heading_is_stale ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:25:11.6716397Z tests/test_status_missing_rows.py::StatusMissingRowTests::test_evidence_row_but_no_report_row_says_so ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:25:11.6745567Z tests/test_status_missing_rows.py::StatusMissingRowTests::test_shared_bulletin_alias_is_not_no_evidence ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:25:11.7222161Z tests/test_status_missing_rows.py::RepoRecipeEvidenceTests::test_every_active_recipe_has_an_evidence_row_or_is_a_shared_alias ^[[31mFAILED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:25:11.7627785Z tests/test_stitcher_junk_pages.py::StitcherJunkPageTests::test_error_page_excluded_but_real_page_kept ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:25:11.8044123Z tests/test_stitcher_junk_pages.py::StitcherJunkPageTests::test_first_november_left_out_and_irish_this_week_stays ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:25:11.8405693Z tests/test_stitcher_junk_pages.py::StitcherJunkPageTests::test_irish_bilingual_short_page_kept ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:25:11.8841628Z tests/test_stitcher_junk_pages.py::StitcherRepeatedPageTests::test_repeated_pages_of_one_parish_kept_once ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:25:11.8864569Z tests/test_sunday_stitch_single_guard.py::test_sunday_stitch_uses_one_snapshot_and_one_guard ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:25:11.8886477Z tests/test_sunday_stitch_single_guard.py::test_blocked_stitch_preserves_candidate_without_approving_it_for_ocr ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:25:11.8908199Z tests/test_sunday_stitch_single_guard.py::test_matrix_slice_keeps_parish_pdfs_until_stitch_downloads_them ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:25:11.8938250Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_clean_ocr_line_keeps_real_ordinals ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:25:11.9006626Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_collapse_ardara_style_bulletin_dump ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:25:11.9247532Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_collapse_keeps_real_short_words ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:25:11.9294195Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_collapse_midword_splits_and_glyphs ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:25:11.9343326Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_collapse_ocr_spacing_fixes_letter_spaced_titles ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:25:11.9404778Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_extract_all_keeps_mixed_pages ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:25:11.9427103Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_pick_richer_keeps_boxed_notice ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:25:11.9448336Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_pick_richer_keeps_legible_extra_notices ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:25:11.9474643Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_pick_richer_rejects_longer_glyph_garbage ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:25:11.9525292Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_prefer_embedded_beats_incomplete_vision ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:25:11.9583492Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_sparse_page_keeps_vision ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:25:11.9606319Z tests/test_train_matching.py::ParishMatchingTests::test_background_js_does_not_auto_show_toolbar ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:25:11.9628043Z tests/test_train_matching.py::ParishMatchingTests::test_background_normalizes_recipe_to_single_terminal_url ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:25:11.9649589Z tests/test_train_matching.py::ParishMatchingTests::test_build_mark_step_validates_http_and_supported_actions ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:25:11.9685170Z tests/test_train_matching.py::ParishMatchingTests::test_build_parish_header_pdf_sets_new_window_for_website_link ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:25:11.9706218Z tests/test_train_matching.py::ParishMatchingTests::test_bulletin_page_limit_constant ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:25:11.9726915Z tests/test_train_matching.py::ParishMatchingTests::test_click_tracker_script_is_invisible_and_records_clicks ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:25:11.9758509Z tests/test_train_matching.py::ParishMatchingTests::test_content_js_auto_shows_toolbar_on_training_bindings ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:25:11.9781768Z tests/test_train_matching.py::ParishMatchingTests::test_deploy_pages_builds_extension_update_assets ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:25:11.9815686Z tests/test_train_matching.py::ParishMatchingTests::test_extension_manifest_and_toolbar_are_present ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:25:11.9837123Z tests/test_train_matching.py::ParishMatchingTests::test_extension_version_bump_workflow_configuration ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:25:11.9860861Z tests/test_train_matching.py::ParishMatchingTests::test_harvest_workflow_runs_tests_before_harvester ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:25:11.9882802Z tests/test_train_matching.py::ParishMatchingTests::test_main_deletes_single_pdfs_after_diocese_mega ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:25:11.9911344Z tests/test_train_matching.py::ParishMatchingTests::test_match_parish_handles_common_name_variants ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:25:11.9935725Z tests/test_train_matching.py::ParishMatchingTests::test_match_parish_ignores_nested_parenthetical_parts ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:25:11.9959793Z tests/test_train_matching.py::ParishMatchingTests::test_match_parish_mismatch_error_lists_detected_parishes ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:25:11.9982932Z tests/test_train_matching.py::ParishMatchingTests::test_ocr_bulletin_workflow_configuration ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:25:12.0004255Z tests/test_train_matching.py::ParishMatchingTests::test_ocr_convert_beautifying_markup ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:25:12.0027533Z tests/test_train_matching.py::ParishMatchingTests::test_ocr_convert_provider_fallback_order ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:25:12.0538644Z tests/test_train_matching.py::ParishMatchingTests::test_ocr_staging_rejects_old_index_and_accepts_matching_pair ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:25:12.0564378Z tests/test_train_matching.py::ParishMatchingTests::test_operator_console_hides_wizard_and_uses_directory_details ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:25:12.0609829Z tests/test_train_matching.py::ParishMatchingTests::test_parish_header_has_new_window_link ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:25:12.0634155Z tests/test_train_matching.py::ParishMatchingTests::test_parse_evidence_file_handles_header_and_url_format_variants ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:25:12.0657363Z tests/test_train_matching.py::ParishMatchingTests::test_popup_version_and_diagnostics_controls_exist ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:25:12.1095646Z tests/test_train_matching.py::ParishMatchingTests::test_problematic_real_world_parishes_match_from_repository_file ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:25:12.1138623Z tests/test_train_matching.py::ParishMatchingTests::test_seven_orphan_evidence_keys_and_alias_skips ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:25:12.1739053Z tests/test_train_matching.py::ParishMatchingTests::test_stitch_mega_pdf_includes_long_bulletin_with_fresh_heading ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:25:12.2144592Z tests/test_train_matching.py::ParishMatchingTests::test_stitch_mega_pdf_skips_oversized_bulletins ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:25:12.2168859Z tests/test_train_matching.py::ParishMatchingTests::test_train_auto_shows_toolbar_via_postmessage ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:25:12.2191635Z tests/test_train_matching.py::ParishMatchingTests::test_training_uses_persistent_context_with_extension_args ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:25:12.2215015Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_candidate_score_current_week_beats_undated ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:25:12.2237332Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_candidate_score_may3_over_apr26_realistic_urls ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:25:12.2258999Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_candidate_score_prefers_target_week_over_older ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:25:12.2280398Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_candidate_score_stale_dates_ranked_below_undated ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:25:12.2301585Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_candidate_date_combines_parsers ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:25:12.2321520Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_ddmmyyyy ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:25:12.2341937Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_iso_format ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:25:12.2362057Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_iso_nodash ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:25:12.2383614Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_month_abbrev_trailing_dot ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:25:12.2403818Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_ordinal ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:25:12.2423869Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_plain_dash ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:25:12.2443972Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_spaces ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:25:12.2464059Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_underscore ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:25:12.2485505Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_weekend_yyyymmdddd ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:25:12.2506817Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_wix_split_year ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:25:12.2529384Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_year_monthname_day_glued ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:25:12.2550610Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_rewrite_date_url_preserves_ordinal_slug ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:25:12.2571519Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_rewrite_date_url_wix_slug_across_years ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:25:12.2599404Z tests/test_train_matching.py::ToolbarImprovementsTests::test_chrome_interstitial_detection ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:25:12.2626208Z tests/test_train_matching.py::ToolbarImprovementsTests::test_chrome_storage_guarded_in_main_world ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:25:12.2652408Z tests/test_train_matching.py::ToolbarImprovementsTests::test_dock_button ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:25:12.2681306Z tests/test_train_matching.py::ToolbarImprovementsTests::test_drag_clamp ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:25:12.2707642Z tests/test_train_matching.py::ToolbarImprovementsTests::test_interstitial_result_list_scrollable ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:25:12.2734667Z tests/test_train_matching.py::ToolbarImprovementsTests::test_no_bulletin_button ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:25:12.2761257Z tests/test_train_matching.py::ToolbarImprovementsTests::test_no_bulletin_train_handler ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:25:12.2787575Z tests/test_train_matching.py::ToolbarImprovementsTests::test_pick_newest_recommended_label ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:25:12.2814578Z tests/test_train_matching.py::ToolbarImprovementsTests::test_scroll_container_declared_before_use ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:25:12.2841092Z tests/test_train_matching.py::ToolbarImprovementsTests::test_toolbar_max_height_set ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:25:12.2868617Z tests/test_train_matching.py::ToolbarImprovementsTests::test_toolbar_scroll_container ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:25:12.2894646Z tests/test_train_matching.py::PickImageModeTests::test_pick_image_button_in_wizard ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:25:12.2919902Z tests/test_train_matching.py::PickImageModeTests::test_pick_image_cleans_up_on_close ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:25:12.2946015Z tests/test_train_matching.py::PickImageModeTests::test_pick_image_confirmation ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:25:12.2972020Z tests/test_train_matching.py::PickImageModeTests::test_pick_image_mode_exists ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:25:12.2999494Z tests/test_train_matching.py::DeadUrlTests::test_bare_timeout_not_in_dead_url_errors ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:25:12.3027512Z tests/test_train_matching.py::DeadUrlTests::test_dead_page_overlay_removed ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:25:12.3053903Z tests/test_train_matching.py::DeadUrlTests::test_dead_url_handler_in_mark_download ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:25:12.3081559Z tests/test_train_matching.py::DeadUrlTests::test_train_catches_navigation_errors ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:25:12.3107865Z tests/test_train_matching.py::DeadUrlTests::test_train_writes_dead_recipe ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:25:12.3135063Z tests/test_train_matching.py::WixViewerTests::test_wix_download_instruction_correct ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:25:12.3160478Z tests/test_train_matching.py::WixViewerTests::test_wix_url_extraction ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:25:12.3185723Z tests/test_train_matching.py::WixViewerTests::test_wix_viewer_detected ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:25:12.3211490Z tests/test_train_matching.py::WixViewerTests::test_wix_viewer_type_in_detect ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:25:12.3233194Z tests/test_train_matching.py::BlobUrlTests::test_blob_url_not_saved_to_recipe ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:25:12.3254009Z tests/test_train_matching.py::BlobUrlTests::test_blob_url_rejected ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:25:12.3275270Z tests/test_train_matching.py::BlobUrlTests::test_blob_url_substitution ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:25:12.3296655Z tests/test_train_matching.py::BlobUrlTests::test_network_request_monitor ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:25:12.3317801Z tests/test_train_matching.py::BlobUrlTests::test_response_monitor_for_pdf_content_type ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:25:12.3343665Z tests/test_train_matching.py::BulletinDateRankingTests::test_bulletin_date_sort_fn_exists ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:25:12.3373012Z tests/test_train_matching.py::BulletinDateRankingTests::test_date_badge_shown_in_picker ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:25:12.3398965Z tests/test_train_matching.py::BulletinDateRankingTests::test_date_first_sort_not_position_sort ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:25:12.3425102Z tests/test_train_matching.py::BulletinDateRankingTests::test_dom_idx_stored_in_scored ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:25:12.3450538Z tests/test_train_matching.py::BulletinDateRankingTests::test_get_display_date_helper_exists ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:25:12.3476243Z tests/test_train_matching.py::BulletinDateRankingTests::test_inverted_position_tiebreaker ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:25:12.3520402Z tests/test_train_matching.py::BulletinDateRankingTests::test_named_bulletins_handled ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:25:12.3546309Z tests/test_train_matching.py::BulletinDateRankingTests::test_reversed_page_warning ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:25:12.3572259Z tests/test_train_matching.py::BulletinDateRankingTests::test_this_week_candidate_highlight ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:25:12.3599951Z tests/test_train_matching.py::BulletinDateRankingTests::test_undated_links_separated ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:25:12.3828805Z tests/test_unskip_missed_week_batch1.py::UnskipMissedWeekBatch1Tests::test_batch_is_active_and_runnable ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:25:12.3860520Z tests/test_viewer_rules.py::ViewerRulesTests::test_diocese_and_parish_shells_write_locked_boxes ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:25:12.3885348Z tests/test_viewer_rules.py::ViewerRulesTests::test_viewer_js_locks_sizes_and_reports_load ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:25:12.3911613Z tests/test_vision_reader_limits.py::test_pages_read_before_a_reader_runs_out_are_kept ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:25:12.3936517Z tests/test_vision_reader_limits.py::test_a_page_read_before_is_not_sent_again ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:25:12.3962419Z tests/test_vision_reader_limits.py::test_saved_plain_ocr_is_upgraded_by_an_ai_reader_but_reused_when_none_left ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:25:12.3984014Z tests/test_vision_reader_limits.py::test_unread_page_keeps_its_pdf_text ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:25:17.4014572Z tests/test_vision_reader_limits.py::test_gemini_moves_to_the_next_model_when_one_days_allowance_is_gone ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:25:17.4036796Z tests/test_vision_reader_limits.py::test_events_do_not_use_the_ocr_vision_model ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:25:17.4056930Z tests/test_volunteer_bulletin_dates.py::test_previous_sunday_is_stale ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:25:17.4076860Z tests/test_volunteer_bulletin_dates.py::test_saturday_upload_for_sunday_is_fresh ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:25:17.4095907Z tests/test_volunteer_bulletin_dates.py::test_next_sunday_early_upload_is_fresh ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:25:17.4115090Z tests/test_volunteer_bulletin_dates.py::test_old_holiday_bulletin_remains_stale ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:25:17.4260679Z tests/test_volunteer_bulletin_dates.py::test_undated_permanent_link_is_unknown ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:25:17.4280602Z tests/test_webcam_bulletin_dig.py::test_parse_mcn_camera_paths_unique ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:25:17.4300094Z tests/test_webcam_bulletin_dig.py::test_parse_churchservices_skips_wp_noise ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:25:17.4322106Z tests/test_webcam_bulletin_dig.py::test_churchmedia_slugs_from_recipes ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:25:17.4342567Z tests/test_webcam_bulletin_dig.py::test_dig_churchmedia_bad_slug_no_network ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:25:17.4363728Z tests/test_weekly_diff.py::WeeklyDiffTests::test_diff_detects_added_removed_and_kept_lines ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:25:17.4385024Z tests/test_weekly_diff.py::WeeklyDiffTests::test_diff_preserves_first_30_in_printed_order ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:25:17.4404811Z tests/test_weekly_diff.py::WeeklyDiffTests::test_empty_prior_text_case ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:25:17.4425783Z tests/test_weekly_diff.py::WeeklyDiffTests::test_short_irish_notice_and_case_only_change ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:25:17.4478930Z tests/test_weekly_html_archive.py::test_prints_only_the_requested_sunday ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:25:17.4540677Z tests/test_weekly_html_archive.py::test_weekly_issue_date_survives_an_unreadable_font_map ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:25:17.4561466Z tests/test_weekly_stats.py::test_week_bounds_are_seven_days_ending_sunday ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:25:17.4581751Z tests/test_weekly_stats.py::test_goatcounter_week_counts_and_ranks ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:25:17.4607445Z tests/test_weekly_stats.py::test_report_line_compares_with_last_week ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:25:17.4631003Z tests/test_weekly_stats.py::test_missing_token_is_a_note_not_a_failure ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:25:17.4651462Z tests/test_year_misreads_2026_12_01.py::test_split_year_after_month_is_joined ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:25:17.4798597Z tests/test_year_misreads_2026_12_01.py::test_last_years_typo_accepted_only_with_all_proofs ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:25:17.4861521Z tests/test_year_misreads_2026_12_01.py::test_body_verdict_uses_typo_rule ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:25:17.5526100Z tests/test_year_misreads_2026_12_01.py::test_clock_time_after_month_is_not_a_year ^[[32mPASSED^[[0m^[[31m [100%]^[[0m
test	Run tests	2026-12-04T14:25:17.5526590Z 
test	Run tests	2026-12-04T14:25:17.5526809Z =================================== FAILURES ===================================
test	Run tests	2026-12-04T14:25:17.5527514Z ^[[31m^[[1m_________________ DatedPinRatchetTests.test_no_new_dated_pins __________________^[[0m
test	Run tests	2026-12-04T14:25:17.5528100Z ^[[1m^[[31mtests/test_recipe_dated_pins.py^[[0m:59: in test_no_new_dated_pins
test	Run tests	2026-12-04T14:25:17.5528665Z     self.assertEqual(sorted(found - frozen), [], "New recipe pins a dated file — use a listing page or pattern.")
test	Run tests	2026-12-04T14:25:17.5529093Z ^[[1m^[[31mE   AssertionError: Lists differ: ['cork_and_ross/thecathedral'] != []^[[0m
test	Run tests	2026-12-04T14:25:17.5529362Z ^[[1m^[[31mE   ^[[0m
test	Run tests	2026-12-04T14:25:17.5529577Z ^[[1m^[[31mE   First list contains 1 additional elements.^[[0m
test	Run tests	2026-12-04T14:25:17.5529963Z ^[[1m^[[31mE   First extra element 0:^[[0m
test	Run tests	2026-12-04T14:25:17.5530268Z ^[[1m^[[31mE   'cork_and_ross/thecathedral'^[[0m
test	Run tests	2026-12-04T14:25:17.5530833Z ^[[1m^[[31mE   ^[[0m
test	Run tests	2026-12-04T14:25:17.5531141Z ^[[1m^[[31mE   - ['cork_and_ross/thecathedral']^[[0m
test	Run tests	2026-12-04T14:25:17.5531642Z ^[[1m^[[31mE   + [] : New recipe pins a dated file — use a listing page or pattern.^[[0m
test	Run tests	2026-12-04T14:25:17.5532326Z ^[[31m^[[1m_ RepoRecipeEvidenceTests.test_every_active_recipe_has_an_evidence_row_or_is_a_shared_alias _^[[0m
test	Run tests	2026-12-04T14:25:17.5533313Z ^[[1m^[[31mtests/test_status_missing_rows.py^[[0m:83: in test_every_active_recipe_has_an_evidence_row_or_is_a_shared_alias
test	Run tests	2026-12-04T14:25:17.5533775Z     self.assertEqual(orphans, [])
test	Run tests	2026-12-04T14:25:17.5534414Z ^[[1m^[[31mE   AssertionError: Lists differ: ['attymassparish', 'aughavascloone', 'corofinbelclare', 'dioceseofkerry'] != []^[[0m
test	Run tests	2026-12-04T14:25:17.5534893Z ^[[1m^[[31mE   ^[[0m
test	Run tests	2026-12-04T14:25:17.5535207Z ^[[1m^[[31mE   First list contains 4 additional elements.^[[0m
test	Run tests	2026-12-04T14:25:17.5535554Z ^[[1m^[[31mE   First extra element 0:^[[0m
test	Run tests	2026-12-04T14:25:17.5535857Z ^[[1m^[[31mE   'attymassparish'^[[0m
test	Run tests	2026-12-04T14:25:17.5536108Z ^[[1m^[[31mE   ^[[0m
test	Run tests	2026-12-04T14:25:17.5536545Z ^[[1m^[[31mE   - ['attymassparish', 'aughavascloone', 'corofinbelclare', 'dioceseofkerry']^[[0m
test	Run tests	2026-12-04T14:25:17.5536926Z ^[[1m^[[31mE   + []^[[0m
test	Run tests	2026-12-04T14:25:17.5537307Z ^[[33m=============================== warnings summary ===============================^[[0m
test	Run tests	2026-12-04T14:25:17.5537861Z ../../../../../opt/hostedtoolcache/Python/3.12.16/x64/lib/python3.12/site-packages/fitz/__init__.py:17
test	Run tests	2026-12-04T14:25:17.5538750Z   /opt/hostedtoolcache/Python/3.12.16/x64/lib/python3.12/site-packages/fitz/__init__.py:17: FutureWarning: The `fitz` API is deprecated and will be removed in future. Use `import pymupdf` instead.
test	Run tests	2026-12-04T14:25:17.5539407Z     warnings.warn(
test	Run tests	2026-12-04T14:25:17.5539524Z 
test	Run tests	2026-12-04T14:25:17.5539773Z -- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
test	Run tests	2026-12-04T14:25:17.5540348Z ^[[36m^[[1m=========================== short test summary info ============================^[[0m
test	Run tests	2026-12-04T14:25:17.5541795Z ^[[31mFAILED^[[0m tests/test_recipe_dated_pins.py::^[[1mDatedPinRatchetTests::test_no_new_dated_pins^[[0m - AssertionError: Lists differ: ['cork_and_ross/thecathedral'] != []
test	Run tests	2026-12-04T14:25:17.5542292Z 
test	Run tests	2026-12-04T14:25:17.5542432Z First list contains 1 additional elements.
test	Run tests	2026-12-04T14:25:17.5542940Z First extra element 0:
test	Run tests	2026-12-04T14:25:17.5543160Z 'cork_and_ross/thecathedral'
test	Run tests	2026-12-04T14:25:17.5543296Z 
test	Run tests	2026-12-04T14:25:17.5543418Z - ['cork_and_ross/thecathedral']
test	Run tests	2026-12-04T14:25:17.5543815Z + [] : New recipe pins a dated file — use a listing page or pattern.
test	Run tests	2026-12-04T14:25:17.5545086Z ^[[31mFAILED^[[0m tests/test_status_missing_rows.py::^[[1mRepoRecipeEvidenceTests::test_every_active_recipe_has_an_evidence_row_or_is_a_shared_alias^[[0m - AssertionError: Lists differ: ['attymassparish', 'aughavascloone', 'corofinbelclare', 'dioceseofkerry'] != []
test	Run tests	2026-12-04T14:25:17.5545868Z 
test	Run tests	2026-12-04T14:25:17.5546010Z First list contains 4 additional elements.
test	Run tests	2026-12-04T14:25:17.5546259Z First extra element 0:
test	Run tests	2026-12-04T14:25:17.5546461Z 'attymassparish'
test	Run tests	2026-12-04T14:25:17.5546575Z 
test	Run tests	2026-12-04T14:25:17.5546803Z - ['attymassparish', 'aughavascloone', 'corofinbelclare', 'dioceseofkerry']
test	Run tests	2026-12-04T14:25:17.5547123Z + []
test	Run tests	2026-12-04T14:25:17.5547726Z ^[[31m======= ^[[31m^[[1m2 failed^[[0m, ^[[32m1459 passed^[[0m, ^[[33m7 skipped^[[0m, ^[[33m1 xfailed^[[0m, ^[[33m1 warning^[[0m^[[31m in 41.18s^[[0m^[[31m =======^[[0m
test	Run tests	2026-12-04T14:25:17.8609247Z ##[error]Process completed with exit code 1.
```
