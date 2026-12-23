"""Offline fixtures, no USB access."""
import ctypes, runpy, struct, unittest
from pathlib import Path
from unittest.mock import patch

m = runpy.run_path(str(Path(__file__).with_name('fallback_watch.py')))
target = (1,2,3)
class Tests(unittest.TestCase):
    def test_passive(self):
        with patch.dict(m['watch'].__globals__,detect=lambda:None), patch('os.open') as op, patch('time.sleep',side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                m['watch']()
            op.assert_not_called()

    def test_reads(self):
        seen = []
        def ioctl(fd,cmd,buf,mut):
            typ,r,a,i,n,t,p = struct.unpack('@BBHHHIP',buf)
            self.assertEqual((typ,n,cmd),(192,4,0xc0005500|(len(buf)<<16)))
            self.assertIn((r,i),[(129,0),(129,1),(16,0)])
            seen.append((r,a,i))
            ctypes.memmove(p,b'\x03\0\0\0',4)
            return 4
        with patch('os.open',return_value=123), patch('os.close'), patch('os.pread',return_value=bytes(8)+bytes.fromhex('950b90170002')),patch('fcntl.ioctl',side_effect=ioctl),patch('time.sleep'):
            with patch.dict(m['acquire'].__globals__,detect=lambda:target):
                rows,wire = m['acquire'](target)
                self.assertEqual(len(wire),102)
                self.assertEqual(len(set(seen)),34)
                self.assertEqual(seen[:3],[(129,768,1),(129,792,1),(16,6432,0)])
                self.assertEqual(rows[0],rows[2])
            statuses = iter([target,target,None])
            with patch.dict(m['acquire'].__globals__,detect=lambda:next(statuses)):
                with self.assertRaises(RuntimeError):
                    m['acquire'](target)
                self.assertEqual(len(seen),103)

if __name__=='__main__':
    unittest.main()
