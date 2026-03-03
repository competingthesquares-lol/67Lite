.data
str_0: .ascii "Hello World\n"

.text
.global _start
_start:
    mov x0, #1
    adrp x1, str_0@PAGE
    add x1, x1, str_0@PAGEOFF
    mov x2, #12
    mov x8, #64
    svc #0
    mov x0, #0
    mov x8, #93
    svc #0
