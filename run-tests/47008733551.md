# Run tests — run 47008733551

- Title: Deploy: from a one-diocese harvest take only that diocese's mega PDF
- Event: push · branch main · commit 1ed661e8
- Started: 2026-12-03T01:06:18Z · updated: 2026-12-03T01:08:50Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/47008733551

## Jobs

- test: failure
    - step 'Run tests': failure

## Warnings and errors (3)

- **failure**: Process completed with exit code 1.
- **notice**: groq switched off for the rest of this OCR run (RuntimeError).
- **warning**: Groq OCR failed (RuntimeError: Limit 200000 tokens per day (TPD)).

## Failed step log (last 600 lines)

```
test	Run tests	2026-12-03T01:08:16.1979439Z tests/test_parish_splitter.py::SplitOcrByParishTests::test_split_ocr_by_parish_no_markers_returns_empty ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T01:08:16.2014310Z tests/test_parish_splitter.py::SplitOcrHtmlByParishTests::test_chunk_html_does_not_leak_into_neighbour ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T01:08:16.2036245Z tests/test_parish_splitter.py::SplitOcrHtmlByParishTests::test_empty_fragment_returns_empty_chunks ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T01:08:16.2063391Z tests/test_parish_splitter.py::SplitOcrHtmlByParishTests::test_finds_page_aligned_ranges ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T01:08:16.2102099Z tests/test_parish_splitter.py::SplitOcrHtmlByParishTests::test_live_shaped_banner_same_paragraph_newline_no_br ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T01:08:16.2123722Z tests/test_parish_splitter.py::SplitOcrHtmlByParishTests::test_no_markers_returns_empty_with_none_pages ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T01:08:16.2167988Z tests/test_parish_splitter.py::SplitOcrHtmlByPageRangesTests::test_irish_alias_matches_gort_a_choirce_banner ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T01:08:16.2207043Z tests/test_parish_splitter.py::SplitOcrHtmlByPageRangesTests::test_page_ranges_match_plain_page_markers ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T01:08:16.2232930Z tests/test_parish_splitter.py::SplitOcrHtmlByPageRangesTests::test_slices_by_authoritative_page_index ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T01:08:16.3788016Z tests/test_parish_status.py::ParishStatusTests::test_builds_actionable_from_failed_and_stale ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T01:08:16.4828429Z tests/test_parish_status.py::ParishStatusTests::test_drive_folder_listing_is_failed_not_ok ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T01:08:16.5064300Z tests/test_parish_status.py::ParishStatusTests::test_harvest_note_copies_into_diagnosis_and_error ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
test	Run tests	2026-12-03T01:08:16.5898682Z tests/test_parish_status.py::ParishStatusTests::test_last_tested_at_keeps_previous_row_when_item_has_no_stamp ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T01:08:16.5936028Z tests/test_parish_status.py::ParishStatusTests::test_live_recipe_without_evidence_row_is_no_evidence ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T01:08:16.6596855Z tests/test_parish_status.py::ParishStatusTests::test_ok_and_stale_rows_record_bulletin_date ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T01:08:16.6641298Z tests/test_parish_status.py::ParishStatusTests::test_write_after_patch ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T01:08:16.6662750Z tests/test_parish_uploader_pdf.py::TestIsParishUploaderBulletinUrl::test_case_insensitive_extension ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T01:08:16.6684180Z tests/test_parish_uploader_pdf.py::TestIsParishUploaderBulletinUrl::test_recognises_every_supported_extension ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T01:08:16.6704988Z tests/test_parish_uploader_pdf.py::TestIsParishUploaderBulletinUrl::test_recognises_url_with_cache_bust_query ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T01:08:16.6725775Z tests/test_parish_uploader_pdf.py::TestIsParishUploaderBulletinUrl::test_rejects_non_uploader_urls ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T01:08:16.6747155Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_docx_url_still_tries_pdf_first ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T01:08:16.6768248Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_empty_url_returns_empty ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T01:08:16.6788869Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_every_candidate_starts_with_same_base_and_has_cache_bust ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T01:08:16.6809565Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_non_uploader_url_returns_empty ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T01:08:16.6831218Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_pdf_url_tries_pdf_first_then_all_other_extensions ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T01:08:16.6855191Z tests/test_parish_uploader_pdf.py::TestResolveDownloadCandidatesForUploaderUrls::test_non_uploader_url_still_gets_date_rewritten ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
test	Run tests	2026-12-03T01:08:16.6876724Z tests/test_parish_uploader_pdf.py::TestResolveDownloadCandidatesForUploaderUrls::test_non_uploader_url_unaffected_by_use_captured_url ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T01:08:16.6899670Z tests/test_parish_uploader_pdf.py::TestResolveDownloadCandidatesForUploaderUrls::test_uploader_url_expands_to_all_extensions_even_with_use_captured_url ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T01:08:16.6922812Z tests/test_parishofardstraweast_recipe.py::ArdstrawEastRecipeTests::test_recipe_prints_latest_on_parishnews_page ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T01:08:16.6945406Z tests/test_parishofardstraweast_recipe.py::ArdstrawEastSkipNameTests::test_form_gdpr_privacy_and_parishioner_are_non_bulletin ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T01:08:16.6967908Z tests/test_parishofardstraweast_recipe.py::ArdstrawEastSkipNameTests::test_href_skip_list_blocks_form_and_keeps_july_article ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T01:08:16.7391370Z tests/test_parishofardstraweast_recipe.py::ArdstrawEastFreshnessTests::test_form_url_has_no_date_and_july_heading_is_stale ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T01:08:16.7414127Z tests/test_parishofmaghera_recipe.py::ParishOfMagheraRecipeTests::test_recipe_stacks_two_images_on_permanent_bulletin_page ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T01:08:16.7447247Z tests/test_patch_report.py::PatchReportTests::test_creates_report_when_missing ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T01:08:16.7498433Z tests/test_patch_report.py::PatchReportTests::test_patches_existing_failed_parish_to_downloaded ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T01:08:16.7526977Z tests/test_patch_report.py::PatchReportTests::test_reconcile_moves_inactive_failed_parishes_to_skipped ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T01:08:16.7561146Z tests/test_patch_report.py::PatchReportTests::test_stale_result_goes_to_stale_rejected_with_timestamp ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T01:08:16.7583692Z tests/test_pdf_compress.py::PdfCompressTests::test_ghostscript_cmd_downsamples_and_linearizes ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T01:08:16.7605184Z tests/test_pdf_compress.py::PdfCompressTests::test_missing_file_returns_false ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T01:08:16.8065279Z tests/test_pdf_compress.py::PdfCompressTests::test_two_page_reportlab_stays_valid ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
test	Run tests	2026-12-03T01:08:16.8087432Z tests/test_permanent_bulletin_fingerprints.py::test_same_url_same_size_changed_pdf_bytes_are_detectable ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T01:08:16.8110741Z tests/test_permanent_bulletin_fingerprints.py::test_identical_downloaded_pdf_has_same_fingerprint ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T01:08:16.8133785Z tests/test_permanent_bulletin_fingerprints.py::test_missing_file_does_not_produce_fingerprint ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T01:08:16.8394976Z tests/test_permanent_weekly_url_freshness.py::PermanentWeeklyUrlTests::test_current_masthead_overrides_old_wp_upload_directory ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T01:08:16.8846135Z tests/test_permanent_weekly_url_freshness.py::PermanentWeeklyUrlTests::test_outdated_masthead_does_not_override_old_wp_directory ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T01:08:16.8903287Z tests/test_permanent_weekly_url_freshness.py::PermanentWeeklyUrlTests::test_report_uses_proved_week_not_original_folder_year ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T01:08:16.8926117Z tests/test_pick_strategy.py::test_best_newsletter_link_index_picks_highest_number ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T01:08:16.8948466Z tests/test_pick_strategy.py::test_best_newsletter_link_index_bottom_tiebreak ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T01:08:16.8972007Z tests/test_pick_strategy.py::test_best_newsletter_link_index_portglenone_bulletins_folder ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T01:08:16.9396037Z tests/test_pick_strategy.py::test_best_scored_link_index_prefers_newer_slug_date ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T01:08:16.9821565Z tests/test_pick_strategy.py::test_best_scored_link_index_ignores_garbled_future_year_filename ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T01:08:17.0258251Z tests/test_pick_strategy.py::test_best_scored_link_index_ignores_two_digit_year_archive_slug ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T01:08:17.0689728Z tests/test_pick_strategy.py::test_best_scored_link_index_ignores_garbled_future_year_in_label_text ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T01:08:17.0715208Z tests/test_picker_challenge.py::PickerChallengeTests::test_empty_listing_keeps_pin ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T01:08:17.0741567Z tests/test_picker_challenge.py::PickerChallengeTests::test_equal_or_older_listing_keeps_pin ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
test	Run tests	2026-12-03T01:08:17.0765190Z tests/test_picker_challenge.py::PickerChallengeTests::test_far_ahead_listing_does_not_beat_pin ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T01:08:17.0788950Z tests/test_picker_challenge.py::PickerChallengeTests::test_newer_listing_beats_stale_pin ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T01:08:17.0813225Z tests/test_picker_challenge.py::PickerChallengeTests::test_next_sunday_on_the_list_does_not_replace_this_sunday ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T01:08:17.1233559Z tests/test_picker_challenge.py::PickerChallengeTests::test_undated_pin_beaten_by_this_week_listing ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T01:08:17.1256537Z tests/test_pipeline_modules.py::TextExtractTests::test_banner_only_page_is_sparse ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T01:08:17.1297939Z tests/test_pipeline_modules.py::TextExtractTests::test_extract_returns_none_for_empty_pdf ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T01:08:17.1321459Z tests/test_pipeline_modules.py::TextExtractTests::test_extract_returns_none_for_missing_file ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T01:08:17.1345389Z tests/test_pipeline_modules.py::ParishSplitterTests::test_split_finds_parish_sections ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T01:08:17.1368660Z tests/test_pipeline_modules.py::SiteHealthTests::test_hostname_from_url ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T01:08:17.1401807Z tests/test_pipeline_modules.py::SiteHealthTests::test_ok_resets_strikes ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T01:08:17.1427642Z tests/test_pipeline_modules.py::SiteHealthTests::test_probe_dns_localhost_ok ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T01:08:17.1460768Z tests/test_pipeline_modules.py::SiteHealthTests::test_record_probe_nxdomain_strikes ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T01:08:17.1495340Z tests/test_previous_sunday_schedule_ocr.py::test_previous_sunday_scanned_bulletin_can_prove_current_sunday_schedule ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T01:08:17.1531411Z tests/test_previous_sunday_schedule_ocr.py::test_previous_sunday_scan_without_target_schedule_stays_stale ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
test	Run tests	2026-12-03T01:08:17.1556107Z tests/test_previous_sunday_schedule_ocr.py::test_two_week_old_issue_is_not_accepted_by_schedule_ocr ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T01:08:17.1582146Z tests/test_previous_sunday_schedule_ocr.py::test_bulletin_dated_at_week_end_can_prove_target_sunday_schedule ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T01:08:17.1608154Z tests/test_previous_sunday_schedule_ocr.py::test_week_end_date_without_target_schedule_stays_rejected ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T01:08:17.1641520Z tests/test_previous_sunday_schedule_ocr.py::test_future_dated_weekly_issue_is_accepted_only_when_schedule_covers_target ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T01:08:17.1823800Z tests/test_previous_sunday_schedule_ocr.py::test_masthead_website_and_previous_issue_do_not_hide_current_schedule ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T01:08:17.1853639Z tests/test_priority_queue.py::OneParishDioceseTests::test_cloyne_is_not_fetched_in_every_diocese ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T01:08:17.1879294Z tests/test_priority_queue.py::PriorityQueueTests::test_escape_hatch_env_var_disables_priority_reordering ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T01:08:17.1904507Z tests/test_priority_queue.py::PriorityQueueTests::test_prioritise_keeps_unseen_parishes_in_original_order ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T01:08:17.1931156Z tests/test_priority_queue.py::PriorityQueueTests::test_prioritise_orders_highest_failures_then_alphabetical ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T01:08:17.1955344Z tests/test_raphoe_assets.py::RaphoeAssetsTests::test_drumholm_recipe_is_static_pdf ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T01:08:17.1979156Z tests/test_raphoe_assets.py::RaphoeAssetsTests::test_raphoe_bruckless_recipe_uses_cloud_folder ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T01:08:17.2002647Z tests/test_raphoe_assets.py::RaphoeAssetsTests::test_raphoe_contacts_file_contains_placeholder_entries ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T01:08:17.2026944Z tests/test_raphoe_assets.py::RaphoeAssetsTests::test_renamed_raphoe_evidence_file_is_structured ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T01:08:17.2049114Z tests/test_reader_count.py::test_page_counts_split_pdf_text_and_sparse_reader ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T01:08:17.2486561Z tests/test_reader_count.py::test_record_replaces_a_reread_and_summarises_the_week ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
test	Run tests	2026-12-03T01:08:17.5258547Z tests/test_reader_count.py::test_only_eight_weeks_are_kept ^[[32mPASSED^[[0m^[[33m        [ 74%]^[[0m
test	Run tests	2026-12-03T01:08:17.5282379Z tests/test_reader_count.py::test_diocese_from_mega_pdf_name ^[[32mPASSED^[[0m^[[33m       [ 74%]^[[0m
test	Run tests	2026-12-03T01:08:17.5307199Z tests/test_recipe_bom.py::test_kiltubrid_html_capture_is_visible_to_replay_and_fetcher ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-03T01:08:17.5329535Z tests/test_recipe_brain.py::test_mcn_camera_url_is_mcn_live ^[[32mPASSED^[[0m^[[33m       [ 74%]^[[0m
test	Run tests	2026-12-03T01:08:17.5351178Z tests/test_recipe_brain.py::test_mayo_listing_is_scrape_not_guid_pin ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-03T01:08:17.5372041Z tests/test_recipe_brain.py::test_theparishioner_listing_is_joomla_pdf ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-03T01:08:17.5393751Z tests/test_recipe_brain.py::test_arklow_homepage_date_is_in_brackets ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-03T01:08:17.5415412Z tests/test_recipe_brain.py::test_armagh_predicted_pdf_skips_listing_challenge ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-03T01:08:17.5437139Z tests/test_recipe_brain.py::test_adamstown_listing_stays_stale ^[[32mPASSED^[[0m^[[33m    [ 74%]^[[0m
test	Run tests	2026-12-03T01:08:17.5458494Z tests/test_recipe_brain.py::test_ashbourne_403_is_not_a_missing_file ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-03T01:08:17.5479952Z tests/test_recipe_brain.py::test_birr_bodyke_and_kerry_listings ^[[32mPASSED^[[0m^[[33m   [ 74%]^[[0m
test	Run tests	2026-12-03T01:08:17.5501597Z tests/test_recipe_brain.py::test_bree_and_booterstown_use_the_media_library ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
test	Run tests	2026-12-03T01:08:17.5525395Z tests/test_recipe_brain.py::test_listing_pdfs_proved_31_october ^[[32mPASSED^[[0m^[[33m   [ 74%]^[[0m
test	Run tests	2026-12-03T01:08:17.5547973Z tests/test_recipe_brain.py::test_churchmedia_is_api_newsletter ^[[32mPASSED^[[0m^[[33m    [ 74%]^[[0m
test	Run tests	2026-12-03T01:08:17.5569048Z tests/test_recipe_brain.py::test_churchservices_is_pointer_only ^[[32mPASSED^[[0m^[[33m   [ 75%]^[[0m
test	Run tests	2026-12-03T01:08:17.5591229Z tests/test_recipe_brain.py::test_current_newsletter_is_permanent_redirect ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T01:08:17.5616167Z tests/test_recipe_brain.py::test_unskip_permanent_redirect_disables_homepage_rescrape ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T01:08:17.5639064Z tests/test_recipe_brain.py::test_unknown_host_has_no_invented_hint ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T01:08:17.5660871Z tests/test_recipe_brain.py::test_cloyne_upload_is_the_forbidden_page_trick ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T01:08:17.5682601Z tests/test_recipe_brain.py::test_longford_pdf_folder_is_a_stored_step ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T01:08:17.5704125Z tests/test_recipe_brain.py::test_brain_steps_hold_the_hunt_lessons ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T01:08:17.5725455Z tests/test_recipe_brain.py::test_facebook_is_not_probed ^[[32mPASSED^[[0m^[[33m           [ 75%]^[[0m
test	Run tests	2026-12-03T01:08:17.5749538Z tests/test_recipe_brain.py::test_parish_site_gets_current_newsletter_and_wp_json_probes ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T01:08:17.5771308Z tests/test_recipe_brain.py::test_sunday_guess_includes_cloyne_and_longford_names ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T01:08:17.5796235Z tests/test_recipe_brain.py::test_bree_weekend_name_is_18_october_not_2018 ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T01:08:17.5822400Z tests/test_recipe_brain.py::test_bree_page_photo_is_this_sunday_once_the_week_rolls ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T01:08:17.5905340Z tests/test_recipe_brain.py::test_horeswood_thirtieth_sunday_is_25_october ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T01:08:17.5931288Z tests/test_recipe_brain.py::test_ferns_parish_weekend_file_is_this_sunday_not_2018 ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T01:08:17.5955392Z tests/test_recipe_brain.py::test_blanchardstown_iso_and_day_span_takes_sunday ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
test	Run tests	2026-12-03T01:08:17.5977965Z tests/test_recipe_brain.py::test_anspideal_irish_october_name_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T01:08:17.6001077Z tests/test_recipe_brain.py::test_anspideal_samhain_name_is_1_november ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T01:08:17.6430295Z tests/test_recipe_brain.py::test_salthill_october_page_name_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T01:08:17.6457558Z tests/test_recipe_brain.py::test_annagry_251025_in_the_2026_folder_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T01:08:17.6482933Z tests/test_recipe_brain.py::test_tawnawilly_dot_after_oct_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T01:08:17.6514233Z tests/test_recipe_brain.py::test_week_audit_stops_the_book_when_last_week_was_kept ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T01:08:17.6540197Z tests/test_recipe_brain.py::test_kilmyshall_october_name_keeps_the_th ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T01:08:17.6565503Z tests/test_recipe_brain.py::test_clonard_keeps_the_scan_on_or_before_this_sunday ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T01:08:17.6589555Z tests/test_recipe_brain.py::test_st_senan_glued_name_is_18_october_and_rolls ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T01:08:17.6614181Z tests/test_recipe_brain.py::test_remember_win_writes_parish_into_site_patterns ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T01:08:17.6641112Z tests/test_recipe_brain.py::test_scan_skips_aliases_and_does_not_unskip_without_proof ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T01:08:17.6662501Z tests/test_recipe_brain.py::test_missed_week_is_tried_again_and_facebook_stays_skipped ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T01:08:17.6684246Z tests/test_recipe_brain.py::test_recipe_is_inactive_missed_week_stays_runnable ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T01:08:17.6705820Z tests/test_recipe_brain.py::test_cookstown_html_bulletin_recipe_is_active ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
test	Run tests	2026-12-03T01:08:17.6730151Z tests/test_recipe_brain.py::test_undated_pdf_name_uses_the_date_inside_the_file ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T01:08:17.6758393Z tests/test_recipe_brain.py::test_saved_pdf_with_no_date_in_the_name_gets_the_heading_date ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T01:08:17.6782460Z tests/test_recipe_brain.py::test_front_page_date_does_not_need_the_word_newsletter ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T01:08:17.6806483Z tests/test_recipe_brain.py::test_do_not_reenable_keeps_the_recipe_skipped ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T01:08:17.7229514Z tests/test_recipe_dated_pins.py::DatedPinRatchetTests::test_no_new_dated_pins ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T01:08:17.7262172Z tests/test_recipe_health.py::test_recipe_paths_finds_recipes_in_diocese_subfolders ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T01:08:17.7316431Z tests/test_recipe_health.py::test_apply_dns_inactive_flags_checks_nested_recipes ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T01:08:17.7341972Z tests/test_recipe_timeouts.py::RecipeTimeoutTests::test_diagnosis_includes_budget_fields ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T01:08:17.7364263Z tests/test_recipe_timeouts.py::RecipeTimeoutTests::test_low_saved_total_timeout_is_not_used_alone ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T01:08:17.7386450Z tests/test_recipe_timeouts.py::RecipeTimeoutTests::test_observed_load_ms_still_wins_when_present ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T01:08:17.7409797Z tests/test_recipe_timeouts.py::RecipeTimeoutTests::test_timeout_field_derives_total_budget_not_60s_default ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T01:08:17.7852511Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_ballymoney_yy_mm_dd_filename_this_week_beats_last_week ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T01:08:17.7876095Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_bishops_pastoral_letter_is_non_bulletin ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T01:08:17.8330758Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_dd_mm_yy_dot_filename_outscores_yy_mm_dd_misreading ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T01:08:17.8563081Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_pdfemb_url_prefers_pdf_embedder_links ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
test	Run tests	2026-12-03T01:08:17.8590745Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_stacked_bulletin_image_urls_falls_back_for_lazy_loaded_images ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T01:08:17.8617333Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_stacked_bulletin_image_urls_keeps_dom_order ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T01:08:17.8646276Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_stacked_bulletin_image_urls_keeps_wix_1x_page_scans ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T01:08:17.8674376Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_stacked_bulletin_image_urls_supports_last_position ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T01:08:17.8699885Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_gdpr_pdf_is_non_bulletin ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T01:08:17.8808471Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_glenariffe_august_feast_outscores_july ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T01:08:17.9256567Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_godaddy_uuid_path_does_not_fake_a_date ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T01:08:17.9684624Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_kincasslagh_app_uploads_august_beats_july_yyyymmdd ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T01:08:18.0134976Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_newer_newsletter_scores_higher ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T01:08:18.0158917Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_newsletter_docx_is_bulletin ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T01:08:18.0391995Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_opaque_hash_does_not_inflate_bulletin_score ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T01:08:20.5458609Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_print_to_pdf_honours_skip_listing_nav ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T01:08:20.5723395Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_recent_undated_slug_outscores_old_dated_slug ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T01:08:20.5759640Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_auto_goto_start_url_before_click ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
test	Run tests	2026-12-03T01:08:20.5803424Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_crop_screenshot_step ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T01:08:25.5887366Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_html_step ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T01:08:27.5955832Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_image_stack_step ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T01:08:27.7295554Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_image_step ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T01:08:32.7390305Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_print_to_pdf_step ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T01:08:37.7484526Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_uses_recipe_timeout_field ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T01:08:37.8310331Z tests/test_replay_recipe_steps.py::TestNavigationWaitUntil::test_find_mdocs_pdf_urls_includes_mdocs_file_query ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T01:08:37.9149177Z tests/test_replay_recipe_steps.py::TestNavigationWaitUntil::test_find_mdocs_pdf_urls_prefers_newest_dated_pdf ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T01:08:37.9172431Z tests/test_replay_recipe_steps.py::TestNavigationWaitUntil::test_recipe_navigation_wait_until_reads_recipe_field ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T01:08:39.9245651Z tests/test_replay_recipe_steps.py::TestNavigationWaitUntil::test_replay_goto_uses_commit_when_recipe_requests_it ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T01:08:39.9271087Z tests/test_replay_timeouts.py::ReplayTimeoutTests::test_antrim_recipe_uses_host_profile_timeout_and_commit ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T01:08:39.9294049Z tests/test_replay_timeouts.py::ReplayTimeoutTests::test_recipe_explicit_navigation_overrides_host ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T01:08:39.9317355Z tests/test_replay_timeouts.py::ReplayTimeoutTests::test_recipe_timeout_ms_respected ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T01:08:39.9340727Z tests/test_replay_timeouts.py::ReplayTimeoutTests::test_start_url_from_goto_step ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
test	Run tests	2026-12-03T01:08:39.9591099Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_accepts_genuinely_current_long_html_bulletin ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T01:08:39.9628549Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_accepts_pdf_within_page_limit ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T01:08:39.9673658Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_rejects_and_deletes_pdf_over_page_limit ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T01:08:40.0142552Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_rejects_long_html_bulletin_with_previous_week_heading ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T01:08:40.0171174Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_unreadable_file_does_not_raise ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T01:08:40.0400823Z tests/test_report_alias_stale_conflict.py::test_canonical_stale_file_not_counted_again_as_undated_alias_success ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T01:08:40.0423566Z tests/test_report_alias_stale_conflict.py::test_current_dated_alias_not_erased_even_if_canonical_was_stale ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T01:08:40.0446047Z tests/test_report_alias_stale_conflict.py::test_unrelated_source_maintained_even_if_parish_alias ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T01:08:40.0471753Z tests/test_report_alias_stale_conflict.py::test_same_document_detected_across_google_drive_url_formats ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T01:08:40.0493602Z tests/test_report_alias_stale_conflict.py::test_unrelated_failed_canonical_does_not_suppress_alias_download ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T01:08:40.0923546Z tests/test_report_alias_stale_conflict.py::test_merged_reports_do_not_restore_undated_false_success ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T01:08:40.1149717Z tests/test_report_alias_stale_conflict.py::test_other_parish_untouched ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T01:08:40.1203310Z tests/test_report_error_pages.py::PdfErrorPageTests::test_502_and_500_internal_server_error_are_flagged ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T01:08:40.1242344Z tests/test_report_error_pages.py::PdfErrorPageTests::test_apache_503_service_unavailable_is_flagged ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T01:08:40.1282585Z tests/test_report_error_pages.py::PdfErrorPageTests::test_blank_no_text_pdf_is_not_flagged ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
test	Run tests	2026-12-03T01:08:40.1320755Z tests/test_report_error_pages.py::PdfErrorPageTests::test_collection_500_number_is_not_flagged ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T01:08:40.1358465Z tests/test_report_error_pages.py::PdfErrorPageTests::test_error_page_text_is_flagged ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T01:08:40.1407427Z tests/test_report_error_pages.py::PdfErrorPageTests::test_generate_report_routes_error_page_to_failed ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T01:08:40.2064578Z tests/test_report_error_pages.py::PdfErrorPageTests::test_ok_download_writes_proof_pdf_not_zip ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T01:08:40.2106232Z tests/test_report_error_pages.py::PdfErrorPageTests::test_real_short_bulletin_text_is_not_flagged ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T01:08:40.2145065Z tests/test_report_error_pages.py::PdfErrorPageTests::test_result_to_report_entry_routes_error_page_to_failed ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T01:08:40.2173456Z tests/test_report_error_pages.py::PdfErrorPageTests::test_unreadable_file_is_not_flagged ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T01:08:40.2199454Z tests/test_report_quality_directory.py::ReportQualityTests::test_directory_html_capture_rejected_for_major_dioceses ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T01:08:40.2225553Z tests/test_report_quality_directory.py::ReportQualityTests::test_future_edition_rejected_from_prior_sunday ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T01:08:40.2254489Z tests/test_report_quality_directory.py::ReportQualityTests::test_future_weekly_range_with_target_mass_schedule_is_kept ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T01:08:40.2278297Z tests/test_report_quality_directory.py::ReportQualityTests::test_historical_kincasslagh_pdf_is_not_counted_as_current ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T01:08:40.2301764Z tests/test_report_quality_directory.py::ReportQualityTests::test_real_downloadable_diocesan_pdf_is_not_blocked ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T01:08:40.2325406Z tests/test_report_quality_directory.py::ReportQualityTests::test_real_parish_news_article_is_not_blocked ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T01:08:40.2349516Z tests/test_report_quality_directory.py::ReportQualityTests::test_reclassify_without_counting_fake_as_success ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
test	Run tests	2026-12-03T01:08:40.2373462Z tests/test_report_quality_directory.py::ReportQualityTests::test_repeated_diocesan_safeguarding_pdf_rejected ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T01:08:40.2830254Z tests/test_report_quality_directory.py::ReportQualityTests::test_status_rejects_saved_false_successes_without_rewriting_report ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T01:08:40.2863055Z tests/test_retention.py::RetentionDryRunTests::test_dry_run_makes_no_changes ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T01:08:40.2889486Z tests/test_retention.py::RetentionOldFilesTests::test_default_policy_disables_archives ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T01:08:40.2921282Z tests/test_retention.py::RetentionOldFilesTests::test_mega_pdfs_never_deleted ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T01:08:40.2952120Z tests/test_retention.py::RetentionOldFilesTests::test_old_archives_deleted ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T01:08:40.2982653Z tests/test_retention.py::RetentionOldFilesTests::test_old_individual_pdfs_deleted_without_zip ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T01:08:40.3012763Z tests/test_retention.py::RetentionOldFilesTests::test_recent_pdfs_not_touched ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T01:08:40.3040526Z tests/test_retention.py::RetentionOldFilesTests::test_report_keys_present ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T01:08:40.3066770Z tests/test_retention.py::RetentionHardCapTests::test_default_policy_loaded_when_no_file ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T01:08:40.3097221Z tests/test_retention.py::RetentionHardCapTests::test_hard_cap_triggers_warning ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T01:08:40.3128381Z tests/test_retention.py::RetentionPolicyTests::test_custom_policy_respected ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T01:08:40.3153543Z tests/test_retention.py::RetentionWorkflowTests::test_harvest_workflow_has_no_disabled_pdf_cleanup ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T01:08:40.3178757Z tests/test_retention.py::RetentionWorkflowTests::test_workflow_does_not_auto_run_after_harvest ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T01:08:40.3205389Z tests/test_roslea_weekly_prediction.py::test_roslea_predicted_weekly_finds_verified_15_november_pdf ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
test	Run tests	2026-12-03T01:08:40.3232413Z tests/test_roslea_weekly_prediction.py::test_roslea_rolls_forward_to_next_sunday_without_manual_repin ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T01:08:40.3258314Z tests/test_saved_bulletin_dates.py::test_later_sunday_line_without_the_word_newsletter ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T01:08:40.3284186Z tests/test_saved_bulletin_dates.py::test_october_front_page_is_not_replaced_by_a_later_mass_time ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T01:08:40.3308247Z tests/test_saved_bulletin_dates.py::test_a_later_full_sunday_does_not_override_an_october_front_page ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T01:08:40.3331800Z tests/test_saved_bulletin_dates.py::test_death_date_is_not_the_issue_date ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T01:08:40.3414860Z tests/test_saved_bulletin_dates.py::test_thirty_second_sunday_and_2026_is_this_sunday ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T01:08:40.3440738Z tests/test_saved_bulletin_dates.py::test_thirty_second_sunday_with_no_year_stays_blank ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T01:08:40.3523803Z tests/test_saved_bulletin_dates.py::test_thirty_second_sunday_in_another_year_is_not_this_sunday ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T01:08:40.3562522Z tests/test_saved_bulletin_dates.py::test_row_url_fills_a_blank_pdf_when_the_parser_reads_this_week ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T01:08:40.3610637Z tests/test_saved_bulletin_dates.py::test_09_11_08_filename_is_not_this_sunday ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T01:08:40.3657068Z tests/test_saved_bulletin_dates.py::test_later_page_is_read_from_the_pdf_itself ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T01:08:40.3700964Z tests/test_saved_bulletin_dates.py::test_ocr_text_counts_only_inside_this_week ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T01:08:40.3737277Z tests/test_saved_bulletin_dates.py::test_missing_tesseract_leaves_a_photo_blank ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T01:08:40.3823412Z tests/test_saved_bulletin_dates.py::test_script_writes_only_a_date_inside_the_week ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
test	Run tests	2026-12-03T01:08:40.4473972Z tests/test_saved_bulletin_dates.py::test_blank_pdf_keeps_an_in_week_filename_and_not_09_11_08 ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T01:08:40.4513338Z tests/test_saved_bulletin_dates.py::test_in_week_url_is_kept_when_pdf_heading_is_empty ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T01:08:40.4539885Z tests/test_saved_bulletin_dates.py::test_october_front_page_this_week_url_uses_leftover_filename_win ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T01:08:40.4564495Z tests/test_saved_bulletin_dates.py::test_all_saints_front_page_this_week_url_stays_out ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T01:08:40.4588474Z tests/test_saved_bulletin_dates.py::test_irish_in_week_date_is_this_sunday ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T01:08:40.4611685Z tests/test_saved_bulletin_dates.py::test_irish_outside_week_is_not_this_sunday ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T01:08:40.4634989Z tests/test_saved_bulletin_dates.py::test_irish_death_line_is_not_the_issue_date ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T01:08:40.5075567Z tests/test_saved_bulletin_dates.py::test_blank_pdf_never_invents_harvest_sunday ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T01:08:40.5128674Z tests/test_saved_bulletin_dates.py::test_script_reads_a_pdf_from_current ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T01:08:40.5192585Z tests/test_saved_bulletin_dates.py::test_script_fills_report_downloaded_rows ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T01:08:40.6678281Z tests/test_scan_pasted_sites.py::test_missing_parish_gets_brain_probe_urls_and_saved_sunday_is_skipped ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T01:08:40.6707675Z tests/test_scoreboard.py::test_build_scoreboard_counts_and_watchlist ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T01:08:40.6738746Z tests/test_send_test_comms.py::SendTestCommsTests::test_back_room_fetches_fresh_parish_status ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T01:08:40.6763940Z tests/test_send_test_comms.py::SendTestCommsTests::test_ballinascreen_uses_wix_predictor_then_print_to_pdf ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T01:08:40.6803869Z tests/test_send_test_comms.py::SendTestCommsTests::test_c3_rate_limit_one_poller_locate_errors ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
test	Run tests	2026-12-03T01:08:40.6846888Z tests/test_send_test_comms.py::SendTestCommsTests::test_c4_dead_extension_symbols_removed ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T01:08:40.6874319Z tests/test_send_test_comms.py::SendTestCommsTests::test_dispatch_explains_404 ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T01:08:40.6913797Z tests/test_send_test_comms.py::SendTestCommsTests::test_failed_dispatch_is_not_treated_as_pending ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T01:08:40.6941114Z tests/test_send_test_comms.py::SendTestCommsTests::test_harvest_commits_parish_status_after_single_parish ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T01:08:40.6966556Z tests/test_send_test_comms.py::SendTestCommsTests::test_harvest_run_name_and_single_parish_queue ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T01:08:40.6997239Z tests/test_send_test_comms.py::SendTestCommsTests::test_harvest_yml_options_cover_every_recipe_folder ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T01:08:40.7041872Z tests/test_send_test_comms.py::SendTestCommsTests::test_manifest_bumped_for_extension_js ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T01:08:40.7066867Z tests/test_send_test_comms.py::SendTestCommsTests::test_poll_finishes_on_fresh_parish_status ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T01:08:40.7096209Z tests/test_send_test_comms.py::SendTestCommsTests::test_problems_console_queue_labels ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T01:08:40.7146523Z tests/test_send_test_comms.py::SendTestCommsTests::test_send_test_uses_saved_recipe_when_local_steps_incomplete ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T01:08:40.7172622Z tests/test_send_test_comms.py::SendTestCommsTests::test_stteresas_uses_wp_json_post_images ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T01:08:40.7197294Z tests/test_shared_bulletin_single_publication.py::test_one_shared_drive_bulletin_downloaded_once_with_coverage_retained ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T01:08:40.7224133Z tests/test_shared_bulletin_single_publication.py::test_shared_parish_same_drive_file_id_without_hash_collapses ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T01:08:40.7248209Z tests/test_shared_bulletin_single_publication.py::test_two_different_pdfs_from_shared_parish_are_never_silently_erased ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
test	Run tests	2026-12-03T01:08:40.7271875Z tests/test_shared_bulletin_single_publication.py::test_conflicting_hashes_veto_even_identical_permanent_url ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T01:08:40.7295312Z tests/test_shared_bulletin_single_publication.py::test_conflicting_issue_dates_veto_duplicate_even_same_drive_id ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T01:08:40.7318648Z tests/test_shared_bulletin_single_publication.py::test_identical_pdf_from_unrelated_parishes_is_not_automatically_collapsed ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T01:08:40.7342236Z tests/test_shared_bulletin_single_publication.py::test_alias_download_with_missing_canonical_is_flagged_not_invented ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T01:08:40.7366329Z tests/test_shared_bulletin_single_publication.py::test_previous_week_shared_metadata_does_not_survive_new_harvest ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T01:08:40.7391443Z tests/test_shared_bulletin_single_publication.py::test_parallel_diocese_reports_are_deduplicated_after_merge ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T01:08:40.7416672Z tests/test_since_6_nov_a.py::Since6NovRecipeTests::test_balally_uses_wp_json_not_a_pinned_pdf ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T01:08:40.7441670Z tests/test_since_6_nov_a.py::Since6NovRecipeTests::test_cappoquin_uses_wp_json_not_the_july_listing ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T01:08:40.7469844Z tests/test_since_6_nov_a.py::Since6NovRecipeTests::test_confey_pattern_keeps_both_full_pages ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T01:08:40.7495638Z tests/test_since_6_nov_a.py::Since6NovRecipeTests::test_confey_stacks_two_listing_images ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T01:08:40.7532927Z tests/test_site_builder.py::SiteBuilderTests::test_disabled_parishes_have_no_external_az_href ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T01:08:40.7557588Z tests/test_site_builder.py::SiteBuilderTests::test_mega_pdf_url_stamps_harvest_clock ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T01:08:40.7590230Z tests/test_site_builder.py::SiteBuilderTests::test_ocr_links_only_use_the_requested_bulletin_week ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T01:08:40.7705091Z tests/test_site_builder.py::SiteBuilderTests::test_run_writes_live_and_placeholder_pages ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T01:08:40.7735209Z tests/test_site_builder.py::SiteBuilderTests::test_short_ocr_filename_is_used_when_the_folder_name_is_longer ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
test	Run tests	2026-12-03T01:08:40.7762272Z tests/test_site_chrome.py::ScrollTopInnerBoxTests::test_scroll_top_js_watches_inner_pdf_and_ocr_boxes ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T01:08:40.7788065Z tests/test_site_discovery.py::DateTests::test_day_month_without_year_uses_harvest_year ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T01:08:40.7812896Z tests/test_site_discovery.py::DateTests::test_full_dates ^[[32mPASSED^[[0m^[[33m          [ 87%]^[[0m
test	Run tests	2026-12-03T01:08:40.7837044Z tests/test_site_discovery.py::DateTests::test_window_is_friday_to_saturday_after ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T01:08:40.7861280Z tests/test_site_discovery.py::EligibilityTests::test_placeholder_detection ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T01:08:40.7885205Z tests/test_site_discovery.py::EligibilityTests::test_shared_and_facebook_recipes_are_not_searched ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T01:08:40.7910222Z tests/test_site_discovery.py::EligibilityTests::test_social_and_directory_hosts_are_not_searched ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T01:08:40.7935673Z tests/test_site_discovery.py::LinkTests::test_bulletin_pages_are_same_site_only ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T01:08:40.7963385Z tests/test_site_discovery.py::LinkTests::test_document_candidates_skip_policies_and_logos ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T01:08:40.7990432Z tests/test_site_discovery.py::LinkTests::test_wordpress_upload_date_only_counts_for_named_newsletters ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T01:08:40.8021474Z tests/test_site_discovery.py::DiscoverTests::test_follows_newsletter_page_and_saves_this_weeks_pdf ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T01:08:40.8050328Z tests/test_site_discovery.py::DiscoverTests::test_last_weeks_file_only_means_no_file ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T01:08:40.8076207Z tests/test_site_discovery.py::DiscoverTests::test_never_searches_a_diocese_card ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T01:08:40.8155152Z tests/test_site_discovery.py::FetchEntrySkipTests::test_placeholder_without_file_is_skipped_not_failed ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
test	Run tests	2026-12-03T01:08:40.8227409Z tests/test_site_discovery.py::FetchEntrySkipTests::test_skipped_real_site_found_by_discovery ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T01:08:40.8273923Z tests/test_site_discovery.py::LatePickupTests::test_harvest_choice_names_match_harvest_yml ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T01:08:40.8299914Z tests/test_site_discovery.py::UploadFolderYearTests::test_december_folder_january_issue ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T01:08:40.8325172Z tests/test_site_discovery.py::UploadFolderYearTests::test_explicit_year_beats_an_old_upload_folder ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T01:08:40.8350774Z tests/test_site_discovery.py::UploadFolderYearTests::test_yearless_name_takes_the_upload_folder_year ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T01:08:40.8376131Z tests/test_site_discovery.py::BrainMemoryTests::test_memory_file_cannot_block_the_harvest_push ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T01:08:40.8410218Z tests/test_site_discovery.py::BrainMemoryTests::test_win_is_remembered_and_the_page_is_read_first_next_time ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T01:08:40.8482097Z tests/test_site_discovery.py::MeathHubRegressionTests::test_placeholder_on_a_diocesan_hub_still_gets_the_missed_week_probe ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T01:08:40.8550663Z tests/test_site_discovery.py::MeathHubRegressionTests::test_placeholder_without_file_is_skipped_not_failed ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T01:08:40.8622201Z tests/test_site_discovery.py::MeathHubRegressionTests::test_skipped_real_site_found_by_discovery ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T01:08:40.8983359Z tests/test_site_memory_generated.py::test_site_memory_js_matches_site_patterns ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T01:08:40.9558951Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_annagry_pdf_has_sidebar_gutter ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T01:08:40.9586517Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_annagry_vision_looks_smashed_irish_does_not ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T01:08:40.9619305Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_clean_column_read_beats_smashed_even_with_ordinals ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T01:08:40.9794919Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_column_gutter_finds_sidebar_not_midpage ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
test	Run tests	2026-12-03T01:08:40.9819935Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_irish_body_is_not_sparse ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T01:08:40.9898385Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_prefer_embedded_pages_restores_church_car_park ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T01:08:41.0114836Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_printed_column_rule_is_a_gutter ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T01:08:41.0146442Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_repair_leaves_born_digital_page ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T01:08:41.0261323Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_repair_replaces_smashed_image_page ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T01:08:41.0287066Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_scan_speckle_dropped_but_short_notices_kept ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T01:08:41.0319257Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_smashed_embedded_text_is_sent_to_vision ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T01:08:41.0343687Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_split_and_join_plain_page_markers ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T01:08:41.0404662Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_vision_page_cap_keeps_sparse_first ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T01:08:41.0433146Z tests/test_sparse_page_ocr.py::OcrTierOrderTests::test_all_embedded_sends_zero_pages_to_vision ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T01:08:41.0460711Z tests/test_sparse_page_ocr.py::OcrTierOrderTests::test_mixed_mega_sends_only_sparse_pages_to_vision ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T01:08:41.0486368Z tests/test_stagnesbelfast_bulletin_recipe.py::test_st_agnes_recipe_reenabled_for_html_bulletin ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T01:08:41.0511397Z tests/test_stagnesbelfast_bulletin_recipe.py::test_st_agnes_picks_current_15_nov_post_not_prior_sunday ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T01:08:41.0537670Z tests/test_stagnesbelfast_bulletin_recipe.py::test_st_agnes_picks_22_nov_when_published_without_manual_repin ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
test	Run tests	2026-12-03T01:08:41.0584320Z tests/test_stale_discovery_rescue.py::StaleDiscoveryRescueTests::test_no_scanner_row_keeps_stale_path ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-03T01:08:41.0633552Z tests/test_stale_discovery_rescue.py::StaleDiscoveryRescueTests::test_rescue_that_is_itself_stale_is_refused ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-03T01:08:41.0684980Z tests/test_stale_discovery_rescue.py::StaleDiscoveryRescueTests::test_scanner_file_replaces_stale_file ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-03T01:08:41.0986845Z tests/test_stale_mega_gate.py::ReclassifyStaleDownloadedTests::test_dated_last_week_url_leaves_downloaded ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-03T01:08:41.1163314Z tests/test_stale_mega_gate.py::BuildMegaStitchResultsTests::test_empty_url_old_heading_rejected_from_stitch ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-03T01:08:41.1342579Z tests/test_stale_mega_gate.py::BuildMegaStitchResultsTests::test_orphan_pdf_on_disk_is_not_stitched ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-03T01:08:41.1516013Z tests/test_stale_mega_gate.py::SafetyNetEmptyUrlTests::test_empty_url_with_old_pdf_heading_is_stale ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-03T01:08:41.1553551Z tests/test_status_missing_rows.py::StatusMissingRowTests::test_evidence_row_but_no_report_row_says_so ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-03T01:08:41.1588612Z tests/test_status_missing_rows.py::StatusMissingRowTests::test_shared_bulletin_alias_is_not_no_evidence ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-03T01:08:41.2192063Z tests/test_status_missing_rows.py::RepoRecipeEvidenceTests::test_every_active_recipe_has_an_evidence_row_or_is_a_shared_alias ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-03T01:08:41.2786303Z tests/test_stitcher_junk_pages.py::StitcherJunkPageTests::test_error_page_excluded_but_real_page_kept ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-03T01:08:41.3412658Z tests/test_stitcher_junk_pages.py::StitcherJunkPageTests::test_first_november_left_out_and_irish_this_week_stays ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-03T01:08:41.3945889Z tests/test_stitcher_junk_pages.py::StitcherJunkPageTests::test_irish_bilingual_short_page_kept ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-03T01:08:41.4573642Z tests/test_stitcher_junk_pages.py::StitcherRepeatedPageTests::test_repeated_pages_of_one_parish_kept_once ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
test	Run tests	2026-12-03T01:08:41.4603342Z tests/test_sunday_stitch_single_guard.py::test_sunday_stitch_uses_one_snapshot_and_one_guard ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
test	Run tests	2026-12-03T01:08:41.4632292Z tests/test_sunday_stitch_single_guard.py::test_blocked_stitch_preserves_candidate_without_approving_it_for_ocr ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
test	Run tests	2026-12-03T01:08:41.4661289Z tests/test_sunday_stitch_single_guard.py::test_matrix_slice_keeps_parish_pdfs_until_stitch_downloads_them ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
test	Run tests	2026-12-03T01:08:41.4701520Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_clean_ocr_line_keeps_real_ordinals ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
test	Run tests	2026-12-03T01:08:41.4794742Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_collapse_ardara_style_bulletin_dump ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
test	Run tests	2026-12-03T01:08:41.5132349Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_collapse_keeps_real_short_words ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
test	Run tests	2026-12-03T01:08:41.5179398Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_collapse_midword_splits_and_glyphs ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
test	Run tests	2026-12-03T01:08:41.5249832Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_collapse_ocr_spacing_fixes_letter_spaced_titles ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
test	Run tests	2026-12-03T01:08:41.5323105Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_extract_all_keeps_mixed_pages ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
test	Run tests	2026-12-03T01:08:41.5349803Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_pick_richer_keeps_boxed_notice ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
test	Run tests	2026-12-03T01:08:41.5376097Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_pick_richer_keeps_legible_extra_notices ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
test	Run tests	2026-12-03T01:08:41.5409306Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_pick_richer_rejects_longer_glyph_garbage ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
test	Run tests	2026-12-03T01:08:41.5472875Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_prefer_embedded_beats_incomplete_vision ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
test	Run tests	2026-12-03T01:08:41.5544530Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_sparse_page_keeps_vision ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
test	Run tests	2026-12-03T01:08:41.5572704Z tests/test_train_matching.py::ParishMatchingTests::test_background_js_does_not_auto_show_toolbar ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
test	Run tests	2026-12-03T01:08:41.5599715Z tests/test_train_matching.py::ParishMatchingTests::test_background_normalizes_recipe_to_single_terminal_url ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
test	Run tests	2026-12-03T01:08:41.5626538Z tests/test_train_matching.py::ParishMatchingTests::test_build_mark_step_validates_http_and_supported_actions ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
test	Run tests	2026-12-03T01:08:41.5688046Z tests/test_train_matching.py::ParishMatchingTests::test_build_parish_header_pdf_sets_new_window_for_website_link ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
test	Run tests	2026-12-03T01:08:41.5713615Z tests/test_train_matching.py::ParishMatchingTests::test_bulletin_page_limit_constant ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
test	Run tests	2026-12-03T01:08:41.5738785Z tests/test_train_matching.py::ParishMatchingTests::test_click_tracker_script_is_invisible_and_records_clicks ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
test	Run tests	2026-12-03T01:08:41.5785293Z tests/test_train_matching.py::ParishMatchingTests::test_content_js_auto_shows_toolbar_on_training_bindings ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
test	Run tests	2026-12-03T01:08:41.5813879Z tests/test_train_matching.py::ParishMatchingTests::test_deploy_pages_builds_extension_update_assets ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
test	Run tests	2026-12-03T01:08:41.5861315Z tests/test_train_matching.py::ParishMatchingTests::test_extension_manifest_and_toolbar_are_present ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
test	Run tests	2026-12-03T01:08:41.5887468Z tests/test_train_matching.py::ParishMatchingTests::test_extension_version_bump_workflow_configuration ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
test	Run tests	2026-12-03T01:08:41.5917865Z tests/test_train_matching.py::ParishMatchingTests::test_harvest_workflow_runs_tests_before_harvester ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
test	Run tests	2026-12-03T01:08:41.5944406Z tests/test_train_matching.py::ParishMatchingTests::test_main_deletes_single_pdfs_after_diocese_mega ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
test	Run tests	2026-12-03T01:08:41.5978807Z tests/test_train_matching.py::ParishMatchingTests::test_match_parish_handles_common_name_variants ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
test	Run tests	2026-12-03T01:08:41.6008326Z tests/test_train_matching.py::ParishMatchingTests::test_match_parish_ignores_nested_parenthetical_parts ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
test	Run tests	2026-12-03T01:08:41.6038259Z tests/test_train_matching.py::ParishMatchingTests::test_match_parish_mismatch_error_lists_detected_parishes ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
test	Run tests	2026-12-03T01:08:41.6065720Z tests/test_train_matching.py::ParishMatchingTests::test_ocr_bulletin_workflow_configuration ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
test	Run tests	2026-12-03T01:08:41.6093613Z tests/test_train_matching.py::ParishMatchingTests::test_ocr_convert_beautifying_markup ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
test	Run tests	2026-12-03T01:08:41.6122982Z tests/test_train_matching.py::ParishMatchingTests::test_ocr_convert_provider_fallback_order ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
test	Run tests	2026-12-03T01:08:41.6822056Z tests/test_train_matching.py::ParishMatchingTests::test_ocr_staging_rejects_old_index_and_accepts_matching_pair ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
test	Run tests	2026-12-03T01:08:41.6855193Z tests/test_train_matching.py::ParishMatchingTests::test_operator_console_hides_wizard_and_uses_directory_details ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
test	Run tests	2026-12-03T01:08:41.6917640Z tests/test_train_matching.py::ParishMatchingTests::test_parish_header_has_new_window_link ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
test	Run tests	2026-12-03T01:08:41.6947682Z tests/test_train_matching.py::ParishMatchingTests::test_parse_evidence_file_handles_header_and_url_format_variants ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
test	Run tests	2026-12-03T01:08:41.6977658Z tests/test_train_matching.py::ParishMatchingTests::test_popup_version_and_diagnostics_controls_exist ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
test	Run tests	2026-12-03T01:08:41.7639675Z tests/test_train_matching.py::ParishMatchingTests::test_problematic_real_world_parishes_match_from_repository_file ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
test	Run tests	2026-12-03T01:08:41.7695663Z tests/test_train_matching.py::ParishMatchingTests::test_seven_orphan_evidence_keys_and_alias_skips ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
test	Run tests	2026-12-03T01:08:41.8596069Z tests/test_train_matching.py::ParishMatchingTests::test_stitch_mega_pdf_includes_long_bulletin_with_fresh_heading ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
test	Run tests	2026-12-03T01:08:41.9185888Z tests/test_train_matching.py::ParishMatchingTests::test_stitch_mega_pdf_skips_oversized_bulletins ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
test	Run tests	2026-12-03T01:08:41.9214108Z tests/test_train_matching.py::ParishMatchingTests::test_train_auto_shows_toolbar_via_postmessage ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
test	Run tests	2026-12-03T01:08:41.9242223Z tests/test_train_matching.py::ParishMatchingTests::test_training_uses_persistent_context_with_extension_args ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
test	Run tests	2026-12-03T01:08:41.9270190Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_candidate_score_current_week_beats_undated ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
test	Run tests	2026-12-03T01:08:41.9298053Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_candidate_score_may3_over_apr26_realistic_urls ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
test	Run tests	2026-12-03T01:08:41.9326225Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_candidate_score_prefers_target_week_over_older ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
test	Run tests	2026-12-03T01:08:41.9353766Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_candidate_score_stale_dates_ranked_below_undated ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
test	Run tests	2026-12-03T01:08:41.9381944Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_candidate_date_combines_parsers ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
test	Run tests	2026-12-03T01:08:41.9408025Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_ddmmyyyy ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
test	Run tests	2026-12-03T01:08:41.9433825Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_iso_format ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
test	Run tests	2026-12-03T01:08:41.9460121Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_iso_nodash ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
test	Run tests	2026-12-03T01:08:41.9487060Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_month_abbrev_trailing_dot ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
test	Run tests	2026-12-03T01:08:41.9512986Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_ordinal ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
test	Run tests	2026-12-03T01:08:41.9538139Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_plain_dash ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
test	Run tests	2026-12-03T01:08:41.9563562Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_spaces ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
test	Run tests	2026-12-03T01:08:41.9590033Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_underscore ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
test	Run tests	2026-12-03T01:08:41.9617609Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_weekend_yyyymmdddd ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
test	Run tests	2026-12-03T01:08:41.9646135Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_wix_split_year ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
test	Run tests	2026-12-03T01:08:41.9675523Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_year_monthname_day_glued ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
test	Run tests	2026-12-03T01:08:41.9702130Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_rewrite_date_url_preserves_ordinal_slug ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
test	Run tests	2026-12-03T01:08:41.9728591Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_rewrite_date_url_wix_slug_across_years ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
test	Run tests	2026-12-03T01:08:41.9769664Z tests/test_train_matching.py::ToolbarImprovementsTests::test_chrome_interstitial_detection ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
test	Run tests	2026-12-03T01:08:41.9807173Z tests/test_train_matching.py::ToolbarImprovementsTests::test_chrome_storage_guarded_in_main_world ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
test	Run tests	2026-12-03T01:08:41.9844656Z tests/test_train_matching.py::ToolbarImprovementsTests::test_dock_button ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
test	Run tests	2026-12-03T01:08:41.9885462Z tests/test_train_matching.py::ToolbarImprovementsTests::test_drag_clamp ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
test	Run tests	2026-12-03T01:08:41.9923710Z tests/test_train_matching.py::ToolbarImprovementsTests::test_interstitial_result_list_scrollable ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
test	Run tests	2026-12-03T01:08:41.9963335Z tests/test_train_matching.py::ToolbarImprovementsTests::test_no_bulletin_button ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
test	Run tests	2026-12-03T01:08:42.0000520Z tests/test_train_matching.py::ToolbarImprovementsTests::test_no_bulletin_train_handler ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
test	Run tests	2026-12-03T01:08:42.0037400Z tests/test_train_matching.py::ToolbarImprovementsTests::test_pick_newest_recommended_label ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
test	Run tests	2026-12-03T01:08:42.0077014Z tests/test_train_matching.py::ToolbarImprovementsTests::test_scroll_container_declared_before_use ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
test	Run tests	2026-12-03T01:08:42.0115812Z tests/test_train_matching.py::ToolbarImprovementsTests::test_toolbar_max_height_set ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
test	Run tests	2026-12-03T01:08:42.0155205Z tests/test_train_matching.py::ToolbarImprovementsTests::test_toolbar_scroll_container ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
test	Run tests	2026-12-03T01:08:42.0191267Z tests/test_train_matching.py::PickImageModeTests::test_pick_image_button_in_wizard ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
test	Run tests	2026-12-03T01:08:42.0226749Z tests/test_train_matching.py::PickImageModeTests::test_pick_image_cleans_up_on_close ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
test	Run tests	2026-12-03T01:08:42.0262962Z tests/test_train_matching.py::PickImageModeTests::test_pick_image_confirmation ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
test	Run tests	2026-12-03T01:08:42.0299594Z tests/test_train_matching.py::PickImageModeTests::test_pick_image_mode_exists ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
test	Run tests	2026-12-03T01:08:42.0336868Z tests/test_train_matching.py::DeadUrlTests::test_bare_timeout_not_in_dead_url_errors ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
test	Run tests	2026-12-03T01:08:42.0378806Z tests/test_train_matching.py::DeadUrlTests::test_dead_page_overlay_removed ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
test	Run tests	2026-12-03T01:08:42.0414671Z tests/test_train_matching.py::DeadUrlTests::test_dead_url_handler_in_mark_download ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
test	Run tests	2026-12-03T01:08:42.0451457Z tests/test_train_matching.py::DeadUrlTests::test_train_catches_navigation_errors ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
test	Run tests	2026-12-03T01:08:42.0906001Z tests/test_train_matching.py::DeadUrlTests::test_train_writes_dead_recipe ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
test	Run tests	2026-12-03T01:08:42.0955246Z tests/test_train_matching.py::WixViewerTests::test_wix_download_instruction_correct ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
test	Run tests	2026-12-03T01:08:42.0991889Z tests/test_train_matching.py::WixViewerTests::test_wix_url_extraction ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
test	Run tests	2026-12-03T01:08:42.1028492Z tests/test_train_matching.py::WixViewerTests::test_wix_viewer_detected ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
test	Run tests	2026-12-03T01:08:42.1071824Z tests/test_train_matching.py::WixViewerTests::test_wix_viewer_type_in_detect ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
test	Run tests	2026-12-03T01:08:42.1105268Z tests/test_train_matching.py::BlobUrlTests::test_blob_url_not_saved_to_recipe ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
test	Run tests	2026-12-03T01:08:42.1138008Z tests/test_train_matching.py::BlobUrlTests::test_blob_url_rejected ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
test	Run tests	2026-12-03T01:08:42.1165162Z tests/test_train_matching.py::BlobUrlTests::test_blob_url_substitution ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
test	Run tests	2026-12-03T01:08:42.1192970Z tests/test_train_matching.py::BlobUrlTests::test_network_request_monitor ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
test	Run tests	2026-12-03T01:08:42.1223676Z tests/test_train_matching.py::BlobUrlTests::test_response_monitor_for_pdf_content_type ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
test	Run tests	2026-12-03T01:08:42.1260517Z tests/test_train_matching.py::BulletinDateRankingTests::test_bulletin_date_sort_fn_exists ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
test	Run tests	2026-12-03T01:08:42.1295884Z tests/test_train_matching.py::BulletinDateRankingTests::test_date_badge_shown_in_picker ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
test	Run tests	2026-12-03T01:08:42.1334202Z tests/test_train_matching.py::BulletinDateRankingTests::test_date_first_sort_not_position_sort ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
test	Run tests	2026-12-03T01:08:42.1370397Z tests/test_train_matching.py::BulletinDateRankingTests::test_dom_idx_stored_in_scored ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
test	Run tests	2026-12-03T01:08:42.1405919Z tests/test_train_matching.py::BulletinDateRankingTests::test_get_display_date_helper_exists ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
test	Run tests	2026-12-03T01:08:42.1441524Z tests/test_train_matching.py::BulletinDateRankingTests::test_inverted_position_tiebreaker ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
test	Run tests	2026-12-03T01:08:42.1523521Z tests/test_train_matching.py::BulletinDateRankingTests::test_named_bulletins_handled ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
test	Run tests	2026-12-03T01:08:42.1562073Z tests/test_train_matching.py::BulletinDateRankingTests::test_reversed_page_warning ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
test	Run tests	2026-12-03T01:08:42.1599187Z tests/test_train_matching.py::BulletinDateRankingTests::test_this_week_candidate_highlight ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
test	Run tests	2026-12-03T01:08:42.1638273Z tests/test_train_matching.py::BulletinDateRankingTests::test_undated_links_separated ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
test	Run tests	2026-12-03T01:08:42.1920286Z tests/test_unskip_missed_week_batch1.py::UnskipMissedWeekBatch1Tests::test_batch_is_active_and_runnable ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
test	Run tests	2026-12-03T01:08:42.1962175Z tests/test_viewer_rules.py::ViewerRulesTests::test_diocese_and_parish_shells_write_locked_boxes ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
test	Run tests	2026-12-03T01:08:42.1994394Z tests/test_viewer_rules.py::ViewerRulesTests::test_viewer_js_locks_sizes_and_reports_load ^[[32mPASSED^[[0m^[[33m [ 98%]^[[0m
test	Run tests	2026-12-03T01:08:42.2360287Z tests/test_vision_reader_limits.py::test_pages_read_before_a_reader_runs_out_are_kept ^[[31mFAILED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-03T01:08:42.2426097Z tests/test_vision_reader_limits.py::test_a_page_read_before_is_not_sent_again ^[[31mFAILED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-03T01:08:42.2488309Z tests/test_vision_reader_limits.py::test_saved_plain_ocr_is_upgraded_by_an_ai_reader_but_reused_when_none_left ^[[31mFAILED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-03T01:08:42.2548132Z tests/test_vision_reader_limits.py::test_unread_page_keeps_its_pdf_text ^[[31mFAILED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-03T01:08:47.2583042Z tests/test_vision_reader_limits.py::test_gemini_moves_to_the_next_model_when_one_days_allowance_is_gone ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-03T01:08:47.2610662Z tests/test_vision_reader_limits.py::test_events_do_not_use_the_ocr_vision_model ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-03T01:08:47.2635120Z tests/test_volunteer_bulletin_dates.py::test_previous_sunday_is_stale ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-03T01:08:47.2660252Z tests/test_volunteer_bulletin_dates.py::test_saturday_upload_for_sunday_is_fresh ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-03T01:08:47.2684403Z tests/test_volunteer_bulletin_dates.py::test_next_sunday_early_upload_is_fresh ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-03T01:08:47.2709962Z tests/test_volunteer_bulletin_dates.py::test_old_holiday_bulletin_remains_stale ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-03T01:08:47.2931638Z tests/test_volunteer_bulletin_dates.py::test_undated_permanent_link_is_unknown ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-03T01:08:47.2957134Z tests/test_webcam_bulletin_dig.py::test_parse_mcn_camera_paths_unique ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-03T01:08:47.2983242Z tests/test_webcam_bulletin_dig.py::test_parse_churchservices_skips_wp_noise ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
test	Run tests	2026-12-03T01:08:47.3011602Z tests/test_webcam_bulletin_dig.py::test_churchmedia_slugs_from_recipes ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-03T01:08:47.3038355Z tests/test_webcam_bulletin_dig.py::test_dig_churchmedia_bad_slug_no_network ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-03T01:08:47.3065750Z tests/test_weekly_diff.py::WeeklyDiffTests::test_diff_detects_added_removed_and_kept_lines ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-03T01:08:47.3093294Z tests/test_weekly_diff.py::WeeklyDiffTests::test_diff_preserves_first_30_in_printed_order ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-03T01:08:47.3119185Z tests/test_weekly_diff.py::WeeklyDiffTests::test_empty_prior_text_case ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-03T01:08:47.3146980Z tests/test_weekly_diff.py::WeeklyDiffTests::test_short_irish_notice_and_case_only_change ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-03T01:08:47.3219124Z tests/test_weekly_html_archive.py::test_prints_only_the_requested_sunday ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-03T01:08:47.3305894Z tests/test_weekly_html_archive.py::test_weekly_issue_date_survives_an_unreadable_font_map ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-03T01:08:47.3331399Z tests/test_weekly_stats.py::test_week_bounds_are_seven_days_ending_sunday ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-03T01:08:47.3356635Z tests/test_weekly_stats.py::test_goatcounter_week_counts_and_ranks ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-03T01:08:47.3388897Z tests/test_weekly_stats.py::test_report_line_compares_with_last_week ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-03T01:08:47.3419298Z tests/test_weekly_stats.py::test_missing_token_is_a_note_not_a_failure ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-03T01:08:47.3445104Z tests/test_year_misreads_2026_12_01.py::test_split_year_after_month_is_joined ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-03T01:08:47.3668972Z tests/test_year_misreads_2026_12_01.py::test_last_years_typo_accepted_only_with_all_proofs ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
test	Run tests	2026-12-03T01:08:47.4430827Z tests/test_year_misreads_2026_12_01.py::test_body_verdict_uses_typo_rule ^[[32mPASSED^[[0m^[[31m [100%]^[[0m
test	Run tests	2026-12-03T01:08:47.4431446Z 
test	Run tests	2026-12-03T01:08:47.4431768Z =================================== FAILURES ===================================
test	Run tests	2026-12-03T01:08:47.4432696Z ^[[31m^[[1m______________ test_pages_read_before_a_reader_runs_out_are_kept _______________^[[0m
test	Run tests	2026-12-03T01:08:47.4434055Z ^[[1m^[[31mtests/test_vision_reader_limits.py^[[0m:44: in test_pages_read_before_a_reader_runs_out_are_kept
test	Run tests	2026-12-03T01:08:47.4434804Z     assert [p[0] for p in pages] == ["Groq line"] * 3 + ["OCR.space line"] * 2
test	Run tests	2026-12-03T01:08:47.4436026Z ^[[1m^[[31mE   AssertionError: assert ['text', 'Groq line', 'Groq line', 'Groq line', 'OCR.space line'] == ['Groq line', 'Groq line', 'Groq line', 'OCR.space line', 'OCR.space line']^[[0m
test	Run tests	2026-12-03T01:08:47.4436808Z ^[[1m^[[31mE     ^[[0m
test	Run tests	2026-12-03T01:08:47.4437353Z ^[[1m^[[31mE     At index 0 diff: 'text' != 'Groq line'^[[0m
test	Run tests	2026-12-03T01:08:47.4438052Z ^[[1m^[[31mE     ^[[0m
test	Run tests	2026-12-03T01:08:47.4438494Z ^[[1m^[[31mE     Full diff:^[[0m
test	Run tests	2026-12-03T01:08:47.4438780Z ^[[1m^[[31mE       [^[[0m
test	Run tests	2026-12-03T01:08:47.4439073Z ^[[1m^[[31mE     +     'text',^[[0m
test	Run tests	2026-12-03T01:08:47.4439394Z ^[[1m^[[31mE           'Groq line',^[[0m
test	Run tests	2026-12-03T01:08:47.4439731Z ^[[1m^[[31mE           'Groq line',^[[0m
test	Run tests	2026-12-03T01:08:47.4440052Z ^[[1m^[[31mE           'Groq line',^[[0m
test	Run tests	2026-12-03T01:08:47.4440406Z ^[[1m^[[31mE           'OCR.space line',^[[0m
test	Run tests	2026-12-03T01:08:47.4440761Z ^[[1m^[[31mE     -     'OCR.space line',^[[0m
test	Run tests	2026-12-03T01:08:47.4441057Z ^[[1m^[[31mE       ]^[[0m
test	Run tests	2026-12-03T01:08:47.4441449Z ----------------------------- Captured stdout call -----------------------------
test	Run tests	2026-12-03T01:08:47.4441904Z   Page 1/5: saved read from Groq (no request sent)
test	Run tests	2026-12-03T01:08:47.4460446Z ##[warning]Groq OCR failed (RuntimeError: Limit 200000 tokens per day (TPD)).
test	Run tests	2026-12-03T01:08:47.4469174Z ##[notice]groq switched off for the rest of this OCR run (RuntimeError).
test	Run tests	2026-12-03T01:08:47.4470595Z ^[[31m^[[1m__________________ test_a_page_read_before_is_not_sent_again ___________________^[[0m
test	Run tests	2026-12-03T01:08:47.4471347Z ^[[1m^[[31mtests/test_vision_reader_limits.py^[[0m:55: in test_a_page_read_before_is_not_sent_again
test	Run tests	2026-12-03T01:08:47.4471853Z     assert calls == {"Gemini fallback (m)": 2}
test	Run tests	2026-12-03T01:08:47.4472366Z ^[[1m^[[31mE   AssertionError: assert {} == {'Gemini fallback (m)': 2}^[[0m
test	Run tests	2026-12-03T01:08:47.4472788Z ^[[1m^[[31mE     ^[[0m
test	Run tests	2026-12-03T01:08:47.4473117Z ^[[1m^[[31mE     Right contains 1 more item:^[[0m
test	Run tests	2026-12-03T01:08:47.4473512Z ^[[1m^[[31mE     {'Gemini fallback (m)': 2}^[[0m
test	Run tests	2026-12-03T01:08:47.4473835Z ^[[1m^[[31mE     ^[[0m
test	Run tests	2026-12-03T01:08:47.4474114Z ^[[1m^[[31mE     Full diff:^[[0m
test	Run tests	2026-12-03T01:08:47.4474399Z ^[[1m^[[31mE     + {}^[[0m
test	Run tests	2026-12-03T01:08:47.4474658Z ^[[1m^[[31mE     - {^[[0m
test	Run tests	2026-12-03T01:08:47.4474990Z ^[[1m^[[31mE     -     'Gemini fallback (m)': 2,^[[0m
test	Run tests	2026-12-03T01:08:47.4475317Z ^[[1m^[[31mE     - }^[[0m
test	Run tests	2026-12-03T01:08:47.4475925Z ----------------------------- Captured stdout call -----------------------------
test	Run tests	2026-12-03T01:08:47.4476344Z   Page 1/2: saved read from Groq (no request sent)
test	Run tests	2026-12-03T01:08:47.4476694Z   Page 2/2: saved read from Groq (no request sent)
test	Run tests	2026-12-03T01:08:47.4477034Z   Page 1/2: saved read from Groq (no request sent)
test	Run tests	2026-12-03T01:08:47.4477365Z   Page 2/2: saved read from Groq (no request sent)
test	Run tests	2026-12-03T01:08:47.4478306Z ^[[31m^[[1m__ test_saved_plain_ocr_is_upgraded_by_an_ai_reader_but_reused_when_none_left __^[[0m
test	Run tests	2026-12-03T01:08:47.4479162Z ^[[1m^[[31mtests/test_vision_reader_limits.py^[[0m:70: in test_saved_plain_ocr_is_upgraded_by_an_ai_reader_but_reused_when_none_left
test	Run tests	2026-12-03T01:08:47.4479691Z     assert calls == {"OCR.space": 1}
test	Run tests	2026-12-03T01:08:47.4480126Z ^[[1m^[[31mE   AssertionError: assert {} == {'OCR.space': 1}^[[0m
test	Run tests	2026-12-03T01:08:47.4480471Z ^[[1m^[[31mE     ^[[0m
test	Run tests	2026-12-03T01:08:47.4480789Z ^[[1m^[[31mE     Right contains 1 more item:^[[0m
test	Run tests	2026-12-03T01:08:47.4481146Z ^[[1m^[[31mE     {'OCR.space': 1}^[[0m
test	Run tests	2026-12-03T01:08:47.4481435Z ^[[1m^[[31mE     ^[[0m
test	Run tests	2026-12-03T01:08:47.4481698Z ^[[1m^[[31mE     Full diff:^[[0m
test	Run tests	2026-12-03T01:08:47.4481972Z ^[[1m^[[31mE     + {}^[[0m
test	Run tests	2026-12-03T01:08:47.4482236Z ^[[1m^[[31mE     - {^[[0m
test	Run tests	2026-12-03T01:08:47.4482536Z ^[[1m^[[31mE     -     'OCR.space': 1,^[[0m
test	Run tests	2026-12-03T01:08:47.4482829Z ^[[1m^[[31mE     - }^[[0m
test	Run tests	2026-12-03T01:08:47.4483209Z ----------------------------- Captured stdout call -----------------------------
test	Run tests	2026-12-03T01:08:47.4483713Z   Page 1/1: saved read from Groq (no request sent)
test	Run tests	2026-12-03T01:08:47.4484046Z   Page 1/1: saved read from Groq (no request sent)
test	Run tests	2026-12-03T01:08:47.4484578Z ^[[31m^[[1m_____________________ test_unread_page_keeps_its_pdf_text ______________________^[[0m
test	Run tests	2026-12-03T01:08:47.4485222Z ^[[1m^[[31mtests/test_vision_reader_limits.py^[[0m:81: in test_unread_page_keeps_its_pdf_text
test	Run tests	2026-12-03T01:08:47.4485652Z     assert (pages, top) == (None, None)
test	Run tests	2026-12-03T01:08:47.4486234Z ^[[1m^[[31mE   AssertionError: assert ([['text'], ['Groq line']], 'Saved read (Groq)') == (None, None)^[[0m
test	Run tests	2026-12-03T01:08:47.4486681Z ^[[1m^[[31mE     ^[[0m
test	Run tests	2026-12-03T01:08:47.4487062Z ^[[1m^[[31mE     At index 0 diff: [['text'], ['Groq line']] != None^[[0m
test	Run tests	2026-12-03T01:08:47.4487414Z ^[[1m^[[31mE     ^[[0m
test	Run tests	2026-12-03T01:08:47.4487672Z ^[[1m^[[31mE     Full diff:^[[0m
test	Run tests	2026-12-03T01:08:47.4488117Z ^[[1m^[[31mE       (^[[0m
test	Run tests	2026-12-03T01:08:47.4488423Z ^[[1m^[[31mE     -     None,^[[0m
test	Run tests	2026-12-03T01:08:47.4488730Z ^[[1m^[[31mE     -     None,^[[0m
test	Run tests	2026-12-03T01:08:47.4489005Z ^[[1m^[[31mE     +     [^[[0m
test	Run tests	2026-12-03T01:08:47.4489299Z ^[[1m^[[31mE     +         [^[[0m
test	Run tests	2026-12-03T01:08:47.4489637Z ^[[1m^[[31mE     +             'text',^[[0m
test	Run tests	2026-12-03T01:08:47.4489960Z ^[[1m^[[31mE     +         ],^[[0m
test	Run tests	2026-12-03T01:08:47.4490261Z ^[[1m^[[31mE     +         [^[[0m
test	Run tests	2026-12-03T01:08:47.4490604Z ^[[1m^[[31mE     +             'Groq line',^[[0m
test	Run tests	2026-12-03T01:08:47.4490933Z ^[[1m^[[31mE     +         ],^[[0m
test	Run tests	2026-12-03T01:08:47.4491213Z ^[[1m^[[31mE     +     ],^[[0m
test	Run tests	2026-12-03T01:08:47.4491546Z ^[[1m^[[31mE     +     'Saved read (Groq)',^[[0m
test	Run tests	2026-12-03T01:08:47.4491856Z ^[[1m^[[31mE       )^[[0m
test	Run tests	2026-12-03T01:08:47.4492236Z ----------------------------- Captured stdout call -----------------------------
test	Run tests	2026-12-03T01:08:47.4492640Z   Page 1/2: saved read from Groq (no request sent)
test	Run tests	2026-12-03T01:08:47.4493028Z   Page 2/2: saved read from Groq (no request sent)
test	Run tests	2026-12-03T01:08:47.4493522Z ^[[33m=============================== warnings summary ===============================^[[0m
test	Run tests	2026-12-03T01:08:47.4494125Z ../../../../../opt/hostedtoolcache/Python/3.12.16/x64/lib/python3.12/site-packages/fitz/__init__.py:17
test	Run tests	2026-12-03T01:08:47.4495072Z   /opt/hostedtoolcache/Python/3.12.16/x64/lib/python3.12/site-packages/fitz/__init__.py:17: FutureWarning: The `fitz` API is deprecated and will be removed in future. Use `import pymupdf` instead.
test	Run tests	2026-12-03T01:08:47.4495746Z     warnings.warn(
test	Run tests	2026-12-03T01:08:47.4495886Z 
test	Run tests	2026-12-03T01:08:47.4496164Z -- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
test	Run tests	2026-12-03T01:08:47.4496744Z ^[[36m^[[1m=========================== short test summary info ============================^[[0m
test	Run tests	2026-12-03T01:08:47.4498696Z ^[[31mFAILED^[[0m tests/test_vision_reader_limits.py::^[[1mtest_pages_read_before_a_reader_runs_out_are_kept^[[0m - AssertionError: assert ['text', 'Groq line', 'Groq line', 'Groq line', 'OCR.space line'] == ['Groq line', 'Groq line', 'Groq line', 'OCR.space line', 'OCR.space line']
test	Run tests	2026-12-03T01:08:47.4499579Z   
test	Run tests	2026-12-03T01:08:47.4499820Z   At index 0 diff: 'text' != 'Groq line'
test	Run tests	2026-12-03T01:08:47.4500078Z   
test	Run tests	2026-12-03T01:08:47.4500283Z   Full diff:
test	Run tests	2026-12-03T01:08:47.4500493Z     [
test	Run tests	2026-12-03T01:08:47.4500692Z   +     'text',
test	Run tests	2026-12-03T01:08:47.4500918Z         'Groq line',
test	Run tests	2026-12-03T01:08:47.4501142Z         'Groq line',
test	Run tests	2026-12-03T01:08:47.4501362Z         'Groq line',
test	Run tests	2026-12-03T01:08:47.4501589Z         'OCR.space line',
test	Run tests	2026-12-03T01:08:47.4501841Z   -     'OCR.space line',
test	Run tests	2026-12-03T01:08:47.4502071Z     ]
test	Run tests	2026-12-03T01:08:47.4502847Z ^[[31mFAILED^[[0m tests/test_vision_reader_limits.py::^[[1mtest_a_page_read_before_is_not_sent_again^[[0m - AssertionError: assert {} == {'Gemini fallback (m)': 2}
test	Run tests	2026-12-03T01:08:47.4503417Z   
test	Run tests	2026-12-03T01:08:47.4503624Z   Right contains 1 more item:
test	Run tests	2026-12-03T01:08:47.4503888Z   {'Gemini fallback (m)': 2}
test	Run tests	2026-12-03T01:08:47.4504126Z   
test	Run tests	2026-12-03T01:08:47.4504310Z   Full diff:
test	Run tests	2026-12-03T01:08:47.4504508Z   + {}
test	Run tests	2026-12-03T01:08:47.4504761Z   - {
test	Run tests	2026-12-03T01:08:47.4505085Z   -     'Gemini fallback (m)': 2,
test	Run tests	2026-12-03T01:08:47.4505359Z   - }
test	Run tests	2026-12-03T01:08:47.4506215Z ^[[31mFAILED^[[0m tests/test_vision_reader_limits.py::^[[1mtest_saved_plain_ocr_is_upgraded_by_an_ai_reader_but_reused_when_none_left^[[0m - AssertionError: assert {} == {'OCR.space': 1}
test	Run tests	2026-12-03T01:08:47.4506848Z   
test	Run tests	2026-12-03T01:08:47.4507056Z   Right contains 1 more item:
test	Run tests	2026-12-03T01:08:47.4507320Z   {'OCR.space': 1}
test	Run tests	2026-12-03T01:08:47.4507528Z   
test	Run tests	2026-12-03T01:08:47.4507818Z   Full diff:
test	Run tests	2026-12-03T01:08:47.4508050Z   + {}
test	Run tests	2026-12-03T01:08:47.4508243Z   - {
test	Run tests	2026-12-03T01:08:47.4508456Z   -     'OCR.space': 1,
test	Run tests	2026-12-03T01:08:47.4508680Z   - }
test	Run tests	2026-12-03T01:08:47.4509540Z ^[[31mFAILED^[[0m tests/test_vision_reader_limits.py::^[[1mtest_unread_page_keeps_its_pdf_text^[[0m - AssertionError: assert ([['text'], ['Groq line']], 'Saved read (Groq)') == (None, None)
test	Run tests	2026-12-03T01:08:47.4510137Z   
test	Run tests	2026-12-03T01:08:47.4510386Z   At index 0 diff: [['text'], ['Groq line']] != None
test	Run tests	2026-12-03T01:08:47.4510674Z   
test	Run tests	2026-12-03T01:08:47.4510866Z   Full diff:
test	Run tests	2026-12-03T01:08:47.4511067Z     (
test	Run tests	2026-12-03T01:08:47.4511266Z   -     None,
test	Run tests	2026-12-03T01:08:47.4511469Z   -     None,
test	Run tests	2026-12-03T01:08:47.4511667Z   +     [
test	Run tests	2026-12-03T01:08:47.4511860Z   +         [
test	Run tests	2026-12-03T01:08:47.4512070Z   +             'text',
test	Run tests	2026-12-03T01:08:47.4512289Z   +         ],
test	Run tests	2026-12-03T01:08:47.4512491Z   +         [
test	Run tests	2026-12-03T01:08:47.4512708Z   +             'Groq line',
test	Run tests	2026-12-03T01:08:47.4512941Z   +         ],
test	Run tests	2026-12-03T01:08:47.4513141Z   +     ],
test	Run tests	2026-12-03T01:08:47.4513359Z   +     'Saved read (Groq)',
test	Run tests	2026-12-03T01:08:47.4513597Z     )
test	Run tests	2026-12-03T01:08:47.4514270Z ^[[31m======= ^[[31m^[[1m4 failed^[[0m, ^[[32m1433 passed^[[0m, ^[[33m7 skipped^[[0m, ^[[33m1 xfailed^[[0m, ^[[33m1 warning^[[0m^[[31m in 44.76s^[[0m^[[31m =======^[[0m
test	Run tests	2026-12-03T01:08:47.6953476Z ##[error]Process completed with exit code 1.
```
