import json
import sqlite3
import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from edition import store


class Storage(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.api = store.Bridge(self.folder)
        self.a = dict(id='rss', title='Acme launches 5 new products', text='Acme released updated models today.',
                      published=datetime.now().astimezone().isoformat(), updated='', fetched='',
                      topic='Technology', source='Journal', kind='Reporting', quality=90, ai=False,
                      url='https://example.org/story')
        mock = patch.object(store.sources, 'collect', return_value=([self.a], []))
        self.collect = mock.start()
        self.addCleanup(mock.stop)

    def test_repeat_restart_and_offline(self):
        first = self.api.refresh()['edition']
        self.assertEqual(first, self.api.refresh()['edition'])
        uid = first['stories'][0]['id']
        self.api.mark(uid, 'saved', True, first['day'])
        self.api.mark(uid, 'read', True, first['day'])
        self.api.configure(dict(store.DEFAULT, dark=True, followed=['Technology'], duplicates=[uid]))
        self.collect.side_effect = TimeoutError()
        result = store.Bridge(self.folder).refresh()
        self.assertEqual(result['edition'], first)
        self.assertEqual(result['saved'], first['stories'])
        self.assertEqual(result['read'], [uid])
        self.assertEqual(result['settings']['duplicates'], [uid])
        self.assertTrue(result['settings']['dark'])
        self.assertIn('failed', result['message'])
        with store.connect(self.folder) as db:
            self.assertFalse(db.execute('PRAGMA foreign_key_check').fetchall())
            self.assertEqual(db.execute('SELECT count(*) FROM editions').fetchone()[0], 1)

    def test_atomic_rollback(self):
        first = self.api.refresh()['edition']
        def broken(db, ed):
            db.execute('DELETE FROM editions')
            raise ValueError()
        with patch.object(store, 'save', broken):
            self.assertEqual(self.api.refresh()['edition'], first)

    def test_competing_refresh(self):
        lock = sqlite3.connect(self.folder/'refresh.lock')
        self.addCleanup(lock.close)
        lock.execute('BEGIN IMMEDIATE')
        self.assertEqual(store.refresh(self.folder), 'busy')
        self.collect.assert_not_called()

    def test_import(self):
        folder = self.folder/'old'
        folder.mkdir()
        raw = dict(date='2024-05-07', articles=[dict(self.a, summary='Original summary')])
        original = folder/'edition.json'
        original.write_text(json.dumps(raw))
        (folder/'bad.json').write_text('{')
        result = store.import_briefs(self.folder, folder)
        self.assertEqual(result,dict(valid=1, imported=0, invalid=['bad.json']))
        self.assertEqual(self.api.state()['dates'], [])
        for n in [1, 0]:
            self.assertEqual(store.import_briefs(self.folder, folder, False)['imported'], n)
        self.assertEqual(self.api.state()['edition']['stories'], [])
        story = self.api.state('V1-2024-05-07')['edition']['stories'][0]
        self.assertEqual(story['text'], 'Original summary')
        self.assertEqual(story['kind'], 'Imported')
        self.assertEqual(self.api.search('Original sum')[0]['day'], 'V1-2024-05-07')
        self.assertEqual(json.loads(original.read_text()), raw)

    def test_unknown_link(self):
        self.assertFalse(self.api.original('file:///not-an-article'))

    def test_partial_outage_preserves_larger_same_day_edition(self):
        second = dict(self.a, title="Delta raises rates", id="two", url="https://example.org/two")
        self.collect.return_value = ([self.a,second], [])
        initial = self.api.refresh()['edition']
        self.assertEqual(len(initial['stories']), 2)
        self.collect.return_value = ([self.a], [dict(status='HTTP 429', count=0)])
        state = self.api.refresh()
        self.assertEqual(state['edition'], initial)
        self.assertIn('Partial',state['message'])

    def test_refetch_does_not_change_edition_time(self):
        initial = self.api.refresh()['edition']
        self.a['fetched'] = '2026-12-18T22:00:00Z'
        self.assertEqual(self.api.refresh()['edition'],initial)
