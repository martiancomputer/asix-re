"""Read the local D108 trace via standard USB control IN. Run with uv run --with pyusb."""
import usb.core

def decode(b):
    if len(b)!=36 or b[:2]!=b"\x24\x03":
        raise ValueError("Unexpected string descriptor")
    s=b[2:].decode("utf-16-le")
    if not s.startswith("D108-") or s[-2:] not in ("D1","D2","D3"):
        return "No D108 signature"
    if any(ord(c)>>8 != 1 for c in s[8:15]):
        raise ValueError("Malformed trace")
    data=[ord(c)&255 for c in s[8:15]]
    if s.endswith("D3"):
        if s[5:7] != "ST": return "D3 incomplete "+s[:8]
        return "D3 BE=%02x masked=%02x 076e=%02x 1675=%02x 14c2=%02x 1494=%02x 14c1=%02x"%tuple(data)
    if data[6] != {"D1":0,"D2":2}[s[-2:]]:
        raise ValueError("Trace revision mismatch")
    messages=[s[-2:],s[:8]]
    if s[5]=="S":
        if (data[0]&127)!=data[1]: raise ValueError("BE mismatch")
        messages.append("BE raw=%02x masked=%02x"%tuple(data[:2]))
    if s[6]=="E":
        messages.append("XRAM 076e=%02x 0740=%02x"%tuple(data[2:4]))
    if s[7]=="C":
        if data[4]&8: raise ValueError("89 branch mismatch")
        messages.append("89 bit3 clear raw=%02x flag3=%02x"%tuple(data[4:6]))
    return " | ".join(messages)

if __name__=="__main__":
    d,=usb.core.find(find_all=True,idVendor=0xb95,idProduct=0x1790)
    print(decode(bytes(d.ctrl_transfer(0x80,6,0x304,0x409,255))))
