; All sites use native R4 bus reads. Extended pages are restricted to
; the initialized tail of the type-D table, beyond the live entry count.
; Replace only the serial debug formatter with a zero-length return.
.org 0x1079 0x128f
    CLR A
    MOV R7,A
    MOV R6,A
    RET
enable_trace:
    MOV DPTR,#0x1260
    MOV A,#0xa0
    MOVX @DPTR,A
    INC DPTR
    MOV A,#0x03
    MOVX @DPTR,A
    MOV DPTR,#0x1300
    MOV A,#0xae
    MOVX @DPTR,A
    INC DPTR
    MOV A,#0x03
    MOVX @DPTR,A
    MOV DPTR,#0x14b9
    MOV A,#0xff
    MOVX @DPTR,A
    INC DPTR
    MOV A,#0x01
    MOVX @DPTR,A
    RET
; 1292..129d is the immutable initial comparison sample.
baseline:
    ACALL initial30
    ACALL read00
    MOV DPTR,#0x1292
    ACALL 0x0ba8
    MOV DPTR,#0x1282
    ACALL 0x0ba8
    ACALL read08
    MOV DPTR,#0x1296
    ACALL 0x0ba8
    MOV DPTR,#0x1286
    ACALL 0x0ba8
    ACALL read50
    MOV DPTR,#0x129a
    ACALL 0x0ba8
    MOV DPTR,#0x128a
    AJMP 0x0ba8
read00:
    MOV R5,#0x00
    SJMP analog
read08:
    MOV R5,#0x08
    SJMP analog
read50:
    MOV R5,#0x50
analog:
    MOV R4,#0x3e
    AJMP 0x31aa

; First pass per adaptive bin. Save the actual tick. Byte 14b9 is the index.
; Missing slots remain invalid even if the scheduler skips a millisecond.
sample_tick:
    MOV DPTR,#0x14b9
    MOVX A,@DPTR
    XRL A,R5
    JNZ fresh
    RET
fresh:
    MOV A,R5
    MOVX @DPTR,A
    ADD A,#0x42
    MOV DPTR,#0x1300
    MOV 0x82,A
    MOV A,R6
    MOVX @DPTR,A
    ACALL sampled_count
    MOV DPTR,#0x14b9
    MOVX A,@DPTR
    ADD A,0xe0
    ADD A,#0x02
    MOV DPTR,#0x1300
    MOV 0x82,A
    MOV A,R7
    MOVX @DPTR,A
    INC DPTR
    PUSH 0x82
    MOV A,R6
    ANL A,#0x03
    SWAP A
    ADD A,0xe0
    ADD A,0xe0
    MOV DPTR,#0x14b8
    MOVX @DPTR,A
    MOV A,R6
    ANL A,#0x01
    JZ no_bit8
    MOV DPTR,#0x14bd
    MOVX @DPTR,A
no_bit8:
    ACALL read_state
    MOV A,R7
    ANL A,#0x3f
    MOV R7,A
    MOV DPTR,#0x14b8
    MOVX A,@DPTR
    ORL A,R7
    MOV DPTR,#0x1300
    POP 0x82
    MOVX @DPTR,A
    MOV DPTR,#0x14b8
    CLR A
    MOVX @DPTR,A
    ACALL read_gate
    MOV A,R7
    ANL A,#0x01
    JZ gate_off
    MOV A,#0x40
    ACALL flag
gate_off:
    PUSH 0xf0
    ACALL read00
    MOV DPTR,#0x1282
    ACALL changed
    JZ same00
    MOV A,#0x01
    ACALL flag
same00:
    ACALL read08
    MOV DPTR,#0x1286
    ACALL changed
    JZ same08
    MOV A,#0x02
    ACALL flag
same08:
    ACALL read50
    MOV DPTR,#0x128a
    ACALL changed
    JZ same50
    MOV A,#0x04
    ACALL flag
same50:
    MOV R4,#0x3e
    MOV R5,#0x10
    ACALL 0x31aa
    MOV DPTR,#0x128e
    ACALL 0x0ba8
    MOV DPTR,#0x14ac
    ACALL 0x3cb6
    JZ reference_ok
    MOV A,#0x08
    ACALL flag
reference_ok:
    MOV A,R4
    ORL A,R5
    ORL A,R6
    ORL A,R7
    JNZ nonzero
    MOV A,#0x10
    ACALL flag
nonzero:
    ACALL sampled30
    MOV DPTR,#0x12d7
    ACALL changed
    JZ nochange30
    MOV A,#0x20
    ACALL flag
nochange30:
    POP 0xf0
