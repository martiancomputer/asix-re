"""Offline playback of the four-word table consumer in all three SPI payloads."""
import replay as e
import json
index=[]
for tag,entry,table,limit,skip in [(4,0xdc64,0x1222,0x1166,0xdf94),(6,0x5768,0x121e,0x1162,0x5a94),(7,0xa676,0x121e,0x1162,0xa9b2)]:
    e.rom=(e.base/f'work/compare/v{tag}.bin').read_bytes()
    assert e.rom[4096:4099]==bytes([1,0,tag])
    machine=e.CPU()
    machine.mem[table:table+32]=b''.join(b[:16] for b in e.blocks)
    machine.mem[limit]=7
    for k in range(256):
        machine.run(entry,k)
        assert machine.trace.count(skip)==2
        assert all(0xc2a<=dest<=0xc42 for dest in machine.writes)
        if k==0:
            (e.out/f'v{tag}-phase0.trace').write_text(''.join(f'{pc:06x}\n' for pc in machine.trace))
    print(tag,'pass')
    index.append(dict(version=f'1.0.{tag}',sha256=e.hashlib.sha256(e.rom).hexdigest(),entry=hex(entry),table=hex(table),skip=hex(skip),phase_inputs=256,records_per_phase=2))
(e.out/'versions.json').write_text(json.dumps(index,indent=2)+'\n')
