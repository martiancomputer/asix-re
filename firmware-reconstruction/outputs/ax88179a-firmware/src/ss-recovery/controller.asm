; R4 fixed-address, event-driven startup and retry policy.
; The last low byte of the existing interface string is our boot token.
; C cold, A armed, L link selected, O observed, R retry consumed.
; All addresses here are payload offsets. Never run these on the host.

; Preserve the normal control flow past a retired verbose debug message.
.org 0x343a 0x344b
    SJMP 0x344b
initialize:
    MOV DPTR,#0x14bf
    MOVX A,@DPTR
    XRL A,#0x43
    JNZ prepare
    MOV A,#0x41
    MOVX @DPTR,A
prepare:
    AJMP 0x4534
.end

; Replace only the R4 mask preparation call. The existing set at 9139 stays.
.org 0x9136 0x9139
    ACALL initialize
.end

; Three R4 speed assignments, preserving every original external entry.
.org 0x10938 0x10940
    MOV A,#0x01
    AJMP commit_speed
.end
.org 0x10940 0x10948
    MOV A,#0x02
    AJMP commit_speed
.end
.org 0x10948 0x10950
    MOV A,#0x03
    AJMP commit_speed
.end

; The original path at 414d falls straight through to 4166, skipping its log.
; The speed helpers enter after the skip. No additional call frame is used.
.org 0x414d 0x4166
    SJMP 0x4166
commit_speed:
    MOV DPTR,#0x772
    MOVX @DPTR,A
    MOV DPTR,#0x14bf
    MOVX A,@DPTR
    XRL A,#0x41
    JNZ restore_speed
    MOV A,#0x4c
    MOVX @DPTR,A
restore_speed:
    MOV DPTR,#0x772
    MOVX A,@DPTR
    RET
.end

; Only the existing D4-nonzero event path enters this block.
; No polling or delay loop. Reject any previously chosen speed class,
; any unexpected counter, a non-idle state, or a nonzero speed byte.
.org 0x8d4d 0x8d81
on_event:
    MOV DPTR,#0x14bf
    MOVX A,@DPTR
    XRL A,#0x41
    JNZ 0x8d81
    ACALL 0xbd6d
    JNZ 0x8d81
    MOV R5,#0x14
    MOV R4,#0x24
    ACALL 0x31aa
    MOV A,R6
    XRL A,#0x01
    ORL A,R7
    JNZ 0x8d81
    MOV R5,#0x34
    MOV R4,#0x25
    ACALL 0x31aa
    MOV A,R7
    XRL A,#0x01
    JNZ 0x8d81
    MOV R5,#0x00
    MOV R4,#0x18
    ACALL 0x31aa
    MOV A,R7
    JNZ 0x8d81
    SJMP eligible
.end

; Consume before any action. The ordinary speed-update path skips this stub.
.org 0x8dad 0x8dc5
    SJMP 0x8dc5
eligible:
    MOV DPTR,#0x14bf
.if observe
    MOV A,#0x4f
    MOVX @DPTR,A
.else
    MOV A,#0x52
    MOVX @DPTR,A
    ACALL 0x4534
    ACALL 0x4d69
    ACALL 0x4534
    ACALL 0x90bb
.endif
    AJMP 0x8d81
.end
