"""Synthetic privacy, continuity, authentication and dashboard trust checks."""
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch, MagicMock

from fastapi.testclient import TestClient
from core.config import AppConfig, StorageConfig, PrivacyConfig, WebConfig
from core.privacy import sanitize_title
from core.storage import ActivityStorage
from core.sensory_engine import SensoryEngine
from web.app import create_app
from web.services.timeline_service import TimelineService


class TestDashboardIntegrity(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        base = Path(self.directory.name)
        self.config = AppConfig(storage=StorageConfig(temp_file_path=base/'today.json',
            archive_folder=base/'archive', reports_folder=base/'reports'))
        self.config.guardian.enabled = False
        self.storage = ActivityStorage(self.config.storage)
        self.service = TimelineService(self.config, self.storage)

    def tearDown(self):
        from core.history import HistoryStore
        HistoryStore.close_all()
        self.directory.cleanup()

    def test_word_boundaries_alias_precedence_and_exclusion(self):
        policy = PrivacyConfig(ignored_apps=['secret.exe'], ignored_titles=['secret.example'],
            mask_titles=['Bank'], custom_title_masks={'customer':'Client work', 'account':'Alias'})
        self.assertEqual(sanitize_title('chrome.exe', 'Embankment plans', policy), 'Embankment plans')
        self.assertEqual(sanitize_title('chrome.exe', 'BANK: account', policy), '[Protected Bank Content]')
        self.assertEqual(sanitize_title('chrome.exe', 'customer work', policy), 'Client work')
        self.assertIsNone(sanitize_title('secret.exe', 'customer work', policy))
        self.assertIsNone(sanitize_title('chrome.exe', 'secret.example Bank', policy))

    def test_excluded_ticks_advance_continuity_without_app_totals(self):
        self.storage.record_activity('Code.exe', 'Project', 5)
        self.storage.record_excluded(360)
        self.storage.record_activity('Code.exe', 'Project', 5, force_flush=True)
        data = self.storage.get_current_data()
        self.assertEqual(data['total_tracked_seconds'], 10)
        self.assertEqual([b['process'] for b in data['timeline_blocks']], ['Code.exe','Excluded','Code.exe'])
        self.assertNotIn('Excluded', data['activities'])
        excluded = data['timeline_blocks'][1]
        self.assertEqual(excluded['title'], 'Excluded activity')
        self.assertIn('start_utc', excluded)

    def test_paused_youtube_and_background_other_process_do_not_relax_idle(self):
        engine = SensoryEngine(self.config, self.storage)
        for playback in [(False,None), (True,'spotify.exe')]:
            with patch('core.sensory_engine.get_idle_time_seconds', return_value=300), \
                 patch('core.sensory_engine.check_active_audio_playback', return_value=playback), \
                 patch.object(engine,'get_active_window_info',return_value=('chrome.exe','YouTube paused')), \
                 patch.object(self.storage,'record_activity') as record:
                engine.last_tick_time = 1000
                with patch('time.time',return_value=1005):
                    engine.tick()
                self.assertEqual(record.call_args.args[0], 'AFK')

    def test_gaming_is_active_but_not_default_work_focus(self):
        data = {'date':'2026-10-01','total_tracked_seconds':3600,'afk_seconds':0,
            'activities':{'factorio.exe':{'Factorio':3360},'Code.exe':{'main.py':240}},
            'timeline_blocks':[{'start':'10:00','end':'10:56','process':'factorio.exe','title':'Factorio','duration_seconds':3360},
                               {'start':'10:56','end':'11:00','process':'Code.exe','title':'main.py','duration_seconds':240}]}
        archive = self.config.storage.archive_folder/'activity_2026-10-01.json'
        archive.write_text(json.dumps(data),encoding='utf-8')
        status = self.service.get_status_payload(target_date='2026-10-01')
        self.assertEqual(status.active_work_seconds,3600) # legacy API alias means active
        self.assertIn('Code.exe',status.cognitive_flow.longest_work_detail)
        self.assertNotIn('factorio',status.cognitive_flow.longest_work_detail.lower())
        self.assertIn('factorio',status.cognitive_flow.longest_flow_detail.lower())
        self.assertEqual(status.cognitive_flow.editor_seconds,240)

    def test_empty_day_is_not_perfect_focus(self):
        status = self.service.get_status_payload(target_date='2026-01-01')
        self.assertEqual(status.cognitive_flow.level,'Insufficient data')
        self.assertEqual(status.cognitive_flow.flow_state_pct,0)
        self.assertEqual(status.sessions,[])

    def test_audit_preview_freezes_masked_payload_and_preserves_live_capture(self):
        self.config.privacy.mask_titles=['Bank']
        self.storage.record_activity('Code.exe','Bank account',60,force_flush=True)
        client=TestClient(create_app(self.config),base_url='http://127.0.0.1')
        with patch('web.routers.audit.get_timeline_service',return_value=self.service):
            preview=client.post('/api/v1/audit/preview').json()
            self.assertNotIn('Bank account',preview['prompt'])
            self.assertIn('[Protected Bank Content]',preview['prompt'])
            self.storage.record_activity('Code.exe','Later work',60,force_flush=True)
            from core.auditor import DailyAuditor
            from core.delivery import DeliveryDispatcher
            with patch.object(DailyAuditor,'_call_gemini_with_fallback',return_value='Focus Score: 8/10') as call, \
                 patch.object(DeliveryDispatcher,'dispatch'):
                result=client.post('/api/v1/audit/trigger',json={'preview_id':preview['preview_id']})
            self.assertEqual(result.status_code,200)
            call.assert_called_once_with(preview['prompt'])
            self.assertEqual(self.storage.get_current_data()['total_tracked_seconds'],120)
            self.assertEqual(client.post('/api/v1/audit/trigger',json={'preview_id':preview['preview_id']}).status_code,409)

    def test_lan_requires_token_and_all_api_routes_are_protected(self):
        self.config.web = WebConfig(host='0.0.0.0')
        with self.assertRaises(ValueError):
            create_app(self.config)
        self.config.web.access_token = 'a-random-test-token-long-enough'
        client = TestClient(create_app(self.config))
        for path in ['/api/v1/status','/api/v1/timeline/today','/api/v1/sessions','/api/v1/stream']:
            self.assertEqual(client.get(path).status_code,401)
        self.assertEqual(client.post('/api/v1/audit/trigger').status_code,401)
        self.assertEqual(client.post('/api/v1/auth/pair',json={'token':'wrong'}).status_code,401)
        paired = client.post('/api/v1/auth/pair',json={'token':self.config.web.access_token})
        self.assertEqual(paired.status_code,200)
        self.assertIn('HttpOnly',paired.headers['set-cookie'])
        with patch('web.routers.status.get_timeline_service',return_value=self.service):
            self.assertEqual(client.get('/api/v1/status').status_code,200)
        self.assertEqual(client.post('/api/v1/audit/trigger',headers={'Origin':'https://evil.example'}).status_code,403)
        client.post('/api/v1/auth/logout')
        self.assertEqual(client.get('/api/v1/status').status_code,401)
