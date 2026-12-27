"""Offline regression: local admission must not discard healthy cold joins."""
import concurrent.futures
import pathlib
import sys
import tempfile
import threading
import time
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'app/src/main/assets'))
from graphite_vk import Broker


class BrokerQueueTests(unittest.TestCase):
    def test_fourth_join_waits_without_increasing_upstream_concurrency(self):
        with tempfile.TemporaryDirectory() as root:
            broker = Broker(root)
            occupied = threading.Event()
            release = threading.Event()
            lock = threading.Lock()
            state = {'active': 0, 'maximum': 0, 'started': 0}

            def vk(method, form):
                with lock:
                    state['active'] += 1
                    state['started'] += 1
                    state['maximum'] = max(state['maximum'], state['active'])
                    if state['started'] == 3:
                        occupied.set()
                try:
                    if not release.wait(5):
                        raise AssertionError('test upstream release timed out')
                    return {'ua': 'offline-test'}, {'token': 'synthetic'}
                finally:
                    with lock:
                        state['active'] -= 1

            def post(url, form, session, cookie=None):
                if form.get('method') == 'auth.anonymLogin':
                    return {'session_key': 'synthetic'}
                return {'turn_server': {'username': 'synthetic', 'credential': 'synthetic',
                                        'urls': ['turn:example.invalid:3478']}}

            broker._vk = vk
            broker._post = post
            timer = None
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
                first = [pool.submit(broker._join, str(i) * 32) for i in range(3)]
                try:
                    self.assertTrue(occupied.wait(2))
                    fourth = pool.submit(broker._join, 'f' * 32)
                    timer = threading.Timer(1.4, release.set)
                    timer.start()
                    self.assertEqual('synthetic', fourth.result(timeout=5)['u'])
                    for future in first:
                        self.assertEqual('synthetic', future.result(timeout=5)['u'])
                    self.assertEqual(3, state['maximum'])
                    self.assertEqual(4, state['started'])
                finally:
                    release.set()
                    if timer:
                        timer.join()


if __name__ == '__main__':
    unittest.main()
