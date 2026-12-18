"""SQLite storage and the shared manual/scheduled refresh."""
import hashlib
import json
import logging
import re
import sqlite3
import webbrowser
from contextlib import closing, contextmanager
from datetime import datetime, timedelta
from pathlib import Path

from . import provider, ranking, sources

DEFAULT = dict(dark=False, target=8, followed=[], less=[], useful=[], duplicates=[], disabled=[],
               weights={}, ai=False, budget=1, model="gpt-5-nano")
SCHEMA = """
BEGIN IMMEDIATE;
CREATE TABLE IF NOT EXISTS config(id INTEGER PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS editions(day TEXT PRIMARY KEY, created TEXT, payload TEXT);
CREATE TABLE IF NOT EXISTS articles(id TEXT PRIMARY KEY, url TEXT, publisher TEXT,
 published TEXT, updated TEXT, fetched TEXT, payload TEXT);
CREATE INDEX IF NOT EXISTS by_url ON articles(url);
CREATE TABLE IF NOT EXISTS evidence(day TEXT REFERENCES editions ON DELETE CASCADE,
 story TEXT, article TEXT REFERENCES articles, PRIMARY KEY(day,story,article));
CREATE INDEX IF NOT EXISTS by_story ON evidence(story);
CREATE TABLE IF NOT EXISTS library(id TEXT PRIMARY KEY, saved TEXT, seen INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS runs(id INTEGER PRIMARY KEY, checked TEXT, ok INTEGER, message TEXT, health TEXT);
PRAGMA user_version=1;
COMMIT;
"""


@contextmanager
def connect(folder):
    folder.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(folder / 'news.sqlite', timeout=8)) as db:
        db.execute('PRAGMA foreign_keys=ON')
        version = db.execute('PRAGMA user_version').fetchone()[0]
        if version > 1:
            raise ValueError("Newer database format")
        if version == 0:
            db.executescript(SCHEMA)
        try:
            db.execute('CREATE VIRTUAL TABLE IF NOT EXISTS search USING fts5(day, story, title, excerpt)')
        except sqlite3.OperationalError:
            pass
        with db:
            yield db


def settings(db):
    row = db.execute('SELECT value FROM config WHERE id=1').fetchone()
    return {**DEFAULT, **(json.loads(row[0]) if row else {})}


def load(db, day=None):
    if day:
        row = db.execute('SELECT payload FROM editions WHERE day=?', (day,)).fetchone()
    else:
        row = db.execute("SELECT payload FROM editions WHERE day NOT LIKE 'V1-%' ORDER BY day DESC LIMIT 1").fetchone()
    return json.loads(row[0]) if row else dict(day=datetime.now().date().isoformat(), created='', stories=[], explore=[])


def save(db, edition):
    day = edition['day']
    old = load(db, day)
    def signature(ed):
        return json.dumps(ed, sort_keys=True, default=str)
    def content(ed):
        # Re-fetching identical evidence and aging a score are not new editorial content.
        return [[(s['id'], s['change'], s.get('brief'), s.get('citations'),
                  [{k: v for k, v in a.items() if k != 'fetched'} for a in s['evidence']])
                 for s in ed[section]] for section in ('stories', 'explore')]
    if old['created'] and content(old) == content(edition):
        return
    db.execute('INSERT OR REPLACE INTO editions VALUES(?,?,?)', (day, edition['created'], signature(edition)))
    fts = db.execute("SELECT 1 FROM sqlite_master WHERE name='search'").fetchone()
    if fts:
        db.execute('DELETE FROM search WHERE day=?', (day,))
    for story in edition['stories'] + edition['explore']:
        if fts:
            db.execute('INSERT INTO search VALUES(?,?,?,?)', (day, story['id'], story['title'], story['text']))
        for a in story['evidence']:
            db.execute('''INSERT INTO articles VALUES(?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET
                        url=excluded.url,updated=excluded.updated,fetched=excluded.fetched,payload=excluded.payload''',
                       (a['id'], a['url'], a['source'], a['published'], a['updated'], a['fetched'], signature(a)))
            db.execute('INSERT OR IGNORE INTO evidence VALUES(?,?,?)', (day, story['id'], a['id']))


