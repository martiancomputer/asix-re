#include <stdio.h>
#include <string.h>
#include <assert.h>
#define DEBUG_PRINT(...)
#define EF_TYPE_REV 0
#define FAIL_IVALID_VALUE 1
#define FAIL_IVALID_CHKSUM 2
#define SUCCESS 0
static void checksum_efuse_block(unsigned char *block)
{
	unsigned int Sum = 0;
	int j;

	DEBUG_PRINT("=== %s - Start\n", __func__);

	for (j = 0; j < 4; j++) {
		if (j == 0)
			Sum += block[j] & 0xF;
		else
			Sum += block[j];
	}

	while (Sum > 0xF)
		Sum = (Sum & 0xF) + (Sum >> 4);

	Sum = 0xF - Sum;

	block[0] = (block[0] & 0xF) | ((Sum << 4) & 0xF0);
}

static int check_efuse_block_valid(unsigned char *data)
{
	unsigned int sum = 0;
	unsigned int tmp;
	int j = 0;

	DEBUG_PRINT("=== %s - Start\n", __func__);

	if ((data[0] & 0xF) == EF_TYPE_REV)
		return -FAIL_IVALID_VALUE;

	for (j = 0; j < 4; j++) {
		if (j == 0)
			sum += data[j] & 0xF;
		else
			sum += data[j];
	}

	while (sum > 0xF)
		sum = (sum & 0xF) + (sum >> 4);

	sum = 0xF - sum;

	tmp = (data[0] & 0xF) | ((sum << 4) & 0xF0);

	if (tmp != data[0])
		return -FAIL_IVALID_CHKSUM;

	return SUCCESS;
}
int main(void){
 unsigned char b[20],s[20];
 for(int i=0;i<2;i++){
   assert(fread(b,1,20,stdin)==20);
   memcpy(s,b,20);s[0]&=15;
   checksum_efuse_block(s);
   assert(!memcmp(s,b,20) && check_efuse_block_valid(b)==0);
   printf("Block %d header %02x type %02x vendor checksum OK\n",i+5,s[0],s[0]&15);
   b[0]^=16;assert(check_efuse_block_valid(b)<0);
 }
}