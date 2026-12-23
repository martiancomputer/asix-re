; SS7. Keep the unconditional gate and 50-tick recovery hold of SS6.
; On the first eligible pass timestamp P. Subsequent passes re-check
; the full guard and the twenty-tick settling deadline before clearing.
.org 0x1369 0x13b6
settle_begin:
    MOV A,#0x50
    MOVX @DPTR,A
    MOV DPTR,#0x12f4
    AJMP timestamp
settle_check:
    ACALL 0xb257
    MOV DPTR,#0x12f4
    MOVX A,@DPTR
    MOV R6,A
    MOV A,R7
    CLR CY
    SUBB A,R6
    CLR CY
    SUBB A,#0x14
    JC hold_off
    INC DPTR
    MOV A,R7
    MOVX @DPTR,A
    MOV DPTR,#0x15
    MOVX A,@DPTR
    JNZ hold_off
    MOV DPTR,#0x14bf
    AJMP action
hold_off:
    RET
timestamp:
    PUSH 0x07
    PUSH 0xd0
    MOV R7,#0x06
    ACALL 0x2531
    MOV A,R7
    MOVX @DPTR,A
    POP 0xd0
    POP 0x07
    RET
active:
    MOV DPTR,#0x14ba
    MOVX A,@DPTR
    RET
.end

; Begin immediately following R4's displaced input save.
.org 0x9074 0x9077
    ACALL start
.end
.org 0x907a 0x907d
    ACALL before_reset
.end
.org 0x907d 0x9080
    ACALL after_reset
.end
.org 0x90a3 0x90a6
    ACALL before1008
.end
.org 0x90b0 0x90b3
    ACALL before_speed
.end
.slot 0x3b78 0x3b90
start:
    ACALL 0x4e1c
    MOV DPTR,#0x14bf
    MOVX A,@DPTR
    XRL A,#0x43
    JNZ start_done
    ACALL active
    JNZ start_done
    AJMP admit
start_done:
    RET
.end
.slot 0x3b9c 0x3bb4
admit:
    MOV DPTR,#0x1162
    MOVX A,@DPTR
    CLR CY
    SUBB A,#0x0d
    JNC refused
    ACALL enable_trace
    MOV DPTR,#0x12ec
    AJMP timestamp
refused:
    RET
.end
.slot 0x3568 0x357f
before_reset:
    ACALL cold
    JNZ skip_before
    ACALL read10
    MOV DPTR,#0x12dc
    ACALL 0x0ba8
    SJMP before14
skip_before:
    AJMP 0x8ffd
.end
.slot 0x359a 0x35b1
before14:
    ACALL read14
    MOV DPTR,#0x12e0
    ACALL 0x0ba8
    MOV DPTR,#0x12ed
    ACALL timestamp
    AJMP 0x8ffd
.end
.slot 0x35d0 0x35e7
after_reset:
    ACALL cold
    JNZ skip_after
    MOV DPTR,#0x12ee
    ACALL timestamp
    AJMP after10
skip_after:
    AJMP 0x90e6
.end
.slot 0x3324 0x333c
after10:
    ACALL read10
    MOV DPTR,#0x12e4
    ACALL 0x0ba8
    ACALL read14
    MOV DPTR,#0x12e8
    AJMP after_done
.end
.slot 0x352e 0x3545
after_done:
    ACALL 0x0ba8
    AJMP 0x90e6
read10:
    MOV R4,#0x3e
    MOV R5,#0x10
    AJMP 0x31aa
read14:
    MOV R4,#0x3e
    MOV R5,#0x14
    AJMP 0x31aa
.end
.slot 0x3f3d 0x3f4e
cold:
    ACALL active
    JNZ cold_active
    INC A
    RET
cold_active:
    MOV DPTR,#0x14bf
    MOVX A,@DPTR
    XRL A,#0x43
    RET
.end
.slot 0x3f73 0x3f84
before1008:
    ACALL active
    JZ skip1008
    MOV DPTR,#0x12ef
    ACALL timestamp
skip1008:
    AJMP 0x109bf
.end
.slot 0x23e1 0x23f2
before_speed:
    ACALL active
    JZ skip_speed
    MOV DPTR,#0x12f0
    ACALL timestamp
skip_speed:
    AJMP 0x109db
.end

; Save unmodified reads before the status masks are applied.
.org 0x31e5 0x31e8
    ACALL event1000
.end
.org 0x3208 0x320b
    ACALL event341c
.end
.org 0x3248 0x324b
    ACALL event2540
.end
.org 0x8d96 0x8d99
    ACALL decision
.end
.slot 0x4608 0x4619
event1000:
    ACALL event_read
    JNZ event_return
    AJMP latest1000
event_return:
    RET
.end
.slot 0x4629 0x463a
event2540:
    ACALL event_read
    JNZ event_return
    AJMP latest2540
.end
.slot 0x3d3c 0x3d54
event_read:
    ACALL 0x31aa
    ACALL active
    JZ inactive
check9:
    MOV DPTR,#0x12ca
    MOVX A,@DPTR
    RET
inactive:
    INC A
    RET
.end
.slot 0x4841 0x4852
latest1000:
    MOV DPTR,#0x1276
    ACALL 0x0ba8
    MOV DPTR,#0x12fc
    AJMP timestamp
.end
.slot 0x48fc 0x490d
latest2540:
    MOV DPTR,#0x1272
    ACALL 0x0ba8
    MOV DPTR,#0x1280
    AJMP timestamp
.end
.slot 0x47aa 0x47c1
event341c:
    ACALL 0x31aa
    ACALL active
    JZ done341
    MOV DPTR,#0x12ca
    MOVX A,@DPTR
    JNZ after9
    AJMP early341
done341:
    RET
.end
.slot 0x481b 0x4832
after9:
    MOV DPTR,#0x12fd
    MOVX A,@DPTR
    JNZ done341
    INC A
    MOVX @DPTR,A
    AJMP save_after
.end
.slot 0x8c93 0x8caa
save_after:
    MOV DPTR,#0x127a
    ACALL 0x0ba8
    MOV DPTR,#0x1281
    AJMP timestamp
.end
.slot 0x8cf7 0x8d0e
early341:
    MOV DPTR,#0x12fb
    MOVX A,@DPTR
    JNZ use_latest
    INC A
    MOVX @DPTR,A
    AJMP first341
use_latest:
    AJMP latest341
.end
.slot 0x8c01 0x8c19
first341:
    MOV DPTR,#0x126a
    ACALL 0x0ba8
    MOV DPTR,#0x127e
    ACALL timestamp
    AJMP latest341
.end
.slot 0x9276 0x9287
latest341:
    MOV DPTR,#0x126e
    ACALL 0x0ba8
    MOV DPTR,#0x127f
    AJMP timestamp
.end

; First two event-driven 3404 reads. The caller masks R7 with 10.
.slot 0x40eb 0x4102
decision_log:
    MOV DPTR,#0x12f6
    MOVX A,@DPTR
    JZ to_first
    XRL A,#0x01
    JNZ done_dec
    MOV A,#0x02
    MOVX @DPTR,A
    AJMP second_dec
to_first:
    AJMP first_dec
done_dec:
    RET
.end
.slot 0x430a 0x4321
first_dec:
    INC A
    MOVX @DPTR,A
    MOV DPTR,#0x1262
    ACALL 0x0ba8
    MOV DPTR,#0x12f2
    AJMP timestamp
.end
.slot 0x4393 0x43aa
second_dec:
    MOV DPTR,#0x1266
    ACALL 0x0ba8
    MOV DPTR,#0x12f3
    AJMP timestamp
.end
