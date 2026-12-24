"""Offline fixtures, no USB access."""
import csv, tempfile, ctypes, runpy, struct, unittest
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
                self.assertEqual(len(wire),103)
                self.assertEqual(len(set(seen)),39)
                self.assertEqual(seen[:7],[(129,a,0) for a in (0x1000,0x1850,0x1854,0x253c,0x2540,0x3418,0x341c)])
                self.assertEqual(seen[7:10],[(129,768,1),(129,792,1),(16,6432,0)])
                self.assertEqual(list(map(len, rows)),[39,32,32])
                self.assertEqual(rows[1],rows[2])
                self.assertEqual(seen[39:71],seen[7:39][::-1])
                self.assertEqual(seen[71:],seen[7:39])
            statuses = iter([target,target,None])
            with patch.dict(m['acquire'].__globals__,detect=lambda:next(statuses)):
                with self.assertRaises(RuntimeError):
                    m['acquire'](target)
                self.assertEqual(len(seen),104)

    def test_superspeed_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'2-1'
            p.mkdir()
            for k,v in dict(idVendor='0b95',idProduct='1790',speed='5000',bcdDevice='0200',bConfigurationValue='2').items():
                (p/k).write_text(v)
            with patch.dict(m['detect'].__globals__,USB=Path(tmp)), patch('os.open') as op:
                self.assertIsNone(m['detect']())
                with self.assertRaises(RuntimeError):
                    m['acquire'](target)
                op.assert_not_called()

    def test_comparison(self):
        ref=m['references']()
        self.assertEqual(ref[2],'0cd11933e45b0449110a14f3d5a4b61fa163d8e5803912dd5593ba74f6df3c7f')
        words=ref[1] | {'0:1800':'01000003','0:3418':'000003b7','0:1854':'00000001','0:2534':'3fff0101'}
        rows=[{k:words[k] for k in keys} for keys in m['PASSES']]
        wire=[[1,2,k,bytes.fromhex(v)[::-1].hex()] for row in rows for k,v in row.items()]
        with tempfile.TemporaryDirectory() as tmp, patch.dict(m['save'].__globals__,OUT=Path(tmp)):
            with self.assertRaises(ValueError):
                m['save'](rows,wire[:-1],ref)
            path=m['save'](rows,wire,ref)
            self.assertEqual((path/'wire.bin').stat().st_size,412)
            with (path/'comparison.csv').open() as f:
                data={r['register']:r for r in csv.DictReader(f)}
            self.assertEqual(len(data),39)
            self.assertEqual(data['0:3418']['xor_ss5000_hs1'],'000003b7')
            self.assertEqual(data['0:1854']['xor_ss5000_hs1'],'00000001')
            self.assertEqual(data['0:1854']['ss1'],'')
            self.assertEqual(data['0:1854']['stable'],'')
            self.assertEqual(data['0:1854']['hs2'],'')
            self.assertEqual(data['0:1800']['stable'],'1')
            self.assertEqual(data['0:1800']['xor_ss5000_hs1'],'00040007')

if __name__=='__main__':
    unittest.main()
