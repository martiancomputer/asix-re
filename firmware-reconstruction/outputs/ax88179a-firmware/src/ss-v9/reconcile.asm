; SS9 experimental R4, flat 80390. Leave W1C status to the masked dispatcher.
; Keep the native endpoint bank clear at 2D40 and all enable mask writes.
.org 0x2d1c 0x2d1f
 CLR A
 MOV R7,A
.end
.org 0x2d23 0x2d26
 CLR A
 MOV R7,A
.end
.org 0x2d34 0x2d37
 CLR A
 MOV R7,A
.end
.org 0x2d72 0x2d75
 CLR A
 MOV R7,A
.end
.org 0x2dac 0x2daf
 CLR A
 MOV R7,A
.end
; Avoid the normal zero write after gate assertion. Leave alternate boot alone.
.org 0x9143 0x9146
 CLR A
 MOV R7,A
.end
; Normal C2DD clears address. Keep nonzero address programming native.
.org 0xc333 0xc336
 AJMP address
.end
.slot 0x47cd 0x47e5
address:
 MOV A,0x25
 JZ zero_addr
 CLR A
 AJMP 0x2c9c
zero_addr:
 ACALL speed
 MOV A,R4
 JZ unchanged
 AJMP update
unchanged:
 CLR A
 RET
.end
.slot 0x487c 0x4894
update:
 CLR A
 MOV R4,A
 ACALL 0x2e06
 MOV R5,#0x00
 MOV R4,#0x18
 CLR A
 MOV R7,A
 AJMP 0x2c9c
.end
; 14BF is the low byte of the final interface string character. Printable
; countdown '4'..'0'. Replaces one conditional diagnostic print.
.org 0x3f71 0x3f84
 ACALL arm
 SJMP 0x3f84
.end
.org 0x3f84 0x3f89
 ACALL poll
.end
.org 0x3f8b 0x3f8e
 ACALL service
.end
.slot 0x48d2 0x48ea
arm:
 MOV DPTR,#0x14bf
 MOV A,#0x34
 MOVX @DPTR,A
 RET
speed:
 MOV R5,#0x00
 MOV R4,#0x18
 AJMP 0x31aa
.end
.slot 0x4918 0x4930
poll:
 MOV DPTR,#0x15
 MOVX A,@DPTR
 JNZ ready
 MOV DPTR,#0x14bf
 MOVX A,@DPTR
 XRL A,#0x30
 JZ ready
 AJMP consume
ready:
 RET
.end
.slot 0x493b 0x4953
consume:
 ANL A,#0xf8
 JNZ idle
 MOVX A,@DPTR
 DEC A
 MOVX @DPTR,A
 MOV DPTR,#0xae
 MOVX A,@DPTR
 JNZ idle
 AJMP pending
idle:
 CLR A
 RET
.end
.slot 0x4962 0x497a
pending:
 MOV R5,#0x00
 MOV R4,#0x10
 ACALL 0x31aa
 MOV A,R7
 ANL A,#0x34
 JNZ dispatch_pending
 ACALL reconcile
 CLR A
 RET
dispatch_pending:
 CLR 0xa8
 RET
.end
; Dispatch native interrupt work. Poll-generated work never rearms itself.
.slot 0x498d 0x49a5
service:
 ACALL 0x31af
 MOV DPTR,#0x89c
 MOVX A,@DPTR
 ANL A,#0x34
 JZ service_end
 AJMP after
service_end:
 RET
.end
.slot 0x49ad 0x49c5
after:
 MOV DPTR,#0x15
 MOVX A,@DPTR
 JZ armed
 ACALL arm
armed:
 AJMP reconcile
.end
.slot 0x721c 0x7234
reconcile:
 MOV DPTR,#0xae
 MOVX A,@DPTR
 JNZ stop
 MOV DPTR,#0xd4
 MOVX A,@DPTR
 JZ stop
 AJMP qualify
stop:
 RET
.end
.slot 0x1ea8 0x1ec0
qualify:
 MOV R5,#0x34
 MOV R4,#0x25
 ACALL 0x31aa
 MOV A,R7
 ANL A,#0x3f
 XRL A,#0x0d
 JNZ no
 AJMP sample
no:
 RET
.end
.slot 0x1f12 0x1f2a
sample:
 ACALL speed
 MOV A,R7
 ANL A,#0x06
 XRL A,#0x04
 JNZ invalid
 MOV A,R7
 ANL A,#0x07
 PUSH 0xe0
 AJMP confirm
invalid:
 RET
.end
.slot 0x3a24 0x3a3c
confirm:
 ACALL speed
 POP 0xe0
 XRL A,R7
 ANL A,#0x07
 JNZ mismatch
 AJMP check_class
mismatch:
 RET
.end
.slot 0xda59 0xda71
check_class:
 MOV DPTR,#0x772
 MOVX A,@DPTR
 XRL A,#0x01
 JNZ correct
 AJMP check_mac
correct:
 AJMP repair
.end
.slot 0x723f 0x7257
check_mac:
 MOV R7,#0x02
 ACALL 0x2531
 MOV A,R7
 ANL A,#0x07
 XRL A,#0x04
 JZ ok
 AJMP repair
ok:
 AJMP check50
.end
.slot 0x733b 0x7353
check50:
 MOV R5,#0x50
 MOV R4,#0x3e
 ACALL 0x31aa
 MOV A,R7
 ANL A,#0x03
 XRL A,#0x03
 JZ consistent
 AJMP repair
consistent:
 RET
.end
.slot 0xdbc6 0xdbde
repair:
 ACALL 0x8f20
 ACALL 0x10938
 AJMP 0x108ad
.end
