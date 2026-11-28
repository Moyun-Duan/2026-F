"""Generate editable LTspice .asc/.asy files for the analog PLL prototype."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def symbol(name, model, box, pins, label):
    x0,y0,x1,y1=box
    lines=["Version 4", "SymbolType CELL", f"RECTANGLE Normal {x0} {y0} {x1} {y1}",
           f"TEXT 0 {(y0+y1)//2} Center 2 {label}",
           f"WINDOW 0 0 {y0-20} Center 2", f"WINDOW 3 0 {y1+20} Center 2",
           "SYMATTR Prefix X", f"SYMATTR Value {model}"]
    for index,(x,y,side,pin_name) in enumerate(pins,1):
        lines.extend([f"PIN {x} {y} {side} 8", f"PINATTR PinName {pin_name}",
                      f"PINATTR SpiceOrder {index}"])
    (ROOT/f"{name}.asy").write_text("\n".join(lines)+"\n",encoding="ascii")


def main():
    symbol("InputComparator","INPUT_COMP",(-80,-32,80,32),
           [(-80,0,"LEFT","X"),(80,0,"RIGHT","REF")],"Zero cross")
    symbol("PfdChargePump","PFD_CP",(-80,-48,80,80),
           [(-80,-16,"LEFT","REF"),(-80,48,"LEFT","FB"),(80,0,"RIGHT","CTRL")],"PFD + CP")
    symbol("LinearVco","VCO_LINEAR",(-80,-48,80,80),
           [(-80,0,"LEFT","CTRL"),(80,0,"RIGHT","CLK"),(80,48,"RIGHT","F_HZ")],"VCO 4f")
    symbol("QuadDivider","QUAD_DIV4",(-80,-48,80,160),
           [(-80,0,"LEFT","CLK"),(80,-16,"RIGHT","QA_f"),(80,48,"RIGHT","QB_f"),
            (80,112,"RIGHT","XOR_2f")],"Johnson /4")
    symbol("SineReconstruction","SINE_RECON",(-80,-32,80,64),
           [(-80,0,"LEFT","SQ"),(80,0,"RIGHT","SIN"),(-80,48,"LEFT","F_HZ")],"Tracking BPF")
    symbol("GainBuffer","GAIN_BUFFER",(-80,-32,80,32),
           [(-80,0,"LEFT","IN"),(80,0,"RIGHT","OUT")],"Gain + buffer")
    lines=["Version 4.1","SHEET 1 2400 1400"]
    wires=[]; flags=[]; symbols=[]; texts=[]
    def wire(x1,y1,x2,y2): wires.append(f"WIRE {x1} {y1} {x2} {y2}")
    def flag(x,y,name): flags.append(f"FLAG {x} {y} {name}")
    def part(kind,x,y,instance,value=None,spice=None):
        symbols.extend([f"SYMBOL {kind} {x} {y} R0", f"SYMATTR InstName {instance}"])
        if value: symbols.append(f"SYMATTR Value {value}")
        if spice: symbols.append(f"SYMATTR SpiceLine {spice}")
    def note(x,y,content,spice=False,size=2):
        texts.append(f"TEXT {x} {y} Left {size} {'!' if spice else ';'}{content}")

    part("bv",64,144,"Bx","V=2*sin(2*pi*({FIN0}*time+({FIN1}-{FIN0})*max(time-{TSTEP},0)))")
    # Keep the long source expression out of the main signal path.
    symbols[-1:-1]=["WINDOW 3 -32 128 Left 1"]
    flag(64,240,"0"); flag(64,160,"x")
    wire(64,160,240,160)
    part("InputComparator",320,160,"Xcmp")
    wire(400,160,520,160); flag(448,160,"ref")
    part("PfdChargePump",600,176,"Xpd",spice="ICP=100u")
    wire(520,224,472,224); flag(472,224,"qa")
    wire(680,176,1040,176); flag(752,176,"ctrl")
    part("LinearVco",1120,176,"Xvco",spice="FMIN={FMIN} KV={KV}")
    wire(1200,176,1360,176); flag(1280,176,"vco")
    wire(1200,224,1280,224); flag(1280,224,"fmon")
    part("QuadDivider",1440,176,"Xquad")
    flag(1520,160,"qa"); flag(1520,224,"qb"); flag(1520,288,"sq2")

    wire(800,176,800,224)
    part("res",784,208,"Rzero","4.7k")
    wire(800,304,800,352); flag(800,336,"vint")
    part("cap",784,352,"Cmain","{CMAIN} IC=2.5"); flag(800,416,"0")
    wire(912,176,912,256)
    part("cap",896,256,"Cripple","{CRIPPLE} IC=2.5"); flag(912,320,"0")

    for y,node,instance,ratio,outnode,final in [
            (160,"qa","Xi","0.25","sini","yi"),
            (432,"qb","Xq","0.25","sinq","yq"),
            (704,"sq2","X2","0.5","sin2","y2")]:
        if y==160: wire(1520,160,1720,160)
        elif y==432:
            wire(1520,224,1648,224); wire(1648,224,1648,432); wire(1648,432,1720,432)
        else:
            wire(1520,288,1584,288); wire(1584,288,1584,704); wire(1584,704,1720,704)
        part("SineReconstruction",1800,y,instance,spice=f"RATIO={{{ratio}*TRACK_SCALE}}")
        wire(1720,y+48,1688,y+48); flag(1688,y+48,"fmon")
        wire(1880,y,2040,y); flag(1968,y,outnode)
        part("GainBuffer",2120,y,"Xout"+final,spice="SCALE={AMP_SCALE}")
        wire(2200,y,2304,y); flag(2304,y,final)

    # Analog bypass, explicitly independent of the loop.
    part("res",336,560,"Rdirect","33"); flag(352,576,"x")
    wire(352,656,352,720); flag(352,688,"ydirect")
    part("res",336,704,"Rldirect","1Meg"); flag(352,800,"0")
    note(256,496,"DIRECT ANALOG PATH (initial scope calibration)")
    note(48,16,"F TOPIC - ANALOG PLL PROTOTYPE",size=3)
    note(48,56,"Behavioral PFD / linear VCO / tracking filters. No chip selection is final.")
    note(48,88,"Loop closes through QA. BPF center derives from VCO control, never from source FIN.")
    note(1008,464,"VCO = 4 x input; QA and QB = input; XOR = 2 x input")
    note(1008,504,"At resonance the modeled BPF has zero fundamental phase shift.")
    note(1008,544,"Actual filter tolerance, op-amp bandwidth and 4046 output stage remain to model.")
    note(48,864,'.include "pll_models.lib"',True)
    note(48,896,".param FBASE=10k FIN0=10k FIN1=12k",True)
    note(48,928,".param TSTEP=200/FBASE TSTOP=500/FBASE",True)
    note(48,960,".param CMAIN=470n*10k/FBASE CRIPPLE=10n*10k/FBASE",True)
    note(48,992,".param FMIN=2*FBASE KV=0.8*FBASE",True)
    note(48,1024,".param AMP_SCALE=1 TRACK_SCALE=1",True)
    note(48,1056,".ic V(ctrl)=2.5 V(vint)=2.5",True)
    note(48,1088,".options plotwinsize=0 reltol=0.0001",True)
    note(48,1120,".tran 0 {TSTOP} 0 {1/(300*FBASE)} uic",True)
    note(48,1152,".save V(x) V(ref) V(ctrl) V(vco) V(fmon) V(qa) V(qb) V(sq2) V(ydirect) V(yi) V(yq) V(y2)",True)
    note(1248,864,"Rleak ctrl 0 1G",True)
    note(1248,896,"Dlo 0 ctrl DCLAMP",True)
    note(1248,928,"Dhi ctrl vcc DCLAMP",True)
    note(1248,960,"Vcc vcc 0 5",True)
    note(1248,992,".model DCLAMP D(Is=1n Rs=1 N=0.1)",True)
    note(1248,1056,".meas tran VPP_Q PP V(yq) FROM {400/FBASE} TO {TSTOP}",True)
    note(1248,1088,".meas tran VPP_2 PP V(y2) FROM {400/FBASE} TO {TSTOP}",True)
    lines.extend(wires+flags+symbols+texts)
    content="\n".join(lines)+"\n"
    (ROOT/"pll_analog.asc").write_text(content,encoding="ascii")
    # Simulate from t=0 as before, but save only the final settled interval.
    steady=content.replace(".tran 0 {TSTOP} 0 {1/(300*FBASE)} uic",
                           ".tran 0 {TSTOP} {400/FBASE} {1/(300*FBASE)} uic")
    # This file is for X-Y viewing. Keep absolute-time .meas diagnostics in
    # the full-transient deck; LTspice 26 may evaluate them against saved time.
    steady="\n".join(line for line in steady.splitlines() if "!.meas " not in line)+"\n"
    (ROOT/"pll_steady.asc").write_text(steady,encoding="ascii")


if __name__=="__main__":
    main()
