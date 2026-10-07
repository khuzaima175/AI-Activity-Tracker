import json
import tempfile
import unittest
from pathlib import Path
from core.history import HistoryStore
from core.queries import scope_data


class TestHistoryQueries(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.history=HistoryStore(Path(self.directory.name)/'history.sqlite3')
        self.data={'date':'2026-10-06','total_tracked_seconds':7200,'afk_seconds':0,
            'activities':{'chrome.exe':{'YouTube tutorial':3600},'factorio.exe':{'Factorio':3600}},
            'timeline_blocks':[
                {'id':'tutorial','start':'10:00','end':'11:00','start_utc':'2026-10-06T10:00:00+00:00','end_utc':'2026-10-06T11:00:00+00:00','process':'chrome.exe','title':'YouTube tutorial','duration_seconds':3600},
                {'id':'gaming','start':'11:00','end':'12:00','start_utc':'2026-10-06T11:00:00+00:00','end_utc':'2026-10-06T12:00:00+00:00','process':'factorio.exe','title':'Factorio','duration_seconds':3600}]}

    def tearDown(self):
        self.directory.cleanup()

    def test_idempotent_import_and_original_observations_survive(self):
        self.history.save_day(self.data);self.history.save_day(self.data)
        with self.history.connect() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM days').fetchone()[0],1)
            self.assertEqual(db.execute('SELECT count(*) FROM intervals').fetchone()[0],2)
        self.history.correct(self.data['date'],'tutorial',{'category':'Media & Streaming','is_work':True})
        self.assertTrue(self.history.apply(self.data)['timeline_blocks'][0]['is_work'])
        self.assertNotIn('is_work',self.history.read_day(self.data['date'])['timeline_blocks'][0])
        self.history.undo(self.data['date'],'tutorial')
        self.assertFalse(self.history.apply(self.data)['timeline_blocks'][0]['is_work'])

    def test_rule_precedence_override_and_budget_use_corrected_data(self):
        self.history.put_item('rules',{'process':'chrome','title_match':'tutorial','category':'Code & Engineering','is_work':True,'priority':2})
        self.history.correct(self.data['date'],'tutorial',{'category':'Media & Streaming','is_work':False})
        corrected=self.history.apply(self.data)
        self.assertFalse(corrected['timeline_blocks'][0]['is_work'])
        self.history.undo(self.data['date'],'tutorial')
        corrected=self.history.apply(self.data)
        self.assertTrue(corrected['timeline_blocks'][0]['is_work'])
        self.history.put_item('goals',{'metric':'work','target_seconds':10800})
        self.history.put_item('goals',{'metric':'gaming','target_seconds':5400})
        goals=self.history.goal_progress(corrected)
        self.assertEqual([g['actual_seconds'] for g in goals],[3600,3600])
        self.assertAlmostEqual(goals[0]['progress'],33.3)

    def test_range_clips_both_endpoints_and_intersects_category(self):
        data=self.history.apply(self.data)
        selected=scope_data(data,start='2026-10-06T10:30:00+00:00',end='2026-10-06T11:30:00+00:00')
        self.assertEqual(selected['total_tracked_seconds'],3600)
        selected=scope_data(data,start='2026-10-06T10:30:00+00:00',end='2026-10-06T11:30:00+00:00',category='Gaming')
        self.assertEqual(selected['total_tracked_seconds'],1800)
        self.assertEqual(selected['timeline_blocks'][0]['start_utc'],'2026-10-06T11:00:00+00:00')
        self.assertEqual(len(selected['activities']),1)

    def test_future_rule_does_not_backfill_history(self):
        self.history.put_item('rules',{'process':'chrome','title_match':'tutorial','category':'Code & Engineering','is_work':True,'effective_from':'2026-10-07T00:00:00+00:00'})
        self.assertFalse(self.history.apply(self.data)['timeline_blocks'][0]['is_work'])
