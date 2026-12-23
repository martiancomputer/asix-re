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
