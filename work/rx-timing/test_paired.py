"""Offline regression checks. Never import the USB transport or access a device."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch, call

import aligned
import correlate

NS = 1_000_000_000


class PairingTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.log = self.folder/'host.log'
        self.host = (correlate.BASE/'host.log').read_bytes().splitlines(keepends=True)
        self.start = int(self.host[0].split()[1])
        self.log.write_bytes(b''.join(self.host))

    def test_edge_after_tick(self):
        self.log.write_bytes(b''.join(self.host[:3]))
        now = self.start + 720_000_000
        self.assertTrue(self.host[2].startswith(b'edge '))
        self.assertFalse(self.host[2].startswith(b'tick '))  # Old predicate
        self.assertTrue(aligned.fresh(self.log,now))
        with self.log.open('ab') as f:
            f.write(b'edge 123')
        self.assertTrue(aligned.fresh(self.log,now))
        self.assertFalse(aligned.fresh(self.log,now+2*NS))

    def test_ended_and_missing(self):
        self.assertFalse(aligned.fresh(self.log,self.start+NS))
        self.assertFalse(aligned.fresh(self.folder/'missing',self.start+NS))
        self.log.write_bytes(self.host[0])
        self.assertFalse(aligned.fresh(self.log,self.start+10))

    @patch('aligned.time.sleep')
    def test_replay_worker(self, sleep):
        t = Mock(stop=False)
        t.attr.return_value = 'active'
        now = [self.start+720_000_000+i*850_000_000 for i in range(5)]
        original = aligned.fresh
        def advance(log):
            ts = now.pop(0)
            self.log.write_bytes(b''.join(x for x in self.host if int(x.split()[1]) <= ts))
            return original(log,ts)
        with patch('aligned.fresh',side_effect=advance), patch('builtins.print'):
            aligned.run_trials(t,self.log,None)
        self.assertEqual(t.trial.call_args_list,[call(i,i!=0) for i in range(5)])
        t.baseline.assert_called_once()

    def test_no_silent_skip(self):
        t = Mock(stop=False)
        with self.assertRaisesRegex(SystemExit,'before trial 0'):
            aligned.run_trials(t,self.log,None)
        t.trial.assert_not_called()

    def test_no_device_files(self):
        (self.folder/'paired.json').touch()
        with self.assertRaisesRegex(ValueError,'0 control and 0 retry'):
            correlate.report(self.folder)
        host = correlate.report(self.folder,True)['host']
        self.assertEqual(host['reads_after_start'],107411)
        self.assertEqual(host['excluding_wake_enables'],['0x000002a0'])
        self.assertEqual(host['links'],['RxDetect'])

    def fixture(self):
        # Re-time previously saved samples ONLY inside a temporary test directory.
        for i in range(5):
            prefix = 'run' if i else 'control'
            src = next((correlate.BASE.parent/'wake-check').glob(prefix+'-*.json'))
            r = json.loads(src.read_text())
            r.update(number=i,window_ns=self.start+NS*(i+1))
            (self.folder/f'{prefix}-{i}.json').write_text(json.dumps(r))
        (self.folder/'paired.json').touch()

    def test_pair_and_reanalyze(self):
        self.fixture()
        result = correlate.report(self.folder)
        self.assertEqual(len(result['trials']),5)
        self.assertEqual(result['trials'][0]['visits_5'],0)
        self.assertGreater(result['trials'][1]['visits_5'],0)
        (self.folder/'paired.json').write_text(json.dumps(result))
        self.assertEqual(result,correlate.report(self.folder))

    def test_corrupt_and_nonoverlapping(self):
        self.fixture()
        f = self.folder/'run-1.json'
        r = json.loads(f.read_text())
        f.write_text('')
        with self.assertRaisesRegex(ValueError,'invalid or empty'):
            correlate.report(self.folder)
        r.update(window_ns=0)
        f.write_text(json.dumps(r))
        with self.assertRaisesRegex(ValueError,'outside host coverage'):
            correlate.report(self.folder)

    def test_edge_during_window(self):
        self.fixture()
        f = self.folder/'control-0.json'
        r = json.loads(f.read_text())
        r.update(window_ns=self.start+500_000_000)
        f.write_text(json.dumps(r))
        changes = correlate.report(self.folder)['trials'][0]['host_changes']
        self.assertEqual(len(changes),1)
        self.assertEqual(changes[0][0],12.954)


if __name__ == '__main__':
    unittest.main()
