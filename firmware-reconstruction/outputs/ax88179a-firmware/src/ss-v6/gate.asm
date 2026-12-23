; 2C9C bank write, after saving PSW and masking interrupts. R2:R3
; holds the physical address, 22 the bank, R4..R7 the staged value.
; The original destination DPTR and R0..7 are restored before 2CB5.
.org 0x2cb1 0x2cb5
    AJMP journal
.end

; Former numeric conversion code of the already retired serial formatter.
.org 0x12d3 0x1362
journal:
    AJMP match_address
matched:
    MOV A,0x22
    JNZ resume
    MOV DPTR,#0x1162
    MOVX A,@DPTR
    CLR CY
    SUBB A,#0x0d
    JNC resume
    MOV DPTR,#0x14bf
    MOVX A,@DPTR
    XRL A,#0x43
    JZ log_gate
    XRL A,#0x02
    JZ log_gate
    XRL A,#0x11
    JZ log_gate
    XRL A,#0x18
    JZ log_gate
    XRL A,#0x05
    JNZ resume
log_gate:
    MOV DPTR,#0x1362
    MOVX A,@DPTR
    CLR CY
    SUBB A,#0x43
    JNC full
    MOVX A,@DPTR
    ADD A,#0x06
    MOVX @DPTR,A
    ADD A,#0x5d
    MOV 0x82,A
    PUSH 0x82
    ACALL journal_tag
    MOV DPTR,#0x1300
    POP 0x82
    MOVX @DPTR,A
    INC DPTR
    PUSH 0x07
    MOV R7,#0x06
    ACALL 0x2531
    MOV A,R7
    POP 0x07
    MOVX @DPTR,A
    INC DPTR
    ACALL 0x0ba8
    MOV DPTR,#0x14bc
    CLR A
    MOVX @DPTR,A
    SJMP resume
full:
    MOV DPTR,#0x12ff
    MOV A,#0x01
    MOVX @DPTR,A
resume:
    MOV DPTR,#0xdff
    AJMP 0x2cb5

; A single, deliberate behavior change. Full Speed still calls trace_mask.
no_hs_mask:
    MOV R5,#0x76
    ACALL snap
    MOV DPTR,#0x14ba
    MOVX A,@DPTR
    JZ bypassed
    MOV DPTR,#0x12fe
    MOV A,#0x01
    MOVX @DPTR,A
bypassed:
    MOV R5,#0x7b
    AJMP snap
read30:
    MOV R4,#0x3e
    MOV R5,#0x30
    AJMP 0x31aa
.end

; Keep displaced diagnostic entries as short jumps to their original exit.
.slot 0x1ea8 0x1ec0
initial30:
    ACALL read30
    MOV DPTR,#0x12d3
    ACALL 0x0ba8
    MOV DPTR,#0x12d7
    AJMP 0x0ba8
.end
.slot 0x1f12 0x1f2a
class_value:
    MOV DPTR,#0x14ba
    MOVX A,@DPTR
    JZ class_done
    MOV DPTR,#0x12db
    MOVX A,@DPTR
    JNZ class_done
    AJMP store_class
class_done:
    RET
.end

; Preserve the 3E30 bit clear. Read gate/count/state directly after it.
.org 0x3421 0x3424
    ACALL clear30
.end
.slot 0x3a24 0x3a3c
clear30:
    MOV A,#0x32
    ACALL tag_clear
    MOV R4,#0xfb
    MOV R5,#0xe1
    AJMP snap30
store_class:
    ACALL 0xbd6d
    MOV DPTR,#0x12db
    MOVX @DPTR,A
    RET
.end

; 3432 calls 12A45, returning A=0, R3=1,R5=0. The wrapper still
; takes an isolated copy of the R7=0 path and rejoins at 8FB7.
.org 0x3435 0x3438
    ACALL hs_path
.end
.slot 0xda59 0xda71
hs_path:
    MOV R5,#0xe6
    ACALL snap
    CLR A
    MOV R5,A
    MOV R3,#0x01
    ACALL hs_only
    MOV R5,#0xf5
    ACALL snap
    AJMP 0x12f08
.end

; Leave every shared 8FB4 caller enabled, tagging the set.
.org 0x8fb4 0x8fb7
    ACALL shared_set
.end
.slot 0xdbc6 0xdbde
tag_clear:
    MOV DPTR,#0x14bc
    MOVX @DPTR,A
    MOV R7,#0x30
    AJMP 0x45b0
tag_set:
    MOV DPTR,#0x14bc
    MOVX @DPTR,A
    MOV R7,#0x30
    AJMP 0x4d52
.end

; R4 = 3E30 low byte storage, R5 = existing five-byte gate snapshot.
.slot 0x3b78 0x3b90
snap30:
    MOV DPTR,#0x14ba
    MOVX A,@DPTR
    JZ skip30
    MOV A,R5
    ADD A,#0x04
    MOV DPTR,#0x1200
    MOV 0x82,A
    MOVX A,@DPTR
    JNZ skip30
    SJMP logged30
skip30:
    RET
.end
.slot 0x3b9c 0x3bb4
logged30:
    PUSH 0x04
    PUSH 0x05
    ACALL read30
    POP 0x05
    POP 0x04
    MOV DPTR,#0x1200
    MOV 0x82,R4
    MOV A,R7
    MOVX @DPTR,A
    AJMP snap
.end
