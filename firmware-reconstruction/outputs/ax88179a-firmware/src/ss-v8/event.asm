; Late 2540 event. Capture the actual native mask, qualifier and path.
; Before selection use the last 253C mask. From selection freeze it.
.org 0x3239 0x323c
    ACALL mask_read
.end
.org 0x489f 0x48a6
    ACALL open_event
    AJMP 0x48a6
.end
.org 0x48af 0x48b2
    ACALL state_read
.end
.org 0x48c1 0x48c4
    ACALL alternate
.end
.org 0x48c9 0x48cc
    ACALL late_normal
.end

.slot 0x3568 0x357f
mask_read:
    ACALL 0x31aa
    ACALL not_taken
    JNZ mask_done
    MOV DPTR,#0x12dc
    AJMP 0x0ba8
mask_done:
    RET
.end
.slot 0x359a 0x35b1
not_taken:
    MOV DPTR,#0x14bf
    MOVX A,@DPTR
    XRL A,#0x4d
    JNZ disabled
    MOV DPTR,#0x12e5
    MOVX A,@DPTR
    RET
disabled:
    MOV A,#0xff
    RET
late_unchanged:
    AJMP read50
.end
.slot 0x35d0 0x35e7
open_event:
    ACALL not_taken
    JNZ late_unchanged
    ACALL 0xb257
    MOV DPTR,#0x14be
    MOVX A,@DPTR
    MOV R6,A
    MOV A,R7
    CLR CY
    SUBB A,R6
    AJMP in_range
.end
.slot 0x3324 0x333c
in_range:
    CLR CY
    SUBB A,#0x96
    JC ordinary_read
    SUBB A,#0x32
    JNC ordinary_read
    MOV DPTR,#0x12f0
    MOV A,R7
    MOVX @DPTR,A
    AJMP record50
ordinary_read:
    AJMP read50
.end
.slot 0x352e 0x3545
record50:
    ACALL read50
    MOV DPTR,#0x12e0
    ACALL 0x0ba8
    MOV DPTR,#0x12e5
    MOV A,#0x01
    MOVX @DPTR,A
    RET
.end
.slot 0x36bc 0x36d3
state_read:
    ACALL 0x31aa
    ACALL not_taken
    XRL A,#0x01
    JNZ state_done
    MOV DPTR,#0x12e4
    MOV A,R7
    MOVX @DPTR,A
    INC DPTR
    MOV A,#0x02
    MOVX @DPTR,A
state_done:
    RET
.end
.slot 0x391c 0x3933
alternate:
    ACALL not_taken
    XRL A,#0x02
    JNZ alt_done
    MOV A,#0x10
    MOVX @DPTR,A
alt_done:
    AJMP 0x10950
original:
    AJMP 0x91b2
.end
.slot 0x3947 0x395e
late_normal:
    ACALL not_taken
    XRL A,#0x01
    JZ bracket
    XRL A,#0x03
    JNZ original
    MOV A,#0x22
    MOVX @DPTR,A
    AJMP before
bracket:
    AJMP direct
.end
.slot 0x3c4a 0x3c61
direct:
    MOV A,#0x20
    MOVX @DPTR,A
before:
    MOV R5,#0xe6
    ACALL snapshot
    MOV R4,#0x34
    MOV R5,#0x04
    ACALL 0x31aa
    AJMP compare_word
.end
.slot 0x3eca 0x3ee2
compare_word:
    MOV DPTR,#0x12f7
    ACALL 0x0ba8
    MOV A,R4
    ORL A,R5
    JNZ retain
    MOV A,R6
    XRL A,#0x61
    JNZ retain
    AJMP low_byte
retain:
    AJMP write
.end
.slot 0x5cd0 0x5ce7
low_byte:
    MOV A,R7
    XRL A,#0xf1
    JNZ keep
    MOV DPTR,#0x12e5
    MOVX A,@DPTR
    XRL A,#0x20
    JNZ keep
    AJMP test_speed
keep:
    AJMP write
.end
.slot 0x5cf2 0x5d09
test_speed:
    ACALL 0xbd6d
    XRL A,#0x02
    JNZ write
    MOV DPTR,#0x14b4
    MOVX A,@DPTR
    XRL A,#0x03
    JNZ write
.if observe
    AJMP write
.else
    AJMP recheck
.endif
.end
.slot 0x5d28 0x5d3f
late_skip:
    MOV DPTR,#0x12e5
    MOV A,#0x21
    MOVX @DPTR,A
    SJMP after
write:
    ACALL 0x91b2
after:
    MOV R5,#0xeb
    AJMP snapshot
.end

; Sequential samples. Stamp at the beginning of each group.
.slot 0x5dc1 0x5dd8
snapshot:
    MOV DPTR,#0x1200
    MOV 0x82,R5
    ACALL timestamp
    INC DPTR
    PUSH 0x82
    ACALL read_count
    AJMP record_count
.end
.slot 0x7d0c 0x7d23
record_count:
    MOV DPTR,#0x1200
    POP 0x82
    ACALL store16
    INC DPTR
    PUSH 0x82
    ACALL read_state
    AJMP record_state
.end
.slot 0xb69a 0xb6b2
record_state:
    MOV DPTR,#0x1200
    POP 0x82
    MOV A,R7
    MOVX @DPTR,A
    INC DPTR
    PUSH 0x82
    ACALL read_gate
    AJMP record_gate
.end
.slot 0xb6b9 0xb6d0
record_gate:
    MOV DPTR,#0x1200
    POP 0x82
    MOV A,R7
    MOVX @DPTR,A
    RET
compare_again:
    JNZ changed_again
    AJMP late_skip
changed_again:
    AJMP write
.end
; Match the control's second read. If it changed use the stock RMW.
.slot 0xc648 0xc65f
recheck:
    MOV R4,#0x34
    MOV R5,#0x04
    ACALL 0x31aa
    MOV DPTR,#0x12f7
    PUSH 0xf0
    ACALL 0x3cb6
    POP 0xf0
    AJMP compare_again
.end
