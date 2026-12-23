; R4 caller contract. Mask in XRAM 0xBEC, saved address 0xBEA,
; previous value 0xBF0. The existing bus routines own interrupt exclusion.
.org 0x4534
mask_bit0:
    clr a
    mov r7,#1
    mov r6,a
    mov r5,a
    mov r4,a
stage_mask:
    mov dptr,#0xbec
    ajmp 0x0ba8
.end 0x4541

.org 0x4d69
clear_gate:
    mov r7,#0x1c
    mov r6,#0x24
    ajmp 0x4a4d
.end 0x4d70

.org 0x90bb
set_gate:
    mov r7,#0x1c
set_24xx:
    mov r6,#0x24
    sjmp set_mask
set_3e00:
    mov r7,#0
    mov r6,#0x3e
set_mask:
    acall 0x12c85
    mov r5,a
    acall 0x31aa
    acall 0x12dec
    acall 0x0b90
    mov dptr,#0xbf0
    acall 0x11279
    acall 0x2e06
    mov dptr,#0xbea
    acall 0xf772
    ajmp 0x2c9c
.end 0x90e6

.org 0x9103
start_controller:
    mov dptr,#0xd4
    movx a,@dptr
    jz 0x914a
    mov dptr,#0xa5
    movx a,@dptr
    jz no_pair
    inc dptr
    movx a,@dptr
    jz no_pair
    mov dptr,#0xa5
    movx a,@dptr
    mov r7,a
    acall 0x91c1
    mov dptr,#0xa6
    movx a,@dptr
    mov r7,a
    sjmp finish_pair
no_pair:
    clr a
    mov r7,a
    acall 0x91c1
    clr a
    mov r7,a
finish_pair:
    acall 0x9203
    acall 0x10a52
    acall 0x10ab3
    acall mask_bit0
    acall set_gate
    clr a
    acall 0x2d4c
    mov r5,a
    mov r4,#0x18
    acall 0x91bb
    mov r7,#0x21
    sjmp 0x916b
.end 0x914a

.org 0x8d4d
retry_policy:
    mov dptr,#0x1670
    movx a,@dptr
    jnb 0xe7,check_hs
    acall 0x928e
    jz pulse
check_hs:
    mov dptr,#0x1670
    movx a,@dptr
    jnb 0xe6,0x8d81
    mov dptr,#0x772
    movx a,@dptr
    cjne a,#2,0x8d81
pulse:
    acall mask_bit0
    acall clear_gate
    mov dptr,#0x1670
    movx a,@dptr
    anl a,#0x3f
    mov r7,a
    acall 0x1161b
    acall mask_bit0
    acall set_gate
.end 0x8d81
