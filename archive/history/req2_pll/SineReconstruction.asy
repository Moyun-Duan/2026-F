Version 4
SymbolType CELL
RECTANGLE Normal -60 -50 60 70
LINE Normal -60 0 -80 0
LINE Normal -60 48 -80 48
LINE Normal 60 0 80 0
PIN -80 0 NONE 0
PINATTR PinName IN
PINATTR SpiceOrder 1
PIN -80 48 NONE 0
PINATTR PinName FMON
PINATTR SpiceOrder 2
PIN 80 0 NONE 0
PINATTR PinName OUT
PINATTR SpiceOrder 3
SYMATTR Prefix X
SYMATTR SpiceModel SineReconstruction
SYMATTR Description Square-to-sine reconstruction, tracking ratio
TEXT -70 16 Left 2 IN
TEXT -70 64 Left 2 FMON
TEXT 30 16 Left 2 OUT
TEXT 0 -40 Center 2 SIN
