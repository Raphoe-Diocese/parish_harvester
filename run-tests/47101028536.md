# Run tests — run 47101028536

- Title: Enniscorthy St Aidan's: follow the cathedral's /current-newsletter/ r…
- Event: push · branch main · commit 6ea025e6
- Started: 2026-12-03T11:58:23Z · updated: 2026-12-03T12:00:50Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/47101028536

## Jobs

- test: failure
    - step 'Run tests': failure

## Warnings and errors (3)

- **failure**: Process completed with exit code 1.
- **notice**: groq switched off for the rest of this OCR run (RuntimeError).
- **warning**: Groq OCR failed (RuntimeError: Limit 200000 tokens per day (TPD)).

## Failed step log (last 600 lines)

```
test	Run tests	2026-12-03T12:00:23.0041183Z tests/test_parish_scan.py::test_fast_scan_teaches_a_missed_week ^[[32mPASSED^[[0m^[[33m   [ 67%]^[[0m
test	Run tests	2026-12-03T12:00:23.0067299Z tests/test_parish_scan.py::test_deep_pass_finds_what_the_fast_pass_missed ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T12:00:23.0090718Z tests/test_parish_scan.py::test_active_recipe_is_not_rewritten ^[[32mPASSED^[[0m^[[33m    [ 68%]^[[0m
test	Run tests	2026-12-03T12:00:23.0107767Z tests/test_parish_splitter.py::SplitOcrByParishTests::test_split_ocr_by_parish_basic ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T12:00:23.0123399Z tests/test_parish_splitter.py::SplitOcrByParishTests::test_split_ocr_by_parish_no_markers_returns_empty ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T12:00:23.0148524Z tests/test_parish_splitter.py::SplitOcrHtmlByParishTests::test_chunk_html_does_not_leak_into_neighbour ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T12:00:23.0164408Z tests/test_parish_splitter.py::SplitOcrHtmlByParishTests::test_empty_fragment_returns_empty_chunks ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T12:00:23.0183148Z tests/test_parish_splitter.py::SplitOcrHtmlByParishTests::test_finds_page_aligned_ranges ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T12:00:23.0210905Z tests/test_parish_splitter.py::SplitOcrHtmlByParishTests::test_live_shaped_banner_same_paragraph_newline_no_br ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T12:00:23.0227402Z tests/test_parish_splitter.py::SplitOcrHtmlByParishTests::test_no_markers_returns_empty_with_none_pages ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T12:00:23.0259350Z tests/test_parish_splitter.py::SplitOcrHtmlByPageRangesTests::test_irish_alias_matches_gort_a_choirce_banner ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T12:00:23.0288363Z tests/test_parish_splitter.py::SplitOcrHtmlByPageRangesTests::test_page_ranges_match_plain_page_markers ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T12:00:23.0308602Z tests/test_parish_splitter.py::SplitOcrHtmlByPageRangesTests::test_slices_by_authoritative_page_index ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T12:00:23.1505276Z tests/test_parish_status.py::ParishStatusTests::test_builds_actionable_from_failed_and_stale ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T12:00:23.2290647Z tests/test_parish_status.py::ParishStatusTests::test_drive_folder_listing_is_failed_not_ok ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T12:00:23.2463062Z tests/test_parish_status.py::ParishStatusTests::test_harvest_note_copies_into_diagnosis_and_error ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T12:00:23.3103741Z tests/test_parish_status.py::ParishStatusTests::test_last_tested_at_keeps_previous_row_when_item_has_no_stamp ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T12:00:23.3128146Z tests/test_parish_status.py::ParishStatusTests::test_live_recipe_without_evidence_row_is_no_evidence ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T12:00:23.3625215Z tests/test_parish_status.py::ParishStatusTests::test_ok_and_stale_rows_record_bulletin_date ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T12:00:23.3659892Z tests/test_parish_status.py::ParishStatusTests::test_write_after_patch ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T12:00:23.3673251Z tests/test_parish_uploader_pdf.py::TestIsParishUploaderBulletinUrl::test_case_insensitive_extension ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T12:00:23.3688153Z tests/test_parish_uploader_pdf.py::TestIsParishUploaderBulletinUrl::test_recognises_every_supported_extension ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T12:00:23.3703493Z tests/test_parish_uploader_pdf.py::TestIsParishUploaderBulletinUrl::test_recognises_url_with_cache_bust_query ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T12:00:23.3718414Z tests/test_parish_uploader_pdf.py::TestIsParishUploaderBulletinUrl::test_rejects_non_uploader_urls ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T12:00:23.3734152Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_docx_url_still_tries_pdf_first ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T12:00:23.3748934Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_empty_url_returns_empty ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T12:00:23.3764600Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_every_candidate_starts_with_same_base_and_has_cache_bust ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T12:00:23.3779442Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_non_uploader_url_returns_empty ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T12:00:23.3795207Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_pdf_url_tries_pdf_first_then_all_other_extensions ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T12:00:23.3812797Z tests/test_parish_uploader_pdf.py::TestResolveDownloadCandidatesForUploaderUrls::test_non_uploader_url_still_gets_date_rewritten ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T12:00:23.3828129Z tests/test_parish_uploader_pdf.py::TestResolveDownloadCandidatesForUploaderUrls::test_non_uploader_url_unaffected_by_use_captured_url ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T12:00:23.3844387Z tests/test_parish_uploader_pdf.py::TestResolveDownloadCandidatesForUploaderUrls::test_uploader_url_expands_to_all_extensions_even_with_use_captured_url ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T12:00:23.3860712Z tests/test_parishofardstraweast_recipe.py::ArdstrawEastRecipeTests::test_recipe_prints_latest_on_parishnews_page ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T12:00:23.3876934Z tests/test_parishofardstraweast_recipe.py::ArdstrawEastSkipNameTests::test_form_gdpr_privacy_and_parishioner_are_non_bulletin ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T12:00:23.3893066Z tests/test_parishofardstraweast_recipe.py::ArdstrawEastSkipNameTests::test_href_skip_list_blocks_form_and_keeps_july_article ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T12:00:23.4207949Z tests/test_parishofardstraweast_recipe.py::ArdstrawEastFreshnessTests::test_form_url_has_no_date_and_july_heading_is_stale ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T12:00:23.4224356Z tests/test_parishofmaghera_recipe.py::ParishOfMagheraRecipeTests::test_recipe_stacks_two_images_on_permanent_bulletin_page ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T12:00:23.4249702Z tests/test_patch_report.py::PatchReportTests::test_creates_report_when_missing ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T12:00:23.4285649Z tests/test_patch_report.py::PatchReportTests::test_patches_existing_failed_parish_to_downloaded ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T12:00:23.4304315Z tests/test_patch_report.py::PatchReportTests::test_reconcile_moves_inactive_failed_parishes_to_skipped ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T12:00:23.4327857Z tests/test_patch_report.py::PatchReportTests::test_stale_result_goes_to_stale_rejected_with_timestamp ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T12:00:23.4344200Z tests/test_pdf_compress.py::PdfCompressTests::test_ghostscript_cmd_downsamples_and_linearizes ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T12:00:23.4362373Z tests/test_pdf_compress.py::PdfCompressTests::test_missing_file_returns_false ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T12:00:23.4750609Z tests/test_pdf_compress.py::PdfCompressTests::test_two_page_reportlab_stays_valid ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T12:00:23.4770233Z tests/test_permanent_bulletin_fingerprints.py::test_same_url_same_size_changed_pdf_bytes_are_detectable ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T12:00:23.4787097Z tests/test_permanent_bulletin_fingerprints.py::test_identical_downloaded_pdf_has_same_fingerprint ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T12:00:23.4801323Z tests/test_permanent_bulletin_fingerprints.py::test_missing_file_does_not_produce_fingerprint ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T12:00:23.4995868Z tests/test_permanent_weekly_url_freshness.py::PermanentWeeklyUrlTests::test_current_masthead_overrides_old_wp_upload_directory ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T12:00:23.5330948Z tests/test_permanent_weekly_url_freshness.py::PermanentWeeklyUrlTests::test_outdated_masthead_does_not_override_old_wp_directory ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T12:00:23.5371036Z tests/test_permanent_weekly_url_freshness.py::PermanentWeeklyUrlTests::test_report_uses_proved_week_not_original_folder_year ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T12:00:23.5387871Z tests/test_pick_strategy.py::test_best_newsletter_link_index_picks_highest_number ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T12:00:23.5403998Z tests/test_pick_strategy.py::test_best_newsletter_link_index_bottom_tiebreak ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T12:00:23.5421007Z tests/test_pick_strategy.py::test_best_newsletter_link_index_portglenone_bulletins_folder ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T12:00:23.5729711Z tests/test_pick_strategy.py::test_best_scored_link_index_prefers_newer_slug_date ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T12:00:23.6043275Z tests/test_pick_strategy.py::test_best_scored_link_index_ignores_garbled_future_year_filename ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T12:00:23.6359224Z tests/test_pick_strategy.py::test_best_scored_link_index_ignores_two_digit_year_archive_slug ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T12:00:23.6671882Z tests/test_pick_strategy.py::test_best_scored_link_index_ignores_garbled_future_year_in_label_text ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T12:00:23.6690654Z tests/test_picker_challenge.py::PickerChallengeTests::test_empty_listing_keeps_pin ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T12:00:23.6709783Z tests/test_picker_challenge.py::PickerChallengeTests::test_equal_or_older_listing_keeps_pin ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T12:00:23.6727101Z tests/test_picker_challenge.py::PickerChallengeTests::test_far_ahead_listing_does_not_beat_pin ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T12:00:23.6744900Z tests/test_picker_challenge.py::PickerChallengeTests::test_newer_listing_beats_stale_pin ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T12:00:23.6762994Z tests/test_picker_challenge.py::PickerChallengeTests::test_next_sunday_on_the_list_does_not_replace_this_sunday ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T12:00:23.7069133Z tests/test_picker_challenge.py::PickerChallengeTests::test_undated_pin_beaten_by_this_week_listing ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T12:00:23.7086500Z tests/test_pipeline_modules.py::TextExtractTests::test_banner_only_page_is_sparse ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T12:00:23.7119602Z tests/test_pipeline_modules.py::TextExtractTests::test_extract_returns_none_for_empty_pdf ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T12:00:23.7136827Z tests/test_pipeline_modules.py::TextExtractTests::test_extract_returns_none_for_missing_file ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T12:00:23.7153450Z tests/test_pipeline_modules.py::ParishSplitterTests::test_split_finds_parish_sections ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T12:00:23.7169676Z tests/test_pipeline_modules.py::SiteHealthTests::test_hostname_from_url ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T12:00:23.7191369Z tests/test_pipeline_modules.py::SiteHealthTests::test_ok_resets_strikes ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T12:00:23.7209934Z tests/test_pipeline_modules.py::SiteHealthTests::test_probe_dns_localhost_ok ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T12:00:23.7231990Z tests/test_pipeline_modules.py::SiteHealthTests::test_record_probe_nxdomain_strikes ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T12:00:23.7258612Z tests/test_previous_sunday_schedule_ocr.py::test_previous_sunday_scanned_bulletin_can_prove_current_sunday_schedule ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T12:00:23.7285377Z tests/test_previous_sunday_schedule_ocr.py::test_previous_sunday_scan_without_target_schedule_stays_stale ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T12:00:23.7303692Z tests/test_previous_sunday_schedule_ocr.py::test_two_week_old_issue_is_not_accepted_by_schedule_ocr ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T12:00:23.7323339Z tests/test_previous_sunday_schedule_ocr.py::test_bulletin_dated_at_week_end_can_prove_target_sunday_schedule ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T12:00:23.7342946Z tests/test_previous_sunday_schedule_ocr.py::test_week_end_date_without_target_schedule_stays_rejected ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T12:00:23.7368686Z tests/test_previous_sunday_schedule_ocr.py::test_future_dated_weekly_issue_is_accepted_only_when_schedule_covers_target ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T12:00:23.7527704Z tests/test_previous_sunday_schedule_ocr.py::test_masthead_website_and_previous_issue_do_not_hide_current_schedule ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T12:00:23.7550956Z tests/test_priority_queue.py::OneParishDioceseTests::test_cloyne_is_not_fetched_in_every_diocese ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T12:00:23.7568021Z tests/test_priority_queue.py::PriorityQueueTests::test_escape_hatch_env_var_disables_priority_reordering ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T12:00:23.7586296Z tests/test_priority_queue.py::PriorityQueueTests::test_prioritise_keeps_unseen_parishes_in_original_order ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T12:00:23.7607016Z tests/test_priority_queue.py::PriorityQueueTests::test_prioritise_orders_highest_failures_then_alphabetical ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T12:00:23.7625498Z tests/test_raphoe_assets.py::RaphoeAssetsTests::test_drumholm_recipe_is_static_pdf ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T12:00:23.7640248Z tests/test_raphoe_assets.py::RaphoeAssetsTests::test_raphoe_bruckless_recipe_uses_cloud_folder ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T12:00:23.7659991Z tests/test_raphoe_assets.py::RaphoeAssetsTests::test_raphoe_contacts_file_contains_placeholder_entries ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T12:00:23.7675458Z tests/test_raphoe_assets.py::RaphoeAssetsTests::test_renamed_raphoe_evidence_file_is_structured ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T12:00:23.7691287Z tests/test_reader_count.py::test_page_counts_split_pdf_text_and_sparse_reader ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T12:00:23.7712804Z tests/test_reader_count.py::test_record_replaces_a_reread_and_summarises_the_week ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T12:00:23.7748269Z tests/test_reader_count.py::test_only_eight_weeks_are_kept ^[[32mPASSED^[[0m^[[33m        [ 74%]^[[0m
test	Run tests	2026-12-03T12:00:23.7765134Z tests/test_reader_count.py::test_diocese_from_mega_pdf_name ^[[32mPASSED^[[0m^[[33m       [ 74%]^[[0m
test	Run tests	2026-12-03T12:00:23.7784436Z tests/test_recipe_bom.py::test_kiltubrid_html_capture_is_visible_to_replay_and_fetcher ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-03T12:00:23.7800788Z tests/test_recipe_brain.py::test_mcn_camera_url_is_mcn_live ^[[32mPASSED^[[0m^[[33m       [ 74%]^[[0m
test	Run tests	2026-12-03T12:00:23.7817117Z tests/test_recipe_brain.py::test_mayo_listing_is_scrape_not_guid_pin ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-03T12:00:23.7833478Z tests/test_recipe_brain.py::test_theparishioner_listing_is_joomla_pdf ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-03T12:00:23.7849461Z tests/test_recipe_brain.py::test_arklow_homepage_date_is_in_brackets ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-03T12:00:23.7865467Z tests/test_recipe_brain.py::test_armagh_predicted_pdf_skips_listing_challenge ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-03T12:00:23.7881200Z tests/test_recipe_brain.py::test_adamstown_listing_stays_stale ^[[32mPASSED^[[0m^[[33m    [ 74%]^[[0m
test	Run tests	2026-12-03T12:00:23.7897150Z tests/test_recipe_brain.py::test_ashbourne_403_is_not_a_missing_file ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-03T12:00:23.7913218Z tests/test_recipe_brain.py::test_birr_bodyke_and_kerry_listings ^[[32mPASSED^[[0m^[[33m   [ 74%]^[[0m
test	Run tests	2026-12-03T12:00:23.7929200Z tests/test_recipe_brain.py::test_bree_and_booterstown_use_the_media_library ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-03T12:00:23.7946752Z tests/test_recipe_brain.py::test_listing_pdfs_proved_31_october ^[[32mPASSED^[[0m^[[33m   [ 74%]^[[0m
test	Run tests	2026-12-03T12:00:23.7962710Z tests/test_recipe_brain.py::test_churchmedia_is_api_newsletter ^[[32mPASSED^[[0m^[[33m    [ 74%]^[[0m
test	Run tests	2026-12-03T12:00:23.7978660Z tests/test_recipe_brain.py::test_churchservices_is_pointer_only ^[[32mPASSED^[[0m^[[33m   [ 75%]^[[0m
test	Run tests	2026-12-03T12:00:23.7994650Z tests/test_recipe_brain.py::test_current_newsletter_is_permanent_redirect ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T12:00:23.8013652Z tests/test_recipe_brain.py::test_unskip_permanent_redirect_disables_homepage_rescrape ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T12:00:23.8029877Z tests/test_recipe_brain.py::test_unknown_host_has_no_invented_hint ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T12:00:23.8046422Z tests/test_recipe_brain.py::test_cloyne_upload_is_the_forbidden_page_trick ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T12:00:23.8062742Z tests/test_recipe_brain.py::test_longford_pdf_folder_is_a_stored_step ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T12:00:23.8078565Z tests/test_recipe_brain.py::test_brain_steps_hold_the_hunt_lessons ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T12:00:23.8094593Z tests/test_recipe_brain.py::test_facebook_is_not_probed ^[[32mPASSED^[[0m^[[33m           [ 75%]^[[0m
test	Run tests	2026-12-03T12:00:23.8112569Z tests/test_recipe_brain.py::test_parish_site_gets_current_newsletter_and_wp_json_probes ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T12:00:23.8128532Z tests/test_recipe_brain.py::test_sunday_guess_includes_cloyne_and_longford_names ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T12:00:23.8147705Z tests/test_recipe_brain.py::test_bree_weekend_name_is_18_october_not_2018 ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T12:00:23.8165749Z tests/test_recipe_brain.py::test_bree_page_photo_is_this_sunday_once_the_week_rolls ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T12:00:23.8226113Z tests/test_recipe_brain.py::test_horeswood_thirtieth_sunday_is_25_october ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T12:00:23.8243674Z tests/test_recipe_brain.py::test_ferns_parish_weekend_file_is_this_sunday_not_2018 ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T12:00:23.8261493Z tests/test_recipe_brain.py::test_blanchardstown_iso_and_day_span_takes_sunday ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T12:00:23.8278251Z tests/test_recipe_brain.py::test_anspideal_irish_october_name_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T12:00:23.8294980Z tests/test_recipe_brain.py::test_anspideal_samhain_name_is_1_november ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T12:00:23.8606863Z tests/test_recipe_brain.py::test_salthill_october_page_name_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T12:00:23.8626627Z tests/test_recipe_brain.py::test_annagry_251025_in_the_2026_folder_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T12:00:23.8644468Z tests/test_recipe_brain.py::test_tawnawilly_dot_after_oct_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T12:00:23.8668414Z tests/test_recipe_brain.py::test_week_audit_stops_the_book_when_last_week_was_kept ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T12:00:23.8689472Z tests/test_recipe_brain.py::test_kilmyshall_october_name_keeps_the_th ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T12:00:23.8708977Z tests/test_recipe_brain.py::test_clonard_keeps_the_scan_on_or_before_this_sunday ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T12:00:23.8725603Z tests/test_recipe_brain.py::test_st_senan_glued_name_is_18_october_and_rolls ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T12:00:23.8743318Z tests/test_recipe_brain.py::test_remember_win_writes_parish_into_site_patterns ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T12:00:23.8763151Z tests/test_recipe_brain.py::test_scan_skips_aliases_and_does_not_unskip_without_proof ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T12:00:23.8779254Z tests/test_recipe_brain.py::test_missed_week_is_tried_again_and_facebook_stays_skipped ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T12:00:23.8795622Z tests/test_recipe_brain.py::test_recipe_is_inactive_missed_week_stays_runnable ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T12:00:23.8811803Z tests/test_recipe_brain.py::test_cookstown_html_bulletin_recipe_is_active ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T12:00:23.8829096Z tests/test_recipe_brain.py::test_undated_pdf_name_uses_the_date_inside_the_file ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T12:00:23.8846742Z tests/test_recipe_brain.py::test_saved_pdf_with_no_date_in_the_name_gets_the_heading_date ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T12:00:23.8863414Z tests/test_recipe_brain.py::test_front_page_date_does_not_need_the_word_newsletter ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T12:00:23.8879555Z tests/test_recipe_brain.py::test_do_not_reenable_keeps_the_recipe_skipped ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T12:00:23.9199247Z tests/test_recipe_dated_pins.py::DatedPinRatchetTests::test_no_new_dated_pins ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T12:00:23.9218207Z tests/test_recipe_health.py::test_recipe_paths_finds_recipes_in_diocese_subfolders ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T12:00:23.9239603Z tests/test_recipe_health.py::test_apply_dns_inactive_flags_checks_nested_recipes ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T12:00:23.9257054Z tests/test_recipe_timeouts.py::RecipeTimeoutTests::test_diagnosis_includes_budget_fields ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T12:00:23.9274041Z tests/test_recipe_timeouts.py::RecipeTimeoutTests::test_low_saved_total_timeout_is_not_used_alone ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T12:00:23.9290049Z tests/test_recipe_timeouts.py::RecipeTimeoutTests::test_observed_load_ms_still_wins_when_present ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T12:00:23.9307306Z tests/test_recipe_timeouts.py::RecipeTimeoutTests::test_timeout_field_derives_total_budget_not_60s_default ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T12:00:23.9616770Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_ballymoney_yy_mm_dd_filename_this_week_beats_last_week ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T12:00:23.9634225Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_bishops_pastoral_letter_is_non_bulletin ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T12:00:23.9951981Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_dd_mm_yy_dot_filename_outscores_yy_mm_dd_misreading ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T12:00:24.0121107Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_pdfemb_url_prefers_pdf_embedder_links ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T12:00:24.0138519Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_stacked_bulletin_image_urls_falls_back_for_lazy_loaded_images ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T12:00:24.0157548Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_stacked_bulletin_image_urls_keeps_dom_order ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T12:00:24.0177421Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_stacked_bulletin_image_urls_keeps_wix_1x_page_scans ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T12:00:24.0196299Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_stacked_bulletin_image_urls_supports_last_position ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T12:00:24.0212682Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_gdpr_pdf_is_non_bulletin ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T12:00:24.0292216Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_glenariffe_august_feast_outscores_july ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T12:00:24.0608530Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_godaddy_uuid_path_does_not_fake_a_date ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T12:00:24.0914273Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_kincasslagh_app_uploads_august_beats_july_yyyymmdd ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T12:00:24.1223121Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_newer_newsletter_scores_higher ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T12:00:24.1240907Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_newsletter_docx_is_bulletin ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T12:00:24.1404906Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_opaque_hash_does_not_inflate_bulletin_score ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T12:00:26.6464834Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_print_to_pdf_honours_skip_listing_nav ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T12:00:26.6656827Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_recent_undated_slug_outscores_old_dated_slug ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T12:00:26.6685520Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_auto_goto_start_url_before_click ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T12:00:26.6719094Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_crop_screenshot_step ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T12:00:31.6806485Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_html_step ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T12:00:33.6865367Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_image_stack_step ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T12:00:33.7253091Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_image_step ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T12:00:38.7342575Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_print_to_pdf_step ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T12:00:43.7431387Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_uses_recipe_timeout_field ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T12:00:43.8027678Z tests/test_replay_recipe_steps.py::TestNavigationWaitUntil::test_find_mdocs_pdf_urls_includes_mdocs_file_query ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T12:00:43.8643103Z tests/test_replay_recipe_steps.py::TestNavigationWaitUntil::test_find_mdocs_pdf_urls_prefers_newest_dated_pdf ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T12:00:43.8660780Z tests/test_replay_recipe_steps.py::TestNavigationWaitUntil::test_recipe_navigation_wait_until_reads_recipe_field ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T12:00:45.8727580Z tests/test_replay_recipe_steps.py::TestNavigationWaitUntil::test_replay_goto_uses_commit_when_recipe_requests_it ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T12:00:45.8747751Z tests/test_replay_timeouts.py::ReplayTimeoutTests::test_antrim_recipe_uses_host_profile_timeout_and_commit ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T12:00:45.8765156Z tests/test_replay_timeouts.py::ReplayTimeoutTests::test_recipe_explicit_navigation_overrides_host ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T12:00:45.8782615Z tests/test_replay_timeouts.py::ReplayTimeoutTests::test_recipe_timeout_ms_respected ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T12:00:45.8800703Z tests/test_replay_timeouts.py::ReplayTimeoutTests::test_start_url_from_goto_step ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T12:00:45.8993030Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_accepts_genuinely_current_long_html_bulletin ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T12:00:45.9023243Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_accepts_pdf_within_page_limit ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T12:00:45.9057061Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_rejects_and_deletes_pdf_over_page_limit ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T12:00:45.9407986Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_rejects_long_html_bulletin_with_previous_week_heading ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T12:00:45.9428380Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_unreadable_file_does_not_raise ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T12:00:45.9598269Z tests/test_report_alias_stale_conflict.py::test_canonical_stale_file_not_counted_again_as_undated_alias_success ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T12:00:45.9615508Z tests/test_report_alias_stale_conflict.py::test_current_dated_alias_not_erased_even_if_canonical_was_stale ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T12:00:45.9630202Z tests/test_report_alias_stale_conflict.py::test_unrelated_source_maintained_even_if_parish_alias ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T12:00:45.9649018Z tests/test_report_alias_stale_conflict.py::test_same_document_detected_across_google_drive_url_formats ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T12:00:45.9665504Z tests/test_report_alias_stale_conflict.py::test_unrelated_failed_canonical_does_not_suppress_alias_download ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T12:00:45.9976642Z tests/test_report_alias_stale_conflict.py::test_merged_reports_do_not_restore_undated_false_success ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T12:00:46.0141556Z tests/test_report_alias_stale_conflict.py::test_other_parish_untouched ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T12:00:46.0179674Z tests/test_report_error_pages.py::PdfErrorPageTests::test_502_and_500_internal_server_error_are_flagged ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T12:00:46.0208542Z tests/test_report_error_pages.py::PdfErrorPageTests::test_apache_503_service_unavailable_is_flagged ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T12:00:46.0237305Z tests/test_report_error_pages.py::PdfErrorPageTests::test_blank_no_text_pdf_is_not_flagged ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T12:00:46.0266119Z tests/test_report_error_pages.py::PdfErrorPageTests::test_collection_500_number_is_not_flagged ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T12:00:46.0293776Z tests/test_report_error_pages.py::PdfErrorPageTests::test_error_page_text_is_flagged ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T12:00:46.0329600Z tests/test_report_error_pages.py::PdfErrorPageTests::test_generate_report_routes_error_page_to_failed ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T12:00:46.0826644Z tests/test_report_error_pages.py::PdfErrorPageTests::test_ok_download_writes_proof_pdf_not_zip ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T12:00:46.0856734Z tests/test_report_error_pages.py::PdfErrorPageTests::test_real_short_bulletin_text_is_not_flagged ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T12:00:46.0885601Z tests/test_report_error_pages.py::PdfErrorPageTests::test_result_to_report_entry_routes_error_page_to_failed ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T12:00:46.0906437Z tests/test_report_error_pages.py::PdfErrorPageTests::test_unreadable_file_is_not_flagged ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T12:00:46.0924394Z tests/test_report_quality_directory.py::ReportQualityTests::test_directory_html_capture_rejected_for_major_dioceses ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T12:00:46.0942267Z tests/test_report_quality_directory.py::ReportQualityTests::test_future_edition_rejected_from_prior_sunday ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T12:00:46.0963070Z tests/test_report_quality_directory.py::ReportQualityTests::test_future_weekly_range_with_target_mass_schedule_is_kept ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T12:00:46.0980128Z tests/test_report_quality_directory.py::ReportQualityTests::test_historical_kincasslagh_pdf_is_not_counted_as_current ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T12:00:46.0996623Z tests/test_report_quality_directory.py::ReportQualityTests::test_real_downloadable_diocesan_pdf_is_not_blocked ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T12:00:46.1013288Z tests/test_report_quality_directory.py::ReportQualityTests::test_real_parish_news_article_is_not_blocked ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T12:00:46.1030045Z tests/test_report_quality_directory.py::ReportQualityTests::test_reclassify_without_counting_fake_as_success ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T12:00:46.1049234Z tests/test_report_quality_directory.py::ReportQualityTests::test_repeated_diocesan_safeguarding_pdf_rejected ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T12:00:46.1368235Z tests/test_report_quality_directory.py::ReportQualityTests::test_status_rejects_saved_false_successes_without_rewriting_report ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T12:00:46.1391233Z tests/test_retention.py::RetentionDryRunTests::test_dry_run_makes_no_changes ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T12:00:46.1413053Z tests/test_retention.py::RetentionOldFilesTests::test_default_policy_disables_archives ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T12:00:46.1436700Z tests/test_retention.py::RetentionOldFilesTests::test_mega_pdfs_never_deleted ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T12:00:46.1458458Z tests/test_retention.py::RetentionOldFilesTests::test_old_archives_deleted ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T12:00:46.1481263Z tests/test_retention.py::RetentionOldFilesTests::test_old_individual_pdfs_deleted_without_zip ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T12:00:46.1503570Z tests/test_retention.py::RetentionOldFilesTests::test_recent_pdfs_not_touched ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T12:00:46.1526719Z tests/test_retention.py::RetentionOldFilesTests::test_report_keys_present ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T12:00:46.1546628Z tests/test_retention.py::RetentionHardCapTests::test_default_policy_loaded_when_no_file ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T12:00:46.1570050Z tests/test_retention.py::RetentionHardCapTests::test_hard_cap_triggers_warning ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T12:00:46.1593502Z tests/test_retention.py::RetentionPolicyTests::test_custom_policy_respected ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T12:00:46.1612538Z tests/test_retention.py::RetentionWorkflowTests::test_harvest_workflow_has_no_disabled_pdf_cleanup ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T12:00:46.1631870Z tests/test_retention.py::RetentionWorkflowTests::test_workflow_does_not_auto_run_after_harvest ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T12:00:46.1651877Z tests/test_roslea_weekly_prediction.py::test_roslea_predicted_weekly_finds_verified_15_november_pdf ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T12:00:46.1673000Z tests/test_roslea_weekly_prediction.py::test_roslea_rolls_forward_to_next_sunday_without_manual_repin ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T12:00:46.1692567Z tests/test_saved_bulletin_dates.py::test_later_sunday_line_without_the_word_newsletter ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T12:00:46.1712465Z tests/test_saved_bulletin_dates.py::test_october_front_page_is_not_replaced_by_a_later_mass_time ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T12:00:46.1730503Z tests/test_saved_bulletin_dates.py::test_a_later_full_sunday_does_not_override_an_october_front_page ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T12:00:46.1748000Z tests/test_saved_bulletin_dates.py::test_death_date_is_not_the_issue_date ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T12:00:46.1809462Z tests/test_saved_bulletin_dates.py::test_thirty_second_sunday_and_2026_is_this_sunday ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T12:00:46.1828949Z tests/test_saved_bulletin_dates.py::test_thirty_second_sunday_with_no_year_stays_blank ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T12:00:46.1893391Z tests/test_saved_bulletin_dates.py::test_thirty_second_sunday_in_another_year_is_not_this_sunday ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T12:00:46.1920558Z tests/test_saved_bulletin_dates.py::test_row_url_fills_a_blank_pdf_when_the_parser_reads_this_week ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T12:00:46.1955575Z tests/test_saved_bulletin_dates.py::test_09_11_08_filename_is_not_this_sunday ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T12:00:46.1990549Z tests/test_saved_bulletin_dates.py::test_later_page_is_read_from_the_pdf_itself ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T12:00:46.2024020Z tests/test_saved_bulletin_dates.py::test_ocr_text_counts_only_inside_this_week ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T12:00:46.2053741Z tests/test_saved_bulletin_dates.py::test_missing_tesseract_leaves_a_photo_blank ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T12:00:46.2115906Z tests/test_saved_bulletin_dates.py::test_script_writes_only_a_date_inside_the_week ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T12:00:46.2592984Z tests/test_saved_bulletin_dates.py::test_blank_pdf_keeps_an_in_week_filename_and_not_09_11_08 ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T12:00:46.2619268Z tests/test_saved_bulletin_dates.py::test_in_week_url_is_kept_when_pdf_heading_is_empty ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T12:00:46.2641304Z tests/test_saved_bulletin_dates.py::test_october_front_page_this_week_url_uses_leftover_filename_win ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T12:00:46.2660216Z tests/test_saved_bulletin_dates.py::test_all_saints_front_page_this_week_url_stays_out ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T12:00:46.2674704Z tests/test_saved_bulletin_dates.py::test_irish_in_week_date_is_this_sunday ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T12:00:46.2691779Z tests/test_saved_bulletin_dates.py::test_irish_outside_week_is_not_this_sunday ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T12:00:46.2709156Z tests/test_saved_bulletin_dates.py::test_irish_death_line_is_not_the_issue_date ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T12:00:46.3026575Z tests/test_saved_bulletin_dates.py::test_blank_pdf_never_invents_harvest_sunday ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T12:00:46.3064341Z tests/test_saved_bulletin_dates.py::test_script_reads_a_pdf_from_current ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T12:00:46.3108929Z tests/test_saved_bulletin_dates.py::test_script_fills_report_downloaded_rows ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T12:00:46.4178204Z tests/test_scan_pasted_sites.py::test_missing_parish_gets_brain_probe_urls_and_saved_sunday_is_skipped ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T12:00:46.4201112Z tests/test_scoreboard.py::test_build_scoreboard_counts_and_watchlist ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T12:00:46.4224533Z tests/test_send_test_comms.py::SendTestCommsTests::test_back_room_fetches_fresh_parish_status ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T12:00:46.4240598Z tests/test_send_test_comms.py::SendTestCommsTests::test_ballinascreen_uses_wix_predictor_then_print_to_pdf ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T12:00:46.4270275Z tests/test_send_test_comms.py::SendTestCommsTests::test_c3_rate_limit_one_poller_locate_errors ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T12:00:46.4301900Z tests/test_send_test_comms.py::SendTestCommsTests::test_c4_dead_extension_symbols_removed ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T12:00:46.4319770Z tests/test_send_test_comms.py::SendTestCommsTests::test_dispatch_explains_404 ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T12:00:46.4349443Z tests/test_send_test_comms.py::SendTestCommsTests::test_failed_dispatch_is_not_treated_as_pending ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T12:00:46.4369723Z tests/test_send_test_comms.py::SendTestCommsTests::test_harvest_commits_parish_status_after_single_parish ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T12:00:46.4386651Z tests/test_send_test_comms.py::SendTestCommsTests::test_harvest_run_name_and_single_parish_queue ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T12:00:46.4409729Z tests/test_send_test_comms.py::SendTestCommsTests::test_harvest_yml_options_cover_every_recipe_folder ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T12:00:46.4442723Z tests/test_send_test_comms.py::SendTestCommsTests::test_manifest_bumped_for_extension_js ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T12:00:46.4461205Z tests/test_send_test_comms.py::SendTestCommsTests::test_poll_finishes_on_fresh_parish_status ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T12:00:46.4482424Z tests/test_send_test_comms.py::SendTestCommsTests::test_problems_console_queue_labels ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T12:00:46.4523539Z tests/test_send_test_comms.py::SendTestCommsTests::test_send_test_uses_saved_recipe_when_local_steps_incomplete ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T12:00:46.4540521Z tests/test_send_test_comms.py::SendTestCommsTests::test_stteresas_uses_wp_json_post_images ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T12:00:46.4558158Z tests/test_shared_bulletin_single_publication.py::test_one_shared_drive_bulletin_downloaded_once_with_coverage_retained ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T12:00:46.4575546Z tests/test_shared_bulletin_single_publication.py::test_shared_parish_same_drive_file_id_without_hash_collapses ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T12:00:46.4592901Z tests/test_shared_bulletin_single_publication.py::test_two_different_pdfs_from_shared_parish_are_never_silently_erased ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T12:00:46.4609857Z tests/test_shared_bulletin_single_publication.py::test_conflicting_hashes_veto_even_identical_permanent_url ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T12:00:46.4626993Z tests/test_shared_bulletin_single_publication.py::test_conflicting_issue_dates_veto_duplicate_even_same_drive_id ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T12:00:46.4646117Z tests/test_shared_bulletin_single_publication.py::test_identical_pdf_from_unrelated_parishes_is_not_automatically_collapsed ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T12:00:46.4663649Z tests/test_shared_bulletin_single_publication.py::test_alias_download_with_missing_canonical_is_flagged_not_invented ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T12:00:46.4680813Z tests/test_shared_bulletin_single_publication.py::test_previous_week_shared_metadata_does_not_survive_new_harvest ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T12:00:46.4699459Z tests/test_shared_bulletin_single_publication.py::test_parallel_diocese_reports_are_deduplicated_after_merge ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T12:00:46.4718358Z tests/test_since_6_nov_a.py::Since6NovRecipeTests::test_balally_uses_wp_json_not_a_pinned_pdf ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T12:00:46.4735905Z tests/test_since_6_nov_a.py::Since6NovRecipeTests::test_cappoquin_uses_wp_json_not_the_july_listing ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T12:00:46.4757752Z tests/test_since_6_nov_a.py::Since6NovRecipeTests::test_confey_pattern_keeps_both_full_pages ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T12:00:46.4777252Z tests/test_since_6_nov_a.py::Since6NovRecipeTests::test_confey_stacks_two_listing_images ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T12:00:46.4805411Z tests/test_site_builder.py::SiteBuilderTests::test_disabled_parishes_have_no_external_az_href ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T12:00:46.4823601Z tests/test_site_builder.py::SiteBuilderTests::test_mega_pdf_url_stamps_harvest_clock ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T12:00:46.4846861Z tests/test_site_builder.py::SiteBuilderTests::test_ocr_links_only_use_the_requested_bulletin_week ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T12:00:46.4936229Z tests/test_site_builder.py::SiteBuilderTests::test_run_writes_live_and_placeholder_pages ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T12:00:46.4955913Z tests/test_site_builder.py::SiteBuilderTests::test_short_ocr_filename_is_used_when_the_folder_name_is_longer ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T12:00:46.4976874Z tests/test_site_chrome.py::ScrollTopInnerBoxTests::test_scroll_top_js_watches_inner_pdf_and_ocr_boxes ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T12:00:46.4996400Z tests/test_site_discovery.py::DateTests::test_day_month_without_year_uses_harvest_year ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T12:00:46.5012711Z tests/test_site_discovery.py::DateTests::test_full_dates ^[[32mPASSED^[[0m^[[33m          [ 87%]^[[0m
test	Run tests	2026-12-03T12:00:46.5029589Z tests/test_site_discovery.py::DateTests::test_window_is_friday_to_saturday_after ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T12:00:46.5046899Z tests/test_site_discovery.py::EligibilityTests::test_placeholder_detection ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T12:00:46.5064693Z tests/test_site_discovery.py::EligibilityTests::test_shared_and_facebook_recipes_are_not_searched ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T12:00:46.5082598Z tests/test_site_discovery.py::EligibilityTests::test_social_and_directory_hosts_are_not_searched ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T12:00:46.5101112Z tests/test_site_discovery.py::LinkTests::test_bulletin_pages_are_same_site_only ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T12:00:46.5121061Z tests/test_site_discovery.py::LinkTests::test_document_candidates_skip_policies_and_logos ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T12:00:46.5140592Z tests/test_site_discovery.py::LinkTests::test_wordpress_upload_date_only_counts_for_named_newsletters ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T12:00:46.5165924Z tests/test_site_discovery.py::DiscoverTests::test_follows_newsletter_page_and_saves_this_weeks_pdf ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T12:00:46.5185622Z tests/test_site_discovery.py::DiscoverTests::test_last_weeks_file_only_means_no_file ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T12:00:46.5202327Z tests/test_site_discovery.py::DiscoverTests::test_never_searches_a_diocese_card ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T12:00:46.5261256Z tests/test_site_discovery.py::FetchEntrySkipTests::test_placeholder_without_file_is_skipped_not_failed ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T12:00:46.5315663Z tests/test_site_discovery.py::FetchEntrySkipTests::test_skipped_real_site_found_by_discovery ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T12:00:46.5350641Z tests/test_site_discovery.py::LatePickupTests::test_harvest_choice_names_match_harvest_yml ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T12:00:46.5369498Z tests/test_site_discovery.py::UploadFolderYearTests::test_december_folder_january_issue ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T12:00:46.5388351Z tests/test_site_discovery.py::UploadFolderYearTests::test_explicit_year_beats_an_old_upload_folder ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T12:00:46.5406534Z tests/test_site_discovery.py::UploadFolderYearTests::test_yearless_name_takes_the_upload_folder_year ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T12:00:46.5424593Z tests/test_site_discovery.py::BrainMemoryTests::test_memory_file_cannot_block_the_harvest_push ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T12:00:46.5448186Z tests/test_site_discovery.py::BrainMemoryTests::test_win_is_remembered_and_the_page_is_read_first_next_time ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T12:00:46.5502746Z tests/test_site_discovery.py::MeathHubRegressionTests::test_placeholder_on_a_diocesan_hub_still_gets_the_missed_week_probe ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T12:00:46.5552001Z tests/test_site_discovery.py::MeathHubRegressionTests::test_placeholder_without_file_is_skipped_not_failed ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T12:00:46.5605281Z tests/test_site_discovery.py::MeathHubRegressionTests::test_skipped_real_site_found_by_discovery ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T12:00:46.5888963Z tests/test_site_memory_generated.py::test_site_memory_js_matches_site_patterns ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T12:00:46.6326667Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_annagry_pdf_has_sidebar_gutter ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T12:00:46.6347709Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_annagry_vision_looks_smashed_irish_does_not ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T12:00:46.6371132Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_clean_column_read_beats_smashed_even_with_ordinals ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T12:00:46.6504130Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_column_gutter_finds_sidebar_not_midpage ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T12:00:46.6520896Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_irish_body_is_not_sparse ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T12:00:46.6583679Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_prefer_embedded_pages_restores_church_car_park ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T12:00:46.6748264Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_printed_column_rule_is_a_gutter ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T12:00:46.6773502Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_repair_leaves_born_digital_page ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T12:00:46.6860094Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_repair_replaces_smashed_image_page ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T12:00:46.6878211Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_scan_speckle_dropped_but_short_notices_kept ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T12:00:46.6899530Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_smashed_embedded_text_is_sent_to_vision ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T12:00:46.6917970Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_split_and_join_plain_page_markers ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T12:00:46.6964112Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_vision_page_cap_keeps_sparse_first ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T12:00:46.6985594Z tests/test_sparse_page_ocr.py::OcrTierOrderTests::test_all_embedded_sends_zero_pages_to_vision ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T12:00:46.7008259Z tests/test_sparse_page_ocr.py::OcrTierOrderTests::test_mixed_mega_sends_only_sparse_pages_to_vision ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T12:00:46.7027583Z tests/test_stagnesbelfast_bulletin_recipe.py::test_st_agnes_recipe_reenabled_for_html_bulletin ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T12:00:46.7043783Z tests/test_stagnesbelfast_bulletin_recipe.py::test_st_agnes_picks_current_15_nov_post_not_prior_sunday ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T12:00:46.7063417Z tests/test_stagnesbelfast_bulletin_recipe.py::test_st_agnes_picks_22_nov_when_published_without_manual_repin ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T12:00:46.7100153Z tests/test_stale_discovery_rescue.py::StaleDiscoveryRescueTests::test_no_scanner_row_keeps_stale_path ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-03T12:00:46.7135046Z tests/test_stale_discovery_rescue.py::StaleDiscoveryRescueTests::test_rescue_that_is_itself_stale_is_refused ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-03T12:00:46.7171115Z tests/test_stale_discovery_rescue.py::StaleDiscoveryRescueTests::test_scanner_file_replaces_stale_file ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-03T12:00:46.7403272Z tests/test_stale_mega_gate.py::ReclassifyStaleDownloadedTests::test_dated_last_week_url_leaves_downloaded ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-03T12:00:46.7537863Z tests/test_stale_mega_gate.py::BuildMegaStitchResultsTests::test_empty_url_old_heading_rejected_from_stitch ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-03T12:00:46.7675012Z tests/test_stale_mega_gate.py::BuildMegaStitchResultsTests::test_orphan_pdf_on_disk_is_not_stitched ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-03T12:00:46.7802941Z tests/test_stale_mega_gate.py::SafetyNetEmptyUrlTests::test_empty_url_with_old_pdf_heading_is_stale ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-03T12:00:46.7830795Z tests/test_status_missing_rows.py::StatusMissingRowTests::test_evidence_row_but_no_report_row_says_so ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-03T12:00:46.7856357Z tests/test_status_missing_rows.py::StatusMissingRowTests::test_shared_bulletin_alias_is_not_no_evidence ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-03T12:00:46.8527238Z tests/test_status_missing_rows.py::RepoRecipeEvidenceTests::test_every_active_recipe_has_an_evidence_row_or_is_a_shared_alias ^[[31mFAILED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-03T12:00:46.9030718Z tests/test_stitcher_junk_pages.py::StitcherJunkPageTests::test_error_page_excluded_but_real_page_kept ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-03T12:00:46.9549756Z tests/test_stitcher_junk_pages.py::StitcherJunkPageTests::test_first_november_left_out_and_irish_this_week_stays ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-03T12:00:47.0002391Z tests/test_stitcher_junk_pages.py::StitcherJunkPageTests::test_irish_bilingual_short_page_kept ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-03T12:00:47.0515220Z tests/test_stitcher_junk_pages.py::StitcherRepeatedPageTests::test_repeated_pages_of_one_parish_kept_once ^[[32mPASSED^[[0m^[[31m [ 90%]^[[0m
test	Run tests	2026-12-03T12:00:47.0536822Z tests/test_sunday_stitch_single_guard.py::test_sunday_stitch_uses_one_snapshot_and_one_guard ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-03T12:00:47.0558151Z tests/test_sunday_stitch_single_guard.py::test_blocked_stitch_preserves_candidate_without_approving_it_for_ocr ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-03T12:00:47.0580426Z tests/test_sunday_stitch_single_guard.py::test_matrix_slice_keeps_parish_pdfs_until_stitch_downloads_them ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-03T12:00:47.0612887Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_clean_ocr_line_keeps_real_ordinals ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-03T12:00:47.0681483Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_collapse_ardara_style_bulletin_dump ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-03T12:00:47.0927513Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_collapse_keeps_real_short_words ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-03T12:00:47.0961481Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_collapse_midword_splits_and_glyphs ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-03T12:00:47.1013713Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_collapse_ocr_spacing_fixes_letter_spaced_titles ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-03T12:00:47.1070214Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_extract_all_keeps_mixed_pages ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-03T12:00:47.1089722Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_pick_richer_keeps_boxed_notice ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-03T12:00:47.1106114Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_pick_richer_keeps_legible_extra_notices ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-03T12:00:47.1132489Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_pick_richer_rejects_longer_glyph_garbage ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-03T12:00:47.1180629Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_prefer_embedded_beats_incomplete_vision ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-03T12:00:47.1232313Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_sparse_page_keeps_vision ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-03T12:00:47.1252609Z tests/test_train_matching.py::ParishMatchingTests::test_background_js_does_not_auto_show_toolbar ^[[32mPASSED^[[0m^[[31m [ 91%]^[[0m
test	Run tests	2026-12-03T12:00:47.1271402Z tests/test_train_matching.py::ParishMatchingTests::test_background_normalizes_recipe_to_single_terminal_url ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-03T12:00:47.1289969Z tests/test_train_matching.py::ParishMatchingTests::test_build_mark_step_validates_http_and_supported_actions ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-03T12:00:47.1336203Z tests/test_train_matching.py::ParishMatchingTests::test_build_parish_header_pdf_sets_new_window_for_website_link ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-03T12:00:47.1358279Z tests/test_train_matching.py::ParishMatchingTests::test_bulletin_page_limit_constant ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-03T12:00:47.1376800Z tests/test_train_matching.py::ParishMatchingTests::test_click_tracker_script_is_invisible_and_records_clicks ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-03T12:00:47.1413022Z tests/test_train_matching.py::ParishMatchingTests::test_content_js_auto_shows_toolbar_on_training_bindings ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-03T12:00:47.1434717Z tests/test_train_matching.py::ParishMatchingTests::test_deploy_pages_builds_extension_update_assets ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-03T12:00:47.1470557Z tests/test_train_matching.py::ParishMatchingTests::test_extension_manifest_and_toolbar_are_present ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-03T12:00:47.1489760Z tests/test_train_matching.py::ParishMatchingTests::test_extension_version_bump_workflow_configuration ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-03T12:00:47.1512720Z tests/test_train_matching.py::ParishMatchingTests::test_harvest_workflow_runs_tests_before_harvester ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-03T12:00:47.1534370Z tests/test_train_matching.py::ParishMatchingTests::test_main_deletes_single_pdfs_after_diocese_mega ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-03T12:00:47.1560487Z tests/test_train_matching.py::ParishMatchingTests::test_match_parish_handles_common_name_variants ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-03T12:00:47.1583400Z tests/test_train_matching.py::ParishMatchingTests::test_match_parish_ignores_nested_parenthetical_parts ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-03T12:00:47.1603511Z tests/test_train_matching.py::ParishMatchingTests::test_match_parish_mismatch_error_lists_detected_parishes ^[[32mPASSED^[[0m^[[31m [ 92%]^[[0m
test	Run tests	2026-12-03T12:00:47.1624059Z tests/test_train_matching.py::ParishMatchingTests::test_ocr_bulletin_workflow_configuration ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-03T12:00:47.1645138Z tests/test_train_matching.py::ParishMatchingTests::test_ocr_convert_beautifying_markup ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-03T12:00:47.1667547Z tests/test_train_matching.py::ParishMatchingTests::test_ocr_convert_provider_fallback_order ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-03T12:00:47.2206880Z tests/test_train_matching.py::ParishMatchingTests::test_ocr_staging_rejects_old_index_and_accepts_matching_pair ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-03T12:00:47.2232905Z tests/test_train_matching.py::ParishMatchingTests::test_operator_console_hides_wizard_and_uses_directory_details ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-03T12:00:47.2278897Z tests/test_train_matching.py::ParishMatchingTests::test_parish_header_has_new_window_link ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-03T12:00:47.2301946Z tests/test_train_matching.py::ParishMatchingTests::test_parse_evidence_file_handles_header_and_url_format_variants ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-03T12:00:47.2324360Z tests/test_train_matching.py::ParishMatchingTests::test_popup_version_and_diagnostics_controls_exist ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-03T12:00:47.2829715Z tests/test_train_matching.py::ParishMatchingTests::test_problematic_real_world_parishes_match_from_repository_file ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-03T12:00:47.2874836Z tests/test_train_matching.py::ParishMatchingTests::test_seven_orphan_evidence_keys_and_alias_skips ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-03T12:00:47.3608591Z tests/test_train_matching.py::ParishMatchingTests::test_stitch_mega_pdf_includes_long_bulletin_with_fresh_heading ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-03T12:00:47.4097544Z tests/test_train_matching.py::ParishMatchingTests::test_stitch_mega_pdf_skips_oversized_bulletins ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-03T12:00:47.4117127Z tests/test_train_matching.py::ParishMatchingTests::test_train_auto_shows_toolbar_via_postmessage ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-03T12:00:47.4137717Z tests/test_train_matching.py::ParishMatchingTests::test_training_uses_persistent_context_with_extension_args ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-03T12:00:47.4160922Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_candidate_score_current_week_beats_undated ^[[32mPASSED^[[0m^[[31m [ 93%]^[[0m
test	Run tests	2026-12-03T12:00:47.4179723Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_candidate_score_may3_over_apr26_realistic_urls ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-03T12:00:47.4199763Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_candidate_score_prefers_target_week_over_older ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-03T12:00:47.4220016Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_candidate_score_stale_dates_ranked_below_undated ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-03T12:00:47.4239914Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_candidate_date_combines_parsers ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-03T12:00:47.4258595Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_ddmmyyyy ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-03T12:00:47.4277220Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_iso_format ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-03T12:00:47.4295830Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_iso_nodash ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-03T12:00:47.4315906Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_month_abbrev_trailing_dot ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-03T12:00:47.4334511Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_ordinal ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-03T12:00:47.4353305Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_plain_dash ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-03T12:00:47.4372528Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_spaces ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-03T12:00:47.4392700Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_underscore ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-03T12:00:47.4409908Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_weekend_yyyymmdddd ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-03T12:00:47.4429762Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_wix_split_year ^[[32mPASSED^[[0m^[[31m [ 94%]^[[0m
test	Run tests	2026-12-03T12:00:47.4450917Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_year_monthname_day_glued ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-03T12:00:47.4470951Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_rewrite_date_url_preserves_ordinal_slug ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-03T12:00:47.4491369Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_rewrite_date_url_wix_slug_across_years ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-03T12:00:47.4526558Z tests/test_train_matching.py::ToolbarImprovementsTests::test_chrome_interstitial_detection ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-03T12:00:47.4552963Z tests/test_train_matching.py::ToolbarImprovementsTests::test_chrome_storage_guarded_in_main_world ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-03T12:00:47.4580765Z tests/test_train_matching.py::ToolbarImprovementsTests::test_dock_button ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-03T12:00:47.4610777Z tests/test_train_matching.py::ToolbarImprovementsTests::test_drag_clamp ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-03T12:00:47.4638756Z tests/test_train_matching.py::ToolbarImprovementsTests::test_interstitial_result_list_scrollable ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-03T12:00:47.4668136Z tests/test_train_matching.py::ToolbarImprovementsTests::test_no_bulletin_button ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-03T12:00:47.4696142Z tests/test_train_matching.py::ToolbarImprovementsTests::test_no_bulletin_train_handler ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-03T12:00:47.4722435Z tests/test_train_matching.py::ToolbarImprovementsTests::test_pick_newest_recommended_label ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-03T12:00:47.4753462Z tests/test_train_matching.py::ToolbarImprovementsTests::test_scroll_container_declared_before_use ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-03T12:00:47.4781701Z tests/test_train_matching.py::ToolbarImprovementsTests::test_toolbar_max_height_set ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-03T12:00:47.4811029Z tests/test_train_matching.py::ToolbarImprovementsTests::test_toolbar_scroll_container ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-03T12:00:47.4837715Z tests/test_train_matching.py::PickImageModeTests::test_pick_image_button_in_wizard ^[[32mPASSED^[[0m^[[31m [ 95%]^[[0m
test	Run tests	2026-12-03T12:00:47.4863876Z tests/test_train_matching.py::PickImageModeTests::test_pick_image_cleans_up_on_close ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-03T12:00:47.4891072Z tests/test_train_matching.py::PickImageModeTests::test_pick_image_confirmation ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-03T12:00:47.4917293Z tests/test_train_matching.py::PickImageModeTests::test_pick_image_mode_exists ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-03T12:00:47.4946692Z tests/test_train_matching.py::DeadUrlTests::test_bare_timeout_not_in_dead_url_errors ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-03T12:00:47.4975941Z tests/test_train_matching.py::DeadUrlTests::test_dead_page_overlay_removed ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-03T12:00:47.5005062Z tests/test_train_matching.py::DeadUrlTests::test_dead_url_handler_in_mark_download ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-03T12:00:47.5028843Z tests/test_train_matching.py::DeadUrlTests::test_train_catches_navigation_errors ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-03T12:00:47.5071840Z tests/test_train_matching.py::DeadUrlTests::test_train_writes_dead_recipe ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-03T12:00:47.5100098Z tests/test_train_matching.py::WixViewerTests::test_wix_download_instruction_correct ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-03T12:00:47.5125094Z tests/test_train_matching.py::WixViewerTests::test_wix_url_extraction ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-03T12:00:47.5151109Z tests/test_train_matching.py::WixViewerTests::test_wix_viewer_detected ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-03T12:00:47.5178153Z tests/test_train_matching.py::WixViewerTests::test_wix_viewer_type_in_detect ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-03T12:00:47.5197866Z tests/test_train_matching.py::BlobUrlTests::test_blob_url_not_saved_to_recipe ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-03T12:00:47.5217377Z tests/test_train_matching.py::BlobUrlTests::test_blob_url_rejected ^[[32mPASSED^[[0m^[[31m [ 96%]^[[0m
test	Run tests	2026-12-03T12:00:47.5236759Z tests/test_train_matching.py::BlobUrlTests::test_blob_url_substitution ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-03T12:00:47.5256858Z tests/test_train_matching.py::BlobUrlTests::test_network_request_monitor ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-03T12:00:47.5278652Z tests/test_train_matching.py::BlobUrlTests::test_response_monitor_for_pdf_content_type ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-03T12:00:47.5303187Z tests/test_train_matching.py::BulletinDateRankingTests::test_bulletin_date_sort_fn_exists ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-03T12:00:47.5328665Z tests/test_train_matching.py::BulletinDateRankingTests::test_date_badge_shown_in_picker ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-03T12:00:47.5355584Z tests/test_train_matching.py::BulletinDateRankingTests::test_date_first_sort_not_position_sort ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-03T12:00:47.5381947Z tests/test_train_matching.py::BulletinDateRankingTests::test_dom_idx_stored_in_scored ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-03T12:00:47.5408042Z tests/test_train_matching.py::BulletinDateRankingTests::test_get_display_date_helper_exists ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-03T12:00:47.5434874Z tests/test_train_matching.py::BulletinDateRankingTests::test_inverted_position_tiebreaker ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-03T12:00:47.5487980Z tests/test_train_matching.py::BulletinDateRankingTests::test_named_bulletins_handled ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-03T12:00:47.5515882Z tests/test_train_matching.py::BulletinDateRankingTests::test_reversed_page_warning ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-03T12:00:47.5541066Z tests/test_train_matching.py::BulletinDateRankingTests::test_this_week_candidate_highlight ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-03T12:00:47.5571144Z tests/test_train_matching.py::BulletinDateRankingTests::test_undated_links_separated ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-03T12:00:47.5783595Z tests/test_unskip_missed_week_batch1.py::UnskipMissedWeekBatch1Tests::test_batch_is_active_and_runnable ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-03T12:00:47.5813252Z tests/test_viewer_rules.py::ViewerRulesTests::test_diocese_and_parish_shells_write_locked_boxes ^[[32mPASSED^[[0m^[[31m [ 97%]^[[0m
test	Run tests	2026-12-03T12:00:47.5836986Z tests/test_viewer_rules.py::ViewerRulesTests::test_viewer_js_locks_sizes_and_reports_load ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-03T12:00:47.5908483Z tests/test_vision_reader_limits.py::test_pages_read_before_a_reader_runs_out_are_kept ^[[31mFAILED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-03T12:00:47.5963155Z tests/test_vision_reader_limits.py::test_a_page_read_before_is_not_sent_again ^[[31mFAILED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-03T12:00:47.6012695Z tests/test_vision_reader_limits.py::test_saved_plain_ocr_is_upgraded_by_an_ai_reader_but_reused_when_none_left ^[[31mFAILED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-03T12:00:47.6584223Z tests/test_vision_reader_limits.py::test_unread_page_keeps_its_pdf_text ^[[31mFAILED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-03T12:00:47.6584786Z 
test	Run tests	2026-12-03T12:00:47.6585050Z =================================== FAILURES ===================================
test	Run tests	2026-12-03T12:00:47.6585864Z ^[[31m^[[1m_ RepoRecipeEvidenceTests.test_every_active_recipe_has_an_evidence_row_or_is_a_shared_alias _^[[0m
test	Run tests	2026-12-03T12:00:47.6586789Z ^[[1m^[[31mtests/test_status_missing_rows.py^[[0m:83: in test_every_active_recipe_has_an_evidence_row_or_is_a_shared_alias
test	Run tests	2026-12-03T12:00:47.6587405Z     self.assertEqual(orphans, [])
test	Run tests	2026-12-03T12:00:47.6588323Z ^[[1m^[[31mE   AssertionError: Lists differ: ['cloghanbanagherparish'] != []^[[0m
test	Run tests	2026-12-03T12:00:47.6589131Z ^[[1m^[[31mE   ^[[0m
test	Run tests	2026-12-03T12:00:47.6589777Z ^[[1m^[[31mE   First list contains 1 additional elements.^[[0m
test	Run tests	2026-12-03T12:00:47.6590497Z ^[[1m^[[31mE   First extra element 0:^[[0m
test	Run tests	2026-12-03T12:00:47.6591126Z ^[[1m^[[31mE   'cloghanbanagherparish'^[[0m
test	Run tests	2026-12-03T12:00:47.6591642Z ^[[1m^[[31mE   ^[[0m
test	Run tests	2026-12-03T12:00:47.6592484Z ^[[1m^[[31mE   - ['cloghanbanagherparish']^[[0m
test	Run tests	2026-12-03T12:00:47.6593081Z ^[[1m^[[31mE   + []^[[0m
test	Run tests	2026-12-03T12:00:47.6593980Z ^[[31m^[[1m______________ test_pages_read_before_a_reader_runs_out_are_kept _______________^[[0m
test	Run tests	2026-12-03T12:00:47.6595363Z ^[[1m^[[31mtests/test_vision_reader_limits.py^[[0m:44: in test_pages_read_before_a_reader_runs_out_are_kept
test	Run tests	2026-12-03T12:00:47.6596463Z     assert [p[0] for p in pages] == ["Groq line"] * 3 + ["OCR.space line"] * 2
test	Run tests	2026-12-03T12:00:47.6598340Z ^[[1m^[[31mE   AssertionError: assert ['text', 'Groq line', 'Groq line', 'Groq line', 'OCR.space line'] == ['Groq line', 'Groq line', 'Groq line', 'OCR.space line', 'OCR.space line']^[[0m
test	Run tests	2026-12-03T12:00:47.6599602Z ^[[1m^[[31mE     ^[[0m
test	Run tests	2026-12-03T12:00:47.6600213Z ^[[1m^[[31mE     At index 0 diff: 'text' != 'Groq line'^[[0m
test	Run tests	2026-12-03T12:00:47.6600781Z ^[[1m^[[31mE     ^[[0m
test	Run tests	2026-12-03T12:00:47.6601235Z ^[[1m^[[31mE     Full diff:^[[0m
test	Run tests	2026-12-03T12:00:47.6601706Z ^[[1m^[[31mE       [^[[0m
test	Run tests	2026-12-03T12:00:47.6602414Z ^[[1m^[[31mE     +     'text',^[[0m
test	Run tests	2026-12-03T12:00:47.6603021Z ^[[1m^[[31mE           'Groq line',^[[0m
test	Run tests	2026-12-03T12:00:47.6603603Z ^[[1m^[[31mE           'Groq line',^[[0m
test	Run tests	2026-12-03T12:00:47.6604176Z ^[[1m^[[31mE           'Groq line',^[[0m
test	Run tests	2026-12-03T12:00:47.6604775Z ^[[1m^[[31mE           'OCR.space line',^[[0m
test	Run tests	2026-12-03T12:00:47.6605818Z ^[[1m^[[31mE     -     'OCR.space line',^[[0m
test	Run tests	2026-12-03T12:00:47.6606350Z ^[[1m^[[31mE       ]^[[0m
test	Run tests	2026-12-03T12:00:47.6607045Z ----------------------------- Captured stdout call -----------------------------
test	Run tests	2026-12-03T12:00:47.6607850Z   Page 1/5: saved read from Groq (no request sent)
test	Run tests	2026-12-03T12:00:47.6633088Z ##[warning]Groq OCR failed (RuntimeError: Limit 200000 tokens per day (TPD)).
test	Run tests	2026-12-03T12:00:47.6642934Z ##[notice]groq switched off for the rest of this OCR run (RuntimeError).
test	Run tests	2026-12-03T12:00:47.6645196Z ^[[31m^[[1m__________________ test_a_page_read_before_is_not_sent_again ___________________^[[0m
test	Run tests	2026-12-03T12:00:47.6646573Z ^[[1m^[[31mtests/test_vision_reader_limits.py^[[0m:55: in test_a_page_read_before_is_not_sent_again
test	Run tests	2026-12-03T12:00:47.6647454Z     assert calls == {"Gemini fallback (m)": 2}
test	Run tests	2026-12-03T12:00:47.6648373Z ^[[1m^[[31mE   AssertionError: assert {} == {'Gemini fallback (m)': 2}^[[0m
test	Run tests	2026-12-03T12:00:47.6649072Z ^[[1m^[[31mE     ^[[0m
test	Run tests	2026-12-03T12:00:47.6649647Z ^[[1m^[[31mE     Right contains 1 more item:^[[0m
test	Run tests	2026-12-03T12:00:47.6650332Z ^[[1m^[[31mE     {'Gemini fallback (m)': 2}^[[0m
test	Run tests	2026-12-03T12:00:47.6650866Z ^[[1m^[[31mE     ^[[0m
test	Run tests	2026-12-03T12:00:47.6651312Z ^[[1m^[[31mE     Full diff:^[[0m
test	Run tests	2026-12-03T12:00:47.6651796Z ^[[1m^[[31mE     + {}^[[0m
test	Run tests	2026-12-03T12:00:47.6652762Z ^[[1m^[[31mE     - {^[[0m
test	Run tests	2026-12-03T12:00:47.6653352Z ^[[1m^[[31mE     -     'Gemini fallback (m)': 2,^[[0m
test	Run tests	2026-12-03T12:00:47.6653924Z ^[[1m^[[31mE     - }^[[0m
test	Run tests	2026-12-03T12:00:47.6654607Z ----------------------------- Captured stdout call -----------------------------
test	Run tests	2026-12-03T12:00:47.6655363Z   Page 1/2: saved read from Groq (no request sent)
test	Run tests	2026-12-03T12:00:47.6656092Z   Page 2/2: saved read from Groq (no request sent)
test	Run tests	2026-12-03T12:00:47.6656722Z   Page 1/2: saved read from Groq (no request sent)
test	Run tests	2026-12-03T12:00:47.6657337Z   Page 2/2: saved read from Groq (no request sent)
test	Run tests	2026-12-03T12:00:47.6658426Z ^[[31m^[[1m__ test_saved_plain_ocr_is_upgraded_by_an_ai_reader_but_reused_when_none_left __^[[0m
test	Run tests	2026-12-03T12:00:47.6660079Z ^[[1m^[[31mtests/test_vision_reader_limits.py^[[0m:70: in test_saved_plain_ocr_is_upgraded_by_an_ai_reader_but_reused_when_none_left
test	Run tests	2026-12-03T12:00:47.6661105Z     assert calls == {"OCR.space": 1}
test	Run tests	2026-12-03T12:00:47.6661873Z ^[[1m^[[31mE   AssertionError: assert {} == {'OCR.space': 1}^[[0m
test	Run tests	2026-12-03T12:00:47.6662696Z ^[[1m^[[31mE     ^[[0m
test	Run tests	2026-12-03T12:00:47.6663265Z ^[[1m^[[31mE     Right contains 1 more item:^[[0m
test	Run tests	2026-12-03T12:00:47.6663902Z ^[[1m^[[31mE     {'OCR.space': 1}^[[0m
test	Run tests	2026-12-03T12:00:47.6664400Z ^[[1m^[[31mE     ^[[0m
test	Run tests	2026-12-03T12:00:47.6664839Z ^[[1m^[[31mE     Full diff:^[[0m
test	Run tests	2026-12-03T12:00:47.6665312Z ^[[1m^[[31mE     + {}^[[0m
test	Run tests	2026-12-03T12:00:47.6665759Z ^[[1m^[[31mE     - {^[[0m
test	Run tests	2026-12-03T12:00:47.6666290Z ^[[1m^[[31mE     -     'OCR.space': 1,^[[0m
test	Run tests	2026-12-03T12:00:47.6666805Z ^[[1m^[[31mE     - }^[[0m
test	Run tests	2026-12-03T12:00:47.6667493Z ----------------------------- Captured stdout call -----------------------------
test	Run tests	2026-12-03T12:00:47.6668235Z   Page 1/1: saved read from Groq (no request sent)
test	Run tests	2026-12-03T12:00:47.6668860Z   Page 1/1: saved read from Groq (no request sent)
test	Run tests	2026-12-03T12:00:47.6669888Z ^[[31m^[[1m_____________________ test_unread_page_keeps_its_pdf_text ______________________^[[0m
test	Run tests	2026-12-03T12:00:47.6671146Z ^[[1m^[[31mtests/test_vision_reader_limits.py^[[0m:81: in test_unread_page_keeps_its_pdf_text
test	Run tests	2026-12-03T12:00:47.6671965Z     assert (pages, top) == (None, None)
test	Run tests	2026-12-03T12:00:47.6673256Z ^[[1m^[[31mE   AssertionError: assert ([['text'], ['Groq line']], 'Saved read (Groq)') == (None, None)^[[0m
test	Run tests	2026-12-03T12:00:47.6674098Z ^[[1m^[[31mE     ^[[0m
test	Run tests	2026-12-03T12:00:47.6674787Z ^[[1m^[[31mE     At index 0 diff: [['text'], ['Groq line']] != None^[[0m
test	Run tests	2026-12-03T12:00:47.6675421Z ^[[1m^[[31mE     ^[[0m
test	Run tests	2026-12-03T12:00:47.6675868Z ^[[1m^[[31mE     Full diff:^[[0m
test	Run tests	2026-12-03T12:00:47.6676343Z ^[[1m^[[31mE       (^[[0m
test	Run tests	2026-12-03T12:00:47.6676833Z ^[[1m^[[31mE     -     None,^[[0m
test	Run tests	2026-12-03T12:00:47.6677373Z ^[[1m^[[31mE     -     None,^[[0m
test	Run tests	2026-12-03T12:00:47.6677855Z ^[[1m^[[31mE     +     [^[[0m
test	Run tests	2026-12-03T12:00:47.6678565Z ^[[1m^[[31mE     +         [^[[0m
test	Run tests	2026-12-03T12:00:47.6679132Z ^[[1m^[[31mE     +             'text',^[[0m
test	Run tests	2026-12-03T12:00:47.6679701Z ^[[1m^[[31mE     +         ],^[[0m
test	Run tests	2026-12-03T12:00:47.6680217Z ^[[1m^[[31mE     +         [^[[0m
test	Run tests	2026-12-03T12:00:47.6680803Z ^[[1m^[[31mE     +             'Groq line',^[[0m
test	Run tests	2026-12-03T12:00:47.6681395Z ^[[1m^[[31mE     +         ],^[[0m
test	Run tests	2026-12-03T12:00:47.6681879Z ^[[1m^[[31mE     +     ],^[[0m
test	Run tests	2026-12-03T12:00:47.6682656Z ^[[1m^[[31mE     +     'Saved read (Groq)',^[[0m
test	Run tests	2026-12-03T12:00:47.6683208Z ^[[1m^[[31mE       )^[[0m
test	Run tests	2026-12-03T12:00:47.6683893Z ----------------------------- Captured stdout call -----------------------------
test	Run tests	2026-12-03T12:00:47.6684641Z   Page 1/2: saved read from Groq (no request sent)
test	Run tests	2026-12-03T12:00:47.6685272Z   Page 2/2: saved read from Groq (no request sent)
test	Run tests	2026-12-03T12:00:47.6686188Z ^[[33m=============================== warnings summary ===============================^[[0m
test	Run tests	2026-12-03T12:00:47.6687325Z ../../../../../opt/hostedtoolcache/Python/3.12.16/x64/lib/python3.12/site-packages/fitz/__init__.py:17
test	Run tests	2026-12-03T12:00:47.6689296Z   /opt/hostedtoolcache/Python/3.12.16/x64/lib/python3.12/site-packages/fitz/__init__.py:17: FutureWarning: The `fitz` API is deprecated and will be removed in future. Use `import pymupdf` instead.
test	Run tests	2026-12-03T12:00:47.6690909Z     warnings.warn(
test	Run tests	2026-12-03T12:00:47.6691163Z 
test	Run tests	2026-12-03T12:00:47.6691643Z -- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
test	Run tests	2026-12-03T12:00:47.6692923Z ^[[36m^[[1m=========================== short test summary info ============================^[[0m
test	Run tests	2026-12-03T12:00:47.6695770Z ^[[31mFAILED^[[0m tests/test_status_missing_rows.py::^[[1mRepoRecipeEvidenceTests::test_every_active_recipe_has_an_evidence_row_or_is_a_shared_alias^[[0m - AssertionError: Lists differ: ['cloghanbanagherparish'] != []
test	Run tests	2026-12-03T12:00:47.6697181Z 
test	Run tests	2026-12-03T12:00:47.6697460Z First list contains 1 additional elements.
test	Run tests	2026-12-03T12:00:47.6697992Z First extra element 0:
test	Run tests	2026-12-03T12:00:47.6698431Z 'cloghanbanagherparish'
test	Run tests	2026-12-03T12:00:47.6698695Z 
test	Run tests	2026-12-03T12:00:47.6698893Z - ['cloghanbanagherparish']
test	Run tests	2026-12-03T12:00:47.6699316Z + []
test	Run tests	2026-12-03T12:00:47.6701833Z ^[[31mFAILED^[[0m tests/test_vision_reader_limits.py::^[[1mtest_pages_read_before_a_reader_runs_out_are_kept^[[0m - AssertionError: assert ['text', 'Groq line', 'Groq line', 'Groq line', 'OCR.space line'] == ['Groq line', 'Groq line', 'Groq line', 'OCR.space line', 'OCR.space line']
test	Run tests	2026-12-03T12:00:47.6703776Z   
test	Run tests	2026-12-03T12:00:47.6704175Z   At index 0 diff: 'text' != 'Groq line'
test	Run tests	2026-12-03T12:00:47.6704623Z   
test	Run tests	2026-12-03T12:00:47.6704930Z   Full diff:
test	Run tests	2026-12-03T12:00:47.6705258Z     [
test	Run tests	2026-12-03T12:00:47.6705584Z   +     'text',
test	Run tests	2026-12-03T12:00:47.6705937Z         'Groq line',
test	Run tests	2026-12-03T12:00:47.6706303Z         'Groq line',
test	Run tests	2026-12-03T12:00:47.6706671Z         'Groq line',
test	Run tests	2026-12-03T12:00:47.6707044Z         'OCR.space line',
test	Run tests	2026-12-03T12:00:47.6707450Z   -     'OCR.space line',
test	Run tests	2026-12-03T12:00:47.6707846Z     ]
test	Run tests	2026-12-03T12:00:47.6709411Z ^[[31mFAILED^[[0m tests/test_vision_reader_limits.py::^[[1mtest_a_page_read_before_is_not_sent_again^[[0m - AssertionError: assert {} == {'Gemini fallback (m)': 2}
test	Run tests	2026-12-03T12:00:47.6710543Z   
test	Run tests	2026-12-03T12:00:47.6710877Z   Right contains 1 more item:
test	Run tests	2026-12-03T12:00:47.6711325Z   {'Gemini fallback (m)': 2}
test	Run tests	2026-12-03T12:00:47.6711732Z   
test	Run tests	2026-12-03T12:00:47.6712040Z   Full diff:
test	Run tests	2026-12-03T12:00:47.6712594Z   + {}
test	Run tests	2026-12-03T12:00:47.6712917Z   - {
test	Run tests	2026-12-03T12:00:47.6713286Z   -     'Gemini fallback (m)': 2,
test	Run tests	2026-12-03T12:00:47.6713715Z   - }
test	Run tests	2026-12-03T12:00:47.6714483Z ^[[31mFAILED^[[0m tests/test_vision_reader_limits.py::^[[1mtest_saved_plain_ocr_is_upgraded_by_an_ai_reader_but_reused_when_none_left^[[0m - AssertionError: assert {} == {'OCR.space': 1}
test	Run tests	2026-12-03T12:00:47.6714979Z   
test	Run tests	2026-12-03T12:00:47.6715129Z   Right contains 1 more item:
test	Run tests	2026-12-03T12:00:47.6715323Z   {'OCR.space': 1}
test	Run tests	2026-12-03T12:00:47.6715475Z   
test	Run tests	2026-12-03T12:00:47.6715612Z   Full diff:
test	Run tests	2026-12-03T12:00:47.6715896Z   + {}
test	Run tests	2026-12-03T12:00:47.6716032Z   - {
test	Run tests	2026-12-03T12:00:47.6716180Z   -     'OCR.space': 1,
test	Run tests	2026-12-03T12:00:47.6716342Z   - }
test	Run tests	2026-12-03T12:00:47.6717010Z ^[[31mFAILED^[[0m tests/test_vision_reader_limits.py::^[[1mtest_unread_page_keeps_its_pdf_text^[[0m - AssertionError: assert ([['text'], ['Groq line']], 'Saved read (Groq)') == (None, None)
test	Run tests	2026-12-03T12:00:47.6717490Z   
test	Run tests	2026-12-03T12:00:47.6717682Z   At index 0 diff: [['text'], ['Groq line']] != None
test	Run tests	2026-12-03T12:00:47.6717903Z   
test	Run tests	2026-12-03T12:00:47.6718036Z   Full diff:
test	Run tests	2026-12-03T12:00:47.6718183Z     (
test	Run tests	2026-12-03T12:00:47.6718334Z   -     None,
test	Run tests	2026-12-03T12:00:47.6718485Z   -     None,
test	Run tests	2026-12-03T12:00:47.6718630Z   +     [
test	Run tests	2026-12-03T12:00:47.6718771Z   +         [
test	Run tests	2026-12-03T12:00:47.6718928Z   +             'text',
test	Run tests	2026-12-03T12:00:47.6719087Z   +         ],
test	Run tests	2026-12-03T12:00:47.6719233Z   +         [
test	Run tests	2026-12-03T12:00:47.6719390Z   +             'Groq line',
test	Run tests	2026-12-03T12:00:47.6719561Z   +         ],
test	Run tests	2026-12-03T12:00:47.6719705Z   +     ],
test	Run tests	2026-12-03T12:00:47.6719867Z   +     'Saved read (Groq)',
test	Run tests	2026-12-03T12:00:47.6720039Z     )
test	Run tests	2026-12-03T12:00:47.6720381Z ^[[31m!!!!!!!!!!!!!!!!!!!!!!!!!! stopping after 5 failures !!!!!!!!!!!!!!!!!!!!!!!!!!!^[[0m
test	Run tests	2026-12-03T12:00:47.6721011Z ^[[31m======= ^[[31m^[[1m5 failed^[[0m, ^[[32m1408 passed^[[0m, ^[[33m7 skipped^[[0m, ^[[33m1 xfailed^[[0m, ^[[33m1 warning^[[0m^[[31m in 35.03s^[[0m^[[31m =======^[[0m
test	Run tests	2026-12-03T12:00:47.9116857Z ##[error]Process completed with exit code 1.
```
