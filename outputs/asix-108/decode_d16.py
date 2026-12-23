def decode(b):
    sites=(0,0x4561,0x8ce8,0x8d87,0x8e80,0x8f75,0x10953,0x1f7e,0x48c9,0x916e,0x1095e,0x1f8d,0x46e6)
    out=[]
    for j,name in enumerate(('3E50',)):
        n=b[32+j]
        out.append(name+f" count={n}"+("+" if n>=4 else ""))
        for k in range(min(n,3)):
            i=8+12*j+4*k
            old,t,y,m=b[i:i+4]
            if not (1+6*j<=t<=6+6*j):
                out.append(f"invalid tag={t}")
                continue
            op='OR' if 7<=t<=10 else 'CLEAR'
            predicted=old|m if op=='OR' else old&~m
            out.append(f"@{sites[t]:04x} {old:02x} {op} {m:02x} expected={predicted:02x} "+('outgoing' if j else 'reread')+f"={y:02x}")
    out.append(f"3404={b[20]:02x} samples={b[21]} 0772={b[22]:02x} gate_first={b[24]:02x} gate_latest={b[26]:02x} 2534={b[28]:02x} reads={b[29]} calls10950={b[30]}")
    return ' '.join(out)+f" preOR={b[34]:02x} rawSS={int(b[2]==83)} descriptor={b.hex()}"

