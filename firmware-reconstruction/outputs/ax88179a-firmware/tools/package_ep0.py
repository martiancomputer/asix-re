from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib,sys,tempfile,subprocess
root=Path(__file__).resolve().parents[1]
dest=Path(sys.argv[1]).resolve()
archive=dest/'AX88179A-R4-EP0-window.zip'
files=['RECOVERED.md','src/ep0_r4.c','include/r4.h','tests/verify_recovered.py','tests/replay_core.py','tests/ep0.py','tests/ep0_r4.c','tests/ss_init.py','tools/r4_asm.py','tools/emit_r4.py','tools/extract_r4.py','tools/hardware_index.py','tools/build_ss_init.py','build/ss-init/ghidra-both.txt','build/ss-init/verification.txt']
files.extend(['tools/build_ss_recovery.py','tools/read_ss_recovery.py','tests/ss_recovery.py','build/ss-recovery/ghidra-observe.txt','build/ss-recovery/ghidra-once.txt','build/ss-recovery/verification.txt','build/ss-recovery/manifest.json'])
files.extend(["tools/drop_markers.py","tools/read_drop_markers.py","tests/trace_r4_drop.py","tests/check_drop_markers.py","build/ss-recovery/ghidra-drop.txt"])
files.extend(['tools/ep0_markers.py','tools/read_ep0_markers.py','tests/trace_ep0_window.py','tests/check_ep0_markers.py','build/ss-recovery/ghidra-ep0.txt'])
for folder in ['src/ss-recovery','hardware','research/r4','src/recovered','src/ss-init','tools/ghidra']:
    files.extend(str(f.relative_to(root)) for f in (root/folder).iterdir() if f.is_file() and f.name!='candidates.tsv')
make='PYTHON ?= python3\n.DEFAULT_GOAL := check-recovered\n'+(root/'Makefile').read_text().split('.PHONY: recovered')[1].split('\n',1)[1]
make+='''
.PHONY: recovered check-recovered ss-init check-ss-init
ss-init: recovered
	$(PYTHON) -B tools/build_ss_init.py
check-ss-init: ss-init
	$(PYTHON) -B tests/ss_init.py
'''
case='ax88179a-firmware/'
with ZipFile(archive,'w',compression=ZIP_DEFLATED,compresslevel=8) as z:
    for name in sorted(files):
        data=(root/name).read_bytes()
        if any(needle in data for needle in (b'/home/',b'/tmp/',str(Path.home().name).encode())):raise ValueError(name)
        z.writestr(case+name,data)
    z.writestr(case+'Makefile',make)
with tempfile.TemporaryDirectory() as tmp:
    with ZipFile(archive) as z:
        assert not z.testzip()
        z.extractall(tmp)
    p=Path(tmp)/case
    assert not list(p.rglob('*.bin'))
    result=subprocess.run(['make','check-recovered','check-ss-init','check-ss-recovery','check-drop-trace','check-ep0-window'],cwd=p,text=True,capture_output=True)
    print(result.stdout)
    if result.returncode:raise RuntimeError(result.stderr)
    assert (p/'build/reassembled-r4.bin').read_bytes()==(root/'build/ax88179a-r4.bin').read_bytes()
    for variant in ('observe','once','drop-trace','ep0-trace'):
        name='build/ss-recovery/'+variant+'.offline.bin'
        assert (p/name).read_bytes()==(root/name).read_bytes()
    (dest/'ep0-clean-build.txt').write_text(result.stdout+'\nClean extraction contained no .bin files. Rebuilt container equals original R4.\n')
print(len(files)+1,'files',archive.stat().st_size,'bytes',hashlib.sha256(archive.read_bytes()).hexdigest())
