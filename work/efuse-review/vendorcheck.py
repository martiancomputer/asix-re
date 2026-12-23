from pathlib import Path
import subprocess as sp
p=Path.home()/'local/linux-2026/vendor/ax_usb_nic-4.1.0/ax88179a_programmer.c'
s=p.read_text()
body=s[s.index('static void checksum_efuse_block(unsigned char *block)'):s.index('\n}',s.index('static int check_efuse_block_valid(unsigned char *data)'))+2]
assert all(x not in body for x in ['ioctl','system(','asm','fopen','include'])
c='''#include <stdio.h>
#include <string.h>
#include <assert.h>
#define DEBUG_PRINT(...)
#define EF_TYPE_REV 0
#define FAIL_IVALID_VALUE 1
#define FAIL_IVALID_CHKSUM 2
#define SUCCESS 0
'''+body+'''
int main(void){
 unsigned char b[20],s[20];
 for(int i=0;i<2;i++){
   assert(fread(b,1,20,stdin)==20);
   memcpy(s,b,20);s[0]&=15;
   checksum_efuse_block(s);
   assert(!memcmp(s,b,20) && check_efuse_block_valid(b)==0);
   printf("Block %d header %02x type %02x vendor checksum OK\\n",i+5,s[0],s[0]&15);
   b[0]^=16;assert(check_efuse_block_valid(b)<0);
 }
}'''
Path('vendorcheck.c').write_text(c)
sp.run(['gcc','-Wall','-Wextra','-o','vendorcheck','vendorcheck.c'],check=True)
data=(Path.home()/'efuse-capture/config1/efuse-read-1.bin').read_bytes()
sp.run(['./vendorcheck'],input=data[100:140],check=True)
