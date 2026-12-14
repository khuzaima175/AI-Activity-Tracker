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
        HistoryStore.close_all()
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

    def test_wal_synchronous_normal_and_incremental_interval_updates(self):
        with self.history.connect() as db:
            mode = db.execute('PRAGMA journal_mode').fetchone()[0].lower()
            sync = db.execute('PRAGMA synchronous').fetchone()[0]
            self.assertEqual(mode, 'wal')
            self.assertEqual(sync, 1)  # 1 == NORMAL on every fresh connection

        self.history.save_day(self.data)
        with self.history.connect() as db:
            tutorial_rowid_before = db.execute(
                "SELECT rowid FROM intervals WHERE date=? AND block_id='tutorial'",
                (self.data['date'],),
            ).fetchone()[0]
            gaming_rowid_before = db.execute(
                "SELECT rowid FROM intervals WHERE date=? AND block_id='gaming'",
                (self.data['date'],),
            ).fetchone()[0]

        # 1. Update only 'gaming' in-place; 'tutorial' is untouched
        updated = json.loads(json.dumps(self.data))
        updated['total_tracked_seconds'] = 7260
        updated['timeline_blocks'][1]['duration_seconds'] = 3660
        updated['timeline_blocks'][1]['end_utc'] = '2026-10-06T12:01:00+00:00'
        self.history.save_day(updated)

        with self.history.connect() as db:
            tutorial_rowid_after = db.execute(
                "SELECT rowid FROM intervals WHERE date=? AND block_id='tutorial'",
                (self.data['date'],),
            ).fetchone()[0]
            gaming_rowid_after, gaming_dur = db.execute(
                "SELECT rowid, duration_seconds FROM intervals WHERE date=? AND block_id='gaming'",
                (self.data['date'],),
            ).fetchone()
            self.assertEqual(tutorial_rowid_before, tutorial_rowid_after)
            self.assertEqual(gaming_rowid_before, gaming_rowid_after)
            self.assertEqual(gaming_dur, 3660)

        # 2. Removing a block in a newer snapshot (e.g., short work block reassigned to AFK) deletes its interval row
        shrunk = json.loads(json.dumps(updated))
        shrunk['last_updated_utc'] = '2026-10-06T12:02:00+00:00'
        shrunk['timeline_blocks'] = [shrunk['timeline_blocks'][0]]
        self.history.save_day(shrunk)
        with self.history.connect() as db:
            remaining = [
                r[0] for r in db.execute("SELECT block_id FROM intervals WHERE date=?", (self.data['date'],))
            ]
            self.assertEqual(remaining, ['tutorial'])

        # 3. SQLite WHERE guard on upsert touches ONLY changed rows (total_changes == 1 when 1 of 2 rows changed, 0 when 0 changed)
        with self.history.connect() as db:
            before_changes = db.total_changes
            self.history._upsert_intervals(
                db,
                self.data['date'],
                [('tutorial', '2026-10-06T10:00:00+00:00', '2026-10-06T11:00:00+00:00', 'chrome.exe', 3600)],
            )
            self.assertEqual(db.total_changes - before_changes, 0)

            before_mixed = db.total_changes
            self.history._upsert_intervals(
                db,
                self.data['date'],
                [
                    ('tutorial', '2026-10-06T10:00:00+00:00', '2026-10-06T11:00:00+00:00', 'chrome.exe', 3600),
                    ('gaming', '2026-10-06T11:00:00+00:00', '2026-10-06T12:05:00+00:00', 'factorio.exe', 3900),
                ],
            )
            # 1 unchanged ('tutorial') + 1 new/changed ('gaming') => exactly 1 row modified in SQLite!
            self.assertEqual(db.total_changes - before_mixed, 1)

        # 4. WAL checkpoint(TRUNCATE) flushes WAL into main DB file and truncates -wal to 0 bytes
        self.history.checkpoint()
        wal_path = self.history.path.with_name(self.history.path.name + '-wal')
        if wal_path.exists():
            self.assertEqual(wal_path.stat().st_size, 0)

    def test_persistent_connection_and_pragma_data_version_cache_invalidation(self):
        import copy
        self.history.save_day(self.data)
        conn_first = self.history._conn
        self.assertIsNotNone(conn_first)

        # Subsequent operations reuse the exact same persistent connection
        with self.history.connect() as db:
            self.assertIs(db, conn_first)
            ver1 = db.execute("PRAGMA data_version").fetchone()[0]
        self.assertEqual(self.history._cached_day_state[self.data['date']][0], ver1)

        # Simulate a foreign connection committing a newer snapshot (+600s)
        foreign_store = HistoryStore(self.history.path)
        foreign_newer = copy.deepcopy(self.data)
        foreign_newer['total_tracked_seconds'] = 7800
        foreign_newer['last_updated_utc'] = '2026-10-06T12:10:00+00:00'
        foreign_newer['timeline_blocks'][1]['duration_seconds'] = 4200
        foreign_store.save_day(foreign_newer)
        foreign_store.close()

        # PRAGMA data_version on self.history's persistent connection must have incremented
        with self.history.connect() as db:
            ver2 = db.execute("PRAGMA data_version").fetchone()[0]
        self.assertGreater(ver2, ver1)

        # Attempting to save an older snapshot (7500s < 7800s) via self.history must miss cache,
        # read the foreign 7800s snapshot from DB, and refuse to regress it
        stale = copy.deepcopy(self.data)
        stale['total_tracked_seconds'] = 7500
        stale['last_updated_utc'] = '2026-10-06T12:05:00+00:00'
        self.history.save_day(stale)
        self.assertEqual(self.history.read_day(self.data['date'])['total_tracked_seconds'], 7800)
