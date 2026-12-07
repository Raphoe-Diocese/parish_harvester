"""A diocesan parish directory is not a weekly bulletin."""
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

from harvester.parish_status import build_parish_status
from harvester.report_quality import is_directory_html_result, reject_directory_downloads, reject_future_dated_downloads, reject_known_diocesan_admin_downloads


class ReportQualityTests(unittest.TestCase):
    def test_directory_html_capture_rejected_for_major_dioceses(self):
        urls = [
            "https://cashel-emly.ie/parish/anacarty-donohill/",
            "https://clonfertgalway.ie/parish/example/",
            "https://achonryelphin.ie/parish/castlerea/",
            "https://www.killaladiocese.org/parishes-ministries/parish-details/?parishID=10",
            "https://www.dioceseofmeath.ie/map-of-parishes",
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertTrue(is_directory_html_result({"url": url, "file_type": "html_render"}))

    def test_real_downloadable_diocesan_pdf_is_not_blocked(self):
        self.assertFalse(is_directory_html_result({
            "url": "https://www.dioceseofkerry.ie/wp-content/uploads/2026/11/Newsletter-15-November-2026.pdf",
            "file_type": "pdf",
        }))

    def test_real_parish_news_article_is_not_blocked(self):
        self.assertFalse(is_directory_html_result({
            "url": "https://parishofroslea.com/parish-bulletin/bulletin-sunday-15th-november-2026/",
            "file_type": "html_render",
        }))


    def test_future_edition_rejected_from_prior_sunday(self):
        report = {
            "target_date": "2026-11-15",
            "downloaded": [
                {"parish": "next_week", "bulletin_date": "2026-11-22", "url": "https://example.com/22.pdf"},
                {"parish": "this_week", "bulletin_date": "2026-11-15", "url": "https://example.com/15.pdf"},
                {"parish": "weekday", "bulletin_date": "2026-11-13", "url": "https://example.com/13.pdf"},
                {"parish": "undated", "url": "https://example.com/latest.pdf"},
            ],
            "stale_rejected": [],
            "summary": {"downloaded": 4, "stale_rejected": 0},
        }
        self.assertEqual(reject_future_dated_downloads(report), 1)
        self.assertEqual(len(report["downloaded"]), 3)
        self.assertEqual(report["stale_rejected"][0]["reason"], "date_ahead_of_target")
        self.assertEqual(report["summary"]["downloaded"], 3)

    def test_future_weekly_range_with_target_mass_schedule_is_kept(self):
        target = "2026-11-22"
        issue = "2026-11-28"
        with tempfile.TemporaryDirectory() as temp:
            current = Path(temp) / "current"
            current.mkdir()
            pdf = current / "kincasslagh.pdf"
            pdf.write_bytes(b"%PDF-test")
            report = {
                "target_date": target,
                "downloaded": [{
                    "parish": "kincasslagh",
                    "file": "kincasslagh.pdf",
                    "url": "https://kincasslagh.ie/app/uploads/2026/11/Newsletter-latest.pdf",
                    "bulletin_date": issue,
                }],
                "stale_rejected": [],
                "summary": {"downloaded": 1, "stale_rejected": 0},
            }
            with patch(
                "harvester.bulletin_freshness._issue_schedule_covers_target_sunday",
                return_value=True,
            ) as schedule_proof:
                self.assertEqual(
                    reject_future_dated_downloads(report, current_dir=current), 0
                )
            schedule_proof.assert_called_once()
            self.assertEqual(len(report["downloaded"]), 1)
            self.assertEqual(report["summary"]["downloaded"], 1)
            self.assertEqual(report["stale_rejected"], [])

    def test_range_link_keeps_this_week_without_saved_pdf(self):
        """07/12/2026 Kincasslagh: a later run of another diocese has no PDF."""
        report = {
            "target_date": "2026-12-06",
            "downloaded": [
                {"parish": "kincasslagh", "bulletin_date": "2026-12-12",
                 "url": "https://kincasslagh.ie/app/uploads/2026/12/Nesletter-4th-12th-Dec.pdf"},
                {"parish": "dungannon", "bulletin_date": "2026-12-13",
                 "url": "https://example.ie/parish-bulletin-6-&-13-december-2026/"},
                {"parish": "next_week", "bulletin_date": "2026-12-13",
                 "url": "https://example.ie/newsletter-13th-december-2026.pdf"},
            ],
            "stale_rejected": [],
            "summary": {},
        }
        with tempfile.TemporaryDirectory() as temp:
            self.assertEqual(reject_future_dated_downloads(report, current_dir=Path(temp)), 1)
        kept = {row["parish"]: row for row in report["downloaded"]}
        self.assertEqual(set(kept), {"kincasslagh", "dungannon"})
        self.assertEqual(kept["kincasslagh"]["bulletin_date"], "2026-12-06")
        self.assertEqual(kept["kincasslagh"]["bulletin_date_uk"], "06/12/2026")
        self.assertEqual(kept["kincasslagh"]["issue_range_end"], "2026-12-12")
        self.assertEqual(report["stale_rejected"][0]["parish"], "next_week")

    def test_repeated_diocesan_safeguarding_pdf_rejected(self):
        admin = "https://www.kandle.ie/wp-content/uploads/2026/02/Safeguarding-Sunday-Newsletter-2026.pdf"
        weekly = "https://www.kandle.ie/wp-content/uploads/2026/11/Parish-Newsletter-15th-November-2026.pdf"
        report = {
            "downloaded": [
                {"parish": "abbeyleix", "url": admin, "file_type": "pdf"},
                {"parish": "real", "url": weekly, "file_type": "pdf"},
            ],
            "failed": [],
            "summary": {"downloaded": 2, "failed": 0},
        }
        self.assertEqual(reject_known_diocesan_admin_downloads(report), 1)
        self.assertEqual(report["downloaded"][0]["parish"], "real")
        self.assertEqual(report["summary"]["downloaded"], 1)

    def test_historical_kincasslagh_pdf_is_not_counted_as_current(self):
        report = {
            "downloaded": [
                {
                    "parish": "kincasslagh",
                    "display_name": "Kincasslagh",
                    "url": "https://kincasslagh.ie/app/uploads/2017/07/april-easter-2014.pdf",
                    "file_type": "pdf",
                },
                {
                    "parish": "real",
                    "display_name": "Real",
                    "url": "https://example.com/newsletter-2026-11-22.pdf",
                    "file_type": "pdf",
                },
            ],
            "failed": [],
            "summary": {"downloaded": 2, "failed": 0},
        }
        self.assertEqual(reject_known_diocesan_admin_downloads(report), 1)
        self.assertEqual([row["parish"] for row in report["downloaded"]], ["real"])
        self.assertEqual(
            report["failed"][0]["reason"], "historical_bulletin_false_positive"
        )
        self.assertEqual(report["summary"]["downloaded"], 1)

    def test_reclassify_without_counting_fake_as_success(self):
        report = {
            "downloaded": [
                {"parish": "oldcastle", "display_name": "Oldcastle", "url": "https://www.dioceseofmeath.ie/map-of-parishes", "file_type": "html_render"},
                {"parish": "real", "display_name": "Real", "url": "https://example.com/newsletter.pdf", "file_type": "pdf"},
            ],
            "failed": [],
            "summary": {"downloaded": 2, "failed": 0},
        }
        self.assertEqual(reject_directory_downloads(report), 1)
        self.assertEqual([x["parish"] for x in report["downloaded"]], ["real"])
        self.assertEqual(report["failed"][0]["reason"], "directory_html_false_positive")
        self.assertEqual(report["summary"]["downloaded"], 1)
        self.assertEqual(report["summary"]["failed"], 1)
        self.assertEqual(reject_directory_downloads(report), 0)


    def test_status_rejects_saved_false_successes_without_rewriting_report(self):
        """Old 15 November rows must not inflate the Problems-tab success count."""
        directory = "https://www.dioceseofmeath.ie/map-of-parishes"
        admin = "https://www.kandle.ie/wp-content/uploads/2026/02/Safeguarding-Sunday-Newsletter-2026.pdf"
        report = {
            "target_date": "2026-11-15",
            "downloaded": [
                {"parish": "ballivor", "url": directory, "file_type": "html_render"},
                {"parish": "beauparc", "url": "https://parish.ie/news.pdf",
                 "file_type": "pdf", "bulletin_date": "2026-11-22"},
                {"parish": "admin", "url": admin, "file_type": "pdf"},
                {"parish": "genuine", "url": "https://parish.ie/15-November-2026.pdf",
                 "file_type": "pdf", "bulletin_date": "2026-11-15"},
            ],
            "failed": [], "stale_rejected": [], "html_links": [], "skipped": [],
        }
        with tempfile.TemporaryDirectory() as temp:
            status = build_parish_status(
                report, parishes_dir=Path(temp),
                consecutive_failures={}, disabled_keys=set(),
            )
        self.assertEqual(status["summary"]["ok"], 1)
        self.assertEqual(status["parishes"]["genuine"]["outcome"], "ok")
        self.assertEqual(status["parishes"]["ballivor"]["outcome"], "failed")
        self.assertEqual(status["parishes"]["beauparc"]["outcome"], "stale")
        self.assertEqual(status["parishes"]["admin"]["outcome"], "failed")
        self.assertTrue(status["parishes"]["ballivor"]["actionable"])
        self.assertEqual(len(report["downloaded"]), 4)  # No report mutation.
        self.assertEqual(report["failed"], [])


if __name__ == "__main__":
    unittest.main()
