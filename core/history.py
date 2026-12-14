"""Local SQLite history mirror and reversible classification overlays.

JSON remains the capture/recovery source during the migration rollout. Transactions
make snapshots and overrides durable; captured observations are never rewritten.
"""
import copy
import hashlib
import json
import sqlite3
import threading
import weakref
from datetime import datetime, timezone
from contextlib import contextmanager
from pathlib import Path
from core.classification import categorize_activity
from core.snapshots import snapshot_order


class HistoryStore:
    _instances = weakref.WeakSet()

    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = None
        self._cached_day_state = {}
        self._mutation_counter = 0
        self._instances.add(self)
        with self.connect() as db:
            db.executescript("""
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS days(date TEXT PRIMARY KEY, snapshot TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS corrections(date TEXT NOT NULL, block_id TEXT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(date,block_id));
                CREATE TABLE IF NOT EXISTS rules(id INTEGER PRIMARY KEY, payload TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS goals(id INTEGER PRIMARY KEY, payload TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS power_events(timestamp_utc TEXT PRIMARY KEY,kind TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS intervals(date TEXT NOT NULL, block_id TEXT NOT NULL, start_utc TEXT, end_utc TEXT, process TEXT, duration_seconds INTEGER, PRIMARY KEY(date,block_id));
                CREATE INDEX IF NOT EXISTS intervals_time ON intervals(start_utc,end_utc);
                CREATE INDEX IF NOT EXISTS intervals_app ON intervals(process,date);
            """)

    def _get_conn(self, timeout=5):
        if self._conn is None:
            conn = sqlite3.connect(self.path, timeout=timeout, check_same_thread=False)
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA synchronous=NORMAL")
            conn.execute("PRAGMA cache_size=-2000")
            conn.execute("PRAGMA temp_store=MEMORY")
            self._conn = conn
            self._cached_day_state.clear()
        self._conn.execute(f"PRAGMA busy_timeout={max(1, int(timeout * 1000))}")
        return self._conn

    def state_token(self):
        with self._lock:
            db = self._get_conn()
            return (self._mutation_counter, db.execute("PRAGMA data_version").fetchone()[0])

    @contextmanager
    def connect(self, timeout=5):
        with self._lock:
            db = self._get_conn(timeout=timeout)
            with db:
                yield db

    def checkpoint(self):
        with self.connect(timeout=1) as db:
            db.execute("PRAGMA wal_checkpoint(TRUNCATE)")

    def close(self):
        with self._lock:
            self._cached_day_state.clear()
            if self._conn is not None:
                try:
                    if self._conn.in_transaction:
                        self._conn.rollback()
                    self._conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
                except Exception:
                    pass
                try:
                    self._conn.close()
                except Exception:
                    pass
                self._conn = None

    @classmethod
    def close_all(cls):
        for inst in list(cls._instances):
            try:
                inst.close()
            except Exception:
                pass

    def __del__(self):
        try:
            if getattr(self, "_conn", None) is not None:
                self._conn.close()
                self._conn = None
        except Exception:
            pass

    @staticmethod
    def identified(data, *, copy_data=True):
        blocks = data.get('timeline_blocks', [])
        if not copy_data and all('id' in b for b in blocks):
            return data
        result = copy.deepcopy(data) if copy_data else data
        for index, block in enumerate(result.get('timeline_blocks', [])):
            block.setdefault('id', hashlib.sha256(f"{result.get('date')}:{index}:{block.get('start')}:{block.get('process')}".encode()).hexdigest()[:24])
        return result

    @staticmethod
    def _upsert_intervals(db, date_str, rows):
        if not rows:
            return
        db.executemany(
            """INSERT INTO intervals VALUES(?,?,?,?,?,?)
               ON CONFLICT(date,block_id) DO UPDATE SET
                 start_utc=excluded.start_utc,
                 end_utc=excluded.end_utc,
                 process=excluded.process,
                 duration_seconds=excluded.duration_seconds
               WHERE start_utc IS NOT excluded.start_utc
                  OR end_utc IS NOT excluded.end_utc
                  OR process IS NOT excluded.process
                  OR duration_seconds IS NOT excluded.duration_seconds""",
            [(date_str, bid, s_utc, e_utc, proc, dur) for bid, s_utc, e_utc, proc, dur in rows],
        )

    def save_serialized_day(self, date_str, payload, order_tuple, interval_rows):
        payload_hash = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        incoming = {
            bid: (s_utc, e_utc, proc, dur)
            for bid, s_utc, e_utc, proc, dur in interval_rows
        }
        with self._lock:
            db = self._get_conn()
            data_ver = db.execute("PRAGMA data_version").fetchone()[0]
            cached = self._cached_day_state.get(date_str)
            if cached is not None and cached[0] == data_ver:
                prev_hash, prev_order, existing = cached[1], cached[2], cached[3]
                if prev_hash == payload_hash or prev_order > order_tuple:
                    return

            with db:
                db.execute('BEGIN IMMEDIATE')
                data_ver = db.execute("PRAGMA data_version").fetchone()[0]
                cached = self._cached_day_state.get(date_str)
                use_cache = cached is not None and cached[0] == data_ver
                if use_cache:
                    prev_hash, prev_order, existing = cached[1], cached[2], cached[3]
                    if prev_hash == payload_hash or prev_order > order_tuple:
                        return
                else:
                    previous = db.execute('SELECT snapshot FROM days WHERE date=?', (date_str,)).fetchone()
                    if previous:
                        if previous[0] == payload:
                            return
                        if snapshot_order(json.loads(previous[0])) > order_tuple:
                            return
                    existing = {
                        r[0]: r[1:]
                        for r in db.execute(
                            'SELECT block_id, start_utc, end_utc, process, duration_seconds FROM intervals WHERE date=?',
                            (date_str,),
                        )
                    }
                db.execute('INSERT INTO days VALUES(?,?) ON CONFLICT(date) DO UPDATE SET snapshot=excluded.snapshot',
                           (date_str, payload))
                removed = existing.keys() - incoming.keys()
                if removed:
                    db.executemany(
                        'DELETE FROM intervals WHERE date=? AND block_id=?',
                        [(date_str, bid) for bid in removed],
                    )
                changed = [
                    (bid, *vals)
                    for bid, vals in incoming.items()
                    if existing.get(bid) != vals
                ]
                self._upsert_intervals(db, date_str, changed)

            post_ver = db.execute("PRAGMA data_version").fetchone()[0]
            self._mutation_counter += 1
            self._cached_day_state[date_str] = (post_ver, payload_hash, order_tuple, incoming)

    def save_day(self, data):
        data = self.identified(data)
        payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        interval_rows = [
            (b['id'], b.get('start_utc'), b.get('end_utc'), b.get('process'), b.get('duration_seconds', 0))
            for b in data.get('timeline_blocks', [])
        ]
        self.save_serialized_day(data['date'], payload, snapshot_order(data), interval_rows)

    def read_day(self, date):
        with self.connect() as db:
            row = db.execute('SELECT snapshot FROM days WHERE date=?',(date,)).fetchone()
        return json.loads(row[0]) if row else None

    def dates(self):
        with self.connect() as db:
            return [r[0] for r in db.execute('SELECT date FROM days ORDER BY date DESC')]

    def day_snapshots(self, dates=None):
        with self.connect() as db:
            if dates is not None:
                date_list = list(dates)
                if not date_list:
                    return []
                placeholders = ",".join("?" for _ in date_list)
                return db.execute(
                    f"SELECT date,snapshot FROM days WHERE date IN ({placeholders}) ORDER BY date",
                    date_list,
                ).fetchall()
            return db.execute('SELECT date,snapshot FROM days ORDER BY date').fetchall()

    def record_power_event(self, event):
        with self.connect(timeout=.2) as db:
            db.execute('INSERT OR IGNORE INTO power_events VALUES(?,?)',(event['timestamp_utc'],event['kind']))
            self._mutation_counter += 1

    def power_events(self):
        with self.connect() as db:
            return [{'timestamp_utc':row[0],'kind':row[1]} for row in db.execute('SELECT timestamp_utc,kind FROM power_events ORDER BY timestamp_utc')]

    def list_items(self, table):
        if table not in ('rules','goals'):
            raise ValueError('Unsupported collection')
        with self.connect() as db:
            return [{'id':row[0],**json.loads(row[1])} for row in db.execute(f'SELECT id,payload FROM {table} ORDER BY id')]

    def put_item(self, table, payload):
        if table not in ('rules','goals'):
            raise ValueError('Unsupported collection')
        with self.connect() as db:
            row = db.execute(f'INSERT INTO {table}(payload) VALUES(?)',(json.dumps(payload),))
            self._mutation_counter += 1
            return row.lastrowid

    def delete_item(self, table, id):
        if table not in ('rules','goals'):
            raise ValueError('Unsupported collection')
        with self.connect() as db:
            db.execute(f'DELETE FROM {table} WHERE id=?',(id,))
            self._mutation_counter += 1

    def update_item(self, table, id, payload):
        if table not in ('rules','goals'):
            raise ValueError('Unsupported collection')
        with self.connect() as db:
            self._mutation_counter += 1
            return db.execute(f'UPDATE {table} SET payload=? WHERE id=?',(json.dumps(payload),id)).rowcount > 0

    def save_goal(self, payload, goal_id=None):
        """One new goal per measure; preserve and allow editing legacy duplicates."""
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            rows=[(row[0],json.loads(row[1])) for row in db.execute('SELECT id,payload FROM goals')]
            old=next((goal for id,goal in rows if id==goal_id),None)
            if goal_id is not None and old is None:
                return None
            if (old is None or old['metric']!=payload['metric']) and any(goal['metric']==payload['metric'] for id,goal in rows if id!=goal_id):
                raise ValueError('A goal for this measure already exists. Edit its target instead.')
            self._mutation_counter += 1
            if goal_id is None:
                return db.execute('INSERT INTO goals(payload) VALUES(?)',(json.dumps(payload),)).lastrowid
            db.execute('UPDATE goals SET payload=? WHERE id=?',(json.dumps(payload),goal_id))
            return goal_id

    def correct(self, date, block_id, payload):
        with self.connect() as db:
            db.execute('INSERT INTO corrections VALUES(?,?,?) ON CONFLICT(date,block_id) DO UPDATE SET payload=excluded.payload',
                       (date,block_id,json.dumps(payload)))
            self._mutation_counter += 1

    def undo(self, date, block_id):
        with self.connect() as db:
            db.execute('DELETE FROM corrections WHERE date=? AND block_id=?',(date,block_id))
            self._mutation_counter += 1

    def apply(self, data, *, copy_data=True):
        data = self.identified(data, copy_data=copy_data)
        with self.connect() as db:
            overrides = {r[0]:json.loads(r[1]) for r in db.execute('SELECT block_id,payload FROM corrections WHERE date=?',(data['date'],))}
        rules = sorted(self.list_items('rules'),key=lambda r: (-r.get('priority',0),r['id']))
        for block in data.get('timeline_blocks',[]):
            process, title = block.get('process',''),block.get('title','')
            if process in ('AFK','System','Excluded'):
                continue
            block['category'] = categorize_activity(process,title)
            block['is_work'] = block['category'] == 'Code & Engineering'
            block['classification_source'] = 'built-in'
            for rule in rules:
                if not rule.get('enabled',True):
                    continue
                if rule.get('effective_from'):
                    try:
                        if not block.get('start_utc') or datetime.fromisoformat(block['start_utc']) < datetime.fromisoformat(rule['effective_from']):
                            continue
                    except ValueError:
                        continue
                if rule.get('process') and rule['process'].casefold().removesuffix('.exe') != process.casefold().removesuffix('.exe'):
                    continue
                if rule.get('title_match','').casefold() not in title.casefold():
                    continue
                block.update({k:v for k,v in rule.items() if k in ('category','is_work','project') and v is not None})
                block['classification_source'] = f"rule:{rule['id']}"
                break
            if block['id'] in overrides:
                block.update({k:v for k,v in overrides[block['id']].items() if v is not None})
                block['classification_source'] = 'manual'
            block['is_game'] = block['category'] == 'Gaming'
        return data

    def goal_progress(self, data):
        blocks = data.get('timeline_blocks',[])
        work = sum(b.get('duration_seconds',0) for b in blocks if b.get('is_work'))
        deep = sum(b.get('duration_seconds',0) for b in blocks if b.get('is_work') and b.get('duration_seconds',0) >= 1500)
        gaming = sum(b.get('duration_seconds',0) for b in blocks if b.get('category') == 'Gaming')
        values = {'work':work,'deep_work':deep,'gaming':gaming}
        return [{**goal,'actual_seconds':values[goal['metric']],
                 'progress':round(values[goal['metric']]/goal['target_seconds']*100,1),
                 'remaining_seconds':max(0,goal['target_seconds']-values[goal['metric']])}
                for goal in self.list_items('goals')]
