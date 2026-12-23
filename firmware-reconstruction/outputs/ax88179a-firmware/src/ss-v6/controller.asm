; SS6. Flat 80390, payload PCs, exclusive upper limits.
; The reset initializer supplies a private suffix in interface string 4.
; Low bytes 14BB (budget), 14BD (divider), 14BF (phase).
; Code is called from foreground R4, never from the vector table.

; Reset and qualify. Keep the observed 3E98 pulse, the common 3556 work,
; and both finite 3E10 checks. No wait for an SS outcome inside init.
.org 0x8ffd 0x9068
reset:
    MOV A,#0x01
    MOV 0x28,A
    CLR A
    ACALL 0x2d4e
    MOV R4,#0x3e
    MOV R5,#0x98
    ACALL 0x91bb
    ACALL 0x2d4c
    MOV R4,#0x3e
    MOV R5,#0x98
    ACALL 0x91bb
    ACALL 0x3556
    CLR A
    MOV R7,#0x04
    ACALL 0x9068
    MOV R7,#0x04
    ACALL 0x8fe6
    ACALL 0x35e8
    JZ test8
    ACALL timeout
test8:
    CLR A
    MOV R7,#0x08
    ACALL 0x9068
    MOV R7,#0x08
    ACALL 0x8fe6
    ACALL 0x35e8
    JNZ timeout
    RET
timeout:
    MOV DPTR,#0x14bf
    MOV A,#0x54
    MOVX @DPTR,A
    RET
; No sample on a pending event. All exits reload the displaced flag.
scheduler:
    MOV DPTR,#0x15
    MOVX A,@DPTR
    JNZ dispatch
    MOV DPTR,#0x14bf
    MOVX A,@DPTR
    XRL A,#0x41
    JZ due
    XRL A,#0x11
    JNZ dispatch
due:
    AJMP advance
dispatch:
    MOV DPTR,#0x15
    MOVX A,@DPTR
    RET
.end

; Pair A5 and A6 only when both are supplied. Otherwise program both
; defaults. Keep R4's masked tuning primitives and D4=0 bypass.
.org 0x9103 0x914a
initialize:
    MOV DPTR,#0xd4
    MOVX A,@DPTR
    JZ 0x914a
    MOV DPTR,#0xa5
    MOVX A,@DPTR
    JZ defaults
    MOV R7,A
    INC DPTR
    MOVX A,@DPTR
    JZ defaults
    ACALL 0x91c1
    MOV DPTR,#0xa6
    MOVX A,@DPTR
    SJMP second
defaults:
    CLR A
    MOV R7,A
    ACALL 0x91c1
    CLR A
second:
    MOV R7,A
    ACALL 0x9203
    ACALL 0x10a52
    ACALL 0x10ab3
    ACALL guarded_arm
    ACALL 0x4534
    ACALL 0x90bb
    CLR A
    ACALL 0x2d4c
    MOV R4,#0x18
    MOV R5,A
    ACALL 0x91bb
    MOV R7,#0x21
    SJMP 0x916b
.end

; Always visited by the main loop. Preserve conditional dispatch to
; 31AF and the entire original event acknowledgement sequence.
.org 0x3f84 0x3f89
    ACALL mux
    SJMP 0x3f89
.end

; Retire the delayed 1677-based gate cycle. No token on warm reentry.
.org 0x46ec 0x470c
    SJMP 0x470c
arm:
    MOV DPTR,#0x14bf
    MOVX A,@DPTR
    XRL A,#0x43
    JNZ check_lock
    MOV A,#0x41
    MOVX @DPTR,A
    RET
lock:
    MOV DPTR,#0x14bf
check_lock:
    MOVX A,@DPTR
    XRL A,#0x41
    JZ linked
    XRL A,#0x11
    JNZ held
linked:
    MOV A,#0x4c
    MOVX @DPTR,A
held:
    RET
.end

; Retire the 1670-based pulse. Keep R4 event acknowledgement, cleanup
; and 3404 speed decoding. Sample only before speed/config selection.
.org 0x8d4d 0x8d81
    SJMP 0x8d81
sample:
    MOV DPTR,#0x14bb
    MOVX A,@DPTR
    DEC A
    MOVX @DPTR,A
    XRL A,#0x21
    JNZ check_class
    AJMP expired
check_class:
    ACALL 0xbd6d
    JNZ selected
    MOV DPTR,#0x1496
    MOVX A,@DPTR
    JNZ selected
    INC DPTR
    MOVX A,@DPTR
    JNZ selected
    MOV DPTR,#0xd4
    MOVX A,@DPTR
    XRL A,#0x01
    JNZ selected
    AJMP counter
