; Bitmap of direct reads that return the first assigned class between
; assignment and the first nonzero speed code. R7/DPTR and CY preserved.
.slot 0x36bc 0x36d3
uses0:
    PUSH 0x07
    MOV R7,A
    MOV DPTR,#0x12f7
    AJMP use_test
uses1:
    PUSH 0x07
    MOV R7,A
    MOV DPTR,#0x12f8
    AJMP use_test
.end
.slot 0x3c4a 0x3c61
uses2:
    PUSH 0x07
    MOV R7,A
    MOV DPTR,#0x12f9
    AJMP use_test
uses3:
    PUSH 0x07
    MOV R7,A
    MOV DPTR,#0x12fa
    AJMP use_test
.end
.slot 0x3947 0x395e
use_test:
    PUSH 0x82
    ACALL active
    JZ discard
    MOV DPTR,#0x14b4
    MOVX A,@DPTR
    JNZ discard
    AJMP same_class
discard:
    AJMP ignore_read
.end
.slot 0x391c 0x3933
same_class:
    MOV DPTR,#0x12db
    MOVX A,@DPTR
    JZ discard
    PUSH 0x06
    MOV R6,A
    MOV DPTR,#0x772
    MOVX A,@DPTR
    XRL A,R6
    POP 0x06
    AJMP test_equal
.end
.slot 0x5225 0x523c
test_equal:
    JNZ ignore_read
    MOV DPTR,#0x1200
    POP 0x82
    MOVX A,@DPTR
    ORL A,R7
    MOVX @DPTR,A
    SJMP reload
ignore_read:
    POP 0x82
reload:
    POP 0x07
    AJMP 0xbd6d
.end
; Timestamp first call servicing the 15 flag. 31AF replaces all of the
; scratch used here before issuing any operation.
.org 0x3f8b 0x3f8e
    ACALL first_event
.end
.slot 0x71ed 0x7204
first_event:
    ACALL active
    JZ forward
    MOV DPTR,#0x12f1
    MOVX A,@DPTR
    JNZ forward
    ACALL timestamp
forward:
    AJMP 0x31af
.end
; Allow the short-circuit lock to return the early pages when the cold
; admission set their fixed header. The table-length check still follows.
.slot 0x71cf 0x71e6
readable:
    MOV DPTR,#0x14bf
    MOVX A,@DPTR
    XRL A,#0x52
    JZ read_check
    XRL A,#0x1e
    JNZ page_ret
read_check:
    MOV DPTR,#0x1260
    MOVX A,@DPTR
    XRL A,#0xa0
page_ret:
    RET
.end
.slot 0x3979 0x398a
finalize_lock:
    MOV A,#0x4c
    MOVX @DPTR,A
    MOV DPTR,#0x14ba
    CLR A
    MOVX @DPTR,A
    RET
.end
.org 0x250e 0x2513
    MOV A,#0x1
    ACALL uses0
.end
.org 0x34d0 0x34d5
    MOV A,#0x2
    ACALL uses0
.end
.org 0x4351 0x4356
    MOV A,#0x4
    ACALL uses0
.end
.org 0x4e3c 0x4e41
    MOV A,#0x8
    ACALL uses0
.end
.org 0x59e8 0x59ed
    MOV A,#0x10
    ACALL uses0
.end
.org 0x928e 0x9293
    MOV A,#0x20
    ACALL uses0
.end
.org 0xad78 0xad7d
    MOV A,#0x40
    ACALL uses0
.end
.org 0xadaf 0xadb4
    MOV A,#0x80
    ACALL uses0
.end
.org 0xade1 0xade6
    MOV A,#0x1
    ACALL uses1
.end
.org 0xaf5f 0xaf64
    MOV A,#0x2
    ACALL uses1
.end
.org 0xaf8b 0xaf90
    MOV A,#0x4
    ACALL uses1
.end
.org 0xb193 0xb198
    MOV A,#0x8
    ACALL uses1
.end
.org 0xb305 0xb30a
    MOV A,#0x10
    ACALL uses1
.end
.org 0xb319 0xb31e
    MOV A,#0x20
    ACALL uses1
.end
.org 0xb32d 0xb332
    MOV A,#0x40
    ACALL uses1
.end
.org 0xb655 0xb65a
    MOV A,#0x80
    ACALL uses1
.end
.org 0xb6d5 0xb6da
    MOV A,#0x1
    ACALL uses2
.end
.org 0xba87 0xba8c
    MOV A,#0x2
    ACALL uses2
.end
.org 0xbd73 0xbd78
    MOV A,#0x4
    ACALL uses2
.end
.org 0xbdef 0xbdf4
    MOV A,#0x8
    ACALL uses2
.end
.org 0xccf3 0xccf8
    MOV A,#0x10
    ACALL uses2
.end
.org 0x108b6 0x108bb
    MOV A,#0x20
    ACALL uses2
.end
.org 0x108c4 0x108c9
    MOV A,#0x40
    ACALL uses2
.end
.org 0x108d2 0x108d7
    MOV A,#0x80
    ACALL uses2
.end
.org 0x12d0c 0x12d11
    MOV A,#0x1
    ACALL uses3
.end
.org 0x12d16 0x12d1b
    MOV A,#0x2
    ACALL uses3
.end
