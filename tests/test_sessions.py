import unittest
from datetime import datetime, timedelta, timezone
from core.sessions import compute_sessions


def block(start, seconds, process="Code.exe", state="active", **extra):
    start = datetime.fromisoformat(start)
    return {"id": start.isoformat(), "start_utc": start.isoformat(),
            "end_utc": (start + timedelta(seconds=seconds)).isoformat(),
            "duration_seconds": seconds, "process": process, "title": process, "state": state, **extra}


class TestSessions(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(compute_sessions([]), [])

    def test_gap_boundary(self):
        first = block("2026-10-06T10:00:00+00:00", 600)
        for minute, second, count in [(24,59,1), (25,0,1), (25,1,2)]:
            second_block = block(f"2026-10-06T10:{minute:02}:{second:02}+00:00", 600)
            self.assertEqual(len(compute_sessions([first, second_block])), count)

    def test_afk_excluded_and_gaming_are_not_double_counted(self):
        blocks = [block("2026-10-06T10:00:00+00:00", 600, "factorio.exe"),
                  block("2026-10-06T10:10:00+00:00", 1800, "AFK", "afk"),
                  block("2026-10-06T10:40:00+00:00", 600, "Excluded", "excluded")]
        session, = compute_sessions(blocks)
        self.assertEqual(session["active_seconds"], 600)
        self.assertEqual(session["gaming_seconds"], 600)
        self.assertEqual(session["afk_seconds"], 1800)
        self.assertEqual(session["excluded_seconds"], 600)
        self.assertEqual(session["span_seconds"], 3000)

    def test_overnight_and_utc_offset_change(self):
        blocks = [block("2026-11-01T01:50:00-04:00", 600), block("2026-11-01T01:00:00-05:00", 600)]
        session, = compute_sessions(blocks)
        self.assertEqual(session["span_seconds"], 1200)
        blocks = [block("2026-10-06T23:50:00+00:00", 600), block("2026-10-07T00:00:00+00:00", 600)]
        self.assertEqual(len(compute_sessions(blocks)), 1)

    def test_duplicate_and_out_of_order(self):
        first = block("2026-10-06T10:00:00+00:00", 600)
        second = block("2026-10-06T10:10:00+00:00", 600)
        session, = compute_sessions([second, first, first])
        self.assertEqual(session["active_seconds"], 1200)

    def test_short_offline_internal_and_open_freshness(self):
        blocks = [block("2026-10-06T10:00:00+00:00", 600),
                  block("2026-10-06T10:10:00+00:00", 300, "System", "offline"),
                  block("2026-10-06T10:15:00+00:00", 600)]
        now = datetime(2026,10,6,10,25,5,tzinfo=timezone.utc)
        session, = compute_sessions(blocks, as_of=now, is_live=True)
        self.assertEqual(session["offline_seconds"], 300)
        self.assertTrue(session["is_open"])
        session, = compute_sessions(blocks, as_of=now+timedelta(minutes=1), is_live=True)
        self.assertFalse(session["is_open"])

    def test_legacy_equal_endpoints_preserve_duration(self):
        session, = compute_sessions([{"start":"03:50", "end":"03:50", "process":"Code.exe", "duration_seconds":600}], logical_date="2026-10-06")
        self.assertEqual(session["active_seconds"], 600)
        self.assertTrue(session["approximate"])

    def test_confirmed_short_sleep_splits_sessions_even_below_gap_threshold(self):
        blocks=[block('2026-10-06T10:00:00+00:00',600),block('2026-10-06T10:12:00+00:00',600)]
        events=[{'kind':'suspend','timestamp_utc':'2026-10-06T10:10:00+00:00'},
                {'kind':'resume','timestamp_utc':'2026-10-06T10:12:00+00:00'}]
        sessions=compute_sessions(blocks,power_events=events)
        self.assertEqual(len(sessions),2)
        self.assertEqual(sessions[0]['end_reason'],'suspend')
        self.assertEqual(sessions[0]['span_seconds'],600)

    def test_confirmed_shutdown_closes_fresh_session(self):
        sessions=compute_sessions([block('2026-10-06T10:00:00+00:00',600)],
            power_events=[{'kind':'shutdown','timestamp_utc':'2026-10-06T10:10:05+00:00'}],
            as_of=datetime(2026,10,6,10,10,10,tzinfo=timezone.utc),is_live=True)
        self.assertFalse(sessions[0]['is_open'])
        self.assertEqual(sessions[0]['end_reason'],'shutdown')
        self.assertEqual(sessions[0]['span_seconds'],605)

    def test_new_precise_endpoint_can_refresh_estimated_start(self):
        item=block('2026-10-06T10:00:00+00:00',600,approximate=True,end_is_precise=True)
        session,=compute_sessions([item],as_of=datetime(2026,10,6,10,10,5,tzinfo=timezone.utc),is_live=True)
        self.assertTrue(session['is_open'])
        self.assertTrue(session['approximate'])
        self.assertEqual(session['elapsed_seconds'],605)
