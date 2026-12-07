# Run tests — run 47879186309

- Title: fetch-check: Keash newsletters
- Event: push · branch main · commit 61448e4d
- Started: 2026-12-07T17:28:29Z · updated: 2026-12-07T17:31:01Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/47879186309

## Jobs

- test: failure
    - step 'Run tests': failure

## Warnings and errors (1)

- **failure**: Process completed with exit code 1.

## Failed step log (last 600 lines)

```
test	Run tests	2026-12-07T17:30:27.5726825Z tests/test_parish_aliases.py::ParishAliasTests::test_only_proved_aliases ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-07T17:30:27.5744886Z tests/test_parish_aliases.py::ParishAliasTests::test_proved_clogher_and_derry_shared_bulletins ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-07T17:30:27.5762330Z tests/test_parish_aliases.py::ParishAliasTests::test_recipes_keep_drumholm_pdf_and_mark_ballintra_alias ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-07T17:30:27.5781525Z tests/test_parish_aliases.py::ParishAliasTests::test_shared_url_doubles_collapse ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-07T17:30:27.5799810Z tests/test_parish_aliases.py::ParishAliasTests::test_st_carlo_twins_alias_ardfinnan_same_html_pin ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-07T17:30:27.6088397Z tests/test_parish_aliases.py::SharedNotesAreLinked::test_every_harvest_once_under_note_is_an_alias ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-07T17:30:27.6107687Z tests/test_parish_pages.py::LoadOkParishesTests::test_filters_by_diocese_and_outcome ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-07T17:30:27.6122536Z tests/test_parish_pages.py::LoadOkParishesTests::test_missing_file_returns_empty ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-07T17:30:27.6158201Z tests/test_parish_pages.py::SlicePdfPagesTests::test_clamps_out_of_range_pages ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-07T17:30:27.6174700Z tests/test_parish_pages.py::SlicePdfPagesTests::test_missing_pdf_returns_none ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-07T17:30:27.6215550Z tests/test_parish_pages.py::SlicePdfPagesTests::test_slices_expected_page_range ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-07T17:30:27.6244106Z tests/test_parish_pages.py::LoadMegaPageIndexTests::test_falls_back_to_docs_copy_of_the_same_pdf ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-07T17:30:27.6282605Z tests/test_parish_pages.py::LoadMegaPageIndexTests::test_ignores_docs_index_for_a_different_pdf ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-07T17:30:27.6360192Z tests/test_parish_pages.py::WriteParishPagesForDioceseTests::test_falls_back_gracefully_when_parish_not_found_in_ocr ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-07T17:30:27.6378573Z tests/test_parish_pages.py::WriteParishPagesForDioceseTests::test_no_ok_parishes_writes_nothing ^[[32mPASSED^[[0m^[[33m [ 65%]^[[0m
test	Run tests	2026-12-07T17:30:27.6495243Z tests/test_parish_pages.py::WriteParishPagesForDioceseTests::test_page_index_writes_non_empty_parish_pdf ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-07T17:30:27.6513467Z tests/test_parish_pages.py::WriteParishPagesForDioceseTests::test_skips_holy_cross_even_when_marked_ok ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-07T17:30:27.6618331Z tests/test_parish_pages.py::WriteParishPagesForDioceseTests::test_writes_pages_with_sliced_pdf_and_ocr_html ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-07T17:30:27.6731414Z tests/test_parish_pages.py::PreferEmbeddedParishPagesTests::test_filename_sunday_does_not_caption_a_november_body ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-07T17:30:27.6911697Z tests/test_parish_pages.py::PreferEmbeddedParishPagesTests::test_prefers_embedded_slice_text_over_incomplete_vision ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-07T17:30:27.6929733Z tests/test_parish_pages.py::PreferEmbeddedParishPagesTests::test_write_text_strips_nuls_and_leaves_no_tmp ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-07T17:30:27.6945614Z tests/test_parish_pages.py::StaleParishCaptionTests::test_blank_date_does_not_invent_harvest_sunday ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-07T17:30:27.6962322Z tests/test_parish_pages.py::StaleParishCaptionTests::test_caption_uses_real_date_not_harvest_sunday ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-07T17:30:27.6977989Z tests/test_parish_pages.py::StaleParishCaptionTests::test_caption_without_date_does_not_invent_one ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-07T17:30:27.7005935Z tests/test_parish_pages.py::StaleParishCaptionTests::test_leftover_page_loses_this_week_caption ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-07T17:30:27.7033308Z tests/test_parish_pages.py::StaleParishCaptionTests::test_november_body_is_not_rendered_as_this_weeks_bulletin_text ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-07T17:30:27.7050037Z tests/test_parish_pages.py::StaleParishCaptionTests::test_ok_page_does_not_call_last_sunday_this_week ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-07T17:30:27.7066440Z tests/test_parish_pages.py::StaleParishCaptionTests::test_ok_page_keeps_this_sunday_caption ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-07T17:30:27.7109919Z tests/test_parish_pages.py::SliceMissingTests::test_apply_preserves_ok_and_homepage_ready_excludes_flag ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-07T17:30:27.7128121Z tests/test_parish_pickers.py::ParishPickerInferenceTests::test_junk_pdf_slug_keys_rejected ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-07T17:30:27.7144839Z tests/test_parish_pickers.py::ParishPickerInferenceTests::test_mcn_holy_cross ^[[32mPASSED^[[0m^[[33m [ 66%]^[[0m
test	Run tests	2026-12-07T17:30:27.7161587Z tests/test_parish_pickers.py::ParishPickerInferenceTests::test_mcn_killybegs ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-07T17:30:27.7178599Z tests/test_parish_pickers.py::ParishPickerInferenceTests::test_normal_parish_site ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-07T17:30:27.7194556Z tests/test_parish_press_uploader_plugin.py::TestParishPressUploaderPlugin::test_main_plugin_file_exists ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-07T17:30:27.7218264Z tests/test_parish_press_uploader_plugin.py::TestParishPressUploaderPlugin::test_plugin_header_and_version ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-07T17:30:27.7236331Z tests/test_parish_press_uploader_plugin.py::TestParishPressUploaderPlugin::test_public_and_upload_routes_are_wired ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-07T17:30:27.7252129Z tests/test_parish_press_uploader_plugin.py::TestParishPressUploaderPlugin::test_service_worker_does_not_own_wp_admin ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-07T17:30:27.7269825Z tests/test_parish_press_uploader_plugin.py::TestParishPressUploaderPlugin::test_settings_link_and_side_menu_are_registered ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-07T17:30:27.7288479Z tests/test_parish_press_uploader_plugin.py::TestParishPressUploaderPlugin::test_upload_does_not_wipe_options_on_activate ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-07T17:30:27.7304063Z tests/test_parish_scan.py::test_facebook_and_no_website_are_left_out ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-07T17:30:27.7327859Z tests/test_parish_scan.py::test_fast_tries_the_page_that_worked_before ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-07T17:30:27.7354608Z tests/test_parish_scan.py::test_fast_scan_teaches_a_missed_week ^[[32mPASSED^[[0m^[[33m   [ 67%]^[[0m
test	Run tests	2026-12-07T17:30:27.7383260Z tests/test_parish_scan.py::test_deep_pass_finds_what_the_fast_pass_missed ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-07T17:30:27.7408285Z tests/test_parish_scan.py::test_active_recipe_is_not_rewritten ^[[32mPASSED^[[0m^[[33m    [ 67%]^[[0m
test	Run tests	2026-12-07T17:30:27.7425982Z tests/test_parish_splitter.py::SplitOcrByParishTests::test_split_ocr_by_parish_basic ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-07T17:30:27.7444608Z tests/test_parish_splitter.py::SplitOcrByParishTests::test_split_ocr_by_parish_no_markers_returns_empty ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-07T17:30:27.7471208Z tests/test_parish_splitter.py::SplitOcrHtmlByParishTests::test_chunk_html_does_not_leak_into_neighbour ^[[32mPASSED^[[0m^[[33m [ 67%]^[[0m
test	Run tests	2026-12-07T17:30:27.7488335Z tests/test_parish_splitter.py::SplitOcrHtmlByParishTests::test_empty_fragment_returns_empty_chunks ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-07T17:30:27.7507682Z tests/test_parish_splitter.py::SplitOcrHtmlByParishTests::test_finds_page_aligned_ranges ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-07T17:30:27.7536921Z tests/test_parish_splitter.py::SplitOcrHtmlByParishTests::test_live_shaped_banner_same_paragraph_newline_no_br ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-07T17:30:27.7554621Z tests/test_parish_splitter.py::SplitOcrHtmlByParishTests::test_no_markers_returns_empty_with_none_pages ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-07T17:30:27.7588018Z tests/test_parish_splitter.py::SplitOcrHtmlByPageRangesTests::test_irish_alias_matches_gort_a_choirce_banner ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-07T17:30:27.7615386Z tests/test_parish_splitter.py::SplitOcrHtmlByPageRangesTests::test_page_ranges_match_plain_page_markers ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-07T17:30:27.7634547Z tests/test_parish_splitter.py::SplitOcrHtmlByPageRangesTests::test_slices_by_authoritative_page_index ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-07T17:30:27.8305983Z tests/test_parish_status.py::ParishStatusTests::test_builds_actionable_from_failed_and_stale ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-07T17:30:27.9708920Z tests/test_parish_status.py::ParishStatusTests::test_drive_folder_listing_is_failed_not_ok ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-07T17:30:27.9888048Z tests/test_parish_status.py::ParishStatusTests::test_harvest_note_copies_into_diagnosis_and_error ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-07T17:30:28.0542437Z tests/test_parish_status.py::ParishStatusTests::test_last_tested_at_keeps_previous_row_when_item_has_no_stamp ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-07T17:30:28.0575684Z tests/test_parish_status.py::ParishStatusTests::test_live_recipe_without_evidence_row_is_no_evidence ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-07T17:30:28.1109964Z tests/test_parish_status.py::ParishStatusTests::test_ok_and_stale_rows_record_bulletin_date ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-07T17:30:28.1147737Z tests/test_parish_status.py::ParishStatusTests::test_write_after_patch ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-07T17:30:28.1166220Z tests/test_parish_uploader_pdf.py::TestIsParishUploaderBulletinUrl::test_case_insensitive_extension ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-07T17:30:28.1183832Z tests/test_parish_uploader_pdf.py::TestIsParishUploaderBulletinUrl::test_recognises_every_supported_extension ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-07T17:30:28.1201251Z tests/test_parish_uploader_pdf.py::TestIsParishUploaderBulletinUrl::test_recognises_url_with_cache_bust_query ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-07T17:30:28.1219795Z tests/test_parish_uploader_pdf.py::TestIsParishUploaderBulletinUrl::test_rejects_non_uploader_urls ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-07T17:30:28.1236013Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_docx_url_still_tries_pdf_first ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-07T17:30:28.1255280Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_empty_url_returns_empty ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-07T17:30:28.1272201Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_every_candidate_starts_with_same_base_and_has_cache_bust ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-07T17:30:28.1287868Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_non_uploader_url_returns_empty ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-07T17:30:28.1305040Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_pdf_url_tries_pdf_first_then_all_other_extensions ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-07T17:30:28.1325065Z tests/test_parish_uploader_pdf.py::TestResolveDownloadCandidatesForUploaderUrls::test_non_uploader_url_still_gets_date_rewritten ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-07T17:30:28.1342242Z tests/test_parish_uploader_pdf.py::TestResolveDownloadCandidatesForUploaderUrls::test_non_uploader_url_unaffected_by_use_captured_url ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-07T17:30:28.1360680Z tests/test_parish_uploader_pdf.py::TestResolveDownloadCandidatesForUploaderUrls::test_uploader_url_expands_to_all_extensions_even_with_use_captured_url ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-07T17:30:28.1378219Z tests/test_parish_uploads.py::test_parse_upload_name ^[[32mPASSED^[[0m^[[33m              [ 69%]^[[0m
test	Run tests	2026-12-07T17:30:28.1411125Z tests/test_parish_uploads.py::test_newest_upload_inside_the_week_wins ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-07T17:30:28.1451734Z tests/test_parish_uploads.py::test_uploads_replace_the_recipe_and_bad_files_fall_back ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-07T17:30:28.1468958Z tests/test_parish_uploads.py::test_no_upload_folder_means_nothing_changes ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-07T17:30:28.1486531Z tests/test_parish_uploads.py::test_pickup_finds_new_uploads_once ^[[32mPASSED^[[0m^[[33m  [ 69%]^[[0m
test	Run tests	2026-12-07T17:30:28.1504700Z tests/test_parish_uploads.py::test_pickup_state_drops_old_names ^[[32mPASSED^[[0m^[[33m   [ 70%]^[[0m
test	Run tests	2026-12-07T17:30:28.1566691Z tests/test_parish_uploads.py::test_pickup_maps_every_harvest_diocese ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-07T17:30:28.1619276Z tests/test_parish_uploads.py::test_upload_parish_list_leaves_out_aliases ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-07T17:30:28.1642584Z tests/test_parish_uploads.py::test_upload_page_is_private_and_not_in_search ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-07T17:30:28.1712103Z tests/test_parish_uploads.py::test_upload_printed_last_sunday_falls_back_to_recipe ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-07T17:30:28.1732120Z tests/test_parishofardstraweast_recipe.py::ArdstrawEastRecipeTests::test_recipe_prints_latest_on_parishnews_page ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-07T17:30:28.1750110Z tests/test_parishofardstraweast_recipe.py::ArdstrawEastSkipNameTests::test_form_gdpr_privacy_and_parishioner_are_non_bulletin ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-07T17:30:28.1768420Z tests/test_parishofardstraweast_recipe.py::ArdstrawEastSkipNameTests::test_href_skip_list_blocks_form_and_keeps_july_article ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-07T17:30:28.2081220Z tests/test_parishofardstraweast_recipe.py::ArdstrawEastFreshnessTests::test_form_url_has_no_date_and_july_heading_is_stale ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-07T17:30:28.2102394Z tests/test_parishofmaghera_recipe.py::ParishOfMagheraRecipeTests::test_recipe_stacks_two_images_on_permanent_bulletin_page ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-07T17:30:28.2131416Z tests/test_patch_report.py::PatchReportTests::test_creates_report_when_missing ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-07T17:30:28.2168164Z tests/test_patch_report.py::PatchReportTests::test_patches_existing_failed_parish_to_downloaded ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-07T17:30:28.2190761Z tests/test_patch_report.py::PatchReportTests::test_reconcile_moves_inactive_failed_parishes_to_skipped ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-07T17:30:28.2217080Z tests/test_patch_report.py::PatchReportTests::test_stale_result_goes_to_stale_rejected_with_timestamp ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-07T17:30:28.2234857Z tests/test_pdf_compress.py::PdfCompressTests::test_ghostscript_cmd_downsamples_and_linearizes ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-07T17:30:28.2252444Z tests/test_pdf_compress.py::PdfCompressTests::test_missing_file_returns_false ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-07T17:30:28.2668489Z tests/test_pdf_compress.py::PdfCompressTests::test_two_page_reportlab_stays_valid ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-07T17:30:28.2688828Z tests/test_permanent_bulletin_fingerprints.py::test_same_url_same_size_changed_pdf_bytes_are_detectable ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-07T17:30:28.2707877Z tests/test_permanent_bulletin_fingerprints.py::test_identical_downloaded_pdf_has_same_fingerprint ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-07T17:30:28.2726177Z tests/test_permanent_bulletin_fingerprints.py::test_missing_file_does_not_produce_fingerprint ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-07T17:30:28.2776147Z tests/test_permanent_weekly_url_freshness.py::PermanentWeeklyUrlTests::test_current_masthead_overrides_old_wp_upload_directory ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-07T17:30:28.2828456Z tests/test_permanent_weekly_url_freshness.py::PermanentWeeklyUrlTests::test_outdated_masthead_does_not_override_old_wp_directory ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-07T17:30:28.2874860Z tests/test_permanent_weekly_url_freshness.py::PermanentWeeklyUrlTests::test_report_uses_proved_week_not_original_folder_year ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-07T17:30:28.2893781Z tests/test_pick_strategy.py::test_best_newsletter_link_index_picks_highest_number ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-07T17:30:28.2911871Z tests/test_pick_strategy.py::test_best_newsletter_link_index_bottom_tiebreak ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-07T17:30:28.2930735Z tests/test_pick_strategy.py::test_best_newsletter_link_index_portglenone_bulletins_folder ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-07T17:30:28.3246668Z tests/test_pick_strategy.py::test_best_scored_link_index_prefers_newer_slug_date ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-07T17:30:28.3565905Z tests/test_pick_strategy.py::test_best_scored_link_index_ignores_garbled_future_year_filename ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-07T17:30:28.3892131Z tests/test_pick_strategy.py::test_best_scored_link_index_ignores_two_digit_year_archive_slug ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-07T17:30:28.4212784Z tests/test_pick_strategy.py::test_best_scored_link_index_ignores_garbled_future_year_in_label_text ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-07T17:30:28.4233246Z tests/test_picker_challenge.py::PickerChallengeTests::test_empty_listing_keeps_pin ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-07T17:30:28.4256908Z tests/test_picker_challenge.py::PickerChallengeTests::test_equal_or_older_listing_keeps_pin ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-07T17:30:28.4275466Z tests/test_picker_challenge.py::PickerChallengeTests::test_far_ahead_listing_does_not_beat_pin ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-07T17:30:28.4295667Z tests/test_picker_challenge.py::PickerChallengeTests::test_newer_listing_beats_stale_pin ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-07T17:30:28.4315005Z tests/test_picker_challenge.py::PickerChallengeTests::test_next_sunday_on_the_list_does_not_replace_this_sunday ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-07T17:30:28.4631146Z tests/test_picker_challenge.py::PickerChallengeTests::test_undated_pin_beaten_by_this_week_listing ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-07T17:30:28.4648781Z tests/test_pipeline_modules.py::TextExtractTests::test_banner_only_page_is_sparse ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-07T17:30:28.4680722Z tests/test_pipeline_modules.py::TextExtractTests::test_extract_returns_none_for_empty_pdf ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-07T17:30:28.4698726Z tests/test_pipeline_modules.py::TextExtractTests::test_extract_returns_none_for_missing_file ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-07T17:30:28.4717799Z tests/test_pipeline_modules.py::ParishSplitterTests::test_split_finds_parish_sections ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-07T17:30:28.4735221Z tests/test_pipeline_modules.py::SiteHealthTests::test_hostname_from_url ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-07T17:30:28.4758407Z tests/test_pipeline_modules.py::SiteHealthTests::test_ok_resets_strikes ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-07T17:30:28.4779274Z tests/test_pipeline_modules.py::SiteHealthTests::test_probe_dns_localhost_ok ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-07T17:30:28.4806083Z tests/test_pipeline_modules.py::SiteHealthTests::test_record_probe_nxdomain_strikes ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-07T17:30:28.4831882Z tests/test_previous_sunday_schedule_ocr.py::test_previous_sunday_scanned_bulletin_can_prove_current_sunday_schedule ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-07T17:30:28.4861954Z tests/test_previous_sunday_schedule_ocr.py::test_previous_sunday_scan_without_target_schedule_stays_stale ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-07T17:30:28.4881854Z tests/test_previous_sunday_schedule_ocr.py::test_two_week_old_issue_is_not_accepted_by_schedule_ocr ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-07T17:30:28.4902675Z tests/test_previous_sunday_schedule_ocr.py::test_bulletin_dated_at_week_end_can_prove_target_sunday_schedule ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-07T17:30:28.4923220Z tests/test_previous_sunday_schedule_ocr.py::test_week_end_date_without_target_schedule_stays_rejected ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-07T17:30:28.4951443Z tests/test_previous_sunday_schedule_ocr.py::test_future_dated_weekly_issue_is_accepted_only_when_schedule_covers_target ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-07T17:30:28.5095647Z tests/test_previous_sunday_schedule_ocr.py::test_masthead_website_and_previous_issue_do_not_hide_current_schedule ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-07T17:30:28.5114953Z tests/test_print_http_fallback_2026_12_04.py::WithBaseHref::test_inserts_base_after_head ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-07T17:30:28.5134136Z tests/test_print_http_fallback_2026_12_04.py::WithBaseHref::test_keeps_existing_base ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-07T17:30:28.5155306Z tests/test_print_http_fallback_2026_12_04.py::HttpHtmlForPrint::test_html_only ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-07T17:30:28.5178575Z tests/test_priority_queue.py::OneParishDioceseTests::test_cloyne_is_not_fetched_in_every_diocese ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-07T17:30:28.5198645Z tests/test_priority_queue.py::PriorityQueueTests::test_escape_hatch_env_var_disables_priority_reordering ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-07T17:30:28.5218259Z tests/test_priority_queue.py::PriorityQueueTests::test_prioritise_keeps_unseen_parishes_in_original_order ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-07T17:30:28.5238840Z tests/test_priority_queue.py::PriorityQueueTests::test_prioritise_orders_highest_failures_then_alphabetical ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-07T17:30:28.5257650Z tests/test_raphoe_assets.py::RaphoeAssetsTests::test_drumholm_recipe_is_static_pdf ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-07T17:30:28.5276302Z tests/test_raphoe_assets.py::RaphoeAssetsTests::test_raphoe_bruckless_recipe_uses_cloud_folder ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-07T17:30:28.5296027Z tests/test_raphoe_assets.py::RaphoeAssetsTests::test_raphoe_contacts_file_contains_placeholder_entries ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-07T17:30:28.5314344Z tests/test_raphoe_assets.py::RaphoeAssetsTests::test_renamed_raphoe_evidence_file_is_structured ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-07T17:30:28.5332368Z tests/test_reader_count.py::test_page_counts_split_pdf_text_and_sparse_reader ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-07T17:30:28.5356376Z tests/test_reader_count.py::test_record_replaces_a_reread_and_summarises_the_week ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-07T17:30:28.5388454Z tests/test_reader_count.py::test_only_eight_weeks_are_kept ^[[32mPASSED^[[0m^[[33m        [ 74%]^[[0m
test	Run tests	2026-12-07T17:30:28.5407288Z tests/test_reader_count.py::test_diocese_from_mega_pdf_name ^[[32mPASSED^[[0m^[[33m       [ 74%]^[[0m
test	Run tests	2026-12-07T17:30:28.5705391Z tests/test_reader_email_2026_12_07.py::test_readers_selftest_passes ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-07T17:30:28.5723555Z tests/test_reader_email_2026_12_07.py::test_nothing_reaches_readers_unless_frank_switches_it_on ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-07T17:30:28.5740127Z tests/test_reader_email_2026_12_07.py::test_every_reader_email_has_one_tap_unsubscribe ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-07T17:30:28.5877961Z tests/test_reader_email_2026_12_07.py::test_no_reader_addresses_in_the_repo ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-07T17:30:28.5907315Z tests/test_reader_email_2026_12_07.py::test_signup_box_matches_the_sending_list ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-07T17:30:28.5966241Z tests/test_reader_email_2026_12_07.py::test_christmas_line_on_diocese_pages_links_to_its_own_page ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-07T17:30:28.6000693Z tests/test_reader_email_2026_12_07.py::test_christmas_times_join_spaced_ocr_digits_and_drop_repeats ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-07T17:30:28.6020474Z tests/test_recipe_bom.py::test_kiltubrid_html_capture_is_visible_to_replay_and_fetcher ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-07T17:30:28.6039901Z tests/test_recipe_brain.py::test_mcn_camera_url_is_mcn_live ^[[32mPASSED^[[0m^[[33m       [ 74%]^[[0m
test	Run tests	2026-12-07T17:30:28.6056903Z tests/test_recipe_brain.py::test_mayo_listing_is_scrape_not_guid_pin ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-07T17:30:28.6072771Z tests/test_recipe_brain.py::test_theparishioner_listing_is_joomla_pdf ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-07T17:30:28.6089836Z tests/test_recipe_brain.py::test_arklow_homepage_date_is_in_brackets ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-07T17:30:28.6106650Z tests/test_recipe_brain.py::test_armagh_predicted_pdf_skips_listing_challenge ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-07T17:30:28.6123964Z tests/test_recipe_brain.py::test_adamstown_listing_stays_stale ^[[32mPASSED^[[0m^[[33m    [ 75%]^[[0m
test	Run tests	2026-12-07T17:30:28.6141102Z tests/test_recipe_brain.py::test_ashbourne_403_is_not_a_missing_file ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-07T17:30:28.6158262Z tests/test_recipe_brain.py::test_birr_bodyke_and_kerry_listings ^[[32mPASSED^[[0m^[[33m   [ 75%]^[[0m
test	Run tests	2026-12-07T17:30:28.6175351Z tests/test_recipe_brain.py::test_bree_and_booterstown_use_the_media_library ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-07T17:30:28.6193784Z tests/test_recipe_brain.py::test_listing_pdfs_proved_31_october ^[[32mPASSED^[[0m^[[33m   [ 75%]^[[0m
test	Run tests	2026-12-07T17:30:28.6211230Z tests/test_recipe_brain.py::test_churchmedia_is_api_newsletter ^[[32mPASSED^[[0m^[[33m    [ 75%]^[[0m
test	Run tests	2026-12-07T17:30:28.6229664Z tests/test_recipe_brain.py::test_churchservices_is_pointer_only ^[[32mPASSED^[[0m^[[33m   [ 75%]^[[0m
test	Run tests	2026-12-07T17:30:28.6246016Z tests/test_recipe_brain.py::test_current_newsletter_is_permanent_redirect ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-07T17:30:28.6267067Z tests/test_recipe_brain.py::test_unskip_permanent_redirect_disables_homepage_rescrape ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-07T17:30:28.6284439Z tests/test_recipe_brain.py::test_unknown_host_has_no_invented_hint ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-07T17:30:28.6301464Z tests/test_recipe_brain.py::test_cloyne_upload_is_the_forbidden_page_trick ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-07T17:30:28.6316268Z tests/test_recipe_brain.py::test_longford_pdf_folder_is_a_stored_step ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-07T17:30:28.6333617Z tests/test_recipe_brain.py::test_brain_steps_hold_the_hunt_lessons ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-07T17:30:28.6350070Z tests/test_recipe_brain.py::test_facebook_is_not_probed ^[[32mPASSED^[[0m^[[33m           [ 75%]^[[0m
test	Run tests	2026-12-07T17:30:28.6369147Z tests/test_recipe_brain.py::test_parish_site_gets_current_newsletter_and_wp_json_probes ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-07T17:30:28.6387315Z tests/test_recipe_brain.py::test_sunday_guess_includes_cloyne_and_longford_names ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-07T17:30:28.6407839Z tests/test_recipe_brain.py::test_bree_weekend_name_is_18_october_not_2018 ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-07T17:30:28.6426771Z tests/test_recipe_brain.py::test_bree_page_photo_is_this_sunday_once_the_week_rolls ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-07T17:30:28.6488843Z tests/test_recipe_brain.py::test_horeswood_thirtieth_sunday_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-07T17:30:28.6507787Z tests/test_recipe_brain.py::test_ferns_parish_weekend_file_is_this_sunday_not_2018 ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-07T17:30:28.6526644Z tests/test_recipe_brain.py::test_blanchardstown_iso_and_day_span_takes_sunday ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-07T17:30:28.6544816Z tests/test_recipe_brain.py::test_anspideal_irish_october_name_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-07T17:30:28.6562798Z tests/test_recipe_brain.py::test_anspideal_samhain_name_is_1_november ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-07T17:30:28.6877916Z tests/test_recipe_brain.py::test_salthill_october_page_name_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-07T17:30:28.6899341Z tests/test_recipe_brain.py::test_annagry_251025_in_the_2026_folder_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-07T17:30:28.6919322Z tests/test_recipe_brain.py::test_tawnawilly_dot_after_oct_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-07T17:30:28.6943927Z tests/test_recipe_brain.py::test_week_audit_stops_the_book_when_last_week_was_kept ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-07T17:30:28.6965026Z tests/test_recipe_brain.py::test_kilmyshall_october_name_keeps_the_th ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-07T17:30:28.6986515Z tests/test_recipe_brain.py::test_clonard_keeps_the_scan_on_or_before_this_sunday ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-07T17:30:28.7003579Z tests/test_recipe_brain.py::test_st_senan_glued_name_is_18_october_and_rolls ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-07T17:30:28.7022154Z tests/test_recipe_brain.py::test_remember_win_writes_parish_into_site_patterns ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-07T17:30:28.7043383Z tests/test_recipe_brain.py::test_scan_skips_aliases_and_does_not_unskip_without_proof ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-07T17:30:28.7060587Z tests/test_recipe_brain.py::test_missed_week_is_tried_again_and_facebook_stays_skipped ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-07T17:30:28.7077086Z tests/test_recipe_brain.py::test_recipe_is_inactive_missed_week_stays_runnable ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-07T17:30:28.7094639Z tests/test_recipe_brain.py::test_cookstown_html_bulletin_recipe_is_active ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-07T17:30:28.7114712Z tests/test_recipe_brain.py::test_undated_pdf_name_uses_the_date_inside_the_file ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-07T17:30:28.7132581Z tests/test_recipe_brain.py::test_saved_pdf_with_no_date_in_the_name_gets_the_heading_date ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-07T17:30:28.7151389Z tests/test_recipe_brain.py::test_front_page_date_does_not_need_the_word_newsletter ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-07T17:30:28.7169054Z tests/test_recipe_brain.py::test_do_not_reenable_keeps_the_recipe_skipped ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-07T17:30:28.7188003Z tests/test_recipe_brain_skip_duplicates.py::SkipDuplicatesTests::test_achonry_cloghan_copy_stays_skipped ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-07T17:30:28.7211394Z tests/test_recipe_brain_skip_duplicates.py::SkipDuplicatesTests::test_duplicate_of_recipes_are_not_rescanned ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-07T17:30:28.7542420Z tests/test_recipe_dated_pins.py::DatedPinRatchetTests::test_no_new_dated_pins ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-07T17:30:28.7561678Z tests/test_recipe_health.py::test_recipe_paths_finds_recipes_in_diocese_subfolders ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-07T17:30:28.7584854Z tests/test_recipe_health.py::test_apply_dns_inactive_flags_checks_nested_recipes ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-07T17:30:28.7605082Z tests/test_recipe_timeouts.py::RecipeTimeoutTests::test_diagnosis_includes_budget_fields ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-07T17:30:28.7623427Z tests/test_recipe_timeouts.py::RecipeTimeoutTests::test_low_saved_total_timeout_is_not_used_alone ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-07T17:30:28.7639604Z tests/test_recipe_timeouts.py::RecipeTimeoutTests::test_observed_load_ms_still_wins_when_present ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-07T17:30:28.7657883Z tests/test_recipe_timeouts.py::RecipeTimeoutTests::test_timeout_field_derives_total_budget_not_60s_default ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-07T17:30:28.7973138Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_ballymoney_yy_mm_dd_filename_this_week_beats_last_week ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-07T17:30:28.7991389Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_bishops_pastoral_letter_is_non_bulletin ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-07T17:30:28.8307917Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_dd_mm_yy_dot_filename_outscores_yy_mm_dd_misreading ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-07T17:30:28.8477738Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_pdfemb_url_prefers_pdf_embedder_links ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-07T17:30:28.8497975Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_stacked_bulletin_image_urls_falls_back_for_lazy_loaded_images ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-07T17:30:28.8519115Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_stacked_bulletin_image_urls_keeps_dom_order ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-07T17:30:28.8540858Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_stacked_bulletin_image_urls_keeps_wix_1x_page_scans ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-07T17:30:28.8562432Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_stacked_bulletin_image_urls_supports_last_position ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-07T17:30:28.8580946Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_gdpr_pdf_is_non_bulletin ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-07T17:30:28.8662912Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_glenariffe_august_feast_outscores_july ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-07T17:30:28.8989563Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_godaddy_uuid_path_does_not_fake_a_date ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-07T17:30:28.9305939Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_kincasslagh_app_uploads_august_beats_july_yyyymmdd ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-07T17:30:28.9617984Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_newer_newsletter_scores_higher ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-07T17:30:28.9636294Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_newsletter_docx_is_bulletin ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-07T17:30:28.9803748Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_opaque_hash_does_not_inflate_bulletin_score ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-07T17:30:31.4864911Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_print_to_pdf_honours_skip_listing_nav ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-07T17:30:31.5067822Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_recent_undated_slug_outscores_old_dated_slug ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-07T17:30:31.5097302Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_auto_goto_start_url_before_click ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-07T17:30:31.5132787Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_crop_screenshot_step ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-07T17:30:36.5221425Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_html_step ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-07T17:30:38.5280931Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_image_stack_step ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-07T17:30:38.5705474Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_image_step ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-07T17:30:43.5796277Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_print_to_pdf_step ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-07T17:30:48.5888252Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_uses_recipe_timeout_field ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-07T17:30:48.6503276Z tests/test_replay_recipe_steps.py::TestNavigationWaitUntil::test_find_mdocs_pdf_urls_includes_mdocs_file_query ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-07T17:30:48.7129174Z tests/test_replay_recipe_steps.py::TestNavigationWaitUntil::test_find_mdocs_pdf_urls_prefers_newest_dated_pdf ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-07T17:30:48.7148118Z tests/test_replay_recipe_steps.py::TestNavigationWaitUntil::test_recipe_navigation_wait_until_reads_recipe_field ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-07T17:30:50.7209385Z tests/test_replay_recipe_steps.py::TestNavigationWaitUntil::test_replay_goto_uses_commit_when_recipe_requests_it ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-07T17:30:50.7228689Z tests/test_replay_timeouts.py::ReplayTimeoutTests::test_antrim_recipe_uses_host_profile_timeout_and_commit ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-07T17:30:50.7246505Z tests/test_replay_timeouts.py::ReplayTimeoutTests::test_recipe_explicit_navigation_overrides_host ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-07T17:30:50.7264464Z tests/test_replay_timeouts.py::ReplayTimeoutTests::test_recipe_timeout_ms_respected ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-07T17:30:50.7283756Z tests/test_replay_timeouts.py::ReplayTimeoutTests::test_start_url_from_goto_step ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-07T17:30:50.7479975Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_accepts_genuinely_current_long_html_bulletin ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-07T17:30:50.7510144Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_accepts_pdf_within_page_limit ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-07T17:30:50.7546612Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_rejects_and_deletes_pdf_over_page_limit ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-07T17:30:50.7900919Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_rejects_long_html_bulletin_with_previous_week_heading ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-07T17:30:50.7926596Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_unreadable_file_does_not_raise ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-07T17:30:50.8100303Z tests/test_report_alias_stale_conflict.py::test_canonical_stale_file_not_counted_again_as_undated_alias_success ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-07T17:30:50.8118200Z tests/test_report_alias_stale_conflict.py::test_current_dated_alias_not_erased_even_if_canonical_was_stale ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-07T17:30:50.8137675Z tests/test_report_alias_stale_conflict.py::test_unrelated_source_maintained_even_if_parish_alias ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-07T17:30:50.8160336Z tests/test_report_alias_stale_conflict.py::test_same_document_detected_across_google_drive_url_formats ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-07T17:30:50.8179325Z tests/test_report_alias_stale_conflict.py::test_unrelated_failed_canonical_does_not_suppress_alias_download ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-07T17:30:50.8500126Z tests/test_report_alias_stale_conflict.py::test_merged_reports_do_not_restore_undated_false_success ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-07T17:30:50.8671589Z tests/test_report_alias_stale_conflict.py::test_other_parish_untouched ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-07T17:30:50.8713304Z tests/test_report_error_pages.py::PdfErrorPageTests::test_502_and_500_internal_server_error_are_flagged ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-07T17:30:50.8744977Z tests/test_report_error_pages.py::PdfErrorPageTests::test_apache_503_service_unavailable_is_flagged ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-07T17:30:50.8775859Z tests/test_report_error_pages.py::PdfErrorPageTests::test_blank_no_text_pdf_is_not_flagged ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-07T17:30:50.8806307Z tests/test_report_error_pages.py::PdfErrorPageTests::test_collection_500_number_is_not_flagged ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-07T17:30:50.8836431Z tests/test_report_error_pages.py::PdfErrorPageTests::test_error_page_text_is_flagged ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-07T17:30:50.8876359Z tests/test_report_error_pages.py::PdfErrorPageTests::test_generate_report_routes_error_page_to_failed ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-07T17:30:50.9361952Z tests/test_report_error_pages.py::PdfErrorPageTests::test_ok_download_writes_proof_pdf_not_zip ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-07T17:30:50.9394883Z tests/test_report_error_pages.py::PdfErrorPageTests::test_real_short_bulletin_text_is_not_flagged ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-07T17:30:50.9425981Z tests/test_report_error_pages.py::PdfErrorPageTests::test_result_to_report_entry_routes_error_page_to_failed ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-07T17:30:50.9448289Z tests/test_report_error_pages.py::PdfErrorPageTests::test_unreadable_file_is_not_flagged ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-07T17:30:50.9468337Z tests/test_report_quality_directory.py::ReportQualityTests::test_directory_html_capture_rejected_for_major_dioceses ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-07T17:30:50.9488803Z tests/test_report_quality_directory.py::ReportQualityTests::test_future_edition_rejected_from_prior_sunday ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-07T17:30:50.9512376Z tests/test_report_quality_directory.py::ReportQualityTests::test_future_weekly_range_with_target_mass_schedule_is_kept ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-07T17:30:50.9531497Z tests/test_report_quality_directory.py::ReportQualityTests::test_historical_kincasslagh_pdf_is_not_counted_as_current ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-07T17:30:50.9552375Z tests/test_report_quality_directory.py::ReportQualityTests::test_range_link_keeps_this_week_without_saved_pdf ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-07T17:30:50.9571209Z tests/test_report_quality_directory.py::ReportQualityTests::test_real_downloadable_diocesan_pdf_is_not_blocked ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-07T17:30:50.9589864Z tests/test_report_quality_directory.py::ReportQualityTests::test_real_parish_news_article_is_not_blocked ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-07T17:30:50.9608716Z tests/test_report_quality_directory.py::ReportQualityTests::test_reclassify_without_counting_fake_as_success ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-07T17:30:50.9626973Z tests/test_report_quality_directory.py::ReportQualityTests::test_repeated_diocesan_safeguarding_pdf_rejected ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-07T17:30:50.9964913Z tests/test_report_quality_directory.py::ReportQualityTests::test_status_rejects_saved_false_successes_without_rewriting_report ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-07T17:30:50.9988494Z tests/test_retention.py::RetentionDryRunTests::test_dry_run_makes_no_changes ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-07T17:30:51.0008373Z tests/test_retention.py::RetentionOldFilesTests::test_default_policy_disables_archives ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-07T17:30:51.0032809Z tests/test_retention.py::RetentionOldFilesTests::test_mega_pdfs_never_deleted ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-07T17:30:51.0056631Z tests/test_retention.py::RetentionOldFilesTests::test_old_archives_deleted ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-07T17:30:51.0081138Z tests/test_retention.py::RetentionOldFilesTests::test_old_individual_pdfs_deleted_without_zip ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-07T17:30:51.0104435Z tests/test_retention.py::RetentionOldFilesTests::test_recent_pdfs_not_touched ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-07T17:30:51.0126355Z tests/test_retention.py::RetentionOldFilesTests::test_report_keys_present ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-07T17:30:51.0147035Z tests/test_retention.py::RetentionHardCapTests::test_default_policy_loaded_when_no_file ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-07T17:30:51.0171704Z tests/test_retention.py::RetentionHardCapTests::test_hard_cap_triggers_warning ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-07T17:30:51.0199145Z tests/test_retention.py::RetentionPolicyTests::test_custom_policy_respected ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-07T17:30:51.0218371Z tests/test_retention.py::RetentionWorkflowTests::test_harvest_workflow_has_no_disabled_pdf_cleanup ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-07T17:30:51.0235733Z tests/test_retention.py::RetentionWorkflowTests::test_workflow_does_not_auto_run_after_harvest ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-07T17:30:51.0259644Z tests/test_roslea_weekly_prediction.py::test_roslea_predicted_weekly_finds_verified_15_november_pdf ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-07T17:30:51.0281381Z tests/test_roslea_weekly_prediction.py::test_roslea_rolls_forward_to_next_sunday_without_manual_repin ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-07T17:30:51.0301856Z tests/test_saved_bulletin_dates.py::test_later_sunday_line_without_the_word_newsletter ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-07T17:30:51.0323428Z tests/test_saved_bulletin_dates.py::test_october_front_page_is_not_replaced_by_a_later_mass_time ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-07T17:30:51.0343138Z tests/test_saved_bulletin_dates.py::test_a_later_full_sunday_does_not_override_an_october_front_page ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-07T17:30:51.0364685Z tests/test_saved_bulletin_dates.py::test_death_date_is_not_the_issue_date ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-07T17:30:51.0429214Z tests/test_saved_bulletin_dates.py::test_thirty_second_sunday_and_2026_is_this_sunday ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-07T17:30:51.0448364Z tests/test_saved_bulletin_dates.py::test_thirty_second_sunday_with_no_year_stays_blank ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-07T17:30:51.0514092Z tests/test_saved_bulletin_dates.py::test_thirty_second_sunday_in_another_year_is_not_this_sunday ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-07T17:30:51.0545095Z tests/test_saved_bulletin_dates.py::test_row_url_fills_a_blank_pdf_when_the_parser_reads_this_week ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-07T17:30:51.0581461Z tests/test_saved_bulletin_dates.py::test_09_11_08_filename_is_not_this_sunday ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-07T17:30:51.0618824Z tests/test_saved_bulletin_dates.py::test_later_page_is_read_from_the_pdf_itself ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-07T17:30:51.0654406Z tests/test_saved_bulletin_dates.py::test_ocr_text_counts_only_inside_this_week ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-07T17:30:51.0682043Z tests/test_saved_bulletin_dates.py::test_missing_tesseract_leaves_a_photo_blank ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-07T17:30:51.0749478Z tests/test_saved_bulletin_dates.py::test_script_writes_only_a_date_inside_the_week ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-07T17:30:51.1234388Z tests/test_saved_bulletin_dates.py::test_blank_pdf_keeps_an_in_week_filename_and_not_09_11_08 ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-07T17:30:51.1267014Z tests/test_saved_bulletin_dates.py::test_in_week_url_is_kept_when_pdf_heading_is_empty ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-07T17:30:51.1287616Z tests/test_saved_bulletin_dates.py::test_october_front_page_this_week_url_uses_leftover_filename_win ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-07T17:30:51.1307656Z tests/test_saved_bulletin_dates.py::test_all_saints_front_page_this_week_url_stays_out ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-07T17:30:51.1327249Z tests/test_saved_bulletin_dates.py::test_irish_in_week_date_is_this_sunday ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-07T17:30:51.1346477Z tests/test_saved_bulletin_dates.py::test_irish_outside_week_is_not_this_sunday ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-07T17:30:51.1365537Z tests/test_saved_bulletin_dates.py::test_irish_death_line_is_not_the_issue_date ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-07T17:30:51.1689883Z tests/test_saved_bulletin_dates.py::test_blank_pdf_never_invents_harvest_sunday ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-07T17:30:51.1735789Z tests/test_saved_bulletin_dates.py::test_script_reads_a_pdf_from_current ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-07T17:30:51.1783671Z tests/test_saved_bulletin_dates.py::test_script_fills_report_downloaded_rows ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-07T17:30:51.1954494Z tests/test_saved_bulletin_dates.py::test_range_link_dated_by_covered_sunday ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-07T17:30:51.3046239Z tests/test_scan_pasted_sites.py::test_missing_parish_gets_brain_probe_urls_and_saved_sunday_is_skipped ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-07T17:30:51.3070801Z tests/test_scoreboard.py::test_build_scoreboard_counts_and_watchlist ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-07T17:30:51.3089497Z tests/test_scrape_ignores_site_furniture_2026_12_04.py::test_furniture_names ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-07T17:30:51.3108125Z tests/test_scrape_ignores_site_furniture_2026_12_04.py::test_changed_favicon_is_not_scored ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-07T17:30:51.3425722Z tests/test_scrape_ignores_site_furniture_2026_12_04.py::test_changed_undated_pdf_still_scored ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-07T17:30:51.3476099Z tests/test_scrape_ignores_site_furniture_2026_12_04.py::test_harvest_with_previous_url_follows_post_not_favicon ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-07T17:30:51.3499379Z tests/test_send_test_comms.py::SendTestCommsTests::test_back_room_fetches_fresh_parish_status ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-07T17:30:51.3519541Z tests/test_send_test_comms.py::SendTestCommsTests::test_ballinascreen_uses_wix_predictor_then_print_to_pdf ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-07T17:30:51.3551337Z tests/test_send_test_comms.py::SendTestCommsTests::test_c3_rate_limit_one_poller_locate_errors ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-07T17:30:51.3584337Z tests/test_send_test_comms.py::SendTestCommsTests::test_c4_dead_extension_symbols_removed ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-07T17:30:51.3603716Z tests/test_send_test_comms.py::SendTestCommsTests::test_dispatch_explains_404 ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-07T17:30:51.3632510Z tests/test_send_test_comms.py::SendTestCommsTests::test_failed_dispatch_is_not_treated_as_pending ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-07T17:30:51.3654118Z tests/test_send_test_comms.py::SendTestCommsTests::test_harvest_commits_parish_status_after_single_parish ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-07T17:30:51.3676225Z tests/test_send_test_comms.py::SendTestCommsTests::test_harvest_run_name_and_single_parish_queue ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-07T17:30:51.3701570Z tests/test_send_test_comms.py::SendTestCommsTests::test_harvest_yml_options_cover_every_recipe_folder ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-07T17:30:51.3734293Z tests/test_send_test_comms.py::SendTestCommsTests::test_manifest_bumped_for_extension_js ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-07T17:30:51.3753571Z tests/test_send_test_comms.py::SendTestCommsTests::test_poll_finishes_on_fresh_parish_status ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-07T17:30:51.3776517Z tests/test_send_test_comms.py::SendTestCommsTests::test_problems_console_queue_labels ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-07T17:30:51.3816976Z tests/test_send_test_comms.py::SendTestCommsTests::test_send_test_uses_saved_recipe_when_local_steps_incomplete ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-07T17:30:51.3836787Z tests/test_send_test_comms.py::SendTestCommsTests::test_stteresas_uses_wp_json_post_images ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-07T17:30:51.3856327Z tests/test_shared_bulletin_single_publication.py::test_one_shared_drive_bulletin_downloaded_once_with_coverage_retained ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-07T17:30:51.3875584Z tests/test_shared_bulletin_single_publication.py::test_shared_parish_same_drive_file_id_without_hash_collapses ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-07T17:30:51.3894568Z tests/test_shared_bulletin_single_publication.py::test_two_different_pdfs_from_shared_parish_are_never_silently_erased ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-07T17:30:51.3913229Z tests/test_shared_bulletin_single_publication.py::test_conflicting_hashes_veto_even_identical_permanent_url ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-07T17:30:51.3931982Z tests/test_shared_bulletin_single_publication.py::test_conflicting_issue_dates_veto_duplicate_even_same_drive_id ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-07T17:30:51.3950291Z tests/test_shared_bulletin_single_publication.py::test_identical_pdf_from_unrelated_parishes_is_not_automatically_collapsed ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-07T17:30:51.3969214Z tests/test_shared_bulletin_single_publication.py::test_alias_download_with_missing_canonical_is_flagged_not_invented ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-07T17:30:51.3988130Z tests/test_shared_bulletin_single_publication.py::test_previous_week_shared_metadata_does_not_survive_new_harvest ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-07T17:30:51.4008505Z tests/test_shared_bulletin_single_publication.py::test_parallel_diocese_reports_are_deduplicated_after_merge ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-07T17:30:51.4028589Z tests/test_since_6_nov_a.py::Since6NovRecipeTests::test_balally_follows_weekly_post_not_a_pinned_pdf ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-07T17:30:51.4047980Z tests/test_since_6_nov_a.py::Since6NovRecipeTests::test_cappoquin_uses_wp_json_not_the_july_listing ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-07T17:30:51.4070550Z tests/test_since_6_nov_a.py::Since6NovRecipeTests::test_confey_pattern_keeps_both_full_pages ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-07T17:30:51.4092554Z tests/test_since_6_nov_a.py::Since6NovRecipeTests::test_confey_stacks_two_listing_images ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-07T17:30:51.4123179Z tests/test_site_builder.py::SiteBuilderTests::test_disabled_parishes_have_no_external_az_href ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-07T17:30:51.4143483Z tests/test_site_builder.py::SiteBuilderTests::test_mega_pdf_url_stamps_harvest_clock ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-07T17:30:51.4169471Z tests/test_site_builder.py::SiteBuilderTests::test_ocr_links_only_use_the_requested_bulletin_week ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-07T17:30:51.4307781Z tests/test_site_builder.py::SiteBuilderTests::test_run_writes_live_and_placeholder_pages ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-07T17:30:51.4330418Z tests/test_site_builder.py::SiteBuilderTests::test_short_ocr_filename_is_used_when_the_folder_name_is_longer ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-07T17:30:51.4351575Z tests/test_site_chrome.py::ScrollTopInnerBoxTests::test_scroll_top_js_watches_inner_pdf_and_ocr_boxes ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-07T17:30:51.4374158Z tests/test_site_discovery.py::DateTests::test_day_month_without_year_uses_harvest_year ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-07T17:30:51.4394673Z tests/test_site_discovery.py::DateTests::test_full_dates ^[[32mPASSED^[[0m^[[33m          [ 87%]^[[0m
test	Run tests	2026-12-07T17:30:51.4411886Z tests/test_site_discovery.py::DateTests::test_window_is_friday_to_saturday_after ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-07T17:30:51.4430374Z tests/test_site_discovery.py::EligibilityTests::test_placeholder_detection ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-07T17:30:51.4450933Z tests/test_site_discovery.py::EligibilityTests::test_shared_and_facebook_recipes_are_not_searched ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-07T17:30:51.4471220Z tests/test_site_discovery.py::EligibilityTests::test_social_and_directory_hosts_are_not_searched ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-07T17:30:51.4488923Z tests/test_site_discovery.py::LinkTests::test_bulletin_pages_are_same_site_only ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-07T17:30:51.4510361Z tests/test_site_discovery.py::LinkTests::test_document_candidates_skip_policies_and_logos ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-07T17:30:51.4531280Z tests/test_site_discovery.py::LinkTests::test_wordpress_upload_date_only_counts_for_named_newsletters ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-07T17:30:51.4554930Z tests/test_site_discovery.py::DiscoverTests::test_follows_newsletter_page_and_saves_this_weeks_pdf ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-07T17:30:51.4578812Z tests/test_site_discovery.py::DiscoverTests::test_last_weeks_file_only_means_no_file ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-07T17:30:51.4597156Z tests/test_site_discovery.py::DiscoverTests::test_never_searches_a_diocese_card ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-07T17:30:51.4661394Z tests/test_site_discovery.py::FetchEntrySkipTests::test_placeholder_without_file_is_skipped_not_failed ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-07T17:30:51.4718697Z tests/test_site_discovery.py::FetchEntrySkipTests::test_skipped_real_site_found_by_discovery ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-07T17:30:51.4754737Z tests/test_site_discovery.py::LatePickupTests::test_harvest_choice_names_match_harvest_yml ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-07T17:30:51.4775747Z tests/test_site_discovery.py::UploadFolderYearTests::test_december_folder_january_issue ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-07T17:30:51.4795393Z tests/test_site_discovery.py::UploadFolderYearTests::test_explicit_year_beats_an_old_upload_folder ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-07T17:30:51.4815749Z tests/test_site_discovery.py::UploadFolderYearTests::test_yearless_name_takes_the_upload_folder_year ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-07T17:30:51.4835142Z tests/test_site_discovery.py::BrainMemoryTests::test_memory_file_cannot_block_the_harvest_push ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-07T17:30:51.4860734Z tests/test_site_discovery.py::BrainMemoryTests::test_win_is_remembered_and_the_page_is_read_first_next_time ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-07T17:30:51.4919647Z tests/test_site_discovery.py::MeathHubRegressionTests::test_placeholder_on_a_diocesan_hub_still_gets_the_missed_week_probe ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-07T17:30:51.4972847Z tests/test_site_discovery.py::MeathHubRegressionTests::test_placeholder_without_file_is_skipped_not_failed ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-07T17:30:51.5029325Z tests/test_site_discovery.py::MeathHubRegressionTests::test_skipped_real_site_found_by_discovery ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-07T17:30:51.5315041Z tests/test_site_memory_generated.py::test_site_memory_js_matches_site_patterns ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-07T17:30:51.5769134Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_annagry_pdf_has_sidebar_gutter ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-07T17:30:51.5791282Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_annagry_vision_looks_smashed_irish_does_not ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-07T17:30:51.5816652Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_clean_column_read_beats_smashed_even_with_ordinals ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-07T17:30:51.5953634Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_column_gutter_finds_sidebar_not_midpage ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-07T17:30:51.5972236Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_irish_body_is_not_sparse ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-07T17:30:51.6029281Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_prefer_embedded_pages_restores_church_car_park ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-07T17:30:51.6194367Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_printed_column_rule_is_a_gutter ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-07T17:30:51.6219705Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_repair_leaves_born_digital_page ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-07T17:30:51.6310692Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_repair_replaces_smashed_image_page ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-07T17:30:51.6330341Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_scan_speckle_dropped_but_short_notices_kept ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-07T17:30:51.6356035Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_smashed_embedded_text_is_sent_to_vision ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-07T17:30:51.6378182Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_split_and_join_plain_page_markers ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-07T17:30:51.6419749Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_vision_page_cap_keeps_sparse_first ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-07T17:30:51.6442587Z tests/test_sparse_page_ocr.py::OcrTierOrderTests::test_all_embedded_sends_zero_pages_to_vision ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-07T17:30:51.6464465Z tests/test_sparse_page_ocr.py::OcrTierOrderTests::test_mixed_mega_sends_only_sparse_pages_to_vision ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-07T17:30:51.6484518Z tests/test_stagnesbelfast_bulletin_recipe.py::test_st_agnes_recipe_reenabled_for_html_bulletin ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-07T17:30:51.6505532Z tests/test_stagnesbelfast_bulletin_recipe.py::test_st_agnes_picks_current_15_nov_post_not_prior_sunday ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-07T17:30:51.6526864Z tests/test_stagnesbelfast_bulletin_recipe.py::test_st_agnes_picks_22_nov_when_published_without_manual_repin ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-07T17:30:51.6565238Z tests/test_stale_discovery_rescue.py::StaleDiscoveryRescueTests::test_no_scanner_row_keeps_stale_path ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-07T17:30:51.6601487Z tests/test_stale_discovery_rescue.py::StaleDiscoveryRescueTests::test_rescue_that_is_itself_stale_is_refused ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-07T17:30:51.6639520Z tests/test_stale_discovery_rescue.py::StaleDiscoveryRescueTests::test_scanner_file_replaces_stale_file ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-07T17:30:51.6889663Z tests/test_stale_mega_gate.py::ReclassifyStaleDownloadedTests::test_dated_last_week_url_leaves_downloaded ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-07T17:30:51.7025485Z tests/test_stale_mega_gate.py::BuildMegaStitchResultsTests::test_empty_url_old_heading_rejected_from_stitch ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-07T17:30:51.7168843Z tests/test_stale_mega_gate.py::BuildMegaStitchResultsTests::test_orphan_pdf_on_disk_is_not_stitched ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-07T17:30:51.7304034Z tests/test_stale_mega_gate.py::SafetyNetEmptyUrlTests::test_empty_url_with_old_pdf_heading_is_stale ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-07T17:30:51.7332124Z tests/test_status_missing_rows.py::StatusMissingRowTests::test_evidence_row_but_no_report_row_says_so ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-07T17:30:51.7360336Z tests/test_status_missing_rows.py::StatusMissingRowTests::test_shared_bulletin_alias_is_not_no_evidence ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-07T17:30:51.8053174Z tests/test_status_missing_rows.py::RepoRecipeEvidenceTests::test_every_active_recipe_has_an_evidence_row_or_is_a_shared_alias ^[[31mFAILED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-07T17:30:51.8569790Z tests/test_stitcher_junk_pages.py::StitcherJunkPageTests::test_error_page_excluded_but_real_page_kept ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-07T17:30:51.9102129Z tests/test_stitcher_junk_pages.py::StitcherJunkPageTests::test_first_november_left_out_and_irish_this_week_stays ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-07T17:30:51.9552599Z tests/test_stitcher_junk_pages.py::StitcherJunkPageTests::test_irish_bilingual_short_page_kept ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-07T17:30:52.0073816Z tests/test_stitcher_junk_pages.py::StitcherRepeatedPageTests::test_repeated_pages_of_one_parish_kept_once ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-07T17:30:52.0096002Z tests/test_sunday_stitch_single_guard.py::test_sunday_stitch_uses_one_snapshot_and_one_guard ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-07T17:30:52.0118073Z tests/test_sunday_stitch_single_guard.py::test_blocked_stitch_preserves_candidate_without_approving_it_for_ocr ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-07T17:30:52.0141161Z tests/test_sunday_stitch_single_guard.py::test_matrix_slice_keeps_parish_pdfs_until_stitch_downloads_them ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-07T17:30:52.0171835Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_clean_ocr_line_keeps_real_ordinals ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-07T17:30:52.0246100Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_collapse_ardara_style_bulletin_dump ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-07T17:30:52.0494627Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_collapse_keeps_real_short_words ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-07T17:30:52.0530869Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_collapse_midword_splits_and_glyphs ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-07T17:30:52.0584381Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_collapse_ocr_spacing_fixes_letter_spaced_titles ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-07T17:30:52.0641260Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_extract_all_keeps_mixed_pages ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-07T17:30:52.0663333Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_pick_richer_keeps_boxed_notice ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-07T17:30:52.0683220Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_pick_richer_keeps_legible_extra_notices ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-07T17:30:52.0710474Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_pick_richer_rejects_longer_glyph_garbage ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-07T17:30:52.0760339Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_prefer_embedded_beats_incomplete_vision ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-07T17:30:52.0817593Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_sparse_page_keeps_vision ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-07T17:30:52.0837607Z tests/test_tidy_trainer_recipes_2026_12_04.py::TidyHelpers::test_folder_pattern_drops_year_month ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-07T17:30:52.0857000Z tests/test_tidy_trainer_recipes_2026_12_04.py::TidyHelpers::test_match_by_host_needs_one_parish ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-07T17:30:52.0877749Z tests/test_tidy_trainer_recipes_2026_12_04.py::TidyHelpers::test_numbered_and_dated_downloads_are_pins ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-07T17:30:52.0896850Z tests/test_tidy_trainer_recipes_2026_12_04.py::TidyHelpers::test_recent ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-07T17:30:52.0916086Z tests/test_tidy_trainer_recipes_2026_12_04.py::TidyHelpers::test_shared_hosts_never_match_by_host ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-07T17:30:52.0935411Z tests/test_tidy_trainer_recipes_2026_12_04.py::TidyHelpers::test_unpin_refuses_document_start_url ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-07T17:30:52.0955411Z tests/test_tidy_trainer_recipes_2026_12_04.py::TidyHelpers::test_weekly_overwrite_path_is_not_a_pin ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-07T17:30:52.1768383Z tests/test_tidy_trainer_recipes_2026_12_04.py::RepoIsTidy::test_repo_needs_no_tidying ^[[31mFAILED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-07T17:30:52.1789351Z tests/test_train_matching.py::ParishMatchingTests::test_background_js_does_not_auto_show_toolbar ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-07T17:30:52.1810412Z tests/test_train_matching.py::ParishMatchingTests::test_background_normalizes_recipe_to_single_terminal_url ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-07T17:30:52.1830319Z tests/test_train_matching.py::ParishMatchingTests::test_build_mark_step_validates_http_and_supported_actions ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-07T17:30:52.1866287Z tests/test_train_matching.py::ParishMatchingTests::test_build_parish_header_pdf_sets_new_window_for_website_link ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-07T17:30:52.1887324Z tests/test_train_matching.py::ParishMatchingTests::test_bulletin_page_limit_constant ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-07T17:30:52.1905175Z tests/test_train_matching.py::ParishMatchingTests::test_click_tracker_script_is_invisible_and_records_clicks ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-07T17:30:52.1943106Z tests/test_train_matching.py::ParishMatchingTests::test_content_js_auto_shows_toolbar_on_training_bindings ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-07T17:30:52.1966434Z tests/test_train_matching.py::ParishMatchingTests::test_deploy_pages_builds_extension_update_assets ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-07T17:30:52.2001304Z tests/test_train_matching.py::ParishMatchingTests::test_extension_manifest_and_toolbar_are_present ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-07T17:30:52.2025030Z tests/test_train_matching.py::ParishMatchingTests::test_extension_version_bump_workflow_configuration ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-07T17:30:52.2047150Z tests/test_train_matching.py::ParishMatchingTests::test_harvest_workflow_runs_tests_before_harvester ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-07T17:30:52.2065885Z tests/test_train_matching.py::ParishMatchingTests::test_main_deletes_single_pdfs_after_diocese_mega ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-07T17:30:52.2095418Z tests/test_train_matching.py::ParishMatchingTests::test_match_parish_handles_common_name_variants ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-07T17:30:52.2120322Z tests/test_train_matching.py::ParishMatchingTests::test_match_parish_ignores_nested_parenthetical_parts ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-07T17:30:52.2138751Z tests/test_train_matching.py::ParishMatchingTests::test_match_parish_mismatch_error_lists_detected_parishes ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-07T17:30:52.2160628Z tests/test_train_matching.py::ParishMatchingTests::test_ocr_bulletin_workflow_configuration ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-07T17:30:52.2182441Z tests/test_train_matching.py::ParishMatchingTests::test_ocr_convert_beautifying_markup ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-07T17:30:52.2205512Z tests/test_train_matching.py::ParishMatchingTests::test_ocr_convert_provider_fallback_order ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-07T17:30:52.2746927Z tests/test_train_matching.py::ParishMatchingTests::test_ocr_staging_rejects_old_index_and_accepts_matching_pair ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-07T17:30:52.2772643Z tests/test_train_matching.py::ParishMatchingTests::test_operator_console_hides_wizard_and_uses_directory_details ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-07T17:30:52.2825251Z tests/test_train_matching.py::ParishMatchingTests::test_parish_header_has_new_window_link ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-07T17:30:52.2849026Z tests/test_train_matching.py::ParishMatchingTests::test_parse_evidence_file_handles_header_and_url_format_variants ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-07T17:30:52.2873850Z tests/test_train_matching.py::ParishMatchingTests::test_popup_version_and_diagnostics_controls_exist ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-07T17:30:52.3400990Z tests/test_train_matching.py::ParishMatchingTests::test_problematic_real_world_parishes_match_from_repository_file ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-07T17:30:52.3449025Z tests/test_train_matching.py::ParishMatchingTests::test_seven_orphan_evidence_keys_and_alias_skips ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-07T17:30:52.4201460Z tests/test_train_matching.py::ParishMatchingTests::test_stitch_mega_pdf_includes_long_bulletin_with_fresh_heading ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-07T17:30:52.4706997Z tests/test_train_matching.py::ParishMatchingTests::test_stitch_mega_pdf_skips_oversized_bulletins ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-07T17:30:52.4730548Z tests/test_train_matching.py::ParishMatchingTests::test_train_auto_shows_toolbar_via_postmessage ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-07T17:30:52.4753460Z tests/test_train_matching.py::ParishMatchingTests::test_training_uses_persistent_context_with_extension_args ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-07T17:30:52.4776767Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_candidate_score_current_week_beats_undated ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-07T17:30:52.4799974Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_candidate_score_may3_over_apr26_realistic_urls ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-07T17:30:52.4823597Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_candidate_score_prefers_target_week_over_older ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-07T17:30:52.4846139Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_candidate_score_stale_dates_ranked_below_undated ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-07T17:30:52.4870317Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_candidate_date_combines_parsers ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-07T17:30:52.4888761Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_ddmmyyyy ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-07T17:30:52.4910108Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_iso_format ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-07T17:30:52.4931119Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_iso_nodash ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-07T17:30:52.4956525Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_month_abbrev_trailing_dot ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-07T17:30:52.4977632Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_ordinal ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-07T17:30:52.4998683Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_plain_dash ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-07T17:30:52.5019433Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_spaces ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-07T17:30:52.5040737Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_underscore ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-07T17:30:52.5063116Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_weekend_yyyymmdddd ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-07T17:30:52.5084483Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_wix_split_year ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-07T17:30:52.5109433Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_year_monthname_day_glued ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-07T17:30:52.5132019Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_rewrite_date_url_preserves_ordinal_slug ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-07T17:30:52.5152401Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_rewrite_date_url_wix_slug_across_years ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-07T17:30:52.5184340Z tests/test_train_matching.py::ToolbarImprovementsTests::test_chrome_interstitial_detection ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-07T17:30:52.5215792Z tests/test_train_matching.py::ToolbarImprovementsTests::test_chrome_storage_guarded_in_main_world ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-07T17:30:52.5245353Z tests/test_train_matching.py::ToolbarImprovementsTests::test_dock_button ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-07T17:30:52.5276371Z tests/test_train_matching.py::ToolbarImprovementsTests::test_drag_clamp ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-07T17:30:52.5305372Z tests/test_train_matching.py::ToolbarImprovementsTests::test_interstitial_result_list_scrollable ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-07T17:30:52.5335921Z tests/test_train_matching.py::ToolbarImprovementsTests::test_no_bulletin_button ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-07T17:30:52.5364859Z tests/test_train_matching.py::ToolbarImprovementsTests::test_no_bulletin_train_handler ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-07T17:30:52.5395948Z tests/test_train_matching.py::ToolbarImprovementsTests::test_pick_newest_recommended_label ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-07T17:30:52.5427600Z tests/test_train_matching.py::ToolbarImprovementsTests::test_scroll_container_declared_before_use ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-07T17:30:52.5456543Z tests/test_train_matching.py::ToolbarImprovementsTests::test_toolbar_max_height_set ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-07T17:30:52.5488720Z tests/test_train_matching.py::ToolbarImprovementsTests::test_toolbar_scroll_container ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-07T17:30:52.5517595Z tests/test_train_matching.py::PickImageModeTests::test_pick_image_button_in_wizard ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-07T17:30:52.5546611Z tests/test_train_matching.py::PickImageModeTests::test_pick_image_cleans_up_on_close ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-07T17:30:52.5577792Z tests/test_train_matching.py::PickImageModeTests::test_pick_image_confirmation ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-07T17:30:52.5604847Z tests/test_train_matching.py::PickImageModeTests::test_pick_image_mode_exists ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-07T17:30:52.5635701Z tests/test_train_matching.py::DeadUrlTests::test_bare_timeout_not_in_dead_url_errors ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-07T17:30:52.5668210Z tests/test_train_matching.py::DeadUrlTests::test_dead_page_overlay_removed ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-07T17:30:52.5695946Z tests/test_train_matching.py::DeadUrlTests::test_dead_url_handler_in_mark_download ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-07T17:30:52.5728083Z tests/test_train_matching.py::DeadUrlTests::test_train_catches_navigation_errors ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-07T17:30:52.5755043Z tests/test_train_matching.py::DeadUrlTests::test_train_writes_dead_recipe ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-07T17:30:52.5787584Z tests/test_train_matching.py::WixViewerTests::test_wix_download_instruction_correct ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-07T17:30:52.5815336Z tests/test_train_matching.py::WixViewerTests::test_wix_url_extraction ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-07T17:30:52.5843312Z tests/test_train_matching.py::WixViewerTests::test_wix_viewer_detected ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-07T17:30:52.5872406Z tests/test_train_matching.py::WixViewerTests::test_wix_viewer_type_in_detect ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-07T17:30:52.5895193Z tests/test_train_matching.py::BlobUrlTests::test_blob_url_not_saved_to_recipe ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-07T17:30:52.5914989Z tests/test_train_matching.py::BlobUrlTests::test_blob_url_rejected ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-07T17:30:52.5936676Z tests/test_train_matching.py::BlobUrlTests::test_blob_url_substitution ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-07T17:30:52.5958437Z tests/test_train_matching.py::BlobUrlTests::test_network_request_monitor ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-07T17:30:52.5980198Z tests/test_train_matching.py::BlobUrlTests::test_response_monitor_for_pdf_content_type ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-07T17:30:52.6009350Z tests/test_train_matching.py::BulletinDateRankingTests::test_bulletin_date_sort_fn_exists ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-07T17:30:52.6038218Z tests/test_train_matching.py::BulletinDateRankingTests::test_date_badge_shown_in_picker ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-07T17:30:52.6067328Z tests/test_train_matching.py::BulletinDateRankingTests::test_date_first_sort_not_position_sort ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-07T17:30:52.6096792Z tests/test_train_matching.py::BulletinDateRankingTests::test_dom_idx_stored_in_scored ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-07T17:30:52.6125494Z tests/test_train_matching.py::BulletinDateRankingTests::test_get_display_date_helper_exists ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-07T17:30:52.6156556Z tests/test_train_matching.py::BulletinDateRankingTests::test_inverted_position_tiebreaker ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-07T17:30:52.6210576Z tests/test_train_matching.py::BulletinDateRankingTests::test_named_bulletins_handled ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-07T17:30:52.6240525Z tests/test_train_matching.py::BulletinDateRankingTests::test_reversed_page_warning ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-07T17:30:52.6269766Z tests/test_train_matching.py::BulletinDateRankingTests::test_this_week_candidate_highlight ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-07T17:30:52.6300346Z tests/test_train_matching.py::BulletinDateRankingTests::test_undated_links_separated ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-07T17:30:52.6325423Z tests/test_two_week_issue_2026_12_05.py::TwoWeekIssueTests::test_lone_ampersand_joins_the_second_sunday ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-07T17:30:52.6349259Z tests/test_two_week_issue_2026_12_05.py::TwoWeekIssueTests::test_masthead_label_uses_the_later_sunday ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-07T17:30:52.6371701Z tests/test_two_week_issue_2026_12_05.py::TwoWeekIssueTests::test_old_single_week_still_hidden ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-07T17:30:52.6396353Z tests/test_two_week_issue_2026_12_05.py::TwoWeekIssueTests::test_second_sunday_after_harvest_is_ignored ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-07T17:30:52.6420588Z tests/test_two_week_issue_2026_12_05.py::TwoWeekIssueTests::test_trailing_and_on_first_line ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-07T17:30:52.6446211Z tests/test_two_week_issue_2026_12_05.py::TwoWeekIssueTests::test_unjoined_later_date_is_not_the_issue ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-07T17:30:52.6470621Z tests/test_unskip_duplicate_2026_12_06.py::test_unskip_leaves_duplicate_copies_off ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-07T17:30:52.6493750Z tests/test_unskip_duplicate_2026_12_06.py::test_achonry_cloghan_copy_is_off ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-07T17:30:52.6715352Z tests/test_unskip_missed_week_batch1.py::UnskipMissedWeekBatch1Tests::test_batch_is_active_and_runnable ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-07T17:30:52.6749341Z tests/test_viewer_rules.py::ViewerRulesTests::test_diocese_and_parish_shells_write_locked_boxes ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-07T17:30:52.6777129Z tests/test_viewer_rules.py::ViewerRulesTests::test_viewer_js_locks_sizes_and_reports_load ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-07T17:30:52.6806251Z tests/test_vision_reader_limits.py::test_pages_read_before_a_reader_runs_out_are_kept ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-07T17:30:52.6830761Z tests/test_vision_reader_limits.py::test_a_page_read_before_is_not_sent_again ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-07T17:30:52.6859554Z tests/test_vision_reader_limits.py::test_saved_plain_ocr_is_upgraded_by_an_ai_reader_but_reused_when_none_left ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-07T17:30:52.6884113Z tests/test_vision_reader_limits.py::test_unread_page_keeps_its_pdf_text ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-07T17:30:57.6915377Z tests/test_vision_reader_limits.py::test_gemini_moves_to_the_next_model_when_one_days_allowance_is_gone ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-07T17:30:57.6937924Z tests/test_vision_reader_limits.py::test_events_do_not_use_the_ocr_vision_model ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-07T17:30:57.6956184Z tests/test_volunteer_bulletin_dates.py::test_previous_sunday_is_stale ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-07T17:30:57.6975774Z tests/test_volunteer_bulletin_dates.py::test_saturday_upload_for_sunday_is_fresh ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-07T17:30:57.6995374Z tests/test_volunteer_bulletin_dates.py::test_next_sunday_early_upload_is_fresh ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-07T17:30:57.7017558Z tests/test_volunteer_bulletin_dates.py::test_old_holiday_bulletin_remains_stale ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-07T17:30:57.7183938Z tests/test_volunteer_bulletin_dates.py::test_undated_permanent_link_is_unknown ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-07T17:30:57.7203468Z tests/test_webcam_bulletin_dig.py::test_parse_mcn_camera_paths_unique ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-07T17:30:57.7222954Z tests/test_webcam_bulletin_dig.py::test_parse_churchservices_skips_wp_noise ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-07T17:30:57.7246661Z tests/test_webcam_bulletin_dig.py::test_churchmedia_slugs_from_recipes ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-07T17:30:57.7265666Z tests/test_webcam_bulletin_dig.py::test_dig_churchmedia_bad_slug_no_network ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-07T17:30:57.7287265Z tests/test_weekly_diff.py::WeeklyDiffTests::test_diff_detects_added_removed_and_kept_lines ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-07T17:30:57.7309670Z tests/test_weekly_diff.py::WeeklyDiffTests::test_diff_preserves_first_30_in_printed_order ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-07T17:30:57.7330832Z tests/test_weekly_diff.py::WeeklyDiffTests::test_empty_prior_text_case ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-07T17:30:57.7352091Z tests/test_weekly_diff.py::WeeklyDiffTests::test_short_irish_notice_and_case_only_change ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-07T17:30:57.7414020Z tests/test_weekly_html_archive.py::test_prints_only_the_requested_sunday ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-07T17:30:57.7486131Z tests/test_weekly_html_archive.py::test_weekly_issue_date_survives_an_unreadable_font_map ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-07T17:30:57.7507201Z tests/test_weekly_stats.py::test_week_bounds_are_seven_days_ending_sunday ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-07T17:30:57.7526032Z tests/test_weekly_stats.py::test_goatcounter_week_counts_and_ranks ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-07T17:30:57.7555784Z tests/test_weekly_stats.py::test_report_line_compares_with_last_week ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-07T17:30:57.7581099Z tests/test_weekly_stats.py::test_missing_token_is_a_note_not_a_failure ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-07T17:30:57.7600712Z tests/test_year_misreads_2026_12_01.py::test_split_year_after_month_is_joined ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-07T17:30:57.7769518Z tests/test_year_misreads_2026_12_01.py::test_last_years_typo_accepted_only_with_all_proofs ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-07T17:30:57.7839820Z tests/test_year_misreads_2026_12_01.py::test_body_verdict_uses_typo_rule ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-07T17:30:57.7859840Z tests/test_year_misreads_2026_12_01.py::test_clock_time_after_month_is_not_a_year ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-07T17:30:57.8468651Z tests/test_year_misreads_2026_12_01.py::test_dash_between_month_and_time_is_not_a_year ^[[32mPASSED^[[0m^[[31m [100%]^[[0m
test	Run tests	2026-12-07T17:30:57.8469139Z 
test	Run tests	2026-12-07T17:30:57.8469380Z =================================== FAILURES ===================================
test	Run tests	2026-12-07T17:30:57.8470071Z ^[[31m^[[1m_ RepoRecipeEvidenceTests.test_every_active_recipe_has_an_evidence_row_or_is_a_shared_alias _^[[0m
test	Run tests	2026-12-07T17:30:57.8470950Z ^[[1m^[[31mtests/test_status_missing_rows.py^[[0m:83: in test_every_active_recipe_has_an_evidence_row_or_is_a_shared_alias
test	Run tests	2026-12-07T17:30:57.8471456Z     self.assertEqual(orphans, [])
test	Run tests	2026-12-07T17:30:57.8471911Z ^[[1m^[[31mE   AssertionError: Lists differ: ['keashparish'] != []^[[0m
test	Run tests	2026-12-07T17:30:57.8472314Z ^[[1m^[[31mE   ^[[0m
test	Run tests	2026-12-07T17:30:57.8472685Z ^[[1m^[[31mE   First list contains 1 additional elements.^[[0m
test	Run tests	2026-12-07T17:30:57.8473102Z ^[[1m^[[31mE   First extra element 0:^[[0m
test	Run tests	2026-12-07T17:30:57.8473439Z ^[[1m^[[31mE   'keashparish'^[[0m
test	Run tests	2026-12-07T17:30:57.8473707Z ^[[1m^[[31mE   ^[[0m
test	Run tests	2026-12-07T17:30:57.8473999Z ^[[1m^[[31mE   - ['keashparish']^[[0m
test	Run tests	2026-12-07T17:30:57.8474283Z ^[[1m^[[31mE   + []^[[0m
test	Run tests	2026-12-07T17:30:57.8474677Z ^[[31m^[[1m____________________ RepoIsTidy.test_repo_needs_no_tidying _____________________^[[0m
test	Run tests	2026-12-07T17:30:57.8475325Z ^[[1m^[[31mtests/test_tidy_trainer_recipes_2026_12_04.py^[[0m:56: in test_repo_needs_no_tidying
test	Run tests	2026-12-07T17:30:57.8475810Z     self.assertEqual([c for c in tidy.tidy(dry_run=True) if not c.startswith("left orphan")], [])
test	Run tests	2026-12-07T17:30:57.8476367Z ^[[1m^[[31mE   AssertionError: Lists differ: ['moved achonry/keashparish -> achonry/keash'] != []^[[0m
test	Run tests	2026-12-07T17:30:57.8476720Z ^[[1m^[[31mE   ^[[0m
test	Run tests	2026-12-07T17:30:57.8477005Z ^[[1m^[[31mE   First list contains 1 additional elements.^[[0m
test	Run tests	2026-12-07T17:30:57.8477307Z ^[[1m^[[31mE   First extra element 0:^[[0m
test	Run tests	2026-12-07T17:30:57.8478140Z ^[[1m^[[31mE   'moved achonry/keashparish -> achonry/keash'^[[0m
test	Run tests	2026-12-07T17:30:57.8478405Z ^[[1m^[[31mE   ^[[0m
test	Run tests	2026-12-07T17:30:57.8478690Z ^[[1m^[[31mE   - ['moved achonry/keashparish -> achonry/keash']^[[0m
test	Run tests	2026-12-07T17:30:57.8478951Z ^[[1m^[[31mE   + []^[[0m
test	Run tests	2026-12-07T17:30:57.8479274Z ^[[33m=============================== warnings summary ===============================^[[0m
test	Run tests	2026-12-07T17:30:57.8479735Z ../../../../../opt/hostedtoolcache/Python/3.12.16/x64/lib/python3.12/site-packages/fitz/__init__.py:17
test	Run tests	2026-12-07T17:30:57.8480460Z   /opt/hostedtoolcache/Python/3.12.16/x64/lib/python3.12/site-packages/fitz/__init__.py:17: FutureWarning: The `fitz` API is deprecated and will be removed in future. Use `import pymupdf` instead.
test	Run tests	2026-12-07T17:30:57.8480990Z     warnings.warn(
test	Run tests	2026-12-07T17:30:57.8481099Z 
test	Run tests	2026-12-07T17:30:57.8481308Z -- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
test	Run tests	2026-12-07T17:30:57.8481787Z ^[[36m^[[1m=========================== short test summary info ============================^[[0m
test	Run tests	2026-12-07T17:30:57.8483101Z ^[[31mFAILED^[[0m tests/test_status_missing_rows.py::^[[1mRepoRecipeEvidenceTests::test_every_active_recipe_has_an_evidence_row_or_is_a_shared_alias^[[0m - AssertionError: Lists differ: ['keashparish'] != []
test	Run tests	2026-12-07T17:30:57.8483583Z 
test	Run tests	2026-12-07T17:30:57.8483702Z First list contains 1 additional elements.
test	Run tests	2026-12-07T17:30:57.8483936Z First extra element 0:
test	Run tests	2026-12-07T17:30:57.8484113Z 'keashparish'
test	Run tests	2026-12-07T17:30:57.8484214Z 
test	Run tests	2026-12-07T17:30:57.8484290Z - ['keashparish']
test	Run tests	2026-12-07T17:30:57.8484497Z + []
test	Run tests	2026-12-07T17:30:57.8485185Z ^[[31mFAILED^[[0m tests/test_tidy_trainer_recipes_2026_12_04.py::^[[1mRepoIsTidy::test_repo_needs_no_tidying^[[0m - AssertionError: Lists differ: ['moved achonry/keashparish -> achonry/keash'] != []
test	Run tests	2026-12-07T17:30:57.8485626Z 
test	Run tests	2026-12-07T17:30:57.8485740Z First list contains 1 additional elements.
test	Run tests	2026-12-07T17:30:57.8486038Z First extra element 0:
test	Run tests	2026-12-07T17:30:57.8486261Z 'moved achonry/keashparish -> achonry/keash'
test	Run tests	2026-12-07T17:30:57.8486410Z 
test	Run tests	2026-12-07T17:30:57.8486537Z - ['moved achonry/keashparish -> achonry/keash']
test	Run tests	2026-12-07T17:30:57.8486754Z + []
test	Run tests	2026-12-07T17:30:57.8487249Z ^[[31m======= ^[[31m^[[1m2 failed^[[0m, ^[[32m1564 passed^[[0m, ^[[33m7 skipped^[[0m, ^[[33m1 xfailed^[[0m, ^[[33m1 warning^[[0m^[[31m in 41.91s^[[0m^[[31m =======^[[0m
test	Run tests	2026-12-07T17:30:58.1288128Z ##[error]Process completed with exit code 1.
```