def record(db, ok, message, health):
    stamp = datetime.now().astimezone().isoformat(timespec='seconds')
    db.execute('INSERT INTO runs(checked,ok,message,health) VALUES(?,?,?,?)',
               (stamp, ok, message, json.dumps(health)))
    logging.info("refresh ok=%s sources=%d items=%d", ok, len(health), sum(h['count'] for h in health))


def refresh(folder):
    # A separate SQLite write lock is released automatically if a process crashes.
    with connect(folder) as db, closing(sqlite3.connect(folder/'refresh.lock', timeout=0)) as lock:
        try:
            lock.execute('BEGIN IMMEDIATE')
        except sqlite3.OperationalError:
            return 'busy'
        health = []
        try:
            items, health = sources.collect(folder, settings(db)['disabled'])
            now = datetime.now().astimezone()
            day = now.date().isoformat()
            previous = [s for (raw,) in db.execute(
                'SELECT payload FROM editions WHERE day>=? AND day<? ORDER BY day DESC',
                ((now.date()-timedelta(days=10)).isoformat(), day)) for s in json.loads(raw)['stories']]
            prefs = settings(db)
            stories, explore = ranking.rank(items, previous, prefs, now)
            if not stories:
                message = ('No new qualifying stories.' if items else 'Feeds unavailable or disabled.')
                record(db, False, message + ' Your last edition is unchanged.', health)
                return 'empty'
            failed = sum(h['status'] not in ('OK', 'Cached') for h in health)
            current = load(db, day)
            if failed and len(stories) < len(current['stories']):
                record(db, False, 'Partial coverage. Keeping the more complete edition from today.', health)
                return 'partial'
            stories = provider.enrich(folder, stories, settings(db))
            save(db, dict(day=day, created=now.isoformat(timespec='seconds'), stories=stories, explore=explore))
            record(db, True, f'Partial coverage · {failed} unavailable. See Source health.' if failed else '', health)
            return 'ok'
        except Exception as error:
            db.rollback()
            logging.warning('Refresh stopped (%s)', type(error).__name__)
            record(db, False, 'Refresh failed. Your last edition is unchanged.', health)
            return 'failed'


