; Experimental 80390 flat-mode hook design at payload 0x74A4.
; Original bytes: EF 54 7F FD  (MOV A,R7; ANL A,#7F; MOV R5,A)
; Assemble only after selecting and proving a mapped code address.
; This source is not linked into a firmware image.
;
; Incoming R7 is the raw selector-BE readback. The character bytes of
; interface descriptor index 4 are proposed as the output record.
; Stack capacity for the nested call and saved state is still unverified.
;
; Pseudocode layout, expressed with explicit DPTR writes to avoid relying
; on an unverified compiler memory model.
startup_snapshot:
    PUSH PSW
    PUSH ACC
    PUSH 093H
    PUSH DPH
    PUSH DPL
    ; Never touch R7, R5, B or register-bank selection.
    ; Capture EA in PSW before disabling it, restore with the saved PSW
    ; only after all memory stores. An implementation must explicitly
    ; restore EA too; POP PSW alone cannot restore IE.
    ;
    ; Pending: verified interrupt mask/restore sequence and RAM lifetime.
    ; Pending: exact flat-mode MOV DPTR encoding and code placement.
    ;
    POP DPL
    POP DPH
    POP 093H
    POP ACC
    POP PSW
    MOV A,R7
    ANL A,#07FH
    MOV R5,A
    RET
