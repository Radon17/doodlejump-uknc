; UKNC disk boot. The ROM passes the drive number in R0.
        nop
        br boot
        .org 0o40
boot:   mtps #0o340
        mov #508,sp
        bic #0xfffc,r0
        movb r0,unit
        mov #0o176674,r4
        mov #disk,packet
        ; A ROM read can return 0x42 on a track change. Retry before
        ; letting the PPU install a partially loaded program.
        mov #5,r5
read:   mov #0o4000,disk
        mov #payload,dest+2
        call send
        tstb disk
        beq loaded
        sob r5,read
        br err
loaded: mov #pp,packet
        call send
        tstb pp
        bne err
        clr 736
        mov #0o14000,pp
        call send
idle:   tst 736
        beq idle
        jmp worker
err:    br err
send:   mov #packet,r1
        mov #5,r2
        br ready
put:    movb (r1)+,2(r4)
ready:  tstb (r4)
        bpl ready
        sob r2,put
        ret
packet: .word 0,0o177777
disk:   .word 0o4000
device: .word 2
unit = device+1
track:  .word 512
sector = track+1
dest:   .word 512,256
pp:     .word 0o10000,0o32,0o74000,stub,stubwords
