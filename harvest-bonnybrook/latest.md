# Harvest bonnybrook — run 47118548155

- Title: Harvest bonnybrook
- Event: workflow_dispatch · branch main · commit 44ef2c26
- Started: 2026-12-03T13:42:36Z · updated: 2026-12-03T13:45:34Z
- Result: **failure**
- Link: https://github.com/Raphoe-Diocese/parish_harvester/actions/runs/47118548155

## Jobs

- harvest: failure
    - step 'Run tests': failure
- diocese: skipped
- stitch: skipped

## Warnings and errors (4)

- **warning**: Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/cache@v4. For more information see: https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/
- **failure**: Process completed with exit code 1.
- **notice**: groq switched off for the rest of this OCR run (RuntimeError).
- **warning**: Groq OCR failed (RuntimeError: Limit 200000 tokens per day (TPD)).

## Failed step log (last 600 lines)

```
harvest	Run tests	2026-12-03T13:44:55.5421278Z tests/test_parish_status.py::ParishStatusTests::test_harvest_note_copies_into_diagnosis_and_error ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.6277375Z tests/test_parish_status.py::ParishStatusTests::test_last_tested_at_keeps_previous_row_when_item_has_no_stamp ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.6312362Z tests/test_parish_status.py::ParishStatusTests::test_live_recipe_without_evidence_row_is_no_evidence ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7006826Z tests/test_parish_status.py::ParishStatusTests::test_ok_and_stale_rows_record_bulletin_date ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7049645Z tests/test_parish_status.py::ParishStatusTests::test_write_after_patch ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7070339Z tests/test_parish_uploader_pdf.py::TestIsParishUploaderBulletinUrl::test_case_insensitive_extension ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7090609Z tests/test_parish_uploader_pdf.py::TestIsParishUploaderBulletinUrl::test_recognises_every_supported_extension ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7110469Z tests/test_parish_uploader_pdf.py::TestIsParishUploaderBulletinUrl::test_recognises_url_with_cache_bust_query ^[[32mPASSED^[[0m^[[33m [ 68%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7130657Z tests/test_parish_uploader_pdf.py::TestIsParishUploaderBulletinUrl::test_rejects_non_uploader_urls ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7151074Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_docx_url_still_tries_pdf_first ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7170862Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_empty_url_returns_empty ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7190745Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_every_candidate_starts_with_same_base_and_has_cache_bust ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7210627Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_non_uploader_url_returns_empty ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7230911Z tests/test_parish_uploader_pdf.py::TestParishUploaderBulletinCandidates::test_pdf_url_tries_pdf_first_then_all_other_extensions ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7253825Z tests/test_parish_uploader_pdf.py::TestResolveDownloadCandidatesForUploaderUrls::test_non_uploader_url_still_gets_date_rewritten ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7274062Z tests/test_parish_uploader_pdf.py::TestResolveDownloadCandidatesForUploaderUrls::test_non_uploader_url_unaffected_by_use_captured_url ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7295423Z tests/test_parish_uploader_pdf.py::TestResolveDownloadCandidatesForUploaderUrls::test_uploader_url_expands_to_all_extensions_even_with_use_captured_url ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7319372Z tests/test_parish_uploads.py::test_parse_upload_name ^[[32mPASSED^[[0m^[[33m              [ 69%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7357953Z tests/test_parish_uploads.py::test_newest_upload_inside_the_week_wins ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7396238Z tests/test_parish_uploads.py::test_uploads_replace_the_recipe_and_bad_files_fall_back ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7416189Z tests/test_parish_uploads.py::test_no_upload_folder_means_nothing_changes ^[[32mPASSED^[[0m^[[33m [ 69%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7437087Z tests/test_parish_uploads.py::test_pickup_finds_new_uploads_once ^[[32mPASSED^[[0m^[[33m  [ 69%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7458860Z tests/test_parish_uploads.py::test_pickup_state_drops_old_names ^[[32mPASSED^[[0m^[[33m   [ 70%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7526399Z tests/test_parish_uploads.py::test_pickup_maps_every_harvest_diocese ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7549873Z tests/test_parish_uploads.py::test_upload_parish_list_leaves_out_aliases ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7576939Z tests/test_parish_uploads.py::test_upload_page_is_private_and_not_in_search ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7599055Z tests/test_parishofardstraweast_recipe.py::ArdstrawEastRecipeTests::test_recipe_prints_latest_on_parishnews_page ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7620189Z tests/test_parishofardstraweast_recipe.py::ArdstrawEastSkipNameTests::test_form_gdpr_privacy_and_parishioner_are_non_bulletin ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.7641404Z tests/test_parishofardstraweast_recipe.py::ArdstrawEastSkipNameTests::test_href_skip_list_blocks_form_and_keeps_july_article ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.8016077Z tests/test_parishofardstraweast_recipe.py::ArdstrawEastFreshnessTests::test_form_url_has_no_date_and_july_heading_is_stale ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.8039570Z tests/test_parishofmaghera_recipe.py::ParishOfMagheraRecipeTests::test_recipe_stacks_two_images_on_permanent_bulletin_page ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.8072617Z tests/test_patch_report.py::PatchReportTests::test_creates_report_when_missing ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.8127301Z tests/test_patch_report.py::PatchReportTests::test_patches_existing_failed_parish_to_downloaded ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.8153344Z tests/test_patch_report.py::PatchReportTests::test_reconcile_moves_inactive_failed_parishes_to_skipped ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.8185039Z tests/test_patch_report.py::PatchReportTests::test_stale_result_goes_to_stale_rejected_with_timestamp ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.8205717Z tests/test_pdf_compress.py::PdfCompressTests::test_ghostscript_cmd_downsamples_and_linearizes ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.8225761Z tests/test_pdf_compress.py::PdfCompressTests::test_missing_file_returns_false ^[[32mPASSED^[[0m^[[33m [ 70%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.9271343Z tests/test_pdf_compress.py::PdfCompressTests::test_two_page_reportlab_stays_valid ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.9294222Z tests/test_permanent_bulletin_fingerprints.py::test_same_url_same_size_changed_pdf_bytes_are_detectable ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.9315692Z tests/test_permanent_bulletin_fingerprints.py::test_identical_downloaded_pdf_has_same_fingerprint ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.9336684Z tests/test_permanent_bulletin_fingerprints.py::test_missing_file_does_not_produce_fingerprint ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.9569886Z tests/test_permanent_weekly_url_freshness.py::PermanentWeeklyUrlTests::test_current_masthead_overrides_old_wp_upload_directory ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
harvest	Run tests	2026-12-03T13:44:55.9967701Z tests/test_permanent_weekly_url_freshness.py::PermanentWeeklyUrlTests::test_outdated_masthead_does_not_override_old_wp_directory ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.0019777Z tests/test_permanent_weekly_url_freshness.py::PermanentWeeklyUrlTests::test_report_uses_proved_week_not_original_folder_year ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.0041130Z tests/test_pick_strategy.py::test_best_newsletter_link_index_picks_highest_number ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.0062086Z tests/test_pick_strategy.py::test_best_newsletter_link_index_bottom_tiebreak ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.0084095Z tests/test_pick_strategy.py::test_best_newsletter_link_index_portglenone_bulletins_folder ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.0460480Z tests/test_pick_strategy.py::test_best_scored_link_index_prefers_newer_slug_date ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.0836856Z tests/test_pick_strategy.py::test_best_scored_link_index_ignores_garbled_future_year_filename ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.1218644Z tests/test_pick_strategy.py::test_best_scored_link_index_ignores_two_digit_year_archive_slug ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.1594276Z tests/test_pick_strategy.py::test_best_scored_link_index_ignores_garbled_future_year_in_label_text ^[[32mPASSED^[[0m^[[33m [ 71%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.1617868Z tests/test_picker_challenge.py::PickerChallengeTests::test_empty_listing_keeps_pin ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.1640678Z tests/test_picker_challenge.py::PickerChallengeTests::test_equal_or_older_listing_keeps_pin ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.1662441Z tests/test_picker_challenge.py::PickerChallengeTests::test_far_ahead_listing_does_not_beat_pin ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.1684486Z tests/test_picker_challenge.py::PickerChallengeTests::test_newer_listing_beats_stale_pin ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.1706075Z tests/test_picker_challenge.py::PickerChallengeTests::test_next_sunday_on_the_list_does_not_replace_this_sunday ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2078034Z tests/test_picker_challenge.py::PickerChallengeTests::test_undated_pin_beaten_by_this_week_listing ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2100154Z tests/test_pipeline_modules.py::TextExtractTests::test_banner_only_page_is_sparse ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2135983Z tests/test_pipeline_modules.py::TextExtractTests::test_extract_returns_none_for_empty_pdf ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2157145Z tests/test_pipeline_modules.py::TextExtractTests::test_extract_returns_none_for_missing_file ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2178745Z tests/test_pipeline_modules.py::ParishSplitterTests::test_split_finds_parish_sections ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2199295Z tests/test_pipeline_modules.py::SiteHealthTests::test_hostname_from_url ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2227192Z tests/test_pipeline_modules.py::SiteHealthTests::test_ok_resets_strikes ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2250288Z tests/test_pipeline_modules.py::SiteHealthTests::test_probe_dns_localhost_ok ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2283682Z tests/test_pipeline_modules.py::SiteHealthTests::test_record_probe_nxdomain_strikes ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2312879Z tests/test_previous_sunday_schedule_ocr.py::test_previous_sunday_scanned_bulletin_can_prove_current_sunday_schedule ^[[32mPASSED^[[0m^[[33m [ 72%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2345096Z tests/test_previous_sunday_schedule_ocr.py::test_previous_sunday_scan_without_target_schedule_stays_stale ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2367397Z tests/test_previous_sunday_schedule_ocr.py::test_two_week_old_issue_is_not_accepted_by_schedule_ocr ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2391267Z tests/test_previous_sunday_schedule_ocr.py::test_bulletin_dated_at_week_end_can_prove_target_sunday_schedule ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2414668Z tests/test_previous_sunday_schedule_ocr.py::test_week_end_date_without_target_schedule_stays_rejected ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2444234Z tests/test_previous_sunday_schedule_ocr.py::test_future_dated_weekly_issue_is_accepted_only_when_schedule_covers_target ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2607621Z tests/test_previous_sunday_schedule_ocr.py::test_masthead_website_and_previous_issue_do_not_hide_current_schedule ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2637148Z tests/test_priority_queue.py::OneParishDioceseTests::test_cloyne_is_not_fetched_in_every_diocese ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2664699Z tests/test_priority_queue.py::PriorityQueueTests::test_escape_hatch_env_var_disables_priority_reordering ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2687871Z tests/test_priority_queue.py::PriorityQueueTests::test_prioritise_keeps_unseen_parishes_in_original_order ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2711833Z tests/test_priority_queue.py::PriorityQueueTests::test_prioritise_orders_highest_failures_then_alphabetical ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2733408Z tests/test_raphoe_assets.py::RaphoeAssetsTests::test_drumholm_recipe_is_static_pdf ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2754807Z tests/test_raphoe_assets.py::RaphoeAssetsTests::test_raphoe_bruckless_recipe_uses_cloud_folder ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2775952Z tests/test_raphoe_assets.py::RaphoeAssetsTests::test_raphoe_contacts_file_contains_placeholder_entries ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2798294Z tests/test_raphoe_assets.py::RaphoeAssetsTests::test_renamed_raphoe_evidence_file_is_structured ^[[32mPASSED^[[0m^[[33m [ 73%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2818537Z tests/test_reader_count.py::test_page_counts_split_pdf_text_and_sparse_reader ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2846849Z tests/test_reader_count.py::test_record_replaces_a_reread_and_summarises_the_week ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2898454Z tests/test_reader_count.py::test_only_eight_weeks_are_kept ^[[32mPASSED^[[0m^[[33m        [ 74%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2919715Z tests/test_reader_count.py::test_diocese_from_mega_pdf_name ^[[32mPASSED^[[0m^[[33m       [ 74%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2942716Z tests/test_recipe_bom.py::test_kiltubrid_html_capture_is_visible_to_replay_and_fetcher ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2963312Z tests/test_recipe_brain.py::test_mcn_camera_url_is_mcn_live ^[[32mPASSED^[[0m^[[33m       [ 74%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.2984011Z tests/test_recipe_brain.py::test_mayo_listing_is_scrape_not_guid_pin ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3004572Z tests/test_recipe_brain.py::test_theparishioner_listing_is_joomla_pdf ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3024848Z tests/test_recipe_brain.py::test_arklow_homepage_date_is_in_brackets ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3045172Z tests/test_recipe_brain.py::test_armagh_predicted_pdf_skips_listing_challenge ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3065478Z tests/test_recipe_brain.py::test_adamstown_listing_stays_stale ^[[32mPASSED^[[0m^[[33m    [ 74%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3085709Z tests/test_recipe_brain.py::test_ashbourne_403_is_not_a_missing_file ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3106312Z tests/test_recipe_brain.py::test_birr_bodyke_and_kerry_listings ^[[32mPASSED^[[0m^[[33m   [ 74%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3126887Z tests/test_recipe_brain.py::test_bree_and_booterstown_use_the_media_library ^[[32mPASSED^[[0m^[[33m [ 74%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3148852Z tests/test_recipe_brain.py::test_listing_pdfs_proved_31_october ^[[32mPASSED^[[0m^[[33m   [ 74%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3169208Z tests/test_recipe_brain.py::test_churchmedia_is_api_newsletter ^[[32mPASSED^[[0m^[[33m    [ 75%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3189186Z tests/test_recipe_brain.py::test_churchservices_is_pointer_only ^[[32mPASSED^[[0m^[[33m   [ 75%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3209421Z tests/test_recipe_brain.py::test_current_newsletter_is_permanent_redirect ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3232905Z tests/test_recipe_brain.py::test_unskip_permanent_redirect_disables_homepage_rescrape ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3253526Z tests/test_recipe_brain.py::test_unknown_host_has_no_invented_hint ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3273949Z tests/test_recipe_brain.py::test_cloyne_upload_is_the_forbidden_page_trick ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3294297Z tests/test_recipe_brain.py::test_longford_pdf_folder_is_a_stored_step ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3314677Z tests/test_recipe_brain.py::test_brain_steps_hold_the_hunt_lessons ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3334856Z tests/test_recipe_brain.py::test_facebook_is_not_probed ^[[32mPASSED^[[0m^[[33m           [ 75%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3358029Z tests/test_recipe_brain.py::test_parish_site_gets_current_newsletter_and_wp_json_probes ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3378479Z tests/test_recipe_brain.py::test_sunday_guess_includes_cloyne_and_longford_names ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3402294Z tests/test_recipe_brain.py::test_bree_weekend_name_is_18_october_not_2018 ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3425230Z tests/test_recipe_brain.py::test_bree_page_photo_is_this_sunday_once_the_week_rolls ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3496055Z tests/test_recipe_brain.py::test_horeswood_thirtieth_sunday_is_25_october ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3519574Z tests/test_recipe_brain.py::test_ferns_parish_weekend_file_is_this_sunday_not_2018 ^[[32mPASSED^[[0m^[[33m [ 75%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3541901Z tests/test_recipe_brain.py::test_blanchardstown_iso_and_day_span_takes_sunday ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3563223Z tests/test_recipe_brain.py::test_anspideal_irish_october_name_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3584175Z tests/test_recipe_brain.py::test_anspideal_samhain_name_is_1_november ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3956146Z tests/test_recipe_brain.py::test_salthill_october_page_name_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.3982207Z tests/test_recipe_brain.py::test_annagry_251025_in_the_2026_folder_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.4004710Z tests/test_recipe_brain.py::test_tawnawilly_dot_after_oct_is_25_october ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.4034030Z tests/test_recipe_brain.py::test_week_audit_stops_the_book_when_last_week_was_kept ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.4057392Z tests/test_recipe_brain.py::test_kilmyshall_october_name_keeps_the_th ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.4081538Z tests/test_recipe_brain.py::test_clonard_keeps_the_scan_on_or_before_this_sunday ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.4104509Z tests/test_recipe_brain.py::test_st_senan_glued_name_is_18_october_and_rolls ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.4126872Z tests/test_recipe_brain.py::test_remember_win_writes_parish_into_site_patterns ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.4152631Z tests/test_recipe_brain.py::test_scan_skips_aliases_and_does_not_unskip_without_proof ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.4173737Z tests/test_recipe_brain.py::test_missed_week_is_tried_again_and_facebook_stays_skipped ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.4194710Z tests/test_recipe_brain.py::test_recipe_is_inactive_missed_week_stays_runnable ^[[32mPASSED^[[0m^[[33m [ 76%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.4215759Z tests/test_recipe_brain.py::test_cookstown_html_bulletin_recipe_is_active ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.4237897Z tests/test_recipe_brain.py::test_undated_pdf_name_uses_the_date_inside_the_file ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.4259648Z tests/test_recipe_brain.py::test_saved_pdf_with_no_date_in_the_name_gets_the_heading_date ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.4281575Z tests/test_recipe_brain.py::test_front_page_date_does_not_need_the_word_newsletter ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.4305060Z tests/test_recipe_brain.py::test_do_not_reenable_keeps_the_recipe_skipped ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.4328370Z tests/test_recipe_brain_skip_duplicates.py::SkipDuplicatesTests::test_achonry_cloghan_copy_stays_skipped ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.4355030Z tests/test_recipe_brain_skip_duplicates.py::SkipDuplicatesTests::test_duplicate_of_recipes_are_not_rescanned ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.4831464Z tests/test_recipe_dated_pins.py::DatedPinRatchetTests::test_no_new_dated_pins ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.4857292Z tests/test_recipe_health.py::test_recipe_paths_finds_recipes_in_diocese_subfolders ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.4884608Z tests/test_recipe_health.py::test_apply_dns_inactive_flags_checks_nested_recipes ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.4906604Z tests/test_recipe_timeouts.py::RecipeTimeoutTests::test_diagnosis_includes_budget_fields ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.4928021Z tests/test_recipe_timeouts.py::RecipeTimeoutTests::test_low_saved_total_timeout_is_not_used_alone ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.4949233Z tests/test_recipe_timeouts.py::RecipeTimeoutTests::test_observed_load_ms_still_wins_when_present ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.4971253Z tests/test_recipe_timeouts.py::RecipeTimeoutTests::test_timeout_field_derives_total_budget_not_60s_default ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.5357280Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_ballymoney_yy_mm_dd_filename_this_week_beats_last_week ^[[32mPASSED^[[0m^[[33m [ 77%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.5379420Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_bishops_pastoral_letter_is_non_bulletin ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.5757708Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_dd_mm_yy_dot_filename_outscores_yy_mm_dd_misreading ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.5960219Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_pdfemb_url_prefers_pdf_embedder_links ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.5984714Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_stacked_bulletin_image_urls_falls_back_for_lazy_loaded_images ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.6008862Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_stacked_bulletin_image_urls_keeps_dom_order ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.6034440Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_stacked_bulletin_image_urls_keeps_wix_1x_page_scans ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.6058728Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_find_stacked_bulletin_image_urls_supports_last_position ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.6080516Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_gdpr_pdf_is_non_bulletin ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.6179932Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_glenariffe_august_feast_outscores_july ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.6565259Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_godaddy_uuid_path_does_not_fake_a_date ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.6940163Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_kincasslagh_app_uploads_august_beats_july_yyyymmdd ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.7323452Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_newer_newsletter_scores_higher ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.7346235Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_newsletter_docx_is_bulletin ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
harvest	Run tests	2026-12-03T13:44:56.7544547Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_opaque_hash_does_not_inflate_bulletin_score ^[[32mPASSED^[[0m^[[33m [ 78%]^[[0m
harvest	Run tests	2026-12-03T13:44:59.2608952Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_print_to_pdf_honours_skip_listing_nav ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
harvest	Run tests	2026-12-03T13:44:59.2847209Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_recent_undated_slug_outscores_old_dated_slug ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
harvest	Run tests	2026-12-03T13:44:59.2880104Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_auto_goto_start_url_before_click ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
harvest	Run tests	2026-12-03T13:44:59.2917535Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_crop_screenshot_step ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
harvest	Run tests	2026-12-03T13:45:04.2998782Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_html_step ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
harvest	Run tests	2026-12-03T13:45:06.3060752Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_image_stack_step ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
harvest	Run tests	2026-12-03T13:45:06.3585533Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_image_step ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
harvest	Run tests	2026-12-03T13:45:11.3678164Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_supports_print_to_pdf_step ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
harvest	Run tests	2026-12-03T13:45:16.3762372Z tests/test_replay_recipe_steps.py::ClaudyBulletinFilterTests::test_replay_recipe_uses_recipe_timeout_field ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
harvest	Run tests	2026-12-03T13:45:16.4478983Z tests/test_replay_recipe_steps.py::TestNavigationWaitUntil::test_find_mdocs_pdf_urls_includes_mdocs_file_query ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
harvest	Run tests	2026-12-03T13:45:16.5207457Z tests/test_replay_recipe_steps.py::TestNavigationWaitUntil::test_find_mdocs_pdf_urls_prefers_newest_dated_pdf ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
harvest	Run tests	2026-12-03T13:45:16.5231200Z tests/test_replay_recipe_steps.py::TestNavigationWaitUntil::test_recipe_navigation_wait_until_reads_recipe_field ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
harvest	Run tests	2026-12-03T13:45:18.5303327Z tests/test_replay_recipe_steps.py::TestNavigationWaitUntil::test_replay_goto_uses_commit_when_recipe_requests_it ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
harvest	Run tests	2026-12-03T13:45:18.5326614Z tests/test_replay_timeouts.py::ReplayTimeoutTests::test_antrim_recipe_uses_host_profile_timeout_and_commit ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
harvest	Run tests	2026-12-03T13:45:18.5348451Z tests/test_replay_timeouts.py::ReplayTimeoutTests::test_recipe_explicit_navigation_overrides_host ^[[32mPASSED^[[0m^[[33m [ 79%]^[[0m
harvest	Run tests	2026-12-03T13:45:18.5369401Z tests/test_replay_timeouts.py::ReplayTimeoutTests::test_recipe_timeout_ms_respected ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
harvest	Run tests	2026-12-03T13:45:18.5391476Z tests/test_replay_timeouts.py::ReplayTimeoutTests::test_start_url_from_goto_step ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
harvest	Run tests	2026-12-03T13:45:18.5645956Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_accepts_genuinely_current_long_html_bulletin ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
harvest	Run tests	2026-12-03T13:45:18.5681972Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_accepts_pdf_within_page_limit ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
harvest	Run tests	2026-12-03T13:45:18.5723893Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_rejects_and_deletes_pdf_over_page_limit ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
harvest	Run tests	2026-12-03T13:45:18.6180451Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_rejects_long_html_bulletin_with_previous_week_heading ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
harvest	Run tests	2026-12-03T13:45:18.6208152Z tests/test_replay_verify_pdf.py::VerifyBulletinPdfTests::test_unreadable_file_does_not_raise ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
harvest	Run tests	2026-12-03T13:45:18.6412655Z tests/test_report_alias_stale_conflict.py::test_canonical_stale_file_not_counted_again_as_undated_alias_success ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
harvest	Run tests	2026-12-03T13:45:18.6435253Z tests/test_report_alias_stale_conflict.py::test_current_dated_alias_not_erased_even_if_canonical_was_stale ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
harvest	Run tests	2026-12-03T13:45:18.6456733Z tests/test_report_alias_stale_conflict.py::test_unrelated_source_maintained_even_if_parish_alias ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
harvest	Run tests	2026-12-03T13:45:18.6480497Z tests/test_report_alias_stale_conflict.py::test_same_document_detected_across_google_drive_url_formats ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
harvest	Run tests	2026-12-03T13:45:18.6501340Z tests/test_report_alias_stale_conflict.py::test_unrelated_failed_canonical_does_not_suppress_alias_download ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
harvest	Run tests	2026-12-03T13:45:18.6880825Z tests/test_report_alias_stale_conflict.py::test_merged_reports_do_not_restore_undated_false_success ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
harvest	Run tests	2026-12-03T13:45:18.7085197Z tests/test_report_alias_stale_conflict.py::test_other_parish_untouched ^[[32mPASSED^[[0m^[[33m [ 80%]^[[0m
harvest	Run tests	2026-12-03T13:45:18.7134937Z tests/test_report_error_pages.py::PdfErrorPageTests::test_502_and_500_internal_server_error_are_flagged ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
harvest	Run tests	2026-12-03T13:45:18.7169365Z tests/test_report_error_pages.py::PdfErrorPageTests::test_apache_503_service_unavailable_is_flagged ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
harvest	Run tests	2026-12-03T13:45:18.7203652Z tests/test_report_error_pages.py::PdfErrorPageTests::test_blank_no_text_pdf_is_not_flagged ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
harvest	Run tests	2026-12-03T13:45:18.7237899Z tests/test_report_error_pages.py::PdfErrorPageTests::test_collection_500_number_is_not_flagged ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
harvest	Run tests	2026-12-03T13:45:18.7272142Z tests/test_report_error_pages.py::PdfErrorPageTests::test_error_page_text_is_flagged ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
harvest	Run tests	2026-12-03T13:45:18.7318162Z tests/test_report_error_pages.py::PdfErrorPageTests::test_generate_report_routes_error_page_to_failed ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.1511419Z tests/test_report_error_pages.py::PdfErrorPageTests::test_ok_download_writes_proof_pdf_not_zip ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.1549660Z tests/test_report_error_pages.py::PdfErrorPageTests::test_real_short_bulletin_text_is_not_flagged ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.1588654Z tests/test_report_error_pages.py::PdfErrorPageTests::test_result_to_report_entry_routes_error_page_to_failed ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.1615401Z tests/test_report_error_pages.py::PdfErrorPageTests::test_unreadable_file_is_not_flagged ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.1639829Z tests/test_report_quality_directory.py::ReportQualityTests::test_directory_html_capture_rejected_for_major_dioceses ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.1662722Z tests/test_report_quality_directory.py::ReportQualityTests::test_future_edition_rejected_from_prior_sunday ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.1690329Z tests/test_report_quality_directory.py::ReportQualityTests::test_future_weekly_range_with_target_mass_schedule_is_kept ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.1712085Z tests/test_report_quality_directory.py::ReportQualityTests::test_historical_kincasslagh_pdf_is_not_counted_as_current ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.1733461Z tests/test_report_quality_directory.py::ReportQualityTests::test_real_downloadable_diocesan_pdf_is_not_blocked ^[[32mPASSED^[[0m^[[33m [ 81%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.1755051Z tests/test_report_quality_directory.py::ReportQualityTests::test_real_parish_news_article_is_not_blocked ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.1776731Z tests/test_report_quality_directory.py::ReportQualityTests::test_reclassify_without_counting_fake_as_success ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.1798026Z tests/test_report_quality_directory.py::ReportQualityTests::test_repeated_diocesan_safeguarding_pdf_rejected ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.2189706Z tests/test_report_quality_directory.py::ReportQualityTests::test_status_rejects_saved_false_successes_without_rewriting_report ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.2221932Z tests/test_retention.py::RetentionDryRunTests::test_dry_run_makes_no_changes ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.2248131Z tests/test_retention.py::RetentionOldFilesTests::test_default_policy_disables_archives ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.2280327Z tests/test_retention.py::RetentionOldFilesTests::test_mega_pdfs_never_deleted ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.2310165Z tests/test_retention.py::RetentionOldFilesTests::test_old_archives_deleted ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.2340725Z tests/test_retention.py::RetentionOldFilesTests::test_old_individual_pdfs_deleted_without_zip ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.2370562Z tests/test_retention.py::RetentionOldFilesTests::test_recent_pdfs_not_touched ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.2397175Z tests/test_retention.py::RetentionOldFilesTests::test_report_keys_present ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.2421914Z tests/test_retention.py::RetentionHardCapTests::test_default_policy_loaded_when_no_file ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.2452413Z tests/test_retention.py::RetentionHardCapTests::test_hard_cap_triggers_warning ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.2483072Z tests/test_retention.py::RetentionPolicyTests::test_custom_policy_respected ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.2506417Z tests/test_retention.py::RetentionWorkflowTests::test_harvest_workflow_has_no_disabled_pdf_cleanup ^[[32mPASSED^[[0m^[[33m [ 82%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.2530094Z tests/test_retention.py::RetentionWorkflowTests::test_workflow_does_not_auto_run_after_harvest ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.2554710Z tests/test_roslea_weekly_prediction.py::test_roslea_predicted_weekly_finds_verified_15_november_pdf ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.2579968Z tests/test_roslea_weekly_prediction.py::test_roslea_rolls_forward_to_next_sunday_without_manual_repin ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.2603699Z tests/test_saved_bulletin_dates.py::test_later_sunday_line_without_the_word_newsletter ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.2627645Z tests/test_saved_bulletin_dates.py::test_october_front_page_is_not_replaced_by_a_later_mass_time ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.2649654Z tests/test_saved_bulletin_dates.py::test_a_later_full_sunday_does_not_override_an_october_front_page ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.2670760Z tests/test_saved_bulletin_dates.py::test_death_date_is_not_the_issue_date ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.2745740Z tests/test_saved_bulletin_dates.py::test_thirty_second_sunday_and_2026_is_this_sunday ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.2769432Z tests/test_saved_bulletin_dates.py::test_thirty_second_sunday_with_no_year_stays_blank ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.2845769Z tests/test_saved_bulletin_dates.py::test_thirty_second_sunday_in_another_year_is_not_this_sunday ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.2881903Z tests/test_saved_bulletin_dates.py::test_row_url_fills_a_blank_pdf_when_the_parser_reads_this_week ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.7804803Z tests/test_saved_bulletin_dates.py::test_09_11_08_filename_is_not_this_sunday ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.7848177Z tests/test_saved_bulletin_dates.py::test_later_page_is_read_from_the_pdf_itself ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.7886568Z tests/test_saved_bulletin_dates.py::test_ocr_text_counts_only_inside_this_week ^[[32mPASSED^[[0m^[[33m [ 83%]^[[0m
harvest	Run tests	2026-12-03T13:45:19.7918686Z tests/test_saved_bulletin_dates.py::test_missing_tesseract_leaves_a_photo_blank ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
harvest	Run tests	2026-12-03T13:45:20.2866779Z tests/test_saved_bulletin_dates.py::test_script_writes_only_a_date_inside_the_week ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
harvest	Run tests	2026-12-03T13:45:20.8340725Z tests/test_saved_bulletin_dates.py::test_blank_pdf_keeps_an_in_week_filename_and_not_09_11_08 ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
harvest	Run tests	2026-12-03T13:45:20.8376214Z tests/test_saved_bulletin_dates.py::test_in_week_url_is_kept_when_pdf_heading_is_empty ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
harvest	Run tests	2026-12-03T13:45:20.8399978Z tests/test_saved_bulletin_dates.py::test_october_front_page_this_week_url_uses_leftover_filename_win ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
harvest	Run tests	2026-12-03T13:45:20.8422698Z tests/test_saved_bulletin_dates.py::test_all_saints_front_page_this_week_url_stays_out ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
harvest	Run tests	2026-12-03T13:45:20.8445244Z tests/test_saved_bulletin_dates.py::test_irish_in_week_date_is_this_sunday ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
harvest	Run tests	2026-12-03T13:45:20.8467190Z tests/test_saved_bulletin_dates.py::test_irish_outside_week_is_not_this_sunday ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
harvest	Run tests	2026-12-03T13:45:20.8489116Z tests/test_saved_bulletin_dates.py::test_irish_death_line_is_not_the_issue_date ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.3755038Z tests/test_saved_bulletin_dates.py::test_blank_pdf_never_invents_harvest_sunday ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.3805296Z tests/test_saved_bulletin_dates.py::test_script_reads_a_pdf_from_current ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.6332452Z tests/test_saved_bulletin_dates.py::test_script_fills_report_downloaded_rows ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.7620075Z tests/test_scan_pasted_sites.py::test_missing_parish_gets_brain_probe_urls_and_saved_sunday_is_skipped ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.7647263Z tests/test_scoreboard.py::test_build_scoreboard_counts_and_watchlist ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.7675962Z tests/test_send_test_comms.py::SendTestCommsTests::test_back_room_fetches_fresh_parish_status ^[[32mPASSED^[[0m^[[33m [ 84%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.7698920Z tests/test_send_test_comms.py::SendTestCommsTests::test_ballinascreen_uses_wix_predictor_then_print_to_pdf ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.7744662Z tests/test_send_test_comms.py::SendTestCommsTests::test_c3_rate_limit_one_poller_locate_errors ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.7781225Z tests/test_send_test_comms.py::SendTestCommsTests::test_c4_dead_extension_symbols_removed ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.7804305Z tests/test_send_test_comms.py::SendTestCommsTests::test_dispatch_explains_404 ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.7835403Z tests/test_send_test_comms.py::SendTestCommsTests::test_failed_dispatch_is_not_treated_as_pending ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.7860457Z tests/test_send_test_comms.py::SendTestCommsTests::test_harvest_commits_parish_status_after_single_parish ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.7884032Z tests/test_send_test_comms.py::SendTestCommsTests::test_harvest_run_name_and_single_parish_queue ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.7913517Z tests/test_send_test_comms.py::SendTestCommsTests::test_harvest_yml_options_cover_every_recipe_folder ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.7949902Z tests/test_send_test_comms.py::SendTestCommsTests::test_manifest_bumped_for_extension_js ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.7973200Z tests/test_send_test_comms.py::SendTestCommsTests::test_poll_finishes_on_fresh_parish_status ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.7998778Z tests/test_send_test_comms.py::SendTestCommsTests::test_problems_console_queue_labels ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8037572Z tests/test_send_test_comms.py::SendTestCommsTests::test_send_test_uses_saved_recipe_when_local_steps_incomplete ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8061179Z tests/test_send_test_comms.py::SendTestCommsTests::test_stteresas_uses_wp_json_post_images ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8087045Z tests/test_shared_bulletin_single_publication.py::test_one_shared_drive_bulletin_downloaded_once_with_coverage_retained ^[[32mPASSED^[[0m^[[33m [ 85%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8109221Z tests/test_shared_bulletin_single_publication.py::test_shared_parish_same_drive_file_id_without_hash_collapses ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8131173Z tests/test_shared_bulletin_single_publication.py::test_two_different_pdfs_from_shared_parish_are_never_silently_erased ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8153421Z tests/test_shared_bulletin_single_publication.py::test_conflicting_hashes_veto_even_identical_permanent_url ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8175293Z tests/test_shared_bulletin_single_publication.py::test_conflicting_issue_dates_veto_duplicate_even_same_drive_id ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8197071Z tests/test_shared_bulletin_single_publication.py::test_identical_pdf_from_unrelated_parishes_is_not_automatically_collapsed ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8219183Z tests/test_shared_bulletin_single_publication.py::test_alias_download_with_missing_canonical_is_flagged_not_invented ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8241442Z tests/test_shared_bulletin_single_publication.py::test_previous_week_shared_metadata_does_not_survive_new_harvest ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8264859Z tests/test_shared_bulletin_single_publication.py::test_parallel_diocese_reports_are_deduplicated_after_merge ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8288392Z tests/test_since_6_nov_a.py::Since6NovRecipeTests::test_balally_uses_wp_json_not_a_pinned_pdf ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8311109Z tests/test_since_6_nov_a.py::Since6NovRecipeTests::test_cappoquin_uses_wp_json_not_the_july_listing ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8337465Z tests/test_since_6_nov_a.py::Since6NovRecipeTests::test_confey_pattern_keeps_both_full_pages ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8361226Z tests/test_since_6_nov_a.py::Since6NovRecipeTests::test_confey_stacks_two_listing_images ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8399418Z tests/test_site_builder.py::SiteBuilderTests::test_disabled_parishes_have_no_external_az_href ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8422460Z tests/test_site_builder.py::SiteBuilderTests::test_mega_pdf_url_stamps_harvest_clock ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8452452Z tests/test_site_builder.py::SiteBuilderTests::test_ocr_links_only_use_the_requested_bulletin_week ^[[32mPASSED^[[0m^[[33m [ 86%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8583927Z tests/test_site_builder.py::SiteBuilderTests::test_run_writes_live_and_placeholder_pages ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8612425Z tests/test_site_builder.py::SiteBuilderTests::test_short_ocr_filename_is_used_when_the_folder_name_is_longer ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8636822Z tests/test_site_chrome.py::ScrollTopInnerBoxTests::test_scroll_top_js_watches_inner_pdf_and_ocr_boxes ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8660651Z tests/test_site_discovery.py::DateTests::test_day_month_without_year_uses_harvest_year ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8683518Z tests/test_site_discovery.py::DateTests::test_full_dates ^[[32mPASSED^[[0m^[[33m          [ 87%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8705852Z tests/test_site_discovery.py::DateTests::test_window_is_friday_to_saturday_after ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8727966Z tests/test_site_discovery.py::EligibilityTests::test_placeholder_detection ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8750575Z tests/test_site_discovery.py::EligibilityTests::test_shared_and_facebook_recipes_are_not_searched ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8773406Z tests/test_site_discovery.py::EligibilityTests::test_social_and_directory_hosts_are_not_searched ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8797669Z tests/test_site_discovery.py::LinkTests::test_bulletin_pages_are_same_site_only ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8822772Z tests/test_site_discovery.py::LinkTests::test_document_candidates_skip_policies_and_logos ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8846931Z tests/test_site_discovery.py::LinkTests::test_wordpress_upload_date_only_counts_for_named_newsletters ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8874971Z tests/test_site_discovery.py::DiscoverTests::test_follows_newsletter_page_and_saves_this_weeks_pdf ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8900185Z tests/test_site_discovery.py::DiscoverTests::test_last_weeks_file_only_means_no_file ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.8924358Z tests/test_site_discovery.py::DiscoverTests::test_never_searches_a_diocese_card ^[[32mPASSED^[[0m^[[33m [ 87%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.9002420Z tests/test_site_discovery.py::FetchEntrySkipTests::test_placeholder_without_file_is_skipped_not_failed ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.9066926Z tests/test_site_discovery.py::FetchEntrySkipTests::test_skipped_real_site_found_by_discovery ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.9109518Z tests/test_site_discovery.py::LatePickupTests::test_harvest_choice_names_match_harvest_yml ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.9133601Z tests/test_site_discovery.py::UploadFolderYearTests::test_december_folder_january_issue ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.9156799Z tests/test_site_discovery.py::UploadFolderYearTests::test_explicit_year_beats_an_old_upload_folder ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.9179954Z tests/test_site_discovery.py::UploadFolderYearTests::test_yearless_name_takes_the_upload_folder_year ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.9203048Z tests/test_site_discovery.py::BrainMemoryTests::test_memory_file_cannot_block_the_harvest_push ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.9233526Z tests/test_site_discovery.py::BrainMemoryTests::test_win_is_remembered_and_the_page_is_read_first_next_time ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.9297801Z tests/test_site_discovery.py::MeathHubRegressionTests::test_placeholder_on_a_diocesan_hub_still_gets_the_missed_week_probe ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.9359313Z tests/test_site_discovery.py::MeathHubRegressionTests::test_placeholder_without_file_is_skipped_not_failed ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.9423330Z tests/test_site_discovery.py::MeathHubRegressionTests::test_skipped_real_site_found_by_discovery ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
harvest	Run tests	2026-12-03T13:45:21.9752273Z tests/test_site_memory_generated.py::test_site_memory_js_matches_site_patterns ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.0301128Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_annagry_pdf_has_sidebar_gutter ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.0327631Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_annagry_vision_looks_smashed_irish_does_not ^[[32mPASSED^[[0m^[[33m [ 88%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.0356799Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_clean_column_read_beats_smashed_even_with_ordinals ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.0530267Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_column_gutter_finds_sidebar_not_midpage ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.0554691Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_irish_body_is_not_sparse ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.0620710Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_prefer_embedded_pages_restores_church_car_park ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.0845656Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_printed_column_rule_is_a_gutter ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.0876273Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_repair_leaves_born_digital_page ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.0982684Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_repair_replaces_smashed_image_page ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.1007170Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_scan_speckle_dropped_but_short_notices_kept ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.1035832Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_smashed_embedded_text_is_sent_to_vision ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.1058954Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_split_and_join_plain_page_markers ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.1111989Z tests/test_sparse_page_ocr.py::SparsePageOcrHtmlTests::test_vision_page_cap_keeps_sparse_first ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.1138865Z tests/test_sparse_page_ocr.py::OcrTierOrderTests::test_all_embedded_sends_zero_pages_to_vision ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.1164876Z tests/test_sparse_page_ocr.py::OcrTierOrderTests::test_mixed_mega_sends_only_sparse_pages_to_vision ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.1188397Z tests/test_stagnesbelfast_bulletin_recipe.py::test_st_agnes_recipe_reenabled_for_html_bulletin ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.1212137Z tests/test_stagnesbelfast_bulletin_recipe.py::test_st_agnes_picks_current_15_nov_post_not_prior_sunday ^[[32mPASSED^[[0m^[[33m [ 89%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.1236545Z tests/test_stagnesbelfast_bulletin_recipe.py::test_st_agnes_picks_22_nov_when_published_without_manual_repin ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.1279431Z tests/test_stale_discovery_rescue.py::StaleDiscoveryRescueTests::test_no_scanner_row_keeps_stale_path ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.1319131Z tests/test_stale_discovery_rescue.py::StaleDiscoveryRescueTests::test_rescue_that_is_itself_stale_is_refused ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.1362383Z tests/test_stale_discovery_rescue.py::StaleDiscoveryRescueTests::test_scanner_file_replaces_stale_file ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.1641238Z tests/test_stale_mega_gate.py::ReclassifyStaleDownloadedTests::test_dated_last_week_url_leaves_downloaded ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.1796474Z tests/test_stale_mega_gate.py::BuildMegaStitchResultsTests::test_empty_url_old_heading_rejected_from_stitch ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.1959675Z tests/test_stale_mega_gate.py::BuildMegaStitchResultsTests::test_orphan_pdf_on_disk_is_not_stitched ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.2117699Z tests/test_stale_mega_gate.py::SafetyNetEmptyUrlTests::test_empty_url_with_old_pdf_heading_is_stale ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.2155586Z tests/test_status_missing_rows.py::StatusMissingRowTests::test_evidence_row_but_no_report_row_says_so ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.2190750Z tests/test_status_missing_rows.py::StatusMissingRowTests::test_shared_bulletin_alias_is_not_no_evidence ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.2839550Z tests/test_status_missing_rows.py::RepoRecipeEvidenceTests::test_every_active_recipe_has_an_evidence_row_or_is_a_shared_alias ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.4522437Z tests/test_stitcher_junk_pages.py::StitcherJunkPageTests::test_error_page_excluded_but_real_page_kept ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.6215047Z tests/test_stitcher_junk_pages.py::StitcherJunkPageTests::test_first_november_left_out_and_irish_this_week_stays ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.7845960Z tests/test_stitcher_junk_pages.py::StitcherJunkPageTests::test_irish_bilingual_short_page_kept ^[[32mPASSED^[[0m^[[33m [ 90%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.9538070Z tests/test_stitcher_junk_pages.py::StitcherRepeatedPageTests::test_repeated_pages_of_one_parish_kept_once ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.9563504Z tests/test_sunday_stitch_single_guard.py::test_sunday_stitch_uses_one_snapshot_and_one_guard ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.9588957Z tests/test_sunday_stitch_single_guard.py::test_blocked_stitch_preserves_candidate_without_approving_it_for_ocr ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.9614449Z tests/test_sunday_stitch_single_guard.py::test_matrix_slice_keeps_parish_pdfs_until_stitch_downloads_them ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.9650820Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_clean_ocr_line_keeps_real_ordinals ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
harvest	Run tests	2026-12-03T13:45:22.9732648Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_collapse_ardara_style_bulletin_dump ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0033442Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_collapse_keeps_real_short_words ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0074368Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_collapse_midword_splits_and_glyphs ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0132529Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_collapse_ocr_spacing_fixes_letter_spaced_titles ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0198487Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_extract_all_keeps_mixed_pages ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0222730Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_pick_richer_keeps_boxed_notice ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0246135Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_pick_richer_keeps_legible_extra_notices ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0275614Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_pick_richer_rejects_longer_glyph_garbage ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0330973Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_prefer_embedded_beats_incomplete_vision ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0394759Z tests/test_text_extract.py::PreferEmbeddedTextTests::test_sparse_page_keeps_vision ^[[32mPASSED^[[0m^[[33m [ 91%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0419951Z tests/test_train_matching.py::ParishMatchingTests::test_background_js_does_not_auto_show_toolbar ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0443953Z tests/test_train_matching.py::ParishMatchingTests::test_background_normalizes_recipe_to_single_terminal_url ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0467512Z tests/test_train_matching.py::ParishMatchingTests::test_build_mark_step_validates_http_and_supported_actions ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0509756Z tests/test_train_matching.py::ParishMatchingTests::test_build_parish_header_pdf_sets_new_window_for_website_link ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0533338Z tests/test_train_matching.py::ParishMatchingTests::test_bulletin_page_limit_constant ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0557279Z tests/test_train_matching.py::ParishMatchingTests::test_click_tracker_script_is_invisible_and_records_clicks ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0594295Z tests/test_train_matching.py::ParishMatchingTests::test_content_js_auto_shows_toolbar_on_training_bindings ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0620221Z tests/test_train_matching.py::ParishMatchingTests::test_deploy_pages_builds_extension_update_assets ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0658507Z tests/test_train_matching.py::ParishMatchingTests::test_extension_manifest_and_toolbar_are_present ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0681949Z tests/test_train_matching.py::ParishMatchingTests::test_extension_version_bump_workflow_configuration ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0708492Z tests/test_train_matching.py::ParishMatchingTests::test_harvest_workflow_runs_tests_before_harvester ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0732673Z tests/test_train_matching.py::ParishMatchingTests::test_main_deletes_single_pdfs_after_diocese_mega ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0764747Z tests/test_train_matching.py::ParishMatchingTests::test_match_parish_handles_common_name_variants ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0790994Z tests/test_train_matching.py::ParishMatchingTests::test_match_parish_ignores_nested_parenthetical_parts ^[[32mPASSED^[[0m^[[33m [ 92%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0817594Z tests/test_train_matching.py::ParishMatchingTests::test_match_parish_mismatch_error_lists_detected_parishes ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0842316Z tests/test_train_matching.py::ParishMatchingTests::test_ocr_bulletin_workflow_configuration ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0867696Z tests/test_train_matching.py::ParishMatchingTests::test_ocr_convert_beautifying_markup ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.0893806Z tests/test_train_matching.py::ParishMatchingTests::test_ocr_convert_provider_fallback_order ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.1532510Z tests/test_train_matching.py::ParishMatchingTests::test_ocr_staging_rejects_old_index_and_accepts_matching_pair ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.1560828Z tests/test_train_matching.py::ParishMatchingTests::test_operator_console_hides_wizard_and_uses_directory_details ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.1614978Z tests/test_train_matching.py::ParishMatchingTests::test_parish_header_has_new_window_link ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.1642166Z tests/test_train_matching.py::ParishMatchingTests::test_parse_evidence_file_handles_header_and_url_format_variants ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.1669305Z tests/test_train_matching.py::ParishMatchingTests::test_popup_version_and_diagnostics_controls_exist ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.2279495Z tests/test_train_matching.py::ParishMatchingTests::test_problematic_real_world_parishes_match_from_repository_file ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.2332432Z tests/test_train_matching.py::ParishMatchingTests::test_seven_orphan_evidence_keys_and_alias_skips ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.4297686Z tests/test_train_matching.py::ParishMatchingTests::test_stitch_mega_pdf_includes_long_bulletin_with_fresh_heading ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.5971962Z tests/test_train_matching.py::ParishMatchingTests::test_stitch_mega_pdf_skips_oversized_bulletins ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.5997764Z tests/test_train_matching.py::ParishMatchingTests::test_train_auto_shows_toolbar_via_postmessage ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6022633Z tests/test_train_matching.py::ParishMatchingTests::test_training_uses_persistent_context_with_extension_args ^[[32mPASSED^[[0m^[[33m [ 93%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6048400Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_candidate_score_current_week_beats_undated ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6073677Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_candidate_score_may3_over_apr26_realistic_urls ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6098883Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_candidate_score_prefers_target_week_over_older ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6123731Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_candidate_score_stale_dates_ranked_below_undated ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6148317Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_candidate_date_combines_parsers ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6171379Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_ddmmyyyy ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6196162Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_iso_format ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6220084Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_iso_nodash ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6245604Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_month_abbrev_trailing_dot ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6269864Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_ordinal ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6293616Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_plain_dash ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6317192Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_spaces ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6340684Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_slug_underscore ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6366424Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_weekend_yyyymmdddd ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6391555Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_wix_split_year ^[[32mPASSED^[[0m^[[33m [ 94%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6418936Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_extract_date_year_monthname_day_glued ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6444210Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_rewrite_date_url_preserves_ordinal_slug ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6468994Z tests/test_train_matching.py::UrlDateParsingAndScoringTests::test_rewrite_date_url_wix_slug_across_years ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6502775Z tests/test_train_matching.py::ToolbarImprovementsTests::test_chrome_interstitial_detection ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6535895Z tests/test_train_matching.py::ToolbarImprovementsTests::test_chrome_storage_guarded_in_main_world ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6568384Z tests/test_train_matching.py::ToolbarImprovementsTests::test_dock_button ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6602885Z tests/test_train_matching.py::ToolbarImprovementsTests::test_drag_clamp ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6635652Z tests/test_train_matching.py::ToolbarImprovementsTests::test_interstitial_result_list_scrollable ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6669075Z tests/test_train_matching.py::ToolbarImprovementsTests::test_no_bulletin_button ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6703614Z tests/test_train_matching.py::ToolbarImprovementsTests::test_no_bulletin_train_handler ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6736356Z tests/test_train_matching.py::ToolbarImprovementsTests::test_pick_newest_recommended_label ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6770438Z tests/test_train_matching.py::ToolbarImprovementsTests::test_scroll_container_declared_before_use ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6803998Z tests/test_train_matching.py::ToolbarImprovementsTests::test_toolbar_max_height_set ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6838130Z tests/test_train_matching.py::ToolbarImprovementsTests::test_toolbar_scroll_container ^[[32mPASSED^[[0m^[[33m [ 95%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6870405Z tests/test_train_matching.py::PickImageModeTests::test_pick_image_button_in_wizard ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6901946Z tests/test_train_matching.py::PickImageModeTests::test_pick_image_cleans_up_on_close ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6934393Z tests/test_train_matching.py::PickImageModeTests::test_pick_image_confirmation ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6965900Z tests/test_train_matching.py::PickImageModeTests::test_pick_image_mode_exists ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.6998827Z tests/test_train_matching.py::DeadUrlTests::test_bare_timeout_not_in_dead_url_errors ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.7034140Z tests/test_train_matching.py::DeadUrlTests::test_dead_page_overlay_removed ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.7066570Z tests/test_train_matching.py::DeadUrlTests::test_dead_url_handler_in_mark_download ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.7099553Z tests/test_train_matching.py::DeadUrlTests::test_train_catches_navigation_errors ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.7132080Z tests/test_train_matching.py::DeadUrlTests::test_train_writes_dead_recipe ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.7165433Z tests/test_train_matching.py::WixViewerTests::test_wix_download_instruction_correct ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.7197053Z tests/test_train_matching.py::WixViewerTests::test_wix_url_extraction ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.7228328Z tests/test_train_matching.py::WixViewerTests::test_wix_viewer_detected ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.7260488Z tests/test_train_matching.py::WixViewerTests::test_wix_viewer_type_in_detect ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.7286357Z tests/test_train_matching.py::BlobUrlTests::test_blob_url_not_saved_to_recipe ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.7311085Z tests/test_train_matching.py::BlobUrlTests::test_blob_url_rejected ^[[32mPASSED^[[0m^[[33m [ 96%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.7336029Z tests/test_train_matching.py::BlobUrlTests::test_blob_url_substitution ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.7361208Z tests/test_train_matching.py::BlobUrlTests::test_network_request_monitor ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.7386937Z tests/test_train_matching.py::BlobUrlTests::test_response_monitor_for_pdf_content_type ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.7418892Z tests/test_train_matching.py::BulletinDateRankingTests::test_bulletin_date_sort_fn_exists ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.7450925Z tests/test_train_matching.py::BulletinDateRankingTests::test_date_badge_shown_in_picker ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.7483287Z tests/test_train_matching.py::BulletinDateRankingTests::test_date_first_sort_not_position_sort ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.7515127Z tests/test_train_matching.py::BulletinDateRankingTests::test_dom_idx_stored_in_scored ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.7546893Z tests/test_train_matching.py::BulletinDateRankingTests::test_get_display_date_helper_exists ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.7578953Z tests/test_train_matching.py::BulletinDateRankingTests::test_inverted_position_tiebreaker ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.7641207Z tests/test_train_matching.py::BulletinDateRankingTests::test_named_bulletins_handled ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.7673646Z tests/test_train_matching.py::BulletinDateRankingTests::test_reversed_page_warning ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.7705674Z tests/test_train_matching.py::BulletinDateRankingTests::test_this_week_candidate_highlight ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.7738909Z tests/test_train_matching.py::BulletinDateRankingTests::test_undated_links_separated ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.8065124Z tests/test_unskip_missed_week_batch1.py::UnskipMissedWeekBatch1Tests::test_batch_is_active_and_runnable ^[[32mPASSED^[[0m^[[33m [ 97%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.8103821Z tests/test_viewer_rules.py::ViewerRulesTests::test_diocese_and_parish_shells_write_locked_boxes ^[[32mPASSED^[[0m^[[33m [ 98%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.8132924Z tests/test_viewer_rules.py::ViewerRulesTests::test_viewer_js_locks_sizes_and_reports_load ^[[32mPASSED^[[0m^[[33m [ 98%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.8555875Z tests/test_vision_reader_limits.py::test_pages_read_before_a_reader_runs_out_are_kept ^[[31mFAILED^[[0m^[[31m [ 98%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.8619173Z tests/test_vision_reader_limits.py::test_a_page_read_before_is_not_sent_again ^[[31mFAILED^[[0m^[[31m [ 98%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.8681443Z tests/test_vision_reader_limits.py::test_saved_plain_ocr_is_upgraded_by_an_ai_reader_but_reused_when_none_left ^[[31mFAILED^[[0m^[[31m [ 98%]^[[0m
harvest	Run tests	2026-12-03T13:45:23.8740327Z tests/test_vision_reader_limits.py::test_unread_page_keeps_its_pdf_text ^[[31mFAILED^[[0m^[[31m [ 98%]^[[0m
harvest	Run tests	2026-12-03T13:45:28.8774634Z tests/test_vision_reader_limits.py::test_gemini_moves_to_the_next_model_when_one_days_allowance_is_gone ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
harvest	Run tests	2026-12-03T13:45:28.8800570Z tests/test_vision_reader_limits.py::test_events_do_not_use_the_ocr_vision_model ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
harvest	Run tests	2026-12-03T13:45:28.8824997Z tests/test_volunteer_bulletin_dates.py::test_previous_sunday_is_stale ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
harvest	Run tests	2026-12-03T13:45:28.8848392Z tests/test_volunteer_bulletin_dates.py::test_saturday_upload_for_sunday_is_fresh ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
harvest	Run tests	2026-12-03T13:45:28.8871462Z tests/test_volunteer_bulletin_dates.py::test_next_sunday_early_upload_is_fresh ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
harvest	Run tests	2026-12-03T13:45:28.8895437Z tests/test_volunteer_bulletin_dates.py::test_old_holiday_bulletin_remains_stale ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
harvest	Run tests	2026-12-03T13:45:28.9094278Z tests/test_volunteer_bulletin_dates.py::test_undated_permanent_link_is_unknown ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
harvest	Run tests	2026-12-03T13:45:28.9118713Z tests/test_webcam_bulletin_dig.py::test_parse_mcn_camera_paths_unique ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
harvest	Run tests	2026-12-03T13:45:28.9142356Z tests/test_webcam_bulletin_dig.py::test_parse_churchservices_skips_wp_noise ^[[32mPASSED^[[0m^[[31m [ 98%]^[[0m
harvest	Run tests	2026-12-03T13:45:28.9169577Z tests/test_webcam_bulletin_dig.py::test_churchmedia_slugs_from_recipes ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
harvest	Run tests	2026-12-03T13:45:28.9194281Z tests/test_webcam_bulletin_dig.py::test_dig_churchmedia_bad_slug_no_network ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
harvest	Run tests	2026-12-03T13:45:28.9219633Z tests/test_weekly_diff.py::WeeklyDiffTests::test_diff_detects_added_removed_and_kept_lines ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
harvest	Run tests	2026-12-03T13:45:28.9245316Z tests/test_weekly_diff.py::WeeklyDiffTests::test_diff_preserves_first_30_in_printed_order ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
harvest	Run tests	2026-12-03T13:45:28.9269027Z tests/test_weekly_diff.py::WeeklyDiffTests::test_empty_prior_text_case ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
harvest	Run tests	2026-12-03T13:45:28.9294364Z tests/test_weekly_diff.py::WeeklyDiffTests::test_short_irish_notice_and_case_only_change ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
harvest	Run tests	2026-12-03T13:45:28.9361139Z tests/test_weekly_html_archive.py::test_prints_only_the_requested_sunday ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
harvest	Run tests	2026-12-03T13:45:28.9440218Z tests/test_weekly_html_archive.py::test_weekly_issue_date_survives_an_unreadable_font_map ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
harvest	Run tests	2026-12-03T13:45:28.9464520Z tests/test_weekly_stats.py::test_week_bounds_are_seven_days_ending_sunday ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
harvest	Run tests	2026-12-03T13:45:28.9488783Z tests/test_weekly_stats.py::test_goatcounter_week_counts_and_ranks ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
harvest	Run tests	2026-12-03T13:45:28.9519166Z tests/test_weekly_stats.py::test_report_line_compares_with_last_week ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
harvest	Run tests	2026-12-03T13:45:28.9547093Z tests/test_weekly_stats.py::test_missing_token_is_a_note_not_a_failure ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
harvest	Run tests	2026-12-03T13:45:28.9572018Z tests/test_year_misreads_2026_12_01.py::test_split_year_after_month_is_joined ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
harvest	Run tests	2026-12-03T13:45:28.9773050Z tests/test_year_misreads_2026_12_01.py::test_last_years_typo_accepted_only_with_all_proofs ^[[32mPASSED^[[0m^[[31m [ 99%]^[[0m
harvest	Run tests	2026-12-03T13:45:29.0652122Z tests/test_year_misreads_2026_12_01.py::test_body_verdict_uses_typo_rule ^[[32mPASSED^[[0m^[[31m [100%]^[[0m
harvest	Run tests	2026-12-03T13:45:29.0652709Z 
harvest	Run tests	2026-12-03T13:45:29.0652987Z =================================== FAILURES ===================================
harvest	Run tests	2026-12-03T13:45:29.0653770Z ^[[31m^[[1m______________ test_pages_read_before_a_reader_runs_out_are_kept _______________^[[0m
harvest	Run tests	2026-12-03T13:45:29.0654665Z ^[[1m^[[31mtests/test_vision_reader_limits.py^[[0m:44: in test_pages_read_before_a_reader_runs_out_are_kept
harvest	Run tests	2026-12-03T13:45:29.0655473Z     assert [p[0] for p in pages] == ["Groq line"] * 3 + ["OCR.space line"] * 2
harvest	Run tests	2026-12-03T13:45:29.0656584Z ^[[1m^[[31mE   AssertionError: assert ['text', 'Groq line', 'Groq line', 'Groq line', 'OCR.space line'] == ['Groq line', 'Groq line', 'Groq line', 'OCR.space line', 'OCR.space line']^[[0m
harvest	Run tests	2026-12-03T13:45:29.0657476Z ^[[1m^[[31mE     ^[[0m
harvest	Run tests	2026-12-03T13:45:29.0657955Z ^[[1m^[[31mE     At index 0 diff: 'text' != 'Groq line'^[[0m
harvest	Run tests	2026-12-03T13:45:29.0658432Z ^[[1m^[[31mE     ^[[0m
harvest	Run tests	2026-12-03T13:45:29.0658825Z ^[[1m^[[31mE     Full diff:^[[0m
harvest	Run tests	2026-12-03T13:45:29.0659230Z ^[[1m^[[31mE       [^[[0m
harvest	Run tests	2026-12-03T13:45:29.0659631Z ^[[1m^[[31mE     +     'text',^[[0m
harvest	Run tests	2026-12-03T13:45:29.0660075Z ^[[1m^[[31mE           'Groq line',^[[0m
harvest	Run tests	2026-12-03T13:45:29.0660414Z ^[[1m^[[31mE           'Groq line',^[[0m
harvest	Run tests	2026-12-03T13:45:29.0660730Z ^[[1m^[[31mE           'Groq line',^[[0m
harvest	Run tests	2026-12-03T13:45:29.0661073Z ^[[1m^[[31mE           'OCR.space line',^[[0m
harvest	Run tests	2026-12-03T13:45:29.0661426Z ^[[1m^[[31mE     -     'OCR.space line',^[[0m
harvest	Run tests	2026-12-03T13:45:29.0661966Z ^[[1m^[[31mE       ]^[[0m
harvest	Run tests	2026-12-03T13:45:29.0662591Z ----------------------------- Captured stdout call -----------------------------
harvest	Run tests	2026-12-03T13:45:29.0663044Z   Page 1/5: saved read from Groq (no request sent)
harvest	Run tests	2026-12-03T13:45:29.0678623Z ##[warning]Groq OCR failed (RuntimeError: Limit 200000 tokens per day (TPD)).
harvest	Run tests	2026-12-03T13:45:29.0685528Z ##[notice]groq switched off for the rest of this OCR run (RuntimeError).
harvest	Run tests	2026-12-03T13:45:29.0686611Z ^[[31m^[[1m__________________ test_a_page_read_before_is_not_sent_again ___________________^[[0m
harvest	Run tests	2026-12-03T13:45:29.0687268Z ^[[1m^[[31mtests/test_vision_reader_limits.py^[[0m:55: in test_a_page_read_before_is_not_sent_again
harvest	Run tests	2026-12-03T13:45:29.0687879Z     assert calls == ***"Gemini fallback (m)": 2***
harvest	Run tests	2026-12-03T13:45:29.0688393Z ^[[1m^[[31mE   AssertionError: assert *** == ***'Gemini fallback (m)': 2***^[[0m
harvest	Run tests	2026-12-03T13:45:29.0688813Z ^[[1m^[[31mE     ^[[0m
harvest	Run tests	2026-12-03T13:45:29.0689147Z ^[[1m^[[31mE     Right contains 1 more item:^[[0m
harvest	Run tests	2026-12-03T13:45:29.0689736Z ^[[1m^[[31mE     ***'Gemini fallback (m)': 2***^[[0m
harvest	Run tests	2026-12-03T13:45:29.0690100Z ^[[1m^[[31mE     ^[[0m
harvest	Run tests	2026-12-03T13:45:29.0690406Z ^[[1m^[[31mE     Full diff:^[[0m
harvest	Run tests	2026-12-03T13:45:29.0690730Z ^[[1m^[[31mE     + ***^[[0m
harvest	Run tests	2026-12-03T13:45:29.0691038Z ^[[1m^[[31mE     - ***^[[0m
harvest	Run tests	2026-12-03T13:45:29.0691374Z ^[[1m^[[31mE     -     'Gemini fallback (m)': 2,^[[0m
harvest	Run tests	2026-12-03T13:45:29.0691988Z ^[[1m^[[31mE     - ***^[[0m
harvest	Run tests	2026-12-03T13:45:29.0692390Z ----------------------------- Captured stdout call -----------------------------
harvest	Run tests	2026-12-03T13:45:29.0692816Z   Page 1/2: saved read from Groq (no request sent)
harvest	Run tests	2026-12-03T13:45:29.0693176Z   Page 2/2: saved read from Groq (no request sent)
harvest	Run tests	2026-12-03T13:45:29.0693518Z   Page 1/2: saved read from Groq (no request sent)
harvest	Run tests	2026-12-03T13:45:29.0693859Z   Page 2/2: saved read from Groq (no request sent)
harvest	Run tests	2026-12-03T13:45:29.0694366Z ^[[31m^[[1m__ test_saved_plain_ocr_is_upgraded_by_an_ai_reader_but_reused_when_none_left __^[[0m
harvest	Run tests	2026-12-03T13:45:29.0695070Z ^[[1m^[[31mtests/test_vision_reader_limits.py^[[0m:70: in test_saved_plain_ocr_is_upgraded_by_an_ai_reader_but_reused_when_none_left
harvest	Run tests	2026-12-03T13:45:29.0695618Z     assert calls == ***"OCR.space": 1***
harvest	Run tests	2026-12-03T13:45:29.0696059Z ^[[1m^[[31mE   AssertionError: assert *** == ***'OCR.space': 1***^[[0m
harvest	Run tests	2026-12-03T13:45:29.0696446Z ^[[1m^[[31mE     ^[[0m
harvest	Run tests	2026-12-03T13:45:29.0696772Z ^[[1m^[[31mE     Right contains 1 more item:^[[0m
harvest	Run tests	2026-12-03T13:45:29.0697154Z ^[[1m^[[31mE     ***'OCR.space': 1***^[[0m
harvest	Run tests	2026-12-03T13:45:29.0697480Z ^[[1m^[[31mE     ^[[0m
harvest	Run tests	2026-12-03T13:45:29.0697771Z ^[[1m^[[31mE     Full diff:^[[0m
harvest	Run tests	2026-12-03T13:45:29.0698085Z ^[[1m^[[31mE     + ***^[[0m
harvest	Run tests	2026-12-03T13:45:29.0698385Z ^[[1m^[[31mE     - ***^[[0m
harvest	Run tests	2026-12-03T13:45:29.0698693Z ^[[1m^[[31mE     -     'OCR.space': 1,^[[0m
harvest	Run tests	2026-12-03T13:45:29.0699028Z ^[[1m^[[31mE     - ***^[[0m
harvest	Run tests	2026-12-03T13:45:29.0699380Z ----------------------------- Captured stdout call -----------------------------
harvest	Run tests	2026-12-03T13:45:29.0699792Z   Page 1/1: saved read from Groq (no request sent)
harvest	Run tests	2026-12-03T13:45:29.0700148Z   Page 1/1: saved read from Groq (no request sent)
harvest	Run tests	2026-12-03T13:45:29.0700636Z ^[[31m^[[1m_____________________ test_unread_page_keeps_its_pdf_text ______________________^[[0m
harvest	Run tests	2026-12-03T13:45:29.0701220Z ^[[1m^[[31mtests/test_vision_reader_limits.py^[[0m:81: in test_unread_page_keeps_its_pdf_text
harvest	Run tests	2026-12-03T13:45:29.0701801Z     assert (pages, top) == (None, None)
harvest	Run tests	2026-12-03T13:45:29.0702362Z ^[[1m^[[31mE   AssertionError: assert ([['text'], ['Groq line']], 'Saved read (Groq)') == (None, None)^[[0m
harvest	Run tests	2026-12-03T13:45:29.0702818Z ^[[1m^[[31mE     ^[[0m
harvest	Run tests	2026-12-03T13:45:29.0703182Z ^[[1m^[[31mE     At index 0 diff: [['text'], ['Groq line']] != None^[[0m
harvest	Run tests	2026-12-03T13:45:29.0703556Z ^[[1m^[[31mE     ^[[0m
harvest	Run tests	2026-12-03T13:45:29.0703843Z ^[[1m^[[31mE     Full diff:^[[0m
harvest	Run tests	2026-12-03T13:45:29.0704147Z ^[[1m^[[31mE       (^[[0m
harvest	Run tests	2026-12-03T13:45:29.0704446Z ^[[1m^[[31mE     -     None,^[[0m
harvest	Run tests	2026-12-03T13:45:29.0704759Z ^[[1m^[[31mE     -     None,^[[0m
harvest	Run tests	2026-12-03T13:45:29.0705059Z ^[[1m^[[31mE     +     [^[[0m
harvest	Run tests	2026-12-03T13:45:29.0705365Z ^[[1m^[[31mE     +         [^[[0m
harvest	Run tests	2026-12-03T13:45:29.0705920Z ^[[1m^[[31mE     +             'text',^[[0m
harvest	Run tests	2026-12-03T13:45:29.0706246Z ^[[1m^[[31mE     +         ],^[[0m
harvest	Run tests	2026-12-03T13:45:29.0706555Z ^[[1m^[[31mE     +         [^[[0m
harvest	Run tests	2026-12-03T13:45:29.0706880Z ^[[1m^[[31mE     +             'Groq line',^[[0m
harvest	Run tests	2026-12-03T13:45:29.0707225Z ^[[1m^[[31mE     +         ],^[[0m
harvest	Run tests	2026-12-03T13:45:29.0707521Z ^[[1m^[[31mE     +     ],^[[0m
harvest	Run tests	2026-12-03T13:45:29.0707844Z ^[[1m^[[31mE     +     'Saved read (Groq)',^[[0m
harvest	Run tests	2026-12-03T13:45:29.0708172Z ^[[1m^[[31mE       )^[[0m
harvest	Run tests	2026-12-03T13:45:29.0708521Z ----------------------------- Captured stdout call -----------------------------
harvest	Run tests	2026-12-03T13:45:29.0708933Z   Page 1/2: saved read from Groq (no request sent)
harvest	Run tests	2026-12-03T13:45:29.0709285Z   Page 2/2: saved read from Groq (no request sent)
harvest	Run tests	2026-12-03T13:45:29.0709720Z ^[[33m=============================== warnings summary ===============================^[[0m
harvest	Run tests	2026-12-03T13:45:29.0710262Z ../../../../../opt/hostedtoolcache/Python/3.12.16/x64/lib/python3.12/site-packages/fitz/__init__.py:17
harvest	Run tests	2026-12-03T13:45:29.0711217Z   /opt/hostedtoolcache/Python/3.12.16/x64/lib/python3.12/site-packages/fitz/__init__.py:17: FutureWarning: The `fitz` API is deprecated and will be removed in future. Use `import pymupdf` instead.
harvest	Run tests	2026-12-03T13:45:29.0712042Z     warnings.warn(
harvest	Run tests	2026-12-03T13:45:29.0712200Z 
harvest	Run tests	2026-12-03T13:45:29.0712444Z -- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
harvest	Run tests	2026-12-03T13:45:29.0712995Z ^[[36m^[[1m=========================== short test summary info ============================^[[0m
harvest	Run tests	2026-12-03T13:45:29.0714368Z ^[[31mFAILED^[[0m tests/test_vision_reader_limits.py::^[[1mtest_pages_read_before_a_reader_runs_out_are_kept^[[0m - AssertionError: assert ['text', 'Groq line', 'Groq line', 'Groq line', 'OCR.space line'] == ['Groq line', 'Groq line', 'Groq line', 'OCR.space line', 'OCR.space line']
harvest	Run tests	2026-12-03T13:45:29.0715224Z   
harvest	Run tests	2026-12-03T13:45:29.0715494Z   At index 0 diff: 'text' != 'Groq line'
harvest	Run tests	2026-12-03T13:45:29.0715808Z   
harvest	Run tests	2026-12-03T13:45:29.0716044Z   Full diff:
harvest	Run tests	2026-12-03T13:45:29.0716314Z     [
harvest	Run tests	2026-12-03T13:45:29.0716558Z   +     'text',
harvest	Run tests	2026-12-03T13:45:29.0716814Z         'Groq line',
harvest	Run tests	2026-12-03T13:45:29.0717084Z         'Groq line',
harvest	Run tests	2026-12-03T13:45:29.0717339Z         'Groq line',
harvest	Run tests	2026-12-03T13:45:29.0717600Z         'OCR.space line',
harvest	Run tests	2026-12-03T13:45:29.0717892Z   -     'OCR.space line',
harvest	Run tests	2026-12-03T13:45:29.0718157Z     ]
harvest	Run tests	2026-12-03T13:45:29.0718835Z ^[[31mFAILED^[[0m tests/test_vision_reader_limits.py::^[[1mtest_a_page_read_before_is_not_sent_again^[[0m - AssertionError: assert *** == ***'Gemini fallback (m)': 2***
harvest	Run tests	2026-12-03T13:45:29.0719423Z   
harvest	Run tests	2026-12-03T13:45:29.0719678Z   Right contains 1 more item:
harvest	Run tests	2026-12-03T13:45:29.0719983Z   ***'Gemini fallback (m)': 2***
harvest	Run tests	2026-12-03T13:45:29.0720268Z   
harvest	Run tests	2026-12-03T13:45:29.0720505Z   Full diff:
harvest	Run tests	2026-12-03T13:45:29.0720758Z   + ***
harvest	Run tests	2026-12-03T13:45:29.0721000Z   - ***
harvest	Run tests	2026-12-03T13:45:29.0721256Z   -     'Gemini fallback (m)': 2,
harvest	Run tests	2026-12-03T13:45:29.0721577Z   - ***
harvest	Run tests	2026-12-03T13:45:29.0722401Z ^[[31mFAILED^[[0m tests/test_vision_reader_limits.py::^[[1mtest_saved_plain_ocr_is_upgraded_by_an_ai_reader_but_reused_when_none_left^[[0m - AssertionError: assert *** == ***'OCR.space': 1***
harvest	Run tests	2026-12-03T13:45:29.0723050Z   
harvest	Run tests	2026-12-03T13:45:29.0723305Z   Right contains 1 more item:
harvest	Run tests	2026-12-03T13:45:29.0723604Z   ***'OCR.space': 1***
harvest	Run tests	2026-12-03T13:45:29.0723878Z   
harvest	Run tests	2026-12-03T13:45:29.0724117Z   Full diff:
harvest	Run tests	2026-12-03T13:45:29.0724369Z   + ***
harvest	Run tests	2026-12-03T13:45:29.0724606Z   - ***
harvest	Run tests	2026-12-03T13:45:29.0724851Z   -     'OCR.space': 1,
harvest	Run tests	2026-12-03T13:45:29.0725133Z   - ***
harvest	Run tests	2026-12-03T13:45:29.0725851Z ^[[31mFAILED^[[0m tests/test_vision_reader_limits.py::^[[1mtest_unread_page_keeps_its_pdf_text^[[0m - AssertionError: assert ([['text'], ['Groq line']], 'Saved read (Groq)') == (None, None)
harvest	Run tests	2026-12-03T13:45:29.0726473Z   
harvest	Run tests	2026-12-03T13:45:29.0726753Z   At index 0 diff: [['text'], ['Groq line']] != None
harvest	Run tests	2026-12-03T13:45:29.0727079Z   
harvest	Run tests	2026-12-03T13:45:29.0727312Z   Full diff:
harvest	Run tests	2026-12-03T13:45:29.0727558Z     (
harvest	Run tests	2026-12-03T13:45:29.0727803Z   -     None,
harvest	Run tests	2026-12-03T13:45:29.0728202Z   -     None,
harvest	Run tests	2026-12-03T13:45:29.0728449Z   +     [
harvest	Run tests	2026-12-03T13:45:29.0728690Z   +         [
harvest	Run tests	2026-12-03T13:45:29.0728938Z   +             'text',
harvest	Run tests	2026-12-03T13:45:29.0729201Z   +         ],
harvest	Run tests	2026-12-03T13:45:29.0729443Z   +         [
harvest	Run tests	2026-12-03T13:45:29.0729693Z   +             'Groq line',
harvest	Run tests	2026-12-03T13:45:29.0729973Z   +         ],
harvest	Run tests	2026-12-03T13:45:29.0730218Z   +     ],
harvest	Run tests	2026-12-03T13:45:29.0730470Z   +     'Saved read (Groq)',
harvest	Run tests	2026-12-03T13:45:29.0730741Z     )
harvest	Run tests	2026-12-03T13:45:29.0731290Z ^[[31m======= ^[[31m^[[1m4 failed^[[0m, ^[[32m1446 passed^[[0m, ^[[33m7 skipped^[[0m, ^[[33m1 xfailed^[[0m, ^[[33m1 warning^[[0m^[[31m in 50.52s^[[0m^[[31m =======^[[0m
harvest	Run tests	2026-12-03T13:45:29.5056377Z ##[error]Process completed with exit code 1.
```