class Bridge:
    def __init__(self, folder: Path):
        self._folder = folder

    def state(self, day=None):
        with connect(self._folder) as db:
            prefs = settings(db)
            edition = load(db, day)
            dates = [d for d, in db.execute('SELECT day FROM editions ORDER BY substr(day,-10) DESC, day')]
            saved = [json.loads(s) for s, in db.execute('SELECT saved FROM library WHERE saved IS NOT NULL ORDER BY rowid DESC')]
            read = [i for i, in db.execute('SELECT id FROM library WHERE seen=1')]
            checked = db.execute("SELECT checked FROM runs WHERE ok=1 ORDER BY id DESC LIMIT 1").fetchone()
            last = db.execute('SELECT message,health FROM runs ORDER BY id DESC LIMIT 1').fetchone()
            stamp = checked[0] if checked else ''
            now = datetime.now().astimezone()
            stale = not stamp or now - datetime.fromisoformat(stamp) > timedelta(hours=4) or (
                now.hour >= 8 and datetime.fromisoformat(stamp) < now.replace(hour=8, minute=0, second=0, microsecond=0))
            return dict(edition=edition, dates=dates, saved=saved, read=read, settings=prefs,
                        message=last[0] if last else '', checked=stamp, stale=stale,
                        sources=sources.registry(), health=json.loads(last[1]) if last else [],
                        usage=provider.status(self._folder, prefs))

    def refresh(self):
        result = refresh(self._folder)
        state = self.state()
        if result == 'busy':
            state['message'] = 'Another refresh is running.'
        return state

    def search(self, text):
        terms = re.findall(r'\w+', text[:150])[:12]
        if not terms:
            return []
        with connect(self._folder) as db:
            index = db.execute("SELECT 1 FROM sqlite_master WHERE name='search'").fetchone()
            if index:
                expression = ' AND '.join('"' + word + '"*' for word in terms)
                rows = db.execute('SELECT day,story FROM search WHERE search MATCH ? ORDER BY substr(day,-10) DESC',
                                  (expression,))
            else:
                rows = [(day, s['id']) for day, raw in db.execute('SELECT day,payload FROM editions')
                        for s in json.loads(raw)['stories'] if all(
                            t.casefold() in (s['title']+' '+s['text']).casefold() for t in terms)]
            found, cache = [], {}
            for day, uid in rows:
                if day not in cache:
                    ed = load(db, day)
                    cache[day] = {s['id']: s for s in ed['stories']}
                if uid in cache[day]:
                    found.append(dict(cache[day][uid], day=day))
                    if len(found) == 100:
                        break
            return found

    def configure(self, prefs):
        if set(prefs) != set(DEFAULT) or type(prefs['ai']) is not bool or prefs['budget'] not in (0,.25,.5,1,2,5):
            raise ValueError('Invalid settings')
        with connect(self._folder) as db:
            if settings(db)['ai'] and not prefs['ai']:
                provider.stop(self._folder)
            db.execute('INSERT OR REPLACE INTO config VALUES(1,?)', (json.dumps(prefs),))
        return self.state()

    def mark(self, identifier, action, value, day):
        with connect(self._folder) as db:
            db.execute('INSERT OR IGNORE INTO library(id) VALUES(?)', (identifier,))
            if action == 'read':
                db.execute('UPDATE library SET seen=? WHERE id=?', (bool(value), identifier))
            elif action == 'saved':
                ed = load(db, day)
                story = next((s for s in ed['stories'] + ed['explore'] if s['id'] == identifier), None)
                if value and not story:
                    raise ValueError('Story no longer available')
                db.execute('UPDATE library SET saved=? WHERE id=?', (json.dumps(story) if value else None, identifier))
        return self.state()

    def original(self, identifier):
        with connect(self._folder) as db:
            row = db.execute('SELECT url FROM articles WHERE id=?', (identifier,)).fetchone()
        return bool(row and sources.safe_url(row[0]) and webbrowser.open(row[0]))


def import_briefs(folder, directory, dry=True):
    result = {'valid': 0, 'imported': 0, 'invalid': []}
    for path in sorted(directory.glob('*.json')):
        try:
            raw = json.loads(path.read_text('utf-8-sig'))
            day = 'V1-' + datetime.strptime(raw['date'], '%Y-%m-%d').date().isoformat()
            stories = []
            for a in raw['articles']:
                url = a['url']
                sources._host(url)
                uid = hashlib.sha256(('V1:' + url).encode()).hexdigest()
                item = dict(id=uid, title=a['title'], text=a.get('summary') or '', source=a['source'],
                            topic=a.get('category', 'Other'), published=a.get('published_at') or '',
                            kind='Imported', url=url, updated='', fetched=a.get('fetched_at',''), quality=0, ai=False)
                if not all(isinstance(v, str) for k,v in item.items() if k not in ('ai','quality')):
                    raise ValueError()
                stories.append(dict(**item, change='', score=0, reason='Historical', origins=1, evidence=[item]))
            if not stories:
                raise ValueError()
            result['valid'] += 1
            if not dry:
                with connect(folder) as db:
                    db.execute('BEGIN IMMEDIATE')
                    if not db.execute('SELECT 1 FROM editions WHERE day=?', (day,)).fetchone():
                        save(db, dict(day=day, created=raw.get('created_at',''), stories=stories, explore=[]))
                        result['imported'] += 1
        except (ValueError, KeyError, TypeError, AttributeError, OSError):
            result['invalid'].append(path.name)
    return result
