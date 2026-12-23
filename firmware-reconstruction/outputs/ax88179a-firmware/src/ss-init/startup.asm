; AX88179A R4. Flat code addresses, 24-bit DPTR, direct data at 25..29.
; Each section is linked in place. Calls outside these sections use the R4 ABI.
; Bank one words are in controller order. No undocumented pin names assumed.
.org 0x7451
stage_0b1c:
    mov 0x28,#0
    mov 0x27,#WORD_B1C_BYTE1
    mov 0x26,#0x45
    mov 0x25,#0x72
    mov 0x29,#2
    mov r5,#0x1c
    mov r4,#0x0b
    acall bank1_write
.end 0x7467

.org 0x74c4
write_09dc:
    mov r5,#0xdc
    mov r4,#9
bank1_write:
    mov r7,#0x40
    ajmp 0x2c9c
.end 0x74cd

.org 0x7ab1
bank1_read_09xx:
    mov r4,#9
    mov r7,#0x40
    ajmp 0x7b3c
.end 0x7ab8

; Isolate the field at its two hardware consumers, leaving the shared
; XRAM configuration byte 1673 and its other consumers untouched.
.org 0x1335b
field_09dc:
    mov dptr,#0x1673
    movx a,@dptr
    anl a,#FIELD_MASK
    ret
.end 0x13363

.org 0x8552
apply_at_start:
    mov dptr,#0x1673
    movx a,@dptr
    jnb 0xe7,0x858e
    mov dptr,#0xd4
    movx a,@dptr
    jz 0x858e
    mov r5,#0xdc
    acall bank1_read_09xx
    mov a,r4
    anl a,#0xf0
    mov r4,a
    acall 0x8a90
    mov dptr,#0xbcf
    acall 0x0b9c
    push 0
    acall field_09dc
    acall 0x8abb
    pop 0
    acall 0x0af1
    acall 0x8a90
    mov dptr,#0xbcf
    acall 0x2e03
    acall write_09dc
.end 0x858e

.org 0x4683
apply_at_reentry:
    mov dptr,#0x1673
    movx a,@dptr
    jnb 0xe7,0x46b0
    mov r5,#0xdc
    acall bank1_read_09xx
    mov a,r4
    anl a,#0xf0
    mov r4,a
    acall 0x12e44
    acall 0x0b9c
    push 0
    acall field_09dc
    acall 0x8abb
    pop 0
    acall 0x0af1
    acall 0x12e44
    acall 0x2e03
    acall write_09dc
.end 0x46b0
