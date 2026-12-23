#include "nor.h"
#include <string.h>
#define MAGIC 0x31524f4eu
#define CAP (512u*1024u)
enum {PING,SELECT,ID,STATUS,READ,RELEASE,STAGE,ARM,PROGRAM,ERASE,ECHO,DIAGNOSE,WAKE};
enum {OK,FRAME,ARG,INACTIVE,IO,CHIP,LOCKED,BUSY,PROTECTED,VERIFY,NEED_ERASE};
static uint8_t route,armed,bitmap,page[256];
static uint32_t base,deadline,armed_addr;
static uint32_t crc32(const void *p,unsigned n){
    const uint8_t *s=p; uint32_t c=~0u;
    while(n--){c^=*s++;for(unsigned i=0;i<8;i++)c=(c>>1)^((0u-(c&1))&0xedb88320u);}
    return ~c;
}
#ifdef HOST_TEST
#include "fake.h"
#else
#include "stm32f4xx_hal.h"
// External header only. SELECT 14/15 gives mode 0/3 with MISO pull-up.
// SELECT 24/25 uses the same modes with a weak pull-down for diagnosis.
#define CS GPIO_PIN_12
#define SCK GPIO_PIN_13
#define MISO GPIO_PIN_14
#define MOSI GPIO_PIN_15
static void close_bus(void){
    GPIOB->BSRR=CS;
    SPI2->CR1=0;
    HAL_GPIO_DeInit(GPIOB,SCK|MISO|MOSI);
    HAL_GPIO_DeInit(GPIOB,CS);
    __HAL_RCC_SPI2_CLK_DISABLE();
}
static void open_bus(void){
    __HAL_RCC_GPIOB_CLK_ENABLE();
    __HAL_RCC_SPI2_CLK_ENABLE();
    __HAL_RCC_SPI2_FORCE_RESET();
    __HAL_RCC_SPI2_RELEASE_RESET();
    GPIOB->BSRR=CS;
    GPIO_InitTypeDef g={.Pin=CS,.Mode=GPIO_MODE_OUTPUT_PP,.Pull=GPIO_PULLUP,.Speed=GPIO_SPEED_FREQ_LOW};
    HAL_GPIO_Init(GPIOB,&g);
    SPI2->CR1=SPI_CR1_MSTR|SPI_CR1_SSM|SPI_CR1_SSI|SPI_CR1_BR_2|SPI_CR1_BR_1|SPI_CR1_BR_0|
        ((route&1)?SPI_CR1_CPOL|SPI_CR1_CPHA:0);
    g.Mode=GPIO_MODE_AF_PP;
    g.Alternate=GPIO_AF5_SPI2;
    g.Pin=MISO;
    g.Pull=route>=24?GPIO_PULLDOWN:GPIO_PULLUP;
    HAL_GPIO_Init(GPIOB,&g);
    g.Pin=SCK|MOSI;
    g.Pull=GPIO_NOPULL;
    HAL_GPIO_Init(GPIOB,&g);
    SPI2->CR1|=SPI_CR1_SPE;
    HAL_Delay(1);
}
static int transaction(uint8_t op,uint32_t addr,const uint8_t *src,uint8_t *dst,unsigned len){
#ifdef READ_ONLY
    if(op!=0x9f && op!=0xab && op!=3 && op!=5)return LOCKED;
#endif
    const uint8_t header[4]={op,addr>>16,addr>>8,addr};
    unsigned h=(op==3||op==2||op==0x20)?4:1;
    uint32_t t=HAL_GetTick();
    GPIOB->BSRR=CS<<16;
    for(unsigned i=0;i<h+len;i++){
        while(!(SPI2->SR&SPI_SR_TXE))if(HAL_GetTick()-t>50)goto fault;
        *(volatile uint8_t*)&SPI2->DR=i<h?header[i]:(src?src[i-h]:255);
        while(!(SPI2->SR&SPI_SR_RXNE))if(HAL_GetTick()-t>50)goto fault;
        uint8_t x=*(volatile uint8_t*)&SPI2->DR;
        if(i>=h && dst)dst[i-h]=x;
    }
    while(SPI2->SR&SPI_SR_BSY)if(HAL_GetTick()-t>50)goto fault;
    GPIOB->BSRR=CS;
    return OK;
fault:
    GPIOB->BSRR=CS;
    return IO;
}
#endif
void nor_release(void){
    if(route)close_bus();
    route=armed=bitmap=0;
}
static int read_id(uint8_t *v){return transaction(0x9f,0,NULL,v,3);}
static int check_chip(void){
    uint8_t id[3];
    if(read_id(id))return IO;
    return memcmp(id,"\x85\x60\x13",3)==0?OK:CHIP;
}
static int status(uint8_t *v){return transaction(5,0,NULL,v,1);}
static int write_op(uint8_t op,uint32_t a){
    uint8_t s,buf[256];int e=check_chip();
    if(e)return e;
    if(status(&s))return IO;
    if(s&3)return BUSY;
    if(s&0x7c)return PROTECTED;
    if(op==PROGRAM){
        if(transaction(3,a,NULL,buf,256))return IO;
        for(unsigned i=0;i<256;i++)if((buf[i]&page[i])!=page[i])return NEED_ERASE;
    }
    if(transaction(6,0,NULL,NULL,0))return IO;
    if(status(&s)||!(s&2)||transaction(op==PROGRAM?2:0x20,a,page,NULL,op==PROGRAM?256:0)){
        transaction(4,0,NULL,NULL,0);return IO;
    }
    uint32_t start=HAL_GetTick();
    do {
        if(status(&s))return IO;
        if(HAL_GetTick()-start>3000)return BUSY;
    }while(s&1);
    if(s&2){transaction(4,0,NULL,NULL,0);return IO;}
    for(unsigned off=0;off<(op==PROGRAM?256u:4096u);off+=256){
        if(transaction(3,a+off,NULL,buf,256))return IO;
        for(unsigned j=0;j<256;j++)if(buf[j]!=(op==PROGRAM?page[j]:255))return VERIFY;
    }
    return OK;
}
static int handle(const Frame *q,Frame *r){
    uint8_t last=armed;
    armed=0;
    if(q->magic!=MAGIC||q->len>48||q->crc!=crc32(q,60))return FRAME;
    uint32_t a=q->addr;
#ifdef READ_ONLY
    (void)last;
    if(q->cmd!=PING && q->cmd!=SELECT && q->cmd!=ID && q->cmd!=STATUS &&
       q->cmd!=READ && q->cmd!=RELEASE && q->cmd!=ECHO && q->cmd!=WAKE)return LOCKED;

#endif
    switch(q->cmd){
#ifndef HOST_TEST
    case DIAGNOSE:{
        // Passive read of header mode and logic levels only.
        __HAL_RCC_GPIOB_CLK_ENABLE();
        uint32_t mode=(GPIOB->MODER>>24)&255, levels=(GPIOB->IDR>>12)&15;
        r->data[0]=mode; r->data[1]=levels; r->len=2;
        return OK;
    }
#endif
    case PING:
        memcpy(r->data,"F401-NOR/1",10);r->data[10]=route;r->len=11;
#ifndef HOST_TEST
        if(route){
            uint32_t cr=SPI2->CR1, clk=HAL_RCC_GetPCLK1Freq();
            memcpy(r->data+11,&cr,4);memcpy(r->data+15,&clk,4);
            r->len=19;
        }
#endif
        return OK;
    case ECHO:
        memcpy(r->data,q->data,q->len);r->len=q->len;return OK;
    case RELEASE:nor_release();return OK;
    case SELECT:
        if(a!=14 && a!=15 && a!=24 && a!=25)return ARG;
        nor_release();route=a;open_bus();return OK;
    }
    if(!route)return INACTIVE;
    if(a>=CAP)return ARG;
    if(route!=14 && (q->cmd==STAGE || q->cmd==ARM || q->cmd==PROGRAM || q->cmd==ERASE))return LOCKED;
    switch(q->cmd){
    case WAKE:
        if(q->len || a)return ARG;
        // Puya RDP: exactly one byte then CS high for the entire recovery time.
        if(transaction(0xab,0,NULL,NULL,0))return IO;
        HAL_Delay(5);
        return OK;
    case ID:r->len=3;return read_id(r->data);
    case STATUS:r->len=1;return status(r->data);
    case READ:
        if(!q->len||q->len>CAP-a)return ARG;
        r->len=q->len;return transaction(3,a,NULL,r->data,q->len);
    case STAGE:
        if(q->len!=32||(a&31))return ARG;
        if((a&255)==0){base=a;bitmap=0;}
        if((a&~255u)!=base)return ARG;
        memcpy(page+(a&255),q->data,32);
        bitmap|=1u<<((a&255)/32);return OK;
    case ARM:
        if(q->len!=9||memcmp(q->data,"WRITE-1!",8)!=0)return LOCKED;
        if(q->data[8]!=PROGRAM&&q->data[8]!=ERASE)return ARG;
        if(check_chip())return CHIP;
        armed=q->data[8];armed_addr=a;deadline=HAL_GetTick()+2000;return OK;
    case PROGRAM:case ERASE:
        if(last!=q->cmd||a!=armed_addr||(int32_t)(deadline-HAL_GetTick())<=0)return LOCKED;
        if(q->cmd==ERASE){
            if((a&4095)||q->len)return ARG;
        }else{
            uint32_t expected;
            memcpy(&expected,q->data,4);
            if(q->len!=4||a!=base||bitmap!=255||expected!=crc32(page,256))return ARG;
        }
        bitmap=0;return write_op(q->cmd,a);
    default:return ARG;
    }
}
void nor_process(const Frame *q,Frame *r){
    memset(r,0,sizeof(*r));r->magic=MAGIC;r->addr=q->addr;r->seq=q->seq;
    r->cmd=handle(q,r);
    if(r->cmd==IO)nor_release();
    r->crc=crc32(r,60);
}
