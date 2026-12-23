; SS3 foreground deadline, modulo 256 ms. Each .slot displaces only a
; guarded diagnostic print, with the original entry jumping to its end.
; ACALL scheduler is replaced by ACALL mux.
.slot 0x48d2 0x48ea
mux:
    MOV DPTR,#0x14bf
    MOVX A,@DPTR
    XRL A,#0x48
    JZ service
    XRL A,#0x05
    JZ service
    XRL A,#0x03
    JNZ normal
service:
    AJMP save
.end

; During H/M/N the stock event flag is still reloaded on every pass.
.slot 0x487c 0x4894
route:
    MOV DPTR,#0x14bf
    MOVX A,@DPTR
    XRL A,#0x41
    JZ qualify
    XRL A,#0x11
    JZ qualify
    AJMP elapsed
qualify:
    AJMP sample
normal:
    AJMP scheduler
.end

; The common guard read already established the entire word equals 1.
; Store the actual low gate byte at the guarded read instead of synthesizing it.
.slot 0x47cd 0x47e5
gate_record:
    MOV DPTR,#0x14a3
    MOV A,R7
    MOVX @DPTR,A
    AJMP gate_check
read_gate:
    MOV R4,#0x24
    MOV R5,#0x1c
    AJMP 0x31aa
.end

.slot 0x4918 0x4930
begin_hold:
    ACALL stamp
    ACALL read_gate
    MOV DPTR,#0x14a4
    MOV A,R7
    MOVX @DPTR,A
    AJMP low_state
.end
.slot 0x493b 0x4953
low_state:
    ACALL read_state
    MOV DPTR,#0x14a5
    MOV A,R7
    MOVX @DPTR,A
    ACALL read_count
    MOV DPTR,#0x14a6
    ACALL store16
    AJMP ready10
.end
.slot 0x4962 0x497a
ready10:
    MOV R4,#0x3e
    MOV R5,#0x10
    ACALL 0x31aa
    MOV DPTR,#0x14ac
    ACALL 0x0ba8
    AJMP ready14
.end
.slot 0x498d 0x49a5
ready14:
    MOV R4,#0x3e
    MOV R5,#0x14
    ACALL 0x31aa
    MOV DPTR,#0x14b0
    AJMP 0x0ba8
store16:
    MOV A,R6
    MOVX @DPTR,A
    INC DPTR
    MOV A,R7
    MOVX @DPTR,A
    RET
.end

; 14B6:B7 (little endian scratch until final sample) gives a separate
; fail-safe if the timer stops. No backward busy-wait.
.slot 0x49ad 0x49c5
elapsed:
    MOV DPTR,#0x14b6
    MOVX A,@DPTR
    INC A
    MOVX @DPTR,A
    JNZ time
    INC DPTR
    MOVX A,@DPTR
    INC A
    MOVX @DPTR,A
    XRL A,#0x40
    JNZ time
    SJMP stalled
time:
    SJMP compute
early:
    RET
.end
.slot 0x49d4 0x49ec
compute:
    ACALL 0xb257
    MOV DPTR,#0x14be
    MOVX A,@DPTR
    MOV R6,A
    MOV A,R7
    CLR CY
    SUBB A,R6
    MOV R6,A
    MOV DPTR,#0x14bf
    MOVX A,@DPTR
    AJMP compare
.end
.slot 0x49fb 0x4a13
compare:
    XRL A,#0x48
    JNZ after_hold
    MOV A,R6
    CLR CY
    SUBB A,#0x32
    JC early
    MOV DPTR,#0x14b5
    MOV A,R6
    MOVX @DPTR,A
    AJMP release
after_hold:
    AJMP post
.end
.slot 0x4a22 0x4a3a
stalled:
    MOV DPTR,#0x14bf
    MOVX A,@DPTR
    XRL A,#0x48
    JNZ post_stall
    MOV DPTR,#0x14b5
    CLR A
    MOVX @DPTR,A
    AJMP release
post_stall:
    MOV A,#0x46
    MOVX @DPTR,A
    RET
