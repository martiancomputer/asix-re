// Read-only bit-banged transactions. PA7 is released before first data bit.
// For 4-wire mode SIO0 is an input to the chip during 1-1-1 data output.
static void pause_spi(void){for(volatile unsigned j=0;j<48;j++)__NOP();}
static void slow_start(void){
    __HAL_RCC_GPIOA_CLK_ENABLE();__HAL_RCC_GPIOB_CLK_ENABLE();
    GPIOA->BSRR=GPIO_PIN_4 | ((GPIO_PIN_5|GPIO_PIN_7)<<16);
    GPIO_InitTypeDef g={.Pin=GPIO_PIN_4|GPIO_PIN_5,.Mode=GPIO_MODE_OUTPUT_PP,.Pull=GPIO_NOPULL,.Speed=GPIO_SPEED_FREQ_LOW};
    HAL_GPIO_Init(GPIOA,&g);
}
static void slow_inputs(uint32_t pull){
    GPIO_InitTypeDef g={.Pin=GPIO_PIN_6|GPIO_PIN_7,.Mode=GPIO_MODE_INPUT,.Pull=pull};
    HAL_GPIO_Init(GPIOA,&g);g.Pin=GPIO_PIN_4;HAL_GPIO_Init(GPIOB,&g);
}
static void slow_stop(void){
    GPIOA->BSRR=GPIO_PIN_4;
    HAL_GPIO_DeInit(GPIOA,GPIO_PIN_4|GPIO_PIN_5|GPIO_PIN_6|GPIO_PIN_7);
    HAL_GPIO_DeInit(GPIOB,GPIO_PIN_4);
}
static void slow_read(uint8_t op,uint32_t a,unsigned n,uint8_t *out,unsigned pull){
    uint8_t hdr[4]={op,a>>16,a>>8,a};
    unsigned bits=op==3?32:8;
    slow_inputs(pull);
    GPIO_InitTypeDef g={.Pin=GPIO_PIN_7,.Mode=GPIO_MODE_OUTPUT_PP,.Pull=GPIO_NOPULL,.Speed=GPIO_SPEED_FREQ_LOW};
    HAL_GPIO_Init(GPIOA,&g);
    pause_spi();GPIOA->BSRR=1u<<20;pause_spi();
    for(unsigned j=0;j<bits;j++){
        GPIOA->BSRR=(hdr[j/8]&(128u>>(j%8)))?1u<<7:1u<<23;
        pause_spi();GPIOA->BSRR=1u<<5;pause_spi();
        if(j+1==bits)slow_inputs(pull);
        GPIOA->BSRR=1u<<21;pause_spi();
    }
    memset(out,0,3*n);
    for(unsigned i=0;i<n;i++){
        for(unsigned j=0;j<8;j++){
            GPIOA->BSRR=1u<<5;pause_spi();
            uint32_t x=GPIOA->IDR,y=GPIOB->IDR;
            out[i]=(out[i]<<1)|((x>>6)&1);
            out[n+i]=(out[n+i]<<1)|((y>>4)&1);
            out[2*n+i]=(out[2*n+i]<<1)|((x>>7)&1);
            GPIOA->BSRR=1u<<21;pause_spi();
        }
    }
    GPIOA->BSRR=1u<<4;pause_spi();
}
static int diagnose(Frame *r){
    slow_start();
    slow_read(0x9f,0,3,r->data,GPIO_PULLUP);
    slow_read(0x9f,0,3,r->data+9,GPIO_PULLDOWN);
    slow_read(3,0,4,r->data+18,GPIO_PULLUP);
    slow_read(3,0,4,r->data+30,GPIO_PULLDOWN);
    r->len=42;slow_stop();return OK;
}
