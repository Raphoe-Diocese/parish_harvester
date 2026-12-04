# Run tests — run 47353882436

- Title: Aughavas: scrape the Docdownloads listing for the newest NL file (was…
- Event: push · branch main · commit ddbfe43c
- Started: 2026-12-04T14:26:02Z · updated: 2026-12-04T14:28:27Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/47353882436

## Jobs

- test: failure
    - step 'Run tests': failure

## Warnings and errors (1)

- **failure**: Process completed with exit code 1.

## Failed step log (last 600 lines)

```
test	Run tests	2026-12-04T14:27:53.5619591Z tests/test_ocr_speed.py::test_drawn_rule_still_found ^[[32mPASSED^[[0m^[[33m              [ 62%]^[[0m
test	Run tests	2026-12-04T14:27:53.5651783Z tests/test_ocr_speed.py::test_collapse_ocr_spacing_cache_gives_same_text ^[[32mPASSED^[[0m^[[33m [ 62%]^[[0m
test	Run tests	2026-12-04T14:27:53.5691037Z tests/test_ocr_speed.py::test_page_cache_off_by_default ^[[32mPASSED^[[0m^[[33m           [ 62%]^[[0m
test	Run tests	2026-12-04T14:27:53.5778810Z tests/test_ocr_speed.py::test_page_cache_reuses_and_follows_content ^[[32mPASSED^[[0m^[[33m [ 62%]^[[0m
test	Run tests	2026-12-04T14:27:53.6025891Z tests/test_ocr_speed.py::test_unchanged_mega_is_skipped_until_content_changes ^[[32mPASSED^[[0m^[[33m [ 62%]^[[0m
test	Run tests	2026-12-04T14:27:53.6045058Z tests/test_ocr_speed.py::test_ocr_workflow_skips_unchanged_and_can_force ^[[32mPASSED^[[0m^[[33m [ 62%]^[[0m
test	Run tests	2026-12-04T14:27:53.6085927Z tests/test_ocr_speed.py::test_groq_text_skips_retired_model_then_remembers ^[[32mPASSED^[[0m^[[33m [ 62%]^[[0m
test	Run tests	2026-12-04T14:27:53.6107306Z tests/test_ocr_speed.py::test_groq_switched_off_when_every_model_missing ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:27:53.6159678Z tests/test_ocr_speed.py::test_events_reused_for_same_text_and_kept_on_outage ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:27:53.6191196Z tests/test_ocr_speed.py::test_prefetch_runs_pages_in_parallel_only_when_asked ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:27:53.6214354Z tests/test_ocr_speed.py::test_groq_busy_model_hands_call_to_next_then_rests ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:27:53.6232738Z tests/test_ocr_speed.py::test_events_reply_shapes[[{"title": "Bingo"}]-titles0] ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:27:53.6250878Z tests/test_ocr_speed.py::test_events_reply_shapes[{"events": [{"title": "Bingo"}]}-titles1] ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:27:53.6268632Z tests/test_ocr_speed.py::test_events_reply_shapes[<think>hmm [x]</think>\n```json\n[{"title": "Bingo"}]\n```-titles2] ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:27:53.6286328Z tests/test_ocr_speed.py::test_events_reply_shapes[[{"title": "Bingo"}, {"title": "Quiz"}, {"title": "Cut-titles3] ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:27:53.6304396Z tests/test_ocr_speed.py::test_events_reply_shapes[{"events": []}-titles4] ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:27:53.6321964Z tests/test_ocr_speed.py::test_events_reply_shapes[No events here.-None] ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:27:53.6342692Z tests/test_ocr_speed.py::test_groq_empty_answer_tries_next_model ^[[32mPASSED^[[0m^[[33m  [ 63%]^[[0m
test	Run tests	2026-12-04T14:27:53.6378961Z tests/test_offload_pdfs.py::test_stage_then_apply_moves_small_pdfs_and_links ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:27:53.6401512Z tests/test_offload_pdfs.py::test_files_address_must_be_https ^[[32mPASSED^[[0m^[[33m      [ 63%]^[[0m
test	Run tests	2026-12-04T14:27:53.6421821Z tests/test_oneweb_newsletter.py::OnewebNewsletterUrlTests::test_generates_filename_variants ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:27:53.6441230Z tests/test_oneweb_newsletter.py::OnewebNewsletterUrlTests::test_rewrite_claudy_example_to_sunday ^[[32mPASSED^[[0m^[[33m [ 63%]^[[0m
test	Run tests	2026-12-04T14:27:53.6464100Z tests/test_page_renderer.py::PageRendererTests::test_render_diocese_raphoe_page_down_and_connor_ampersand ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:27:53.6486887Z tests/test_page_renderer.py::PageRendererTests::test_render_diocese_raphoe_page_escapes_user_content ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:27:53.6510495Z tests/test_page_renderer.py::PageRendererTests::test_render_diocese_raphoe_page_links_to_internal_parish_pages ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:27:53.6538887Z tests/test_page_renderer.py::PageRendererTests::test_render_diocese_raphoe_page_uses_canonical_viewer_shell ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:27:53.6561671Z tests/test_page_renderer.py::PageRendererTests::test_render_diocese_raphoe_page_uses_placeholder_when_ocr_missing ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:27:53.6582670Z tests/test_parish_aliases.py::ParishAliasTests::test_armoy_and_ballintoy_are_ballycastle ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:27:53.6600383Z tests/test_parish_aliases.py::ParishAliasTests::test_ballintra_is_drumholm ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:27:53.6619222Z tests/test_parish_aliases.py::ParishAliasTests::test_bruckless_harvest_input_is_not_a_skip_alias ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:27:53.6637339Z tests/test_parish_aliases.py::ParishAliasTests::test_collapse_drops_duplicate_ballintra_row ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:27:53.6655285Z tests/test_parish_aliases.py::ParishAliasTests::test_drive_folder_listing_never_stays_ok ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:27:53.6673141Z tests/test_parish_aliases.py::ParishAliasTests::test_grid_uses_one_drumholm_ballintra_name ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:27:53.6692200Z tests/test_parish_aliases.py::ParishAliasTests::test_kilmacrenan_shares_gartan_termon_drive_file ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:27:53.6711169Z tests/test_parish_aliases.py::ParishAliasTests::test_legan_shares_ardagh_and_moydow ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:27:53.6728631Z tests/test_parish_aliases.py::ParishAliasTests::test_only_proved_aliases ^[[32mPASSED^[[0m^[[33m [ 64%]^[[0m
test	Run tests	2026-12-04T14:27:53.6747766Z tests/test_parish_aliases.py::ParishAliasTests::test_proved_clogher_and_derry_shared_bulletins ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:27:53.6766472Z tests/test_parish_aliases.py::ParishAliasTests::test_recipes_keep_drumholm_pdf_and_mark_ballintra_alias ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:27:53.6786098Z tests/test_parish_aliases.py::ParishAliasTests::test_shared_url_doubles_collapse ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:27:53.6806878Z tests/test_parish_aliases.py::ParishAliasTests::test_st_carlo_twins_alias_ardfinnan_same_html_pin ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:27:53.6827292Z tests/test_parish_pages.py::LoadOkParishesTests::test_filters_by_diocese_and_outcome ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:27:53.6845690Z tests/test_parish_pages.py::LoadOkParishesTests::test_missing_file_returns_empty ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:27:53.6886521Z tests/test_parish_pages.py::SlicePdfPagesTests::test_clamps_out_of_range_pages ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:27:53.6905100Z tests/test_parish_pages.py::SlicePdfPagesTests::test_missing_pdf_returns_none ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:27:53.6948861Z tests/test_parish_pages.py::SlicePdfPagesTests::test_slices_expected_page_range ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:27:53.6981406Z tests/test_parish_pages.py::LoadMegaPageIndexTests::test_falls_back_to_docs_copy_of_the_same_pdf ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:27:53.7024355Z tests/test_parish_pages.py::LoadMegaPageIndexTests::test_ignores_docs_index_for_a_different_pdf ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:27:53.7106589Z tests/test_parish_pages.py::WriteParishPagesForDioceseTests::test_falls_back_gracefully_when_parish_not_found_in_ocr ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:27:53.7127183Z tests/test_parish_pages.py::WriteParishPagesForDioceseTests::test_no_ok_parishes_writes_nothing ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:27:53.7248355Z tests/test_parish_pages.py::WriteParishPagesForDioceseTests::test_page_index_writes_non_empty_parish_pdf ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:27:53.7269765Z tests/test_parish_pages.py::WriteParishPagesForDioceseTests::test_skips_holy_cross_even_when_marked_ok ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-04T14:27:53.7378852Z tests/test_parish_pages.py::WriteParishPagesForDioceseTests::test_writes_pages_with_sliced_pdf_and_ocr_html ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:27:53.7504820Z tests/test_parish_pages.py::PreferEmbeddedParishPagesTests::test_filename_sunday_does_not_caption_a_november_body ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:27:53.7704725Z tests/test_parish_pages.py::PreferEmbeddedParishPagesTests::test_prefers_embedded_slice_text_over_incomplete_vision ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:27:53.7726268Z tests/test_parish_pages.py::PreferEmbeddedParishPagesTests::test_write_text_strips_nuls_and_leaves_no_tmp ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:27:53.7746600Z tests/test_parish_pages.py::StaleParishCaptionTests::test_blank_date_does_not_invent_harvest_sunday ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:27:53.7765720Z tests/test_parish_pages.py::StaleParishCaptionTests::test_caption_uses_real_date_not_harvest_sunday ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:27:53.7783605Z tests/test_parish_pages.py::StaleParishCaptionTests::test_caption_without_date_does_not_invent_one ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:27:53.7810188Z tests/test_parish_pages.py::StaleParishCaptionTests::test_leftover_page_loses_this_week_caption ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:27:53.7840424Z tests/test_parish_pages.py::StaleParishCaptionTests::test_november_body_is_not_rendered_as_this_weeks_bulletin_text ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:27:53.7858399Z tests/test_parish_pages.py::StaleParishCaptionTests::test_ok_page_does_not_call_last_sunday_this_week ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:27:53.7876719Z tests/test_parish_pages.py::StaleParishCaptionTests::test_ok_page_keeps_this_sunday_caption ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:27:53.7923378Z tests/test_parish_pages.py::SliceMissingTests::test_apply_preserves_ok_and_homepage_ready_excludes_flag ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:27:53.7943773Z tests/test_parish_pickers.py::ParishPickerInferenceTests::test_junk_pdf_slug_keys_rejected ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:27:53.7965183Z tests/test_parish_pickers.py::ParishPickerInferenceTests::test_mcn_holy_cross ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:27:53.7983718Z tests/test_parish_pickers.py::ParishPickerInferenceTests::test_mcn_killybegs ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-04T14:27:53.8002728Z tests/test_parish_pickers.py::ParishPickerInferenceTests::test_normal_parish_site ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-04T14:27:53.8021303Z tests/test_parish_press_uploader_plugin.py::TestParishPressUploaderPlugin::test_main_plugin_file_exists ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-04T14:27:53.8047086Z tests/test_parish_press_uploader_plugin.py::TestParishPressUploaderPlugin::test_plugin_header_and_version ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-04T14:27:53.8066917Z tests/test_parish_press_uploader_plugin.py::TestParishPressUploaderPlugin::test_public_and_upload_routes_are_wired ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-04T14:27:53.8087392Z tests/test_parish_press_uploader_plugin.py::TestParishPressUploaderPlugin::test_service_worker_does_not_own_wp_admin ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-04T14:27:53.8107688Z tests/test_parish_press_uploader_plugin.py::TestParishPressUploaderPlugin::test_settings_link_and_side_menu_are_registered ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-04T14:27:53.8128607Z tests/test_parish_press_uploader_plugin.py::TestParishPressUploaderPlugin::test_upload_does_not_wipe_options_on_activate ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-04T14:27:53.8146990Z tests/test_parish_scan.py::test_facebook_and_no_website_are_left_out ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-04T14:27:53.8173184Z tests/test_parish_scan.py::test_fast_tries_the_page_that_worked_before ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-04T14:27:53.8201968Z tests/test_parish_scan.py::test_fast_scan_teaches_a_missed_week ^[[32mPASSED^[[0m^[[33m   [ 67%]^[[0m
test	Run tests	2026-12-04T14:27:53.8231798Z tests/test_parish_scan.py::test_deep_pass_finds_what_the_fast_pass_missed ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-04T14:27:53.8258516Z tests/test_parish_scan.py::test_active_recipe_is_not_rewritten ^[[32mPASSED^[[0m^[[33m    [ 67%]^[[0m
test	Run tests	2026-12-04T14:27:53.8278696Z tests/test_parish_splitter.py::SplitOcrByParishTests::test_split_ocr_by_parish_basic ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-04T14:27:53.8298127Z tests/test_parish_splitter.py::SplitOcrByParishTests::test_split_ocr_by_parish_no_markers_returns_empty ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-04T14:27:53.8327034Z tests/test_parish_splitter.py::SplitOcrHtmlByParishTests::test_chunk_html_does_not_leak_into_neighbour ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:27:53.8345806Z tests/test_parish_splitter.py::SplitOcrHtmlByParishTests::test_empty_fragment_returns_empty_chunks ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:27:53.8367313Z tests/test_parish_splitter.py::SplitOcrHtmlByParishTests::test_finds_page_aligned_ranges ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:27:53.8401885Z tests/test_parish_splitter.py::SplitOcrHtmlByParishTests::test_live_shaped_banner_same_paragraph_newline_no_br ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:27:53.8421377Z tests/test_parish_splitter.py::SplitOcrHtmlByParishTests::test_no_markers_returns_empty_with_none_pages ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:27:53.8456101Z tests/test_parish_splitter.py::SplitOcrHtmlByPageRangesTests::test_irish_alias_matches_gort_a_choirce_banner ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:27:53.8489287Z tests/test_parish_splitter.py::SplitOcrHtmlByPageRangesTests::test_page_ranges_match_plain_page_markers ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:27:53.8511309Z tests/test_parish_splitter.py::SplitOcrHtmlByPageRangesTests::test_slices_by_authoritative_page_index ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:27:53.9255693Z tests/test_parish_status.py::ParishStatusTests::test_builds_actionable_from_failed_and_stale ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:27:54.0128491Z tests/test_parish_status.py::ParishStatusTests::test_drive_folder_listing_is_failed_not_ok ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:27:54.0325325Z tests/test_parish_status.py::ParishStatusTests::test_harvest_note_copies_into_diagnosis_and_error ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:27:54.1029105Z tests/test_parish_status.py::ParishStatusTests::test_last_tested_at_keeps_previous_row_when_item_has_no_stamp ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:27:54.1058119Z tests/test_parish_status.py::ParishStatusTests::test_live_recipe_without_evidence_row_is_no_evidence ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:27:54.1605660Z tests/test_parish_status.py::ParishStatusTests::test_ok_and_stale_rows_record_bulletin_date ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:27:54.1641109Z tests/test_parish_status.py::ParishStatusTests::test_write_after_patch ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-04T14:27:54.1660005Z tests/test_parish_uploader_pdf.py::TestIsParishUploaderBulletinUrl::test_case_insensitive_extension ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:27:54.1678596Z tests/test_parish_uploader_pdf.py::TestIsParishUploaderBulletinUrl::test_recognises_every_supported_extension ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:27:54.1696776Z tests/test_parish_uploader_pdf.py::TestIsParishUploaderBulletinUrl::test_recognises_url_with_cache_bust_query ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:27:54.1714891Z tests/test_parish_uploader_pdf.py::TestIsParishUploaderBulletinUrl::test_rejects_non_uploader_urls ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:27:54.1733804Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_docx_url_still_tries_pdf_first ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:27:54.1759186Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_empty_url_returns_empty ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:27:54.1779481Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_every_candidate_starts_with_same_base_and_has_cache_bust ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:27:54.1798663Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_non_uploader_url_returns_empty ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:27:54.1818434Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_pdf_url_tries_pdf_first_then_all_other_extensions ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:27:54.1840250Z tests/test_parish_uploader_pdf.py::TestResolveDownloadCandidatesForUploaderUrls::test_non_uploader_url_still_gets_date_rewritten ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:27:54.1859566Z tests/test_parish_uploader_pdf.py::TestResolveDownloadCandidatesForUploaderUrls::test_non_uploader_url_unaffected_by_use_captured_url ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:27:54.1880519Z tests/test_parish_uploader_pdf.py::TestResolveDownloadCandidatesForUploaderUrls::test_uploader_url_expands_to_all_extensions_even_with_use_captured_url ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:27:54.1903652Z tests/test_parish_uploads.py::test_parse_upload_name ^[[32mPASSED^[[0m^[[33m              [ 69%]^[[0m
test	Run tests	2026-12-04T14:27:54.1938849Z tests/test_parish_uploads.py::test_newest_upload_inside_the_week_wins ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:27:54.1975195Z tests/test_parish_uploads.py::test_uploads_replace_the_recipe_and_bad_files_fall_back ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-04T14:27:54.1995435Z tests/test_parish_uploads.py::test_no_upload_folder_means_nothing_changes ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-04T14:27:54.2015555Z tests/test_parish_uploads.py::test_pickup_finds_new_uploads_once ^[[32mPASSED^[[0m^[[33m  [ 70%]^[[0m
test	Run tests	2026-12-04T14:27:54.2036577Z tests/test_parish_uploads.py::test_pickup_state_drops_old_names ^[[32mPASSED^[[0m^[[33m   [ 70%]^[[0m
test	Run tests	2026-12-04T14:27:54.2097983Z tests/test_parish_uploads.py::test_pickup_maps_every_harvest_diocese ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-04T14:27:54.2120137Z tests/test_parish_uploads.py::test_upload_parish_list_leaves_out_aliases ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-04T14:27:54.2146374Z tests/test_parish_uploads.py::test_upload_page_is_private_and_not_in_search ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-04T14:27:54.2167306Z tests/test_parishofardstraweast_recipe.py::ArdstrawEastRecipeTests::test_recipe_prints_latest_on_parishnews_page ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-04T14:27:54.2187828Z tests/test_parishofardstraweast_recipe.py::ArdstrawEastSkipNameTests::test_form_gdpr_privacy_and_parishioner_are_non_bulletin ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-04T14:27:54.2207667Z tests/test_parishofardstraweast_recipe.py::ArdstrawEastSkipNameTests::test_href_skip_list_blocks_form_and_keeps_july_article ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-04T14:27:54.2567758Z tests/test_parishofardstraweast_recipe.py::ArdstrawEastFreshnessTests::test_form_url_has_no_date_and_july_heading_is_stale ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-04T14:27:54.2589537Z tests/test_parishofmaghera_recipe.py::ParishOfMagheraRecipeTests::test_recipe_stacks_two_images_on_permanent_bulletin_page ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-04T14:27:54.2618778Z tests/test_patch_report.py::PatchReportTests::test_creates_report_when_missing ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-04T14:27:54.2660045Z tests/test_patch_report.py::PatchReportTests::test_patches_existing_failed_parish_to_downloaded ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-04T14:27:54.2683996Z tests/test_patch_report.py::PatchReportTests::test_reconcile_moves_inactive_failed_parishes_to_skipped ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-04T14:27:54.2713072Z tests/test_patch_report.py::PatchReportTests::test_stale_result_goes_to_stale_rejected_with_timestamp ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:27:54.2732940Z tests/test_pdf_compress.py::PdfCompressTests::test_ghostscript_cmd_downsamples_and_linearizes ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:27:54.2751897Z tests/test_pdf_compress.py::PdfCompressTests::test_missing_file_returns_false ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:27:54.3137457Z tests/test_pdf_compress.py::PdfCompressTests::test_two_page_reportlab_stays_valid ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:27:54.3158196Z tests/test_permanent_bulletin_fingerprints.py::test_same_url_same_size_changed_pdf_bytes_are_detectable ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:27:54.3178628Z tests/test_permanent_bulletin_fingerprints.py::test_identical_downloaded_pdf_has_same_fingerprint ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:27:54.3198520Z tests/test_permanent_bulletin_fingerprints.py::test_missing_file_does_not_produce_fingerprint ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:27:54.3423324Z tests/test_permanent_weekly_url_freshness.py::PermanentWeeklyUrlTests::test_current_masthead_overrides_old_wp_upload_directory ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:27:54.3809409Z tests/test_permanent_weekly_url_freshness.py::PermanentWeeklyUrlTests::test_outdated_masthead_does_not_override_old_wp_directory ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:27:54.3859524Z tests/test_permanent_weekly_url_freshness.py::PermanentWeeklyUrlTests::test_report_uses_proved_week_not_original_folder_year ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:27:54.3880045Z tests/test_pick_strategy.py::test_best_newsletter_link_index_picks_highest_number ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:27:54.3899652Z tests/test_pick_strategy.py::test_best_newsletter_link_index_bottom_tiebreak ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:27:54.3921007Z tests/test_pick_strategy.py::test_best_newsletter_link_index_portglenone_bulletins_folder ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:27:54.4280840Z tests/test_pick_strategy.py::test_best_scored_link_index_prefers_newer_slug_date ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:27:54.4643408Z tests/test_pick_strategy.py::test_best_scored_link_index_ignores_garbled_future_year_filename ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-04T14:27:54.5008873Z tests/test_pick_strategy.py::test_best_scored_link_index_ignores_two_digit_year_archive_slug ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:27:54.5370011Z tests/test_pick_strategy.py::test_best_scored_link_index_ignores_garbled_future_year_in_label_text ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:27:54.5391776Z tests/test_picker_challenge.py::PickerChallengeTests::test_empty_listing_keeps_pin ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:27:54.5413853Z tests/test_picker_challenge.py::PickerChallengeTests::test_equal_or_older_listing_keeps_pin ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:27:54.5434840Z tests/test_picker_challenge.py::PickerChallengeTests::test_far_ahead_listing_does_not_beat_pin ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:27:54.5455734Z tests/test_picker_challenge.py::PickerChallengeTests::test_newer_listing_beats_stale_pin ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:27:54.5477032Z tests/test_picker_challenge.py::PickerChallengeTests::test_next_sunday_on_the_list_does_not_replace_this_sunday ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:27:54.5835330Z tests/test_picker_challenge.py::PickerChallengeTests::test_undated_pin_beaten_by_this_week_listing ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:27:54.5855426Z tests/test_pipeline_modules.py::TextExtractTests::test_banner_only_page_is_sparse ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:27:54.5889588Z tests/test_pipeline_modules.py::TextExtractTests::test_extract_returns_none_for_empty_pdf ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:27:54.5908891Z tests/test_pipeline_modules.py::TextExtractTests::test_extract_returns_none_for_missing_file ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:27:54.5929026Z tests/test_pipeline_modules.py::ParishSplitterTests::test_split_finds_parish_sections ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:27:54.5948198Z tests/test_pipeline_modules.py::SiteHealthTests::test_hostname_from_url ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:27:54.5976771Z tests/test_pipeline_modules.py::SiteHealthTests::test_ok_resets_strikes ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:27:54.5998187Z tests/test_pipeline_modules.py::SiteHealthTests::test_probe_dns_localhost_ok ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-04T14:27:54.6028028Z tests/test_pipeline_modules.py::SiteHealthTests::test_record_probe_nxdomain_strikes ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:27:54.6056550Z tests/test_previous_sunday_schedule_ocr.py::test_previous_sunday_scanned_bulletin_can_prove_current_sunday_schedule ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:27:54.6087825Z tests/test_previous_sunday_schedule_ocr.py::test_previous_sunday_scan_without_target_schedule_stays_stale ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:27:54.6109163Z tests/test_previous_sunday_schedule_ocr.py::test_two_week_old_issue_is_not_accepted_by_schedule_ocr ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:27:54.6131730Z tests/test_previous_sunday_schedule_ocr.py::test_bulletin_dated_at_week_end_can_prove_target_sunday_schedule ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:27:54.6154241Z tests/test_previous_sunday_schedule_ocr.py::test_week_end_date_without_target_schedule_stays_rejected ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:27:54.6182641Z tests/test_previous_sunday_schedule_ocr.py::test_future_dated_weekly_issue_is_accepted_only_when_schedule_covers_target ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:27:54.6342370Z tests/test_previous_sunday_schedule_ocr.py::test_masthead_website_and_previous_issue_do_not_hide_current_schedule ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:27:54.6366876Z tests/test_priority_queue.py::OneParishDioceseTests::test_cloyne_is_not_fetched_in_every_diocese ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:27:54.6388400Z tests/test_priority_queue.py::PriorityQueueTests::test_escape_hatch_env_var_disables_priority_reordering ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:27:54.6409479Z tests/test_priority_queue.py::PriorityQueueTests::test_prioritise_keeps_unseen_parishes_in_original_order ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:27:54.6431864Z tests/test_priority_queue.py::PriorityQueueTests::test_prioritise_orders_highest_failures_then_alphabetical ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:27:54.6452124Z tests/test_raphoe_assets.py::RaphoeAssetsTests::test_drumholm_recipe_is_static_pdf ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:27:54.6472608Z tests/test_raphoe_assets.py::RaphoeAssetsTests::test_raphoe_bruckless_recipe_uses_cloud_folder ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:27:54.6492737Z tests/test_raphoe_assets.py::RaphoeAssetsTests::test_raphoe_contacts_file_contains_placeholder_entries ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-04T14:27:54.6513667Z tests/test_raphoe_assets.py::RaphoeAssetsTests::test_renamed_raphoe_evidence_file_is_structured ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-04T14:27:54.6532752Z tests/test_reader_count.py::test_page_counts_split_pdf_text_and_sparse_reader ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-04T14:27:54.6558344Z tests/test_reader_count.py::test_record_replaces_a_reread_and_summarises_the_week ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-04T14:27:54.6608447Z tests/test_reader_count.py::test_only_eight_weeks_are_kept ^[[32mPASSED^[[0m^[[33m        [ 74%]^[[0m
test	Run tests	2026-12-04T14:27:54.6628111Z tests/test_reader_count.py::test_diocese_from_mega_pdf_name ^[[32mPASSED^[[0m^[[33m       [ 74%]^[[0m
test	Run tests	2026-12-04T14:27:54.6649570Z tests/test_recipe_bom.py::test_kiltubrid_html_capture_is_visible_to_replay_and_fetcher ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-04T14:27:54.6670283Z tests/test_recipe_brain.py::test_mcn_camera_url_is_mcn_live ^[[32mPASSED^[[0m^[[33m       [ 74%]^[[0m
test	Run tests	2026-12-04T14:27:54.6688940Z tests/test_recipe_brain.py::test_mayo_listing_is_scrape_not_guid_pin ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-04T14:27:54.6708035Z tests/test_recipe_brain.py::test_theparishioner_listing_is_joomla_pdf ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-04T14:27:54.6726495Z tests/test_recipe_brain.py::test_arklow_homepage_date_is_in_brackets ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-04T14:27:54.6745254Z tests/test_recipe_brain.py::test_armagh_predicted_pdf_skips_listing_challenge ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-04T14:27:54.6763822Z tests/test_recipe_brain.py::test_adamstown_listing_stays_stale ^[[32mPASSED^[[0m^[[33m    [ 74%]^[[0m
test	Run tests	2026-12-04T14:27:54.6782338Z tests/test_recipe_brain.py::test_ashbourne_403_is_not_a_missing_file ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-04T14:27:54.6801348Z tests/test_recipe_brain.py::test_birr_bodyke_and_kerry_listings ^[[32mPASSED^[[0m^[[33m   [ 74%]^[[0m
test	Run tests	2026-12-04T14:27:54.6820447Z tests/test_recipe_brain.py::test_bree_and_booterstown_use_the_media_library ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-04T14:27:54.6840345Z tests/test_recipe_brain.py::test_listing_pdfs_proved_31_october ^[[32mPASSED^[[0m^[[33m   [ 75%]^[[0m
test	Run tests	2026-12-04T14:27:54.6859033Z tests/test_recipe_brain.py::test_churchmedia_is_api_newsletter ^[[32mPASSED^[[0m^[[33m    [ 75%]^[[0m
test	Run tests	2026-12-04T14:27:54.6877710Z tests/test_recipe_brain.py::test_churchservices_is_pointer_only ^[[32mPASSED^[[0m^[[33m   [ 75%]^[[0m
test	Run tests	2026-12-04T14:27:54.6896463Z tests/test_recipe_brain.py::test_current_newsletter_is_permanent_redirect ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-04T14:27:54.6917342Z tests/test_recipe_brain.py::test_unskip_permanent_redirect_disables_homepage_rescrape ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-04T14:27:54.6935974Z tests/test_recipe_brain.py::test_unknown_host_has_no_invented_hint ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-04T14:27:54.6954811Z tests/test_recipe_brain.py::test_cloyne_upload_is_the_forbidden_page_trick ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-04T14:27:54.6973756Z tests/test_recipe_brain.py::test_longford_pdf_folder_is_a_stored_step ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-04T14:27:54.6992563Z tests/test_recipe_brain.py::test_brain_steps_hold_the_hunt_lessons ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-04T14:27:54.7011189Z tests/test_recipe_brain.py::test_facebook_is_not_probed ^[[32mPASSED^[[0m^[[33m           [ 75%]^[[0m
test	Run tests	2026-12-04T14:27:54.7032109Z tests/test_recipe_brain.py::test_parish_site_gets_current_newsletter_and_wp_json_probes ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-04T14:27:54.7051202Z tests/test_recipe_brain.py::test_sunday_guess_includes_cloyne_and_longford_names ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-04T14:27:54.7073038Z tests/test_recipe_brain.py::test_bree_weekend_name_is_18_october_not_2018 ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-04T14:27:54.7094926Z tests/test_recipe_brain.py::test_bree_page_photo_is_this_sunday_once_the_week_rolls ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-04T14:27:54.7162959Z tests/test_recipe_brain.py::test_horeswood_thirtieth_sunday_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:27:54.7185426Z tests/test_recipe_brain.py::test_ferns_parish_weekend_file_is_this_sunday_not_2018 ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:27:54.7206427Z tests/test_recipe_brain.py::test_blanchardstown_iso_and_day_span_takes_sunday ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:27:54.7226532Z tests/test_recipe_brain.py::test_anspideal_irish_october_name_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:27:54.7246206Z tests/test_recipe_brain.py::test_anspideal_samhain_name_is_1_november ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:27:54.7621073Z tests/test_recipe_brain.py::test_salthill_october_page_name_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:27:54.7643389Z tests/test_recipe_brain.py::test_annagry_251025_in_the_2026_folder_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:27:54.7665690Z tests/test_recipe_brain.py::test_tawnawilly_dot_after_oct_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:27:54.7692754Z tests/test_recipe_brain.py::test_week_audit_stops_the_book_when_last_week_was_kept ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:27:54.7715300Z tests/test_recipe_brain.py::test_kilmyshall_october_name_keeps_the_th ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:27:54.7738378Z tests/test_recipe_brain.py::test_clonard_keeps_the_scan_on_or_before_this_sunday ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:27:54.7759453Z tests/test_recipe_brain.py::test_st_senan_glued_name_is_18_october_and_rolls ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:27:54.7780293Z tests/test_recipe_brain.py::test_remember_win_writes_parish_into_site_patterns ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:27:54.7803620Z tests/test_recipe_brain.py::test_scan_skips_aliases_and_does_not_unskip_without_proof ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:27:54.7822491Z tests/test_recipe_brain.py::test_missed_week_is_tried_again_and_facebook_stays_skipped ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-04T14:27:54.7841447Z tests/test_recipe_brain.py::test_recipe_is_inactive_missed_week_stays_runnable ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-04T14:27:54.7860764Z tests/test_recipe_brain.py::test_cookstown_html_bulletin_recipe_is_active ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-04T14:27:54.7881105Z tests/test_recipe_brain.py::test_undated_pdf_name_uses_the_date_inside_the_file ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-04T14:27:54.7901073Z tests/test_recipe_brain.py::test_saved_pdf_with_no_date_in_the_name_gets_the_heading_date ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-04T14:27:54.7921430Z tests/test_recipe_brain.py::test_front_page_date_does_not_need_the_word_newsletter ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-04T14:27:54.7942614Z tests/test_recipe_brain.py::test_do_not_reenable_keeps_the_recipe_skipped ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-04T14:27:54.7964371Z tests/test_recipe_brain_skip_duplicates.py::SkipDuplicatesTests::test_achonry_cloghan_copy_stays_skipped ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-04T14:27:54.7988441Z tests/test_recipe_brain_skip_duplicates.py::SkipDuplicatesTests::test_duplicate_of_recipes_are_not_rescanned ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-04T14:27:54.8595636Z tests/test_recipe_dated_pins.py::DatedPinRatchetTests::test_no_new_dated_pins ^[[31mFAILED^[[0m^[[31m [ 77%]^[[0m
test	Run tests	2026-12-04T14:27:54.8619332Z tests/test_recipe_health.py::test_recipe_paths_finds_recipes_in_diocese_subfolders ^[[32mPASSED^[[0m^[[31m [ 77%]^[[0m
test	Run tests	2026-12-04T14:27:54.8644811Z tests/test_recipe_health.py::test_apply_dns_inactive_flags_checks_nested_recipes ^[[32mPASSED^[[0m^[[31m [ 77%]^[[0m
test	Run tests	2026-12-04T14:27:54.8665921Z tests/test_recipe_timeouts.py::RecipeTimeoutTests::test_diagnosis_includes_budget_fields ^[[32mPASSED^[[0m^[[31m [ 77%]^[[0m
test	Run tests	2026-12-04T14:27:54.8686407Z tests/test_recipe_timeouts.py::RecipeTimeoutTests::test_low_saved_total_timeout_is_not_used_alone ^[[32mPASSED^[[0m^[[31m [ 77%]^[[0m
test	Run tests	2026-12-04T14:27:54.8706893Z tests/test_recipe_timeouts.py::RecipeTimeoutTests::test_observed_load_ms_still_wins_when_present ^[[32mPASSED^[[0m^[[31m [ 77%]^[[0m
test	Run tests	2026-12-04T14:27:54.8728356Z tests/test_recipe_timeouts.py::RecipeTimeoutTests::test_timeout_field_derives_total_budget_not_60s_default ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:27:54.9093886Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_ballymoney_yy_mm_dd_filename_this_week_beats_last_week ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:27:54.9115351Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_bishops_pastoral_letter_is_non_bulletin ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:27:54.9482797Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_dd_mm_yy_dot_filename_outscores_yy_mm_dd_misreading ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:27:54.9678927Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_pdfemb_url_prefers_pdf_embedder_links ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:27:54.9702998Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_stacked_bulletin_image_urls_falls_back_for_lazy_loaded_images ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:27:54.9726687Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_stacked_bulletin_image_urls_keeps_dom_order ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:27:54.9752703Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_stacked_bulletin_image_urls_keeps_wix_1x_page_scans ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:27:54.9776727Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_stacked_bulletin_image_urls_supports_last_position ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:27:54.9797723Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_gdpr_pdf_is_non_bulletin ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:27:54.9891824Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_glenariffe_august_feast_outscores_july ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:27:55.0261743Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_godaddy_uuid_path_does_not_fake_a_date ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:27:55.0620951Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_kincasslagh_app_uploads_august_beats_july_yyyymmdd ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:27:55.0981072Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_newer_newsletter_scores_higher ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:27:55.1002230Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_newsletter_docx_is_bulletin ^[[32mPASSED^[[0m^[[31m [ 78%]^[[0m
test	Run tests	2026-12-04T14:27:55.1192897Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_opaque_hash_does_not_inflate_bulletin_score ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:27:57.6255710Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_print_to_pdf_honours_skip_listing_nav ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:27:57.6488125Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_recent_undated_slug_outscores_old_dated_slug ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:27:57.6521610Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_auto_goto_start_url_before_click ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:27:57.6558546Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_crop_screenshot_step ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:28:02.6646452Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_html_step ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:28:04.6706338Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_image_stack_step ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:28:04.7438849Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_image_step ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:28:09.7529140Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_print_to_pdf_step ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:28:14.7627156Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_uses_recipe_timeout_field ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:28:14.8977594Z tests/test_replay_recipe_steps.py::TestNavigationWaitUntil::test_find_mdocs_pdf_urls_includes_mdocs_file_query ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:28:14.9696603Z tests/test_replay_recipe_steps.py::TestNavigationWaitUntil::test_find_mdocs_pdf_urls_prefers_newest_dated_pdf ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:28:14.9718010Z tests/test_replay_recipe_steps.py::TestNavigationWaitUntil::test_recipe_navigation_wait_until_reads_recipe_field ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:28:16.9778342Z tests/test_replay_recipe_steps.py::TestNavigationWaitUntil::test_replay_goto_uses_commit_when_recipe_requests_it ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:28:16.9800976Z tests/test_replay_timeouts.py::ReplayTimeoutTests::test_antrim_recipe_uses_host_profile_timeout_and_commit ^[[32mPASSED^[[0m^[[31m [ 79%]^[[0m
test	Run tests	2026-12-04T14:28:16.9821565Z tests/test_replay_timeouts.py::ReplayTimeoutTests::test_recipe_explicit_navigation_overrides_host ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:28:16.9841809Z tests/test_replay_timeouts.py::ReplayTimeoutTests::test_recipe_timeout_ms_respected ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:28:16.9863489Z tests/test_replay_timeouts.py::ReplayTimeoutTests::test_start_url_from_goto_step ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:28:17.0080498Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_accepts_genuinely_current_long_html_bulletin ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:28:17.0114053Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_accepts_pdf_within_page_limit ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:28:17.0154202Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_rejects_and_deletes_pdf_over_page_limit ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:28:17.0556816Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_rejects_long_html_bulletin_with_previous_week_heading ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:28:17.0581963Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_unreadable_file_does_not_raise ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:28:17.0781569Z tests/test_report_alias_stale_conflict.py::test_canonical_stale_file_not_counted_again_as_undated_alias_success ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:28:17.0803286Z tests/test_report_alias_stale_conflict.py::test_current_dated_alias_not_erased_even_if_canonical_was_stale ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:28:17.0824261Z tests/test_report_alias_stale_conflict.py::test_unrelated_source_maintained_even_if_parish_alias ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:28:17.0848132Z tests/test_report_alias_stale_conflict.py::test_same_document_detected_across_google_drive_url_formats ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:28:17.0868805Z tests/test_report_alias_stale_conflict.py::test_unrelated_failed_canonical_does_not_suppress_alias_download ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:28:17.1235454Z tests/test_report_alias_stale_conflict.py::test_merged_reports_do_not_restore_undated_false_success ^[[32mPASSED^[[0m^[[31m [ 80%]^[[0m
test	Run tests	2026-12-04T14:28:17.1426822Z tests/test_report_alias_stale_conflict.py::test_other_parish_untouched ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:28:17.1471024Z tests/test_report_error_pages.py::PdfErrorPageTests::test_502_and_500_internal_server_error_are_flagged ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:28:17.1504590Z tests/test_report_error_pages.py::PdfErrorPageTests::test_apache_503_service_unavailable_is_flagged ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:28:17.2062657Z tests/test_report_error_pages.py::PdfErrorPageTests::test_blank_no_text_pdf_is_not_flagged ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:28:17.2095794Z tests/test_report_error_pages.py::PdfErrorPageTests::test_collection_500_number_is_not_flagged ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:28:17.2129133Z tests/test_report_error_pages.py::PdfErrorPageTests::test_error_page_text_is_flagged ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:28:17.2170398Z tests/test_report_error_pages.py::PdfErrorPageTests::test_generate_report_routes_error_page_to_failed ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:28:17.2723175Z tests/test_report_error_pages.py::PdfErrorPageTests::test_ok_download_writes_proof_pdf_not_zip ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:28:17.2756031Z tests/test_report_error_pages.py::PdfErrorPageTests::test_real_short_bulletin_text_is_not_flagged ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:28:17.2789454Z tests/test_report_error_pages.py::PdfErrorPageTests::test_result_to_report_entry_routes_error_page_to_failed ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:28:17.2814479Z tests/test_report_error_pages.py::PdfErrorPageTests::test_unreadable_file_is_not_flagged ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:28:17.2837120Z tests/test_report_quality_directory.py::ReportQualityTests::test_directory_html_capture_rejected_for_major_dioceses ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:28:17.2859393Z tests/test_report_quality_directory.py::ReportQualityTests::test_future_edition_rejected_from_prior_sunday ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:28:17.2886643Z tests/test_report_quality_directory.py::ReportQualityTests::test_future_weekly_range_with_target_mass_schedule_is_kept ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:28:17.2907361Z tests/test_report_quality_directory.py::ReportQualityTests::test_historical_kincasslagh_pdf_is_not_counted_as_current ^[[32mPASSED^[[0m^[[31m [ 81%]^[[0m
test	Run tests	2026-12-04T14:28:17.2927552Z tests/test_report_quality_directory.py::ReportQualityTests::test_real_downloadable_diocesan_pdf_is_not_blocked ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:28:17.2947566Z tests/test_report_quality_directory.py::ReportQualityTests::test_real_parish_news_article_is_not_blocked ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:28:17.2968088Z tests/test_report_quality_directory.py::ReportQualityTests::test_reclassify_without_counting_fake_as_success ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:28:17.2988160Z tests/test_report_quality_directory.py::ReportQualityTests::test_repeated_diocesan_safeguarding_pdf_rejected ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:28:17.3360932Z tests/test_report_quality_directory.py::ReportQualityTests::test_status_rejects_saved_false_successes_without_rewriting_report ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:28:17.3386646Z tests/test_retention.py::RetentionDryRunTests::test_dry_run_makes_no_changes ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:28:17.3409612Z tests/test_retention.py::RetentionOldFilesTests::test_default_policy_disables_archives ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:28:17.3437225Z tests/test_retention.py::RetentionOldFilesTests::test_mega_pdfs_never_deleted ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:28:17.3464141Z tests/test_retention.py::RetentionOldFilesTests::test_old_archives_deleted ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:28:17.3491467Z tests/test_retention.py::RetentionOldFilesTests::test_old_individual_pdfs_deleted_without_zip ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:28:17.3517664Z tests/test_retention.py::RetentionOldFilesTests::test_recent_pdfs_not_touched ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:28:17.3542220Z tests/test_retention.py::RetentionOldFilesTests::test_report_keys_present ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:28:17.3565042Z tests/test_retention.py::RetentionHardCapTests::test_default_policy_loaded_when_no_file ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:28:17.3592056Z tests/test_retention.py::RetentionHardCapTests::test_hard_cap_triggers_warning ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:28:17.3618897Z tests/test_retention.py::RetentionPolicyTests::test_custom_policy_respected ^[[32mPASSED^[[0m^[[31m [ 82%]^[[0m
test	Run tests	2026-12-04T14:28:17.3641158Z tests/test_retention.py::RetentionWorkflowTests::test_harvest_workflow_has_no_disabled_pdf_cleanup ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:28:17.3663530Z tests/test_retention.py::RetentionWorkflowTests::test_workflow_does_not_auto_run_after_harvest ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:28:17.3686446Z tests/test_roslea_weekly_prediction.py::test_roslea_predicted_weekly_finds_verified_15_november_pdf ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:28:17.3710512Z tests/test_roslea_weekly_prediction.py::test_roslea_rolls_forward_to_next_sunday_without_manual_repin ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:28:17.3733085Z tests/test_saved_bulletin_dates.py::test_later_sunday_line_without_the_word_newsletter ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:28:17.3755745Z tests/test_saved_bulletin_dates.py::test_october_front_page_is_not_replaced_by_a_later_mass_time ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:28:17.3777034Z tests/test_saved_bulletin_dates.py::test_a_later_full_sunday_does_not_override_an_october_front_page ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:28:17.3797320Z tests/test_saved_bulletin_dates.py::test_death_date_is_not_the_issue_date ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:28:17.3868765Z tests/test_saved_bulletin_dates.py::test_thirty_second_sunday_and_2026_is_this_sunday ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:28:17.3891940Z tests/test_saved_bulletin_dates.py::test_thirty_second_sunday_with_no_year_stays_blank ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:28:17.3963857Z tests/test_saved_bulletin_dates.py::test_thirty_second_sunday_in_another_year_is_not_this_sunday ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:28:17.3996375Z tests/test_saved_bulletin_dates.py::test_row_url_fills_a_blank_pdf_when_the_parser_reads_this_week ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:28:17.4034055Z tests/test_saved_bulletin_dates.py::test_09_11_08_filename_is_not_this_sunday ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:28:17.4072808Z tests/test_saved_bulletin_dates.py::test_later_page_is_read_from_the_pdf_itself ^[[32mPASSED^[[0m^[[31m [ 83%]^[[0m
test	Run tests	2026-12-04T14:28:17.4112195Z tests/test_saved_bulletin_dates.py::test_ocr_text_counts_only_inside_this_week ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:28:17.4142953Z tests/test_saved_bulletin_dates.py::test_missing_tesseract_leaves_a_photo_blank ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:28:17.4215008Z tests/test_saved_bulletin_dates.py::test_script_writes_only_a_date_inside_the_week ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:28:17.4762400Z tests/test_saved_bulletin_dates.py::test_blank_pdf_keeps_an_in_week_filename_and_not_09_11_08 ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:28:17.4795046Z tests/test_saved_bulletin_dates.py::test_in_week_url_is_kept_when_pdf_heading_is_empty ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:28:17.4817825Z tests/test_saved_bulletin_dates.py::test_october_front_page_this_week_url_uses_leftover_filename_win ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:28:17.4839307Z tests/test_saved_bulletin_dates.py::test_all_saints_front_page_this_week_url_stays_out ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:28:17.4860981Z tests/test_saved_bulletin_dates.py::test_irish_in_week_date_is_this_sunday ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:28:17.4881757Z tests/test_saved_bulletin_dates.py::test_irish_outside_week_is_not_this_sunday ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:28:17.4902780Z tests/test_saved_bulletin_dates.py::test_irish_death_line_is_not_the_issue_date ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:28:17.5271490Z tests/test_saved_bulletin_dates.py::test_blank_pdf_never_invents_harvest_sunday ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:28:17.5311792Z tests/test_saved_bulletin_dates.py::test_script_reads_a_pdf_from_current ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:28:17.5363429Z tests/test_saved_bulletin_dates.py::test_script_fills_report_downloaded_rows ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:28:17.6673095Z tests/test_scan_pasted_sites.py::test_missing_parish_gets_brain_probe_urls_and_saved_sunday_is_skipped ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:28:17.6698041Z tests/test_scoreboard.py::test_build_scoreboard_counts_and_watchlist ^[[32mPASSED^[[0m^[[31m [ 84%]^[[0m
test	Run tests	2026-12-04T14:28:17.6724110Z tests/test_send_test_comms.py::SendTestCommsTests::test_back_room_fetches_fresh_parish_status ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:28:17.6747611Z tests/test_send_test_comms.py::SendTestCommsTests::test_ballinascreen_uses_wix_predictor_then_print_to_pdf ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:28:17.6783539Z tests/test_send_test_comms.py::SendTestCommsTests::test_c3_rate_limit_one_poller_locate_errors ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:28:17.6821116Z tests/test_send_test_comms.py::SendTestCommsTests::test_c4_dead_extension_symbols_removed ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:28:17.6842947Z tests/test_send_test_comms.py::SendTestCommsTests::test_dispatch_explains_404 ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:28:17.6875916Z tests/test_send_test_comms.py::SendTestCommsTests::test_failed_dispatch_is_not_treated_as_pending ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:28:17.6900487Z tests/test_send_test_comms.py::SendTestCommsTests::test_harvest_commits_parish_status_after_single_parish ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:28:17.6923697Z tests/test_send_test_comms.py::SendTestCommsTests::test_harvest_run_name_and_single_parish_queue ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:28:17.6953698Z tests/test_send_test_comms.py::SendTestCommsTests::test_harvest_yml_options_cover_every_recipe_folder ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:28:17.6992620Z tests/test_send_test_comms.py::SendTestCommsTests::test_manifest_bumped_for_extension_js ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:28:17.7014946Z tests/test_send_test_comms.py::SendTestCommsTests::test_poll_finishes_on_fresh_parish_status ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:28:17.7040281Z tests/test_send_test_comms.py::SendTestCommsTests::test_problems_console_queue_labels ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:28:17.7084248Z tests/test_send_test_comms.py::SendTestCommsTests::test_send_test_uses_saved_recipe_when_local_steps_incomplete ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:28:17.7106840Z tests/test_send_test_comms.py::SendTestCommsTests::test_stteresas_uses_wp_json_post_images ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:28:17.7128545Z tests/test_shared_bulletin_single_publication.py::test_one_shared_drive_bulletin_downloaded_once_with_coverage_retained ^[[32mPASSED^[[0m^[[31m [ 85%]^[[0m
test	Run tests	2026-12-04T14:28:17.7149540Z tests/test_shared_bulletin_single_publication.py::test_shared_parish_same_drive_file_id_without_hash_collapses ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:28:17.7170298Z tests/test_shared_bulletin_single_publication.py::test_two_different_pdfs_from_shared_parish_are_never_silently_erased ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:28:17.7191599Z tests/test_shared_bulletin_single_publication.py::test_conflicting_hashes_veto_even_identical_permanent_url ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:28:17.7212591Z tests/test_shared_bulletin_single_publication.py::test_conflicting_issue_dates_veto_duplicate_even_same_drive_id ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:28:17.7233276Z tests/test_shared_bulletin_single_publication.py::test_identical_pdf_from_unrelated_parishes_is_not_automatically_collapsed ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:28:17.7254525Z tests/test_shared_bulletin_single_publication.py::test_alias_download_with_missing_canonical_is_flagged_not_invented ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:28:17.7275717Z tests/test_shared_bulletin_single_publication.py::test_previous_week_shared_metadata_does_not_survive_new_harvest ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:28:17.7298135Z tests/test_shared_bulletin_single_publication.py::test_parallel_diocese_reports_are_deduplicated_after_merge ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:28:17.7320603Z tests/test_since_6_nov_a.py::Since6NovRecipeTests::test_balally_uses_wp_json_not_a_pinned_pdf ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:28:17.7342968Z tests/test_since_6_nov_a.py::Since6NovRecipeTests::test_cappoquin_uses_wp_json_not_the_july_listing ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:28:17.7368387Z tests/test_since_6_nov_a.py::Since6NovRecipeTests::test_confey_pattern_keeps_both_full_pages ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:28:17.7391579Z tests/test_since_6_nov_a.py::Since6NovRecipeTests::test_confey_stacks_two_listing_images ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:28:17.7426487Z tests/test_site_builder.py::SiteBuilderTests::test_disabled_parishes_have_no_external_az_href ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:28:17.7448768Z tests/test_site_builder.py::SiteBuilderTests::test_mega_pdf_url_stamps_harvest_clock ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:28:17.7476711Z tests/test_site_builder.py::SiteBuilderTests::test_ocr_links_only_use_the_requested_bulletin_week ^[[32mPASSED^[[0m^[[31m [ 86%]^[[0m
test	Run tests	2026-12-04T14:28:17.7577556Z tests/test_site_builder.py::SiteBuilderTests::test_run_writes_live_and_placeholder_pages ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:28:17.7605388Z tests/test_site_builder.py::SiteBuilderTests::test_short_ocr_filename_is_used_when_the_folder_name_is_longer ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:28:17.7627114Z tests/test_site_chrome.py::ScrollTopInnerBoxTests::test_scroll_top_js_watches_inner_pdf_and_ocr_boxes ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:28:17.7649975Z tests/test_site_discovery.py::DateTests::test_day_month_without_year_uses_harvest_year ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:28:17.7671694Z tests/test_site_discovery.py::DateTests::test_full_dates ^[[32mPASSED^[[0m^[[31m          [ 87%]^[[0m
test	Run tests	2026-12-04T14:28:17.7692896Z tests/test_site_discovery.py::DateTests::test_window_is_friday_to_saturday_after ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:28:17.7713775Z tests/test_site_discovery.py::EligibilityTests::test_placeholder_detection ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:28:17.7734807Z tests/test_site_discovery.py::EligibilityTests::test_shared_and_facebook_recipes_are_not_searched ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:28:17.7756560Z tests/test_site_discovery.py::EligibilityTests::test_social_and_directory_hosts_are_not_searched ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:28:17.7778787Z tests/test_site_discovery.py::LinkTests::test_bulletin_pages_are_same_site_only ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:28:17.7803877Z tests/test_site_discovery.py::LinkTests::test_document_candidates_skip_policies_and_logos ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:28:17.7832942Z tests/test_site_discovery.py::LinkTests::test_wordpress_upload_date_only_counts_for_named_newsletters ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:28:17.7864118Z tests/test_site_discovery.py::DiscoverTests::test_follows_newsletter_page_and_saves_this_weeks_pdf ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:28:17.7893261Z tests/test_site_discovery.py::DiscoverTests::test_last_weeks_file_only_means_no_file ^[[32mPASSED^[[0m^[[31m [ 87%]^[[0m
test	Run tests	2026-12-04T14:28:17.7922134Z tests/test_site_discovery.py::DiscoverTests::test_never_searches_a_diocese_card ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:28:17.8002179Z tests/test_site_discovery.py::FetchEntrySkipTests::test_placeholder_without_file_is_skipped_not_failed ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:28:17.8071978Z tests/test_site_discovery.py::FetchEntrySkipTests::test_skipped_real_site_found_by_discovery ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:28:17.8119945Z tests/test_site_discovery.py::LatePickupTests::test_harvest_choice_names_match_harvest_yml ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:28:17.8147569Z tests/test_site_discovery.py::UploadFolderYearTests::test_december_folder_january_issue ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:28:17.8173542Z tests/test_site_discovery.py::UploadFolderYearTests::test_explicit_year_beats_an_old_upload_folder ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:28:17.8195800Z tests/test_site_discovery.py::UploadFolderYearTests::test_yearless_name_takes_the_upload_folder_year ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:28:17.8217215Z tests/test_site_discovery.py::BrainMemoryTests::test_memory_file_cannot_block_the_harvest_push ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:28:17.8245371Z tests/test_site_discovery.py::BrainMemoryTests::test_win_is_remembered_and_the_page_is_read_first_next_time ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:28:17.8305882Z tests/test_site_discovery.py::MeathHubRegressionTests::test_placeholder_on_a_diocesan_hub_still_gets_the_missed_week_probe ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:28:17.8372458Z tests/test_site_discovery.py::MeathHubRegressionTests::test_placeholder_without_file_is_skipped_not_failed ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:28:17.8435331Z tests/test_site_discovery.py::MeathHubRegressionTests::test_skipped_real_site_found_by_discovery ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:28:17.8750326Z tests/test_site_memory_generated.py::test_site_memory_js_matches_site_patterns ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:28:17.9255850Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_annagry_pdf_has_sidebar_gutter ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:28:17.9281388Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_annagry_vision_looks_smashed_irish_does_not ^[[32mPASSED^[[0m^[[31m [ 88%]^[[0m
test	Run tests	2026-12-04T14:28:17.9309098Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_clean_column_read_beats_smashed_even_with_ordinals ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:28:17.9452919Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_column_gutter_finds_sidebar_not_midpage ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:28:17.9474136Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_irish_body_is_not_sparse ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:28:17.9534050Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_prefer_embedded_pages_restores_church_car_park ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:28:17.9713898Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_printed_column_rule_is_a_gutter ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:28:17.9740607Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_repair_leaves_born_digital_page ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:28:17.9850438Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_repair_replaces_smashed_image_page ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:28:17.9877236Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_scan_speckle_dropped_but_short_notices_kept ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:28:17.9908791Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_smashed_embedded_text_is_sent_to_vision ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:28:17.9931133Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_split_and_join_plain_page_markers ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:28:17.9982738Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_vision_page_cap_keeps_sparse_first ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:28:18.0008217Z tests/test_sparse_page_ocr.py::OcrTierOrderTests::test_all_embedded_sends_zero_pages_to_vision ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:28:18.0033120Z tests/test_sparse_page_ocr.py::OcrTierOrderTests::test_mixed_mega_sends_only_sparse_pages_to_vision ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:28:18.0055353Z tests/test_stagnesbelfast_bulletin_recipe.py::test_st_agnes_recipe_reenabled_for_html_bulletin ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:28:18.0080064Z tests/test_stagnesbelfast_bulletin_recipe.py::test_st_agnes_picks_current_15_nov_post_not_prior_sunday ^[[32mPASSED^[[0m^[[31m [ 89%]^[[0m
test	Run tests	2026-12-04T14:28:18.0103702Z tests/test_stagnesbelfast_bulletin_recipe.py::test_st_agnes_picks_22_nov_when_published_without_manual_repin ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:28:18.0143371Z tests/test_stale_discovery_rescue.py::StaleDiscoveryRescueTests::test_no_scanner_row_keeps_stale_path ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:28:18.0184223Z tests/test_stale_discovery_rescue.py::StaleDiscoveryRescueTests::test_rescue_that_is_itself_stale_is_refused ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:28:18.0227318Z tests/test_stale_discovery_rescue.py::StaleDiscoveryRescueTests::test_scanner_file_replaces_stale_file ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:28:18.0481802Z tests/test_stale_mega_gate.py::ReclassifyStaleDownloadedTests::test_dated_last_week_url_leaves_downloaded ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:28:18.0629430Z tests/test_stale_mega_gate.py::BuildMegaStitchResultsTests::test_empty_url_old_heading_rejected_from_stitch ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:28:18.0782637Z tests/test_stale_mega_gate.py::BuildMegaStitchResultsTests::test_orphan_pdf_on_disk_is_not_stitched ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:28:18.0925914Z tests/test_stale_mega_gate.py::SafetyNetEmptyUrlTests::test_empty_url_with_old_pdf_heading_is_stale ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:28:18.0959017Z tests/test_status_missing_rows.py::StatusMissingRowTests::test_evidence_row_but_no_report_row_says_so ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:28:18.0990235Z tests/test_status_missing_rows.py::StatusMissingRowTests::test_shared_bulletin_alias_is_not_no_evidence ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:28:18.1513089Z tests/test_status_missing_rows.py::RepoRecipeEvidenceTests::test_every_active_recipe_has_an_evidence_row_or_is_a_shared_alias ^[[31mFAILED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:28:18.2014202Z tests/test_stitcher_junk_pages.py::StitcherJunkPageTests::test_error_page_excluded_but_real_page_kept ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:28:18.2532243Z tests/test_stitcher_junk_pages.py::StitcherJunkPageTests::test_first_november_left_out_and_irish_this_week_stays ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:28:18.2973737Z tests/test_stitcher_junk_pages.py::StitcherJunkPageTests::test_irish_bilingual_short_page_kept ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-04T14:28:18.3502603Z tests/test_stitcher_junk_pages.py::StitcherRepeatedPageTests::test_repeated_pages_of_one_parish_kept_once ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:28:18.3527402Z tests/test_sunday_stitch_single_guard.py::test_sunday_stitch_uses_one_snapshot_and_one_guard ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:28:18.3552195Z tests/test_sunday_stitch_single_guard.py::test_blocked_stitch_preserves_candidate_without_approving_it_for_ocr ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:28:18.3577548Z tests/test_sunday_stitch_single_guard.py::test_matrix_slice_keeps_parish_pdfs_until_stitch_downloads_them ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:28:18.3612845Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_clean_ocr_line_keeps_real_ordinals ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:28:18.3692463Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_collapse_ardara_style_bulletin_dump ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:28:18.3985742Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_collapse_keeps_real_short_words ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:28:18.4025554Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_collapse_midword_splits_and_glyphs ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:28:18.4085456Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_collapse_ocr_spacing_fixes_letter_spaced_titles ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:28:18.4147553Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_extract_all_keeps_mixed_pages ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:28:18.4172191Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_pick_richer_keeps_boxed_notice ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:28:18.4195891Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_pick_richer_keeps_legible_extra_notices ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:28:18.4224912Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_pick_richer_rejects_longer_glyph_garbage ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:28:18.4279466Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_prefer_embedded_beats_incomplete_vision ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:28:18.4341255Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_sparse_page_keeps_vision ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-04T14:28:18.4365915Z tests/test_train_matching.py::ParishMatchingTests::test_background_js_does_not_auto_show_toolbar ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:28:18.4389700Z tests/test_train_matching.py::ParishMatchingTests::test_background_normalizes_recipe_to_single_terminal_url ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:28:18.4413577Z tests/test_train_matching.py::ParishMatchingTests::test_build_mark_step_validates_http_and_supported_actions ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:28:18.4455535Z tests/test_train_matching.py::ParishMatchingTests::test_build_parish_header_pdf_sets_new_window_for_website_link ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:28:18.4478201Z tests/test_train_matching.py::ParishMatchingTests::test_bulletin_page_limit_constant ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:28:18.4501190Z tests/test_train_matching.py::ParishMatchingTests::test_click_tracker_script_is_invisible_and_records_clicks ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:28:18.4543093Z tests/test_train_matching.py::ParishMatchingTests::test_content_js_auto_shows_toolbar_on_training_bindings ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:28:18.4568540Z tests/test_train_matching.py::ParishMatchingTests::test_deploy_pages_builds_extension_update_assets ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:28:18.4611349Z tests/test_train_matching.py::ParishMatchingTests::test_extension_manifest_and_toolbar_are_present ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:28:18.4634877Z tests/test_train_matching.py::ParishMatchingTests::test_extension_version_bump_workflow_configuration ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:28:18.4661612Z tests/test_train_matching.py::ParishMatchingTests::test_harvest_workflow_runs_tests_before_harvester ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:28:18.4685554Z tests/test_train_matching.py::ParishMatchingTests::test_main_deletes_single_pdfs_after_diocese_mega ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:28:18.4716578Z tests/test_train_matching.py::ParishMatchingTests::test_match_parish_handles_common_name_variants ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:28:18.4742534Z tests/test_train_matching.py::ParishMatchingTests::test_match_parish_ignores_nested_parenthetical_parts ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:28:18.4768138Z tests/test_train_matching.py::ParishMatchingTests::test_match_parish_mismatch_error_lists_detected_parishes ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-04T14:28:18.4793228Z tests/test_train_matching.py::ParishMatchingTests::test_ocr_bulletin_workflow_configuration ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:28:18.4818339Z tests/test_train_matching.py::ParishMatchingTests::test_ocr_convert_beautifying_markup ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:28:18.4844790Z tests/test_train_matching.py::ParishMatchingTests::test_ocr_convert_provider_fallback_order ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:28:18.5456208Z tests/test_train_matching.py::ParishMatchingTests::test_ocr_staging_rejects_old_index_and_accepts_matching_pair ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:28:18.5484828Z tests/test_train_matching.py::ParishMatchingTests::test_operator_console_hides_wizard_and_uses_directory_details ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:28:18.5536473Z tests/test_train_matching.py::ParishMatchingTests::test_parish_header_has_new_window_link ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:28:18.5563171Z tests/test_train_matching.py::ParishMatchingTests::test_parse_evidence_file_handles_header_and_url_format_variants ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:28:18.5590163Z tests/test_train_matching.py::ParishMatchingTests::test_popup_version_and_diagnostics_controls_exist ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:28:18.6157765Z tests/test_train_matching.py::ParishMatchingTests::test_problematic_real_world_parishes_match_from_repository_file ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:28:18.6210503Z tests/test_train_matching.py::ParishMatchingTests::test_seven_orphan_evidence_keys_and_alias_skips ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:28:18.6991989Z tests/test_train_matching.py::ParishMatchingTests::test_stitch_mega_pdf_includes_long_bulletin_with_fresh_heading ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:28:18.7544104Z tests/test_train_matching.py::ParishMatchingTests::test_stitch_mega_pdf_skips_oversized_bulletins ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:28:18.7570290Z tests/test_train_matching.py::ParishMatchingTests::test_train_auto_shows_toolbar_via_postmessage ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:28:18.7595344Z tests/test_train_matching.py::ParishMatchingTests::test_training_uses_persistent_context_with_extension_args ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-04T14:28:18.7621151Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_candidate_score_current_week_beats_undated ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:28:18.7648448Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_candidate_score_may3_over_apr26_realistic_urls ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:28:18.7677400Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_candidate_score_prefers_target_week_over_older ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:28:18.7702828Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_candidate_score_stale_dates_ranked_below_undated ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:28:18.7728194Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_candidate_date_combines_parsers ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:28:18.7751416Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_ddmmyyyy ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:28:18.7775490Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_iso_format ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:28:18.7798932Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_iso_nodash ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:28:18.7823700Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_month_abbrev_trailing_dot ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:28:18.7846761Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_ordinal ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:28:18.7869993Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_plain_dash ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:28:18.7893044Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_spaces ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:28:18.7915876Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_underscore ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:28:18.7940469Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_weekend_yyyymmdddd ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:28:18.7965242Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_wix_split_year ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-04T14:28:18.7991868Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_year_monthname_day_glued ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:28:18.8015981Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_rewrite_date_url_preserves_ordinal_slug ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:28:18.8040403Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_rewrite_date_url_wix_slug_across_years ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:28:18.8076549Z tests/test_train_matching.py::ToolbarImprovementsTests::test_chrome_interstitial_detection ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:28:18.8110539Z tests/test_train_matching.py::ToolbarImprovementsTests::test_chrome_storage_guarded_in_main_world ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:28:18.8145108Z tests/test_train_matching.py::ToolbarImprovementsTests::test_dock_button ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:28:18.8181220Z tests/test_train_matching.py::ToolbarImprovementsTests::test_drag_clamp ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:28:18.8215172Z tests/test_train_matching.py::ToolbarImprovementsTests::test_interstitial_result_list_scrollable ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:28:18.8249717Z tests/test_train_matching.py::ToolbarImprovementsTests::test_no_bulletin_button ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:28:18.8282371Z tests/test_train_matching.py::ToolbarImprovementsTests::test_no_bulletin_train_handler ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:28:18.8316598Z tests/test_train_matching.py::ToolbarImprovementsTests::test_pick_newest_recommended_label ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:28:18.8351587Z tests/test_train_matching.py::ToolbarImprovementsTests::test_scroll_container_declared_before_use ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:28:18.8386416Z tests/test_train_matching.py::ToolbarImprovementsTests::test_toolbar_max_height_set ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:28:18.8423063Z tests/test_train_matching.py::ToolbarImprovementsTests::test_toolbar_scroll_container ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:28:18.8456432Z tests/test_train_matching.py::PickImageModeTests::test_pick_image_button_in_wizard ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-04T14:28:18.8487299Z tests/test_train_matching.py::PickImageModeTests::test_pick_image_cleans_up_on_close ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:28:18.8521030Z tests/test_train_matching.py::PickImageModeTests::test_pick_image_confirmation ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:28:18.8553031Z tests/test_train_matching.py::PickImageModeTests::test_pick_image_mode_exists ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:28:18.8586720Z tests/test_train_matching.py::DeadUrlTests::test_bare_timeout_not_in_dead_url_errors ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:28:18.8623501Z tests/test_train_matching.py::DeadUrlTests::test_dead_page_overlay_removed ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:28:18.8655535Z tests/test_train_matching.py::DeadUrlTests::test_dead_url_handler_in_mark_download ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:28:18.8689417Z tests/test_train_matching.py::DeadUrlTests::test_train_catches_navigation_errors ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:28:18.8722966Z tests/test_train_matching.py::DeadUrlTests::test_train_writes_dead_recipe ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:28:18.8756744Z tests/test_train_matching.py::WixViewerTests::test_wix_download_instruction_correct ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:28:18.8788223Z tests/test_train_matching.py::WixViewerTests::test_wix_url_extraction ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:28:18.8819032Z tests/test_train_matching.py::WixViewerTests::test_wix_viewer_detected ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:28:18.8851221Z tests/test_train_matching.py::WixViewerTests::test_wix_viewer_type_in_detect ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:28:18.8875866Z tests/test_train_matching.py::BlobUrlTests::test_blob_url_not_saved_to_recipe ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:28:18.8899258Z tests/test_train_matching.py::BlobUrlTests::test_blob_url_rejected ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-04T14:28:18.8923018Z tests/test_train_matching.py::BlobUrlTests::test_blob_url_substitution ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:28:18.8946906Z tests/test_train_matching.py::BlobUrlTests::test_network_request_monitor ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:28:18.8971406Z tests/test_train_matching.py::BlobUrlTests::test_response_monitor_for_pdf_content_type ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:28:18.9004080Z tests/test_train_matching.py::BulletinDateRankingTests::test_bulletin_date_sort_fn_exists ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:28:18.9035926Z tests/test_train_matching.py::BulletinDateRankingTests::test_date_badge_shown_in_picker ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:28:18.9068034Z tests/test_train_matching.py::BulletinDateRankingTests::test_date_first_sort_not_position_sort ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:28:18.9100185Z tests/test_train_matching.py::BulletinDateRankingTests::test_dom_idx_stored_in_scored ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:28:18.9132326Z tests/test_train_matching.py::BulletinDateRankingTests::test_get_display_date_helper_exists ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:28:18.9163735Z tests/test_train_matching.py::BulletinDateRankingTests::test_inverted_position_tiebreaker ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:28:18.9234393Z tests/test_train_matching.py::BulletinDateRankingTests::test_named_bulletins_handled ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:28:18.9266760Z tests/test_train_matching.py::BulletinDateRankingTests::test_reversed_page_warning ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:28:18.9299009Z tests/test_train_matching.py::BulletinDateRankingTests::test_this_week_candidate_highlight ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:28:18.9332848Z tests/test_train_matching.py::BulletinDateRankingTests::test_undated_links_separated ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:28:18.9574602Z tests/test_unskip_missed_week_batch1.py::UnskipMissedWeekBatch1Tests::test_batch_is_active_and_runnable ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:28:18.9609382Z tests/test_viewer_rules.py::ViewerRulesTests::test_diocese_and_parish_shells_write_locked_boxes ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-04T14:28:18.9637934Z tests/test_viewer_rules.py::ViewerRulesTests::test_viewer_js_locks_sizes_and_reports_load ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:28:18.9666821Z tests/test_vision_reader_limits.py::test_pages_read_before_a_reader_runs_out_are_kept ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:28:18.9694458Z tests/test_vision_reader_limits.py::test_a_page_read_before_is_not_sent_again ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:28:18.9724169Z tests/test_vision_reader_limits.py::test_saved_plain_ocr_is_upgraded_by_an_ai_reader_but_reused_when_none_left ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:28:18.9748513Z tests/test_vision_reader_limits.py::test_unread_page_keeps_its_pdf_text ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:28:23.9782071Z tests/test_vision_reader_limits.py::test_gemini_moves_to_the_next_model_when_one_days_allowance_is_gone ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:28:23.9806889Z tests/test_vision_reader_limits.py::test_events_do_not_use_the_ocr_vision_model ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:28:23.9829340Z tests/test_volunteer_bulletin_dates.py::test_previous_sunday_is_stale ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:28:23.9851714Z tests/test_volunteer_bulletin_dates.py::test_saturday_upload_for_sunday_is_fresh ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:28:23.9873803Z tests/test_volunteer_bulletin_dates.py::test_next_sunday_early_upload_is_fresh ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:28:23.9895838Z tests/test_volunteer_bulletin_dates.py::test_old_holiday_bulletin_remains_stale ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:28:24.0087814Z tests/test_volunteer_bulletin_dates.py::test_undated_permanent_link_is_unknown ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:28:24.0108815Z tests/test_webcam_bulletin_dig.py::test_parse_mcn_camera_paths_unique ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:28:24.0131290Z tests/test_webcam_bulletin_dig.py::test_parse_churchservices_skips_wp_noise ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:28:24.0155797Z tests/test_webcam_bulletin_dig.py::test_churchmedia_slugs_from_recipes ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-04T14:28:24.0179203Z tests/test_webcam_bulletin_dig.py::test_dig_churchmedia_bad_slug_no_network ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:28:24.0203554Z tests/test_weekly_diff.py::WeeklyDiffTests::test_diff_detects_added_removed_and_kept_lines ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:28:24.0228351Z tests/test_weekly_diff.py::WeeklyDiffTests::test_diff_preserves_first_30_in_printed_order ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:28:24.0250774Z tests/test_weekly_diff.py::WeeklyDiffTests::test_empty_prior_text_case ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:28:24.0274704Z tests/test_weekly_diff.py::WeeklyDiffTests::test_short_irish_notice_and_case_only_change ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:28:24.0338328Z tests/test_weekly_html_archive.py::test_prints_only_the_requested_sunday ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:28:24.0415090Z tests/test_weekly_html_archive.py::test_weekly_issue_date_survives_an_unreadable_font_map ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:28:24.0437680Z tests/test_weekly_stats.py::test_week_bounds_are_seven_days_ending_sunday ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:28:24.0460711Z tests/test_weekly_stats.py::test_goatcounter_week_counts_and_ranks ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:28:24.0489603Z tests/test_weekly_stats.py::test_report_line_compares_with_last_week ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:28:24.0516493Z tests/test_weekly_stats.py::test_missing_token_is_a_note_not_a_failure ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:28:24.0540040Z tests/test_year_misreads_2026_12_01.py::test_split_year_after_month_is_joined ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:28:24.0733232Z tests/test_year_misreads_2026_12_01.py::test_last_years_typo_accepted_only_with_all_proofs ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:28:24.0806315Z tests/test_year_misreads_2026_12_01.py::test_body_verdict_uses_typo_rule ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-04T14:28:24.1418408Z tests/test_year_misreads_2026_12_01.py::test_clock_time_after_month_is_not_a_year ^[[32mPASSED^[[0m^[[31m [100%]^[[0m
test	Run tests	2026-12-04T14:28:24.1419036Z 
test	Run tests	2026-12-04T14:28:24.1419331Z =================================== FAILURES ===================================
test	Run tests	2026-12-04T14:28:24.1420442Z ^[[31m^[[1m_________________ DatedPinRatchetTests.test_no_new_dated_pins __________________^[[0m
test	Run tests	2026-12-04T14:28:24.1421351Z ^[[1m^[[31mtests/test_recipe_dated_pins.py^[[0m:59: in test_no_new_dated_pins
test	Run tests	2026-12-04T14:28:24.1422138Z     self.assertEqual(sorted(found - frozen), [], "New recipe pins a dated file — use a listing page or pattern.")
test	Run tests	2026-12-04T14:28:24.1423093Z ^[[1m^[[31mE   AssertionError: Lists differ: ['cork_and_ross/thecathedral'] != []^[[0m
test	Run tests	2026-12-04T14:28:24.1423596Z ^[[1m^[[31mE   ^[[0m
test	Run tests	2026-12-04T14:28:24.1423915Z ^[[1m^[[31mE   First list contains 1 additional elements.^[[0m
test	Run tests	2026-12-04T14:28:24.1424274Z ^[[1m^[[31mE   First extra element 0:^[[0m
test	Run tests	2026-12-04T14:28:24.1424584Z ^[[1m^[[31mE   'cork_and_ross/thecathedral'^[[0m
test	Run tests	2026-12-04T14:28:24.1425065Z ^[[1m^[[31mE   ^[[0m
test	Run tests	2026-12-04T14:28:24.1425358Z ^[[1m^[[31mE   - ['cork_and_ross/thecathedral']^[[0m
test	Run tests	2026-12-04T14:28:24.1425806Z ^[[1m^[[31mE   + [] : New recipe pins a dated file — use a listing page or pattern.^[[0m
test	Run tests	2026-12-04T14:28:24.1426473Z ^[[31m^[[1m_ RepoRecipeEvidenceTests.test_every_active_recipe_has_an_evidence_row_or_is_a_shared_alias _^[[0m
test	Run tests	2026-12-04T14:28:24.1427204Z ^[[1m^[[31mtests/test_status_missing_rows.py^[[0m:83: in test_every_active_recipe_has_an_evidence_row_or_is_a_shared_alias
test	Run tests	2026-12-04T14:28:24.1427644Z     self.assertEqual(orphans, [])
test	Run tests	2026-12-04T14:28:24.1428157Z ^[[1m^[[31mE   AssertionError: Lists differ: ['attymassparish', 'corofinbelclare', 'dioceseofkerry'] != []^[[0m
test	Run tests	2026-12-04T14:28:24.1428567Z ^[[1m^[[31mE   ^[[0m
test	Run tests	2026-12-04T14:28:24.1428876Z ^[[1m^[[31mE   First list contains 3 additional elements.^[[0m
test	Run tests	2026-12-04T14:28:24.1429206Z ^[[1m^[[31mE   First extra element 0:^[[0m
test	Run tests	2026-12-04T14:28:24.1429512Z ^[[1m^[[31mE   'attymassparish'^[[0m
test	Run tests	2026-12-04T14:28:24.1429750Z ^[[1m^[[31mE   ^[[0m
test	Run tests	2026-12-04T14:28:24.1430475Z ^[[1m^[[31mE   - ['attymassparish', 'corofinbelclare', 'dioceseofkerry']^[[0m
test	Run tests	2026-12-04T14:28:24.1430978Z ^[[1m^[[31mE   + []^[[0m
test	Run tests	2026-12-04T14:28:24.1431420Z ^[[33m=============================== warnings summary ===============================^[[0m
test	Run tests	2026-12-04T14:28:24.1431943Z ../../../../../opt/hostedtoolcache/Python/3.12.16/x64/lib/python3.12/site-packages/fitz/__init__.py:17
test	Run tests	2026-12-04T14:28:24.1432762Z   /opt/hostedtoolcache/Python/3.12.16/x64/lib/python3.12/site-packages/fitz/__init__.py:17: FutureWarning: The `fitz` API is deprecated and will be removed in future. Use `import pymupdf` instead.
test	Run tests	2026-12-04T14:28:24.1433355Z     warnings.warn(
test	Run tests	2026-12-04T14:28:24.1433474Z 
test	Run tests	2026-12-04T14:28:24.1433707Z -- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
test	Run tests	2026-12-04T14:28:24.1434248Z ^[[36m^[[1m=========================== short test summary info ============================^[[0m
test	Run tests	2026-12-04T14:28:24.1435566Z ^[[31mFAILED^[[0m tests/test_recipe_dated_pins.py::^[[1mDatedPinRatchetTests::test_no_new_dated_pins^[[0m - AssertionError: Lists differ: ['cork_and_ross/thecathedral'] != []
test	Run tests	2026-12-04T14:28:24.1436037Z 
test	Run tests	2026-12-04T14:28:24.1436182Z First list contains 1 additional elements.
test	Run tests	2026-12-04T14:28:24.1436446Z First extra element 0:
test	Run tests	2026-12-04T14:28:24.1436777Z 'cork_and_ross/thecathedral'
test	Run tests	2026-12-04T14:28:24.1436924Z 
test	Run tests	2026-12-04T14:28:24.1437056Z - ['cork_and_ross/thecathedral']
test	Run tests	2026-12-04T14:28:24.1437448Z + [] : New recipe pins a dated file — use a listing page or pattern.
test	Run tests	2026-12-04T14:28:24.1438550Z ^[[31mFAILED^[[0m tests/test_status_missing_rows.py::^[[1mRepoRecipeEvidenceTests::test_every_active_recipe_has_an_evidence_row_or_is_a_shared_alias^[[0m - AssertionError: Lists differ: ['attymassparish', 'corofinbelclare', 'dioceseofkerry'] != []
test	Run tests	2026-12-04T14:28:24.1439182Z 
test	Run tests	2026-12-04T14:28:24.1439327Z First list contains 3 additional elements.
test	Run tests	2026-12-04T14:28:24.1439587Z First extra element 0:
test	Run tests	2026-12-04T14:28:24.1439795Z 'attymassparish'
test	Run tests	2026-12-04T14:28:24.1440084Z 
test	Run tests	2026-12-04T14:28:24.1440327Z - ['attymassparish', 'corofinbelclare', 'dioceseofkerry']
test	Run tests	2026-12-04T14:28:24.1440597Z + []
test	Run tests	2026-12-04T14:28:24.1441181Z ^[[31m======= ^[[31m^[[1m2 failed^[[0m, ^[[32m1459 passed^[[0m, ^[[33m7 skipped^[[0m, ^[[33m1 xfailed^[[0m, ^[[33m1 warning^[[0m^[[31m in 41.91s^[[0m^[[31m =======^[[0m
test	Run tests	2026-12-04T14:28:24.3641658Z ##[error]Process completed with exit code 1.
```
