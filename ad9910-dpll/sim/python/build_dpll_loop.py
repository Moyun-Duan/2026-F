"""Build the AD9910 digital-PLL phase-domain demo (A2/A3/A4).

The loop is closed in the phase domain:
  PHI_REF = integral(2*pi*F_DDS)
  NCO phase = integral(2*pi*FTW)
  DPLL error -> PI -> FTW / POW
This is the control-law model of the STM32 firmware, not the SPI bitstream.

Run:
    "D:/Anaconda/python.exe" build_dpll_loop.py
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "ltspice" / "req2_dds"
OUT.mkdir(parents=True, exist_ok=True)


def write_dpll_asy() -> Path:
    p = OUT / "STM32_DPLL.asy"
    lines = [
        "Version 4", "SymbolType CELL",
        "RECTANGLE Normal -140 -160 140 160",
        "LINE Normal -140 -100 -172 -100",
        "LINE Normal -140 -40 -172 -40",
        "LINE Normal -140 20 -172 20",
        "LINE Normal -140 80 -172 80",
        "LINE Normal 140 -100 172 -100",
        "LINE Normal 140 -40 172 -40",
        "LINE Normal 140 20 172 20",
        "LINE Normal 0 160 0 192",
        "PIN -172 -100 NONE 0", "PINATTR PinName PHI_REF", "PINATTR SpiceOrder 1",
        "PIN -172 -40 NONE 0", "PINATTR PinName PHI_DDS", "PINATTR SpiceOrder 2",
        "PIN -172 20 NONE 0", "PINATTR PinName PHASE_CMD", "PINATTR SpiceOrder 3",
        "PIN -172 80 NONE 0", "PINATTR PinName ASF_CMD", "PINATTR SpiceOrder 4",
        "PIN 172 -100 NONE 0", "PINATTR PinName FTW", "PINATTR SpiceOrder 5",
        "PIN 172 -40 NONE 0", "PINATTR PinName POW", "PINATTR SpiceOrder 6",
        "PIN 172 20 NONE 0", "PINATTR PinName ASF", "PINATTR SpiceOrder 7",
        "PIN 0 192 NONE 0", "PINATTR PinName GND", "PINATTR SpiceOrder 8",
        "SYMATTR Prefix X", "SYMATTR SpiceModel STM32_DPLL",
        "SYMATTR Description STM32 digital PLL: phase detector + PI + FTW/POW",
        "TEXT -130 -144 Left 2 STM32 DPLL",
        "TEXT -130 -60 Left 2 2 PHI_DDS",
        "TEXT -130 0 Left 2 3 PHASE_CMD",
        "TEXT -130 60 Left 2 4 ASF_CMD",
        "TEXT 130 -60 Right 2 5 FTW",
        "TEXT 130 0 Right 2 6 POW",
        "TEXT 130 60 Right 2 7 ASF",
        "TEXT 0 210 Center 2 8 GND",
        "TEXT 0 140 Center 2 PI",
    ]
    p.write_text("\n".join(lines) + "\n", encoding="ascii")
    return p


def write_nco_asy() -> Path:
    p = OUT / "AD9910_NCO.asy"
    lines = [
        "Version 4", "SymbolType CELL",
        "RECTANGLE Normal -120 -140 120 140",
        "LINE Normal -120 -80 -152 -80",
        "LINE Normal -120 -20 -152 -20",
        "LINE Normal -120 40 -152 40",
        "LINE Normal -120 100 -152 100",
        "LINE Normal 120 -40 152 -40",
        "LINE Normal 120 40 152 40",
        "PIN -152 -80 NONE 0", "PINATTR PinName FTW", "PINATTR SpiceOrder 1",
        "PIN -152 -20 NONE 0", "PINATTR PinName POW", "PINATTR SpiceOrder 2",
        "PIN -152 40 NONE 0", "PINATTR PinName ASF", "PINATTR SpiceOrder 3",
        "PIN 152 -40 NONE 0", "PINATTR PinName PHASE", "PINATTR SpiceOrder 4",
        "PIN 152 40 NONE 0", "PINATTR PinName OUT", "PINATTR SpiceOrder 5",
        "PIN -152 100 NONE 0", "PINATTR PinName GND", "PINATTR SpiceOrder 6",
        "SYMATTR Prefix X", "SYMATTR SpiceModel AD9910_NCO",
        "SYMATTR Description Behavioral AD9910 NCO (32-bit FTW / 16-bit POW / 14-bit ASF)",
        "TEXT 110 -120 Right 2 AD9910 NCO",
        "TEXT -110 -60 Left 2 1 FTW", "TEXT -110 0 Left 2 2 POW",
        "TEXT -110 60 Left 2 3 ASF", "TEXT 110 -60 Right 2 4 PHASE",
        "TEXT 110 60 Right 2 5 OUT", "TEXT -110 118 Left 2 6 GND",
        "TEXT 0 120 Center 2 NCO",
    ]
    p.write_text("\n".join(lines) + "\n", encoding="ascii")
    return p


def write_loop_asc() -> Path:
    lines = ["Version 4", "SHEET 1 3000 2200"]
    # DPLL X1 at (1200,1000)
    lines += [
        "SYMBOL STM32_DPLL 1200 1000 R0",
        "SYMATTR InstName X1",
        "SYMATTR SpiceLine F_REF={F_DDS} KP={KP} KI={KI}",
    ]
    # NCO X2 at (1900,1000)
    lines += [
        "SYMBOL AD9910_NCO 1900 1000 R0",
        "SYMATTR InstName X2",
        "SYMATTR SpiceLine A_FULL=2",
    ]
    # flags at DPLL pins
    for x, y, net in [
        (1028, 900, "PHI_REF"), (1028, 960, "PHI_DDS"),
        (1028, 1020, "PHASE_CMD"), (1028, 1080, "ASF_CMD"),
        (1372, 900, "FTW"), (1372, 960, "POW"), (1372, 1020, "ASF"),
        (1200, 1192, "0"),
    ]:
        lines.append(f"FLAG {x} {y} {net}")
    for x, y, net in [
        (1748, 920, "FTW"), (1748, 980, "POW"), (1748, 1040, "ASF"),
        (2052, 960, "PHI_DDS"), (2052, 1040, "OUT"), (1748, 1100, "0"),
    ]:
        lines.append(f"FLAG {x} {y} {net}")
    # reference phase: BREF = integral(2*pi*F_DDS)
    lines += [
        "SYMBOL bv 600 1000 R0",
        "SYMATTR InstName BREF",
        "SYMATTR Value V=idt(2*pi*{F_DDS})",
        "FLAG 600 1016 PHI_REF",
        "FLAG 600 1096 0",
    ]
    # X source
    lines += [
        "SYMBOL voltage 400 1284 R0",
        "SYMATTR InstName V1",
        "SYMATTR Value SINE(0 2 {F_SRC} 0 0 0)",
        "FLAG 400 1300 X",
        "FLAG 400 1380 0",
    ]
    # phase / amplitude commands
    lines += [
        "SYMBOL voltage 600 1484 R0",
        "SYMATTR InstName VPH",
        "SYMATTR Value {PHASE_CMD}",
        "FLAG 600 1500 PHASE_CMD",
        "FLAG 600 1580 0",
        "SYMBOL voltage 600 1684 R0",
        "SYMATTR InstName VAS",
        "SYMATTR Value {ASF}",
        "FLAG 600 1700 ASF_CMD",
        "FLAG 600 1780 0",
    ]
    # output buffer
    lines += [
        "SYMBOL OPA5 2400 1000 R0",
        "SYMATTR InstName U3",
        "FLAG 2288 1032 OUT",
        "WIRE 2512 1000 2512 940",
        "WIRE 2512 940 2288 940",
        "WIRE 2288 940 2288 968",
        "FLAG 2400 888 +12",
        "FLAG 2400 1112 -12",
        "WIRE 2512 1000 2600 1000",
        "SYMBOL res 2696 984 R90",
        "SYMATTR InstName R_V2",
        "SYMATTR Value 50",
        "FLAG 2680 1000 Y",
    ]
    # supplies
    lines += [
        "SYMBOL voltage 2800 1184 R0", "SYMATTR InstName V12",
        "SYMATTR Value 12", "FLAG 2800 1200 +12", "FLAG 2800 1280 0",
        "SYMBOL voltage 2800 1384 R0", "SYMATTR InstName VEE",
        "SYMATTR Value -12", "FLAG 2800 1400 -12", "FLAG 2800 1480 0",
    ]
    # text
    text = [
        (150, 150, "PHASE-DOMAIN DIGITAL PLL - AD9910 / STM32"),
        (150, 180, "PHI_REF = integral(2*pi*F_DDS); NCO phase = integral(2*pi*FTW); DPLL error -> PI -> FTW/POW."),
        (150, 210, "A2: F_DDS=F_SRC=20.1k, PHASE_CMD=90 deg, ASF=1.  A3: F_DDS=2*F_SRC=40.2k, PHASE_CMD=0."),
        (150, 240, "A4: F_SRC=F_DDS=90.1k, PHASE_CMD=0, ASF=0.25/0.5/0.75/1 -> 2/4/6/8 div Y."),
        (150, 270, "F_LOOP=1 kHz, zeta=0.707, TD=5 us models SPI/IO_UPDATE latency.  F_REF={F_DDS}."),
        (150, 2050, "Simulation is the control-law model; real SPI timing/quantization is added in the next step."),
    ]
    for x, y, body in text:
        lines.append(f"TEXT {x} {y} Left 2 ;{body}")
    directives = [
        ".lib req2_dds.lib",
        ".lib UniversalOpAmp2.lib",
        ".param F_SRC=20.1k",
        ".param F_DDS=20.1k",
        ".param PHASE_CMD=pi/2",
        ".param ASF=1",
        ".param F_LOOP=1k",
        ".param ZETA=0.707",
        ".param KP={2*ZETA*F_LOOP}",
        ".param KI={2*pi*F_LOOP*F_LOOP}",
        ".tran 0 5m 4m 100n",
        ".options plotwinsize=0",
        ".save V(X) V(Y) V(PHI_REF) V(PHI_DDS) V(FTW) V(POW) V(ASF) V(OUT)",
        ".four {F_DDS} V(Y)",
        ".meas TRAN VXPP PP V(X) FROM 0 TO 1m",
        ".meas TRAN VYPP PP V(Y) FROM 0 TO 1m",
    ]
    for i, d in enumerate(directives):
        lines.append(f"TEXT 150 {1800 + i * 30} Left 2 !{d}")
    p = OUT / "dpll_loop.asc"
    p.write_text("\n".join(lines) + "\n", encoding="ascii")
    return p


def write_cir(name: str, f_src: str, f_dds: str, phase: str, asf: str, four: str) -> Path:
    p = OUT / name
    lines = [
        "* 2026F AD9910 digital PLL - phase-domain demo",
        ".lib req2_dds.lib",
        f".param F_SRC={f_src}",
        f".param F_DDS={f_dds}",
        f".param PHASE_CMD={phase}",
        f".param ASF={asf}",
        ".param F_LOOP=1k",
        ".param ZETA=0.707",
        ".param KP={2*ZETA*F_LOOP}",
        ".param KI={2*pi*F_LOOP*F_LOOP}",
        "V1 X 0 SINE(0 2 {F_SRC} 0 0 0)",
        "BREF PHI_REF 0 V=idt(2*pi*{F_DDS})",
        "VPH PHASE_CMD 0 {PHASE_CMD}",
        "VAS ASF_CMD 0 {ASF}",
        "X1 PHI_REF PHASE PHASE_CMD ASF_CMD FTW POW ASF 0 STM32_DPLL F_REF={F_DDS} KP={KP} KI={KI}",
        "X2 FTW POW ASF PHASE OUT 0 AD9910_NCO A_FULL=2",
        ".tran 0 5m 4m 100n",
        ".options plotwinsize=0",
        ".save V(X) V(OUT) V(PHI_REF) V(PHASE) V(FTW) V(POW) V(ASF)",
        f".four {four} V(OUT)",
        ".meas TRAN VXPP PP V(X) FROM 0 TO 1m",
        ".meas TRAN VYPP PP V(OUT) FROM 0 TO 1m",
        ".end",
    ]
    p.write_text("\n".join(lines) + "\n", encoding="ascii")
    return p


def main():
    print(write_dpll_asy())
    print(write_nco_asy())
    print(write_loop_asc())
    print(write_cir("dpll_a2.cir", "20.1k", "20.1k", "pi/2", "1", "20.1k"))
    print(write_cir("dpll_a3.cir", "20.1k", "40.2k", "0", "1", "40.2k"))
    for asf in ("0.25", "0.5", "0.75", "1"):
        tag = asf.replace(".", "")
        print(write_cir(f"dpll_a4_{tag}.cir", "90.1k", "90.1k", "0", asf, "90.1k"))


if __name__ == "__main__":
    main()
