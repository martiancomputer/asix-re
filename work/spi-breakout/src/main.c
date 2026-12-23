#include "usbd_core.h"
#include "usbd_ctlreq.h"
#include "usbd_ioreq.h"
#include "dfu.h"
#include "nor.h"

static USBD_HandleTypeDef usb;
extern PCD_HandleTypeDef hpcd;
static Frame rx,tx;
static volatile uint8_t pending,online,release_pins;
static volatile uint32_t session;
static uint8_t device[] __attribute__((aligned(4)))={
 18,1,0,2,0,0,0,64, 9,0x12,1,0,5,1,1,2,0,1};
static uint8_t config[] __attribute__((aligned(4)))={
 9,2,50,0,2,1,0,0x80,50,
 9,4,0,0,2,0xff,0,0,0,
 7,5,1,2,64,0,0, 7,5,0x81,2,64,0,0,
 9,4,1,0,0,0xfe,1,1,0,
 9,0x21,0x0b,255,0,0,4,0x1a,1};
_Static_assert(sizeof(config)==50,"descriptor length");
static uint8_t lang[4]={4,3,9,4},text[96] __attribute__((aligned(4)));
static uint8_t *dev(USBD_SpeedTypeDef s,uint16_t *n){(void)s;*n=sizeof device;return device;}
static uint8_t *language(USBD_SpeedTypeDef s,uint16_t *n){(void)s;*n=4;return lang;}
static uint8_t *maker(USBD_SpeedTypeDef s,uint16_t *n){(void)s;USBD_GetString((uint8_t*)"Workbench",text,n);return text;}
static uint8_t *name(USBD_SpeedTypeDef s,uint16_t *n){(void)s;USBD_GetString((uint8_t*)"F401 SPI NOR Programmer",text,n);return text;}
static uint8_t *cfg(uint16_t *n){*n=sizeof config;return config;}
static USBD_DescriptorsTypeDef desc={dev,language,maker,name,name,name,name};
static uint8_t arm_rx(USBD_HandleTypeDef *p){
    return USBD_LL_PrepareReceive(p,1,(uint8_t*)&rx,sizeof rx);
}
static uint8_t init(USBD_HandleTypeDef *p,uint8_t c){
    (void)c; session++;pending=0;online=1;p->pClassData=&rx;
    USBD_LL_OpenEP(p,1,USBD_EP_TYPE_BULK,64);
    USBD_LL_OpenEP(p,0x81,USBD_EP_TYPE_BULK,64);
    p->ep_in[1].is_used=p->ep_out[1].is_used=1;
    return arm_rx(p);
}
static uint8_t deinit(USBD_HandleTypeDef *p,uint8_t c){
    (void)c;session++;pending=online=0;release_pins=1;
    USBD_LL_CloseEP(p,1);USBD_LL_CloseEP(p,0x81);
    p->ep_in[1].is_used=p->ep_out[1].is_used=0;p->pClassData=NULL;
    return USBD_OK;
}
static uint8_t setup(USBD_HandleTypeDef *p,USBD_SetupReqTypedef *r){
    static uint8_t zero[4];
    if (r->wIndex==1 && online) {
        if(r->bmRequest==0x21 && r->bRequest==0 && !r->wLength) {
            dfu_request_detach();return USBD_OK;
        }
        if(r->bmRequest==0xa1 && r->bRequest==3 && r->wLength==6)
            return USBD_CtlSendData(p,dfu_get_status(),6);
        if(r->bmRequest==0xa1 && r->bRequest==5 && r->wLength==1)
            return USBD_CtlSendData(p,dfu_get_state(),1);
        if(r->bmRequest==0x81 && r->bRequest==6 && r->wValue==0x2100 && r->wLength)
            return USBD_CtlSendData(p,config+41,MIN(9,r->wLength));
    }
    if(r->wIndex<2 && online) {
        if(r->bmRequest==1 && r->bRequest==11 && !r->wValue && !r->wLength)return USBD_OK;
        if(r->bmRequest==0x81 && r->bRequest==10 && r->wLength==1)return USBD_CtlSendData(p,zero,1);
        if(r->bmRequest==0x81 && r->bRequest==0 && r->wLength==2)return USBD_CtlSendData(p,zero,2);
    }
    USBD_CtlError(p,r);return USBD_FAIL;
}
static uint8_t received(USBD_HandleTypeDef *p,uint8_t ep){
    if(ep!=1)return USBD_FAIL;
    if(USBD_LL_GetRxDataSize(p,1)!=sizeof rx)rx.magic=0;
    __DMB();pending=1;return USBD_OK;
}
static uint8_t sent(USBD_HandleTypeDef *p,uint8_t ep){return ep==1?arm_rx(p):USBD_FAIL;}
static USBD_ClassTypeDef cls={
 .Init=init,.DeInit=deinit,.Setup=setup,.DataIn=sent,.DataOut=received,
 .GetFSConfigDescriptor=cfg,.GetHSConfigDescriptor=cfg,.GetOtherSpeedConfigDescriptor=cfg};
void SysTick_Handler(void){HAL_IncTick();}
void OTG_FS_IRQHandler(void){HAL_PCD_IRQHandler(&hpcd);}
static void clock_init(void){
    __HAL_RCC_PWR_CLK_ENABLE();
    __HAL_PWR_VOLTAGESCALING_CONFIG(PWR_REGULATOR_VOLTAGE_SCALE2);
    RCC_OscInitTypeDef o={0};
    o.OscillatorType=RCC_OSCILLATORTYPE_HSE;o.HSEState=RCC_HSE_ON;
    o.PLL.PLLState=RCC_PLL_ON;o.PLL.PLLSource=RCC_PLLSOURCE_HSE;
    o.PLL.PLLM=25;o.PLL.PLLN=336;o.PLL.PLLP=RCC_PLLP_DIV4;o.PLL.PLLQ=7;
    RCC_ClkInitTypeDef c={0};
    c.ClockType=RCC_CLOCKTYPE_HCLK|RCC_CLOCKTYPE_SYSCLK|RCC_CLOCKTYPE_PCLK1|RCC_CLOCKTYPE_PCLK2;
    c.SYSCLKSource=RCC_SYSCLKSOURCE_PLLCLK;c.AHBCLKDivider=RCC_SYSCLK_DIV1;
    c.APB1CLKDivider=RCC_HCLK_DIV2;c.APB2CLKDivider=RCC_HCLK_DIV4;
    if(HAL_RCC_OscConfig(&o)!=HAL_OK || HAL_RCC_ClockConfig(&c,FLASH_LATENCY_2)!=HAL_OK)
        dfu_enter_bootloader();
}
int main(void){
    HAL_Init();clock_init();
    if(USBD_Init(&usb,&desc,0)!=USBD_OK || USBD_RegisterClass(&usb,&cls)!=USBD_OK ||
       USBD_Start(&usb)!=USBD_OK)dfu_enter_bootloader();
    for(;;){
        if(dfu_detach_pending()){
            nor_release();HAL_Delay(50);USBD_DeInit(&usb);HAL_Delay(50);dfu_enter_bootloader();
        }
        if(release_pins){release_pins=0;nor_release();}
        if(pending && online){
            __disable_irq();
            if(!online || !pending || release_pins){__enable_irq();continue;}
            uint32_t id=session;Frame request=rx;pending=0;
            __enable_irq();
            nor_process(&request,&tx);
            __disable_irq();
            if(online && id==session)USBD_LL_Transmit(&usb,0x81,(uint8_t*)&tx,sizeof tx);
            __enable_irq();
        }
        __WFI();
    }
}
void _init(void){}