.end
.slot 0x88d9 0x88f1
release:
    ACALL 0x4534
    ACALL 0x90bb
    ACALL stamp
    ACALL read_gate
    MOV DPTR,#0x14a8
    MOV A,R7
    MOVX @DPTR,A
    AJMP asserted
.end
.slot 0x88fa 0x8912
asserted:
    ACALL read_state
    MOV DPTR,#0x14a9
    MOV A,R7
    MOVX @DPTR,A
    ACALL read_count
    MOV DPTR,#0x14aa
    ACALL store16
    AJMP released
.end
.slot 0x8a15 0x8a2d
released:
    MOV DPTR,#0x14b6
    CLR A
    MOVX @DPTR,A
    INC DPTR
    MOVX @DPTR,A
    MOV DPTR,#0x14bf
    MOV A,#0x4d
    MOVX @DPTR,A
    RET
late:
    AJMP final_check
.end
.slot 0x8a35 0x8a4d
post:
    XRL A,#0x05
    JNZ late
    MOV A,R6
    CLR CY
    SUBB A,#0x28
    JC pending
    MOV DPTR,#0x14bb
    MOV A,R6
    MOVX @DPTR,A
    AJMP middle
pending:
    RET
.end

.slot 0xbb39 0xbb51
middle:
    ACALL read_count
    MOV DPTR,#0x14b8
    ACALL store16
    ACALL read_state
    MOV DPTR,#0x14ba
    MOV A,R7
    MOVX @DPTR,A
    AJMP next_phase
.end
.slot 0xbb69 0xbb81
next_phase:
    MOV DPTR,#0x14bf
    MOV A,#0x4e
    MOVX @DPTR,A
    RET
final_check:
    MOV A,R6
    CLR CY
    SUBB A,#0x64
    JC wait_more
    AJMP last
wait_more:
    RET
.end
.slot 0xbb9d 0xbbb5
last:
    MOV DPTR,#0x14bd
    MOV A,R6
    MOVX @DPTR,A
    ACALL read_count
    MOV DPTR,#0x14b6
    ACALL store16
    AJMP finish
.end
.slot 0xbbd5 0xbbed
finish:
    ACALL read_state
    MOV DPTR,#0x14bc
    MOV A,R7
    MOVX @DPTR,A
    MOV DPTR,#0x14bf
    MOV A,#0x52
    MOVX @DPTR,A
    RET
.end

; Latch first nonzero low 3 bits from R4 speed readers, preserving DPTR.
.org 0x10929 0x10930
    MOV A,R7
    ANL A,#0x07
    MOV R7,A
    AJMP speed_return
.end
.org 0x109e2 0x109e5
    ACALL speed_early
.end
.slot 0xbc54 0xbc6c
speed_early:
    MOV A,R7
    ANL A,#0x07
    JZ unchanged
    AJMP latch
unchanged:
    RET
speed_return:
    JZ return_zero
    ACALL latch
return_zero:
    CLR A
    MOV R6,A
    RET
.end
.slot 0x9326 0x933e
latch:
    PUSH 0x06
    PUSH 0x82
    PUSH 0x83
    PUSH 0x93
    MOV R6,A
    AJMP latched
read_count:
    MOV R4,#0x24
    MOV R5,#0x14
    AJMP 0x31aa
.end
.slot 0x1f53 0x1f6b
latched:
    MOV DPTR,#0x14b4
    MOVX A,@DPTR
    JNZ recorded
    MOV A,R6
    MOVX @DPTR,A
recorded:
    POP 0x93
    POP 0x83
    POP 0x82
    MOV A,R6
    POP 0x06
    RET
.end

.slot 0x210a 0x2122
stamp:
    ACALL 0xb257
    MOV DPTR,#0x14be
    MOVX @DPTR,A
    RET
read_state:
    MOV R4,#0x25
    MOV R5,#0x34
    AJMP 0x31aa
watch_speed:
    ACALL 0x31aa
    AJMP speed_early
.end
.org 0xc308 0xc30b
    ACALL watch_speed
.end