selected:
    AJMP lock
.end
.org 0x8e8a 0x8e9b
    SJMP 0x8e9b
expired:
    MOV DPTR,#0x14bf
    MOV A,#0x58
    MOVX @DPTR,A
    RET
.end

; Reuse only USB diagnostic print space below. Entry skips the new code.
.org 0x8cb6 0x8cce
    SJMP 0x8cce
counter:
    MOV R4,#0x24
    MOV R5,#0x14
    ACALL 0x31aa
    MOV A,R6
    XRL A,#0x01
    ORL A,R7
    ORL A,R5
    ORL A,R4
    JNZ reject
    AJMP state
.end

.org 0x8d11 0x8d24
    SJMP 0x8d24
reject:
    MOV DPTR,#0x14bf
    MOV A,#0x41
    MOVX @DPTR,A
    RET
check_wrap:
    MOV DPTR,#0x13ad
    MOVX A,@DPTR
    MOV R5,A
    AJMP rollover
.end

.org 0x908b 0x90a3
    SJMP 0x90a3
state:
    MOV R4,#0x25
    MOV R5,#0x34
    ACALL 0x31aa
    MOV A,R7
    ANL A,#0x3f
    XRL A,#0x01
    JNZ rejected
    AJMP gate
rejected:
    AJMP reject
.end

.org 0x33fb 0x340c
    SJMP 0x340c
gate:
    MOV R4,#0x24
    MOV R5,#0x1c
    ACALL 0x31aa
    AJMP gate_record
.end

.org 0x343a 0x344b
    SJMP 0x344b
gate_check:
    MOV A,R7
    XRL A,#0x01
    ORL A,R6
    ORL A,R5
    ORL A,R4
    JNZ denied
    AJMP speed
denied:
    AJMP reject
.end

; Pin the speed on the original 3404 branch as well as the three shared
; assignment helpers. Return with A, DPTR and class as in the original.
.org 0x8dad 0x8dc5
    ACALL note_class
    SJMP 0x8dc5
commit:
    MOV DPTR,#0x772
    MOVX @DPTR,A
    ACALL note_class
    MOV DPTR,#0x772
    MOVX A,@DPTR
    RET
.end
.org 0x10938 0x10940
    MOV A,#0x01
    AJMP commit
.end
.org 0x10940 0x10948
    MOV A,#0x02
    AJMP commit
.end
.org 0x10948 0x10950
    MOV A,#0x03
    AJMP commit
.end


; Clocked in foreground passes, not in milliseconds. Sample every 32.
.org 0x3466 0x347e
    SJMP 0x347e
advance:
    MOV DPTR,#0x14bd
    MOVX A,@DPTR
    INC A
    MOVX @DPTR,A
    XRL A,#0x61
    JZ due_now
    AJMP dispatch
due_now:
    MOV A,#0x41
    MOVX @DPTR,A
    AJMP save
.end

; Main-loop call boundary. Preserve bank-zero working registers and PSW
; across the native bus helpers. A and DPTR are the displaced outputs.
.org 0x3385 0x339d
    SJMP 0x339d
save:
    PUSH 0xd0
    PUSH 0x00
    PUSH 0x01
    PUSH 0x02
    PUSH 0x03
    PUSH 0x04
    PUSH 0x05
    PUSH 0x06
    PUSH 0x07
    AJMP run_sample
.end
.org 0x4731 0x4749
    SJMP 0x4749
run_sample:
    ACALL route
    AJMP restore
action:
    MOV A,#0x48
    MOVX @DPTR,A
    ACALL 0x4534
    ACALL 0x4d69
    AJMP begin_hold
.end
.org 0x8f07 0x8f1f
    SJMP 0x8f1f
restore:
    POP 0x07
    POP 0x06
    POP 0x05
    POP 0x04
    POP 0x03
    POP 0x02
    POP 0x01
    POP 0x00
    POP 0xd0
    AJMP dispatch
.end

.org 0x8ea6 0x8ebe
    SJMP 0x8ebe
speed:
    MOV R4,#0x18
    MOV R5,#0x00
    ACALL watch_speed
    MOV A,R7
    ORL A,R6
    ORL A,R5
    ORL A,R4
    JNZ busy
    SJMP confirm
busy:
    AJMP lock
consume:
    AJMP action
.end
.org 0x8ec6 0x8ede
    SJMP 0x8ede
confirm:
    MOV DPTR,#0x15
    MOVX A,@DPTR
    JNZ busy
    MOV DPTR,#0x14bf
    MOVX A,@DPTR
    XRL A,#0x50
    JZ consume
    MOV A,#0x50
    MOVX @DPTR,A
    RET
.end
