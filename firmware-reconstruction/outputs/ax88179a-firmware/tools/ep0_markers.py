"""Offline-only event counters for R4 control transfers. No USB API."""
import drop_markers as dm
sites=[(0xf5ef,0x9326,0x343c,'out_data_completion'),
       (0xb4cc,0xba80,0x414f,'in_response_start'),
       (0xb602,0x1799,0x4159,'masked_1080_bit16'),
       (0xb677,0xba97,0x8daf,'event_exit_flag'),
       (0xb6b4,0x42f8,0x8db9,'timeout_path'),
       (0x8d8f,0x2313,0x40ed,'event_bit2_cleanup'),
       (0x4cb8,0x4b2b,0x40f7,'config_endpoints_begin')]
def decode(data):
    return dm.decode(data,sites,'ep0')
if __name__=='__main__':dm.gen(sites,'ep0','EP')
