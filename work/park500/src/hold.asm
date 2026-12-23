; R4 flat 80390, linked at the direct call to C342 on normal startup.
; Each slot retains a jump around the replacement code for the former
; conditional diagnostic print path.  No vector changes.
.org 0x3f20 0x3f23
    ACALL entry
.end

.slot 0x47cd 0x47e5
entry:
    MOV DPTR,#0xd4
    MOVX A,@DPTR
    JZ stock
    MOV DPTR,#0x76f
    MOVX A,@DPTR
    JNZ stock
    AJMP check_class
stock:
    MOV R7,#0x01
    AJMP 0xc342
.end

.slot 0x487c 0x4894
check_class:
    MOV DPTR,#0x772
    MOVX A,@DPTR
    JNZ skip
.if park
    ACALL 0x9233
.else
    NOP
    NOP
    NOP
.endif
    AJMP begin
skip:
    AJMP stock
.end

; Only R7, A and flags may be clobbered by the 2531 selector helper.
; R5:R6=sample, A=0 if the high byte was stable during the low read.
.slot 0x48d2 0x48ea
read_clock:
    MOV R7,#0x07
    ACALL 0x2531
    MOV A,R7
    MOV R5,A
    MOV R7,#0x06
    ACALL 0x2531
    MOV A,R7
    MOV R6,A
    MOV R7,#0x07
    ACALL 0x2531
    MOV A,R7
    XRL A,R5
    RET
.end

.slot 0x4918 0x4930
begin:
    MOV R0,#0x00
    MOV R1,#0x00
    MOV R2,#0x10
    MOV R3,#0x00
    MOV R4,#0x00
    ; use DPTR as a first-sample flag, avoids allocating global RAM
    MOV DPTR,#0x14bf
    MOV A,#0x53
    MOVX @DPTR,A
    AJMP sample
.end

; Fixed budget for all retries, even unstable reads. 16*256*256.
.slot 0x493b 0x4953
budget:
    DJNZ R0,sample
    MOV A,R1
    DEC A
    MOV R1,A
    JNZ sample
    DEC R2
    MOV A,R2
    JNZ sample
    MOV A,#0x57
    AJMP finish
.end

.slot 0x4962 0x497a
sample:
    ACALL read_clock
    JNZ budget
    MOVX A,@DPTR
    XRL A,#0x53
    JNZ elapsed
    MOV A,R5
    MOV R3,A
    MOV A,R6
    MOV R4,A
    MOV A,#0x54
    MOVX @DPTR,A
    SJMP budget
.end

; elapsed = (current - first) modulo 65536. Reject implausible jumps
; >=512 ticks rather than treating a backward discontinuity as success.
.slot 0x498d 0x49a5
elapsed:
    CLR CY
    MOV A,R6
    SUBB A,R4
    MOV R6,A
    MOV A,R5
    SUBB A,R3
    JZ budget
    XRL A,#0x01
    JNZ jump
    MOV A,R6
    CLR CY
    SUBB A,#0xf4
    JC budget
    MOV A,#0x44
    SJMP finish
.end

.slot 0x49ad 0x49c5
jump:
    MOV A,#0x4a
finish:
    MOVX @DPTR,A
.if park
    AJMP 0xa324
.else
    MOV R7,#0x01
    AJMP 0xc342
.endif
.end
