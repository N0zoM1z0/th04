; State of master.lib's memory manager (mem[data] and mem[bss]): the heap
; between mem_TopSeg and mem_EndMark, holes from mem_FirstHole, and the
; stack-like smem area from mem_TopHeap down.

.8086

_TEXT segment word public 'CODE' use16
_TEXT ends

_DATA segment word public 'DATA' use16
public mem_TopSeg, mem_MyOwn, mem_AllocID, mem_Reserve
public _mem_TopSeg, _mem_MyOwn, _mem_AllocID, _mem_Reserve
_mem_TopSeg label word
mem_TopSeg dw 0
_mem_MyOwn label word
mem_MyOwn dw 0                ; nonzero when DOS owns the block
_mem_AllocID label word
mem_AllocID dw 0              ; owner ID of the next allocation
_mem_Reserve label word
mem_Reserve dw 256            ; paragraphs mem_assign_all() leaves to DOS
_DATA ends

_BSS segment word public 'BSS' use16
public mem_OutSeg, mem_TopHeap, mem_FirstHole, mem_EndMark
public _mem_OutSeg, _mem_TopHeap, _mem_FirstHole, _mem_EndMark
_mem_OutSeg label word
mem_OutSeg dw ?
_mem_TopHeap label word
mem_TopHeap dw ?
_mem_FirstHole label word
mem_FirstHole dw ?
_mem_EndMark label word
mem_EndMark dw ?
_BSS ends

DGROUP group _DATA, _BSS
end