fast:
    MOV DPTR,#0x14b8
    MOVX A,@DPTR
    ORL A,#0x80
    MOV R7,A
    INC DPTR
    MOVX A,@DPTR
    ADD A,#0xaa
    MOV DPTR,#0x1200
    MOV 0x82,A
    MOV A,R7
    MOVX @DPTR,A
    RET
flag:
    PUSH 0x07
    MOV R7,A
    MOV DPTR,#0x14b8
    MOVX A,@DPTR
    ORL A,R7
    MOVX @DPTR,A
    POP 0x07
    RET
changed:
    PUSH 0x82
    ACALL 0x3cb6
    MOV R0,A
    POP 0x82
    ACALL 0x0ba8
    MOV A,R0
    RET

; Mark first observed branch using absolute selector ticks, with a
; separate valid byte so a timestamp of zero remains distinguishable.
mark:
    PUSH 0x04
    MOV A,0x82
    MOV DPTR,#0x14ba
    MOV R4,A
    MOVX A,@DPTR
    JZ marked
    MOV DPTR,#0x1200
    MOV 0x82,R4
    MOVX A,@DPTR
    JNZ marked
    MOV A,#0x01
    MOVX @DPTR,A
    INC DPTR
    PUSH 0x07
    PUSH 0xd0
    MOV R7,#0x06
    ACALL 0x2531
    MOV A,R7
    MOVX @DPTR,A
    POP 0xd0
    POP 0x07
marked:
    POP 0x04
    RET

; Inside the already validated standard GET_DESCRIPTOR string 4 path.
; Only exact synthetic lengths 0x1a0 and 0x1ae select fixed trace pages.
pages:
    ACALL 0xb120
    MOV A,R6
    XRL A,#0x01
    JNZ ordinary
    MOV DPTR,#0x14bf
    MOVX A,@DPTR
    XRL A,#0x52
    JNZ ordinary
    MOV DPTR,#0x1162
    MOVX A,@DPTR
    CLR CY
    SUBB A,#0x0d
    JNC ordinary
    MOV A,R7
    XRL A,#0xa0
    JZ meta
    MOV A,R7
    XRL A,#0xae
    JNZ ordinary
    MOV R1,#0x00
    MOV R2,#0x13
    SJMP respond
meta:
    MOV R1,#0x60
    MOV R2,#0x12
respond:
    MOV R3,#0x01
    MOV R6,#0x00
    ACALL 0xb10b
    AJMP 0xaf87
ordinary:
    MOV A,R7
    CLR CY
    AJMP 0xaf1c

; Bracket the USB2 2414 mask and the 341C bit 2 cleanup sequence.
trace_mask:
    MOV R5,#0x76
    ACALL snap
    MOV R7,#0x14
    ACALL 0x90bd
    MOV R5,#0x7b
    AJMP snap
trace_cleanup:
    CLR A
    MOV R7,#0x02
    ACALL 0x4537
    MOV R7,#0x50
    ACALL 0x45b0
    MOV R5,#0x67
    ACALL snap
    ACALL 0xc2dd
    MOV R5,#0x6c
    ACALL snap
    ACALL 0x2313
    MOV R5,#0x71
    ACALL snap
    MOV DPTR,#0x12a8
    ACALL mark
    RET
.end
.org 0xaf19 0xaf1c
    AJMP pages
.end
.org 0x33d3 0x33d8
    AJMP fs_entry
.end
.org 0x3412 0x3417
    AJMP hs_entry
.end
.org 0x1369 0x13b6
snap:
    MOV DPTR,#0x14ba
    MOVX A,@DPTR
    JZ no_snap
    MOV A,R5
    ADD A,#0x04
    MOV DPTR,#0x1200
    MOV 0x82,A
    MOVX A,@DPTR
    JNZ no_snap
    MOV 0x82,R5
    ACALL 0xb257
    MOVX @DPTR,A
    INC DPTR
    PUSH 0x82
    ACALL read_count
    MOV DPTR,#0x1200
    POP 0x82
    ACALL store16
    INC DPTR
    PUSH 0x82
    ACALL read_state
    MOV DPTR,#0x1200
    POP 0x82
    MOV A,R7
    MOVX @DPTR,A
    INC DPTR
    PUSH 0x82
    ACALL read_gate
    MOV DPTR,#0x1200
    POP 0x82
    MOV A,R7
    ORL A,#0x80
    MOVX @DPTR,A
no_snap:
    RET
.end
.org 0x8d81 0x8d92
    MOV DPTR,#0x12a6
    ACALL mark
    MOV R5,#0x62
    ACALL snap
    ACALL trace_cleanup
    SJMP 0x8d92
.end
.org 0x33ee 0x33f3
    ACALL trace_mask
    SJMP 0x33f3
.end
.org 0x342d 0x3432
    ACALL no_hs_mask
    SJMP 0x3432
.end
