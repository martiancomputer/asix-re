"""Produce a private, source-only kit and test it without the workspace."""
import hashlib,sys,subprocess,tempfile
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
root=Path(__file__).resolve().parents[1]
dest=Path(sys.argv[1]);dest.mkdir(exist_ok=True,parents=True)
archive=dest/'AX88179A-R4-SS2-source.zip'
files=['tools/'+s for s in ('r4_asm.py','build_ss_v2.py','read_ss_v2.py','project_ss_captures.py','ghidra/check_ss_v2.sh','ghidra/FuseTrace.java')]
files+=['tests/'+s for s in ('ss_v2.py','ep0.py','replay_core.py','ss_v2_captures.json','ss_v2_registers.json')]
files+=['research/r4/'+s+'.csv' for s in ('edges','init','vectors','switches','descriptors','instructions')]
files+=['src/ss-v2/controller.asm','src/ss-v2/README.md','build/ss-v2/verification.txt']
files+=['src/recovered/'+s for s in ('header.hex','padding.hex','r4.asm','isa.json')]
files+=['build/ss-v2/'+p.name for p in (root/'build/ss-v2').glob('ghidra-*')]
make='PYTHON ?= python3\n.DEFAULT_GOAL := check-ss-v2\n.PHONY: recovered\nrecovered:\n\t$(PYTHON) -B tools/r4_asm.py\n\n'
make+='.PHONY: ss-v2 '+(root/'Makefile').read_text().split('.PHONY: ss-v2 ')[1]
with ZipFile(archive,'w',compression=ZIP_DEFLATED,compresslevel=8) as z:
    for name in sorted(files):
        data=(root/name).read_bytes()
        if any(i in data for i in (b'/home/',b'/tmp/',Path.home().name.encode())):raise ValueError(name)
        z.writestr('ss-v2/'+name,data)
    z.writestr('ss-v2/Makefile',make)
with tempfile.TemporaryDirectory() as tmp:
    with ZipFile(archive) as z:
        assert not z.testzip()
        z.extractall(tmp)
    work=Path(tmp)/'ss-v2'
    assert not list(work.rglob('*.bin'))
    log=subprocess.check_output(['make','check-ss-v2'],cwd=work,text=True)
    for name in ('reassembled-r4.bin','ss-v2/observe.offline.bin','ss-v2/once.offline.bin'):
        assert (work/'build'/name).read_bytes()==(root/'build'/name).read_bytes()
    (dest/'ss-v2-clean-build.txt').write_text(log+'Clean extraction reproduced R4 and both experimental containers byte for byte.\n')
print('Clean source rebuild passed. Package digest',hashlib.sha256(archive.read_bytes()).hexdigest())
