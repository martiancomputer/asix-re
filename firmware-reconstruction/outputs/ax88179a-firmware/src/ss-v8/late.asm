; Two unreachable helpers of the SS4-retired formatter.
.org 0x1003 0x102c
match_address:
    MOV A,R2
    XRL A,#0x24
    JNZ test30
    MOV A,R3
    XRL A,#0x14
    JZ accept
    XRL A,#0x08
    JZ accept
    AJMP resume
test30:
    MOV A,R2
    XRL A,#0x3e
    JNZ check_usb2
    MOV A,R3
    XRL A,#0x30
    JNZ ignored
accept:
    AJMP matched
ignored:
    AJMP resume
source30:
    MOV DPTR,#0x14bc
    MOVX A,@DPTR
    RET
.end

; Only 3435 -> hs_path calls here. Reproduce the 12F04/8F2C
; zero-argument leg for A=0, R5=0, R3=1 from 12A45.
; Original 8A7..8A8 writes and mask staging retained. No shared flag.
.org 0x1036 0x1073
hs_only:
    MOV DPTR,#0x8a7
    MOVX @DPTR,A
    INC DPTR
    MOV A,R3
    MOVX @DPTR,A
    CLR A
    MOV R7,#0x02
    ACALL 0x4537
    MOV DPTR,#0x14ba
    MOVX A,@DPTR
    JZ unmarked
    MOV DPTR,#0x12fe
    MOVX A,@DPTR
    ORL A,#0x02
    MOVX @DPTR,A
unmarked:
    AJMP 0x8fb7
check_usb2:
    MOV A,R2
    XRL A,#0x34
    JNZ ignored
    MOV A,R3
    XRL A,#0x04
    JNZ ignored
    AJMP matched
shared_set:
    MOV A,#0x3b
    AJMP tag_set
reset_bucket:
    MOV DPTR,#0x14bd
    CLR A
    MOVX @DPTR,A
    RET
.end

; Journal tags: phase for gate, 14 for counter, 30..3C for 3E30.
.slot 0x721c 0x7234
journal_tag:
    MOV A,R3
    XRL A,#0x1c
    JNZ not_gate
    MOV DPTR,#0x14bf
    MOVX A,@DPTR
    RET
not_gate:
    XRL A,#0x08
    JZ counter_tag
    AJMP source_or_usb
counter_tag:
    MOV A,#0x14
    RET
.end
.slot 0x723f 0x7257
; R5=(elapsed-40)/4. 28..41 -> bins 14..27. 42..49 -> 28..31.
later_bins:
    MOV A,R5
    CLR CY
    SUBB A,#0x2a
    JC mid_bins
    CLR CY
    RRC A
    ADD A,#0x1c
    SJMP mapped
mid_bins:
    MOV A,R5
    ADD A,#0xf2
mapped:
    MOV R5,A
    AJMP sample_tick
.end
.slot 0x733b 0x7353
; Save full raw counter only at first sampled bit 9.
sampled_count:
    ACALL read_count
    MOV A,R6
    ANL A,#0x02
    JZ plain
    AJMP capture9
plain:
    RET
rollover:
    MOV A,R6
    MOVX @DPTR,A
    CLR CY
    SUBB A,R5
    RET
.end
.slot 0x4e8c 0x4ea4
capture9:
    MOV DPTR,#0x12ca
    MOVX A,@DPTR
    JNZ seen9
    MOV DPTR,#0x14b9
    MOVX A,@DPTR
    INC A
    MOV DPTR,#0x12ca
    MOVX @DPTR,A
    AJMP flag9
seen9:
    RET
.end
.slot 0x1088a 0x108a2
flag9:
    INC DPTR
    ACALL 0x0ba8
    MOV DPTR,#0x1362
    MOVX A,@DPTR
    MOV DPTR,#0x13ab
    MOVX @DPTR,A
    INC DPTR
    MOV A,#0x01
    MOVX @DPTR,A
    RET
.end
.slot 0x110df 0x110f7
sampled30:
    ACALL read30
    MOV DPTR,#0x13ac
    MOVX A,@DPTR
    JZ normal30
    CLR A
    MOVX @DPTR,A
    MOV DPTR,#0x12cf
    AJMP 0x0ba8
normal30:
    RET
.end
.org 0x33e0 0x33e5
    MOV A,#0x31
    ACALL tag_clear
.end
.org 0x4573 0x4578
    MOV A,#0x33
    ACALL tag_clear
.end
.org 0x4779 0x477e
    MOV A,#0x34
    ACALL tag_set
.end
.org 0x4803 0x4808
    MOV A,#0x35
    ACALL tag_clear
.end
.org 0x4868 0x486d
    MOV A,#0x36
    ACALL tag_clear
.end
.org 0x8d48 0x8d4d
    MOV A,#0x37
    ACALL tag_clear
.end
.org 0x8e48 0x8e4d
    MOV A,#0x38
    ACALL tag_set
.end
.org 0x8e75 0x8e7a
    MOV A,#0x39
    ACALL tag_clear
.end
.org 0x8f57 0x8f5c
    MOV A,#0x3a
    ACALL tag_clear
.end
