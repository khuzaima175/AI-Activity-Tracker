import json
import tempfile
import unittest
import os
from pathlib import Path
from datetime import datetime,timedelta,timezone
from unittest.mock import patch
from fastapi.testclient import TestClient
from core.config import AppConfig,StorageConfig
from core.storage import ActivityStorage
from core.power_events import power_event_for_message,PowerEventMonitor
from web.app import create_app
from web.services.timeline_service import TimelineService


def interval(start,seconds,id='block'):
    end=start+timedelta(seconds=seconds)
    return {'id':id,'process':'Code.exe','title':'Project','state':'active','duration_seconds':seconds,
            'start':start.astimezone().strftime('%H:%M'),'end':end.astimezone().strftime('%H:%M'),
            'start_utc':start.isoformat(),'end_utc':end.isoformat()}


class TestComputerSessionLifecycle(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        root=Path(self.directory.name)
        self.config=AppConfig(storage=StorageConfig(temp_file_path=root/'today.json',archive_folder=root/'archive',reports_folder=root/'reports'))
        self.storage=ActivityStorage(self.config.storage)
        self.service=TimelineService(self.config,self.storage)

    def tearDown(self):
        from core.history import HistoryStore
        HistoryStore.close_all()
        self.directory.cleanup()

    def test_day_boundary_keeps_one_session_and_all_days_history(self):
        cutoff=datetime(2026,10,6,4).astimezone().astimezone(timezone.utc)
        previous={'date':'2026-10-05','activities':{'Code.exe':{'Project':300}},'total_tracked_seconds':300,'afk_seconds':0,
                  'timeline_blocks':[interval(cutoff-timedelta(minutes=5),300,'before')], 'power_events':[]}
        self.storage.history.save_day(previous)
        self.storage.current_data.update(date='2026-10-06',activities={'Code.exe':{'Project':300}},total_tracked_seconds=300,
            timeline_blocks=[interval(cutoff,300,'after')],power_events=[])
        self.storage._dirty=True;self.storage.flush()
        clock=cutoff+timedelta(minutes=5,seconds=10)
        class FrozenDatetime(datetime):
            @classmethod
            def now(cls,tz=None):return clock.astimezone(tz) if tz else clock.astimezone().replace(tzinfo=None)
        with patch('web.services.timeline_service.get_logical_date',return_value='2026-10-06'),patch('web.services.timeline_service.datetime',FrozenDatetime):
            result=self.service.get_computer_sessions('today',all_dates=True)
            self.assertEqual(len(result['sessions']),1)
            self.assertEqual(result['current_session']['id'],'before')
            self.assertEqual(result['current_session']['span_seconds'],600)
            self.assertEqual(result['current_session']['elapsed_seconds'],610)
            selected=self.service.get_computer_sessions('today')
            self.assertEqual(selected['sessions'][0]['day_span_seconds'],300)
            self.assertEqual(selected['sessions'][0]['span_seconds'],600)

    def test_single_day_sessions_do_not_load_or_cache_unrelated_history_days(self):
        base = datetime(2026, 9, 1, 10, tzinfo=timezone.utc)
        for day_idx in range(10):
            dt = base + timedelta(days=day_idx)
            d_str = dt.strftime('%Y-%m-%d')
            self.storage.history.save_day({
                'date': d_str,
                'activities': {'Code.exe': {'Project': 300}},
                'total_tracked_seconds': 300,
                'afk_seconds': 0,
                'timeline_blocks': [interval(dt, 300, f'blk-{day_idx}')],
                'power_events': [],
            })
        today_dt = datetime(2026, 10, 6, 10, tzinfo=timezone.utc)
        self.storage.current_data.update(
            date='2026-10-06',
            activities={'Code.exe': {'Project': 300}},
            total_tracked_seconds=300,
            timeline_blocks=[interval(today_dt, 300, 'today-blk')],
            power_events=[],
        )
        self.storage._dirty = True
        self.storage.flush()
        with patch('web.services.timeline_service.get_logical_date', return_value='2026-10-06'):
            res = self.service.get_computer_sessions('today', all_dates=False)
            self.assertEqual(len(res['sessions']), 1)
            self.assertLessEqual(len(self.service._session_day_cache), 2)
            for cached_entry in self.service._session_day_cache.values():
                self.assertIsInstance(cached_entry[0], tuple)
            all_res = self.service.get_computer_sessions('today', all_dates=True)
            self.assertEqual(len(all_res['sessions']), 11)
            self.assertLessEqual(len(self.service._session_day_cache), 6)

    def test_power_boundaries_are_persisted_and_break_app_merging(self):
        self.storage.record_activity('Code.exe','Project',5,force_flush=True)
        self.storage.record_power_event('suspend')
        self.storage.record_power_event('resume')
        self.assertEqual(self.storage.retroactive_reassign_last_window_to_afk(180),0)
        self.storage.record_activity('Code.exe','Project',5,force_flush=True)
        data=self.storage.get_current_data()
        self.assertEqual(len(data['timeline_blocks']),2)
        self.assertEqual(len(self.storage.history.power_events()),2)
        self.assertEqual(data['total_tracked_seconds'],10)

    def test_cancelled_shutdown_and_app_restart_are_not_pc_off(self):
        self.assertIsNone(power_event_for_message(0x16,0,0))
        self.assertIsNone(power_event_for_message(0x16,1,1))
        self.assertEqual(power_event_for_message(0x16,1,0),'shutdown')
        self.assertEqual(power_event_for_message(0x16,1,0x80000000),'logoff')
        self.assertEqual(power_event_for_message(0x218,4,0),'suspend')
        self.assertEqual(power_event_for_message(0x218,18,0),'resume')

    @unittest.skipUnless(os.name=='nt','Windows message listener')
    def test_listener_can_start_and_stop_without_creating_power_events(self):
        events=[]
        monitor=PowerEventMonitor(events.append)
        try:
            monitor.start()
            self.assertTrue(monitor._ready.wait(timeout=2))
            self.assertIsNotNone(monitor.hwnd)
        finally:
            monitor.stop()
        self.assertIsNone(monitor.thread)
        self.assertEqual(events,[])

    def test_goals_can_be_edited_and_invalid_ids_are_rejected(self):
        client=TestClient(create_app(self.config),base_url='http://127.0.0.1')
        with patch('web.routers.preferences.get_timeline_service',return_value=self.service):
            id=client.post('/api/v1/goals',json={'metric':'gaming','target_seconds':5400}).json()['id']
            self.assertEqual(client.post('/api/v1/goals',json={'metric':'gaming','target_seconds':3600}).status_code,409)
            self.assertEqual(client.put(f'/api/v1/goals/{id}',json={'metric':'gaming','target_seconds':3600}).status_code,200)
            self.assertEqual(self.service.history.list_items('goals')[0]['target_seconds'],3600)
            self.assertEqual(client.put('/api/v1/goals/99999',json={'metric':'gaming','target_seconds':3600}).status_code,404)
