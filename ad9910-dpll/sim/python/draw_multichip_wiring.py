#!/usr/bin/env python3
from pathlib import Path
import cairosvg
OUT = Path(r"G:/学习/电赛/elec_proj/2026F/docs/多通道芯片方案")
OUT.mkdir(parents=True, exist_ok=True)
W, H = 1900, 1250
FONT = "Microsoft YaHei, SimHei, Arial, sans-serif"
INK, BLUE, RED, GRAY = "#15181c", "#135fa8", "#b3261e", "#6b7280"
S = []
def T(x, y, s, size=13, anchor="start", fill=INK, weight="normal"):
    S.append(f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" text-anchor="{anchor}" fill="{fill}" font-weight="{weight}">{s}</text>')
def L(x1, y1, x2, y2, stroke=INK, w=1.6, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    S.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{w}"{d}/>')
def R(x, y, w, h, fill="#ffffff", stroke=INK, sw=2, rx=5):
    S.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
def C(x, y, r=2.6, fill="#20242a"):
    S.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}"/>')
def package(x, y, w, h, title, sub=""):
    R(x, y, w, h, "#ffffff", "#20242a", 2.4, 8)
    S.append(f'<path d="M {x+w/2-12} {y} A 12 12 0 0 0 {x+w/2+12} {y}" fill="none" stroke="#20242a" stroke-width="2"/>')
    T(x+w/2, y-30, title, 15, "middle", INK, "bold")
    if sub: T(x+w/2, y-12, sub, 11.5, "middle", GRAY)
def pin_left(bx, y, num, name, net, netcol=BLUE):
    L(bx, y, bx-16, y, "#20242a", 1.8); C(bx-16, y)
    T(bx-6, y-6, str(num), 10, "end", GRAY)
    T(bx+10, y+4, name, 12, "start", INK)
    T(bx-24, y+15, net, 10.5, "end", netcol)
def pin_right(bx, y, num, name, net, netcol=BLUE):
    L(bx, y, bx+16, y, "#20242a", 1.8); C(bx+16, y)
    T(bx+6, y-6, str(num), 10, "start", GRAY)
    T(bx-10, y+4, name, 12, "end", INK)
    T(bx+24, y+15, net, 10.5, "start", netcol)
def table(x, y, cols, rows, widths, rh=20, fs=10.5):
    total=sum(widths); n=len(rows)
    R(x, y, total, rh*(n+1), "#ffffff", "#9aa3ad", 1.2, 3)
    S.append(f'<rect x="{x}" y="{y}" width="{total}" height="{rh}" fill="#eef2f5"/>')
    cx=x
    for i,c in enumerate(cols):
        T(cx+5, y+rh-6, c, fs, "start", INK, "bold")
        if i>0: L(cx, y, cx, y+rh*(n+1), "#c7ced6", 1)
        cx+=widths[i]
    for r,row in enumerate(rows):
        yy=y+rh*(r+1); L(x, yy, x+total, yy, "#c7ced6", 1); cx=x
        for i,v in enumerate(row):
            T(cx+5, yy+rh-6, v, fs, "start", INK); cx+=widths[i]
T(50, 44, "2026F 多通道运放 / 比较器接线图", 26, "start", INK, "bold")
T(50, 74, "U1 = OPA4228 四运放（14-DIP）   ·   U4 = TLV3502 双比较器（SOT-23-8）   ·   U5 = ADG409BNZ（16-DIP）", 13.5)
T(50, 98, "外接阻容值与单运放方案完全相同，只合并封装：3×OPA192 → 1×OPA4228；2×TLV3501 → 1×TLV3502。TLV3502 无 SHDN。", 11.5, "start", GRAY)
L(50, 110, 1850, 110, "#b9c2cc", 1.2)
package(160, 220, 300, 400, "U1  OPA4228PA", "Quad op-amp · DIP-14 · V+ pin4 / V− pin11")
opa_left = [(250,1,"OUTA","XBUF"),(305,2,"INA−","XBUF"),(360,3,"INA+","X_SCOPE"),(415,4,"V+","+12 V",RED),(470,5,"INB+","DDSF"),(525,6,"INB−","FB"),(580,7,"OUTB","DDSG")]
opa_right = [(250,14,"OUTD","NC",GRAY),(305,13,"IND−","OUTD"),(360,12,"IND+","GND"),(415,11,"V−","−12 V",RED),(470,10,"INC+","SEL"),(525,9,"INC−","YBUF"),(580,8,"OUTC","YBUF")]
for y,n,nm,net,*col in opa_left: pin_left(160,y,n,nm,net,col[0] if col else BLUE)
for y,n,nm,net,*col in opa_right: pin_right(460,y,n,nm,net,col[0] if col else BLUE)
for lab,x,y in [("A",300,250),("B",300,460),("D",430,250),("C",430,460)]:
    T(x,y,lab,14,"middle","#8a94a0","bold")
T(310, 646, "A=X 缓冲；B=DDS×4；C=输出缓冲；D=备用（+IN(12)→GND，−IN(13)→OUT(14)，OUT 不接）。", 10.2, "middle", GRAY)
opa_rows = [
 ["1","A","OUTA","XBUF","U1A 输出；U5 S1A/S1B；C12 10uF；U1A pin2"],
 ["2","A","INA−","XBUF","与 pin1 短接（单位增益）"],
 ["3","A","INA+","X_SCOPE","J1 SIG → R1 50 → R2 1M/C1 15p/R3 10M → GND"],
 ["4","—","V+","+12 V","100 nF 到 GND；10 uF 入口"],
 ["5","B","INB+","DDSF","AD9910 OUT → R4 50 → R5 100 → C2 1n/R6 1M → GND"],
 ["6","B","INB−","FB","R7 1k 到 GND；R8 3k 到 OUTB"],
 ["7","B","OUTB","DDSG","R8 3k；U5 S2A/S2B"],
 ["8","C","OUTC","YBUF","U1C 输出；U5 OUTA/OUTB 选通后经 U1C"],
 ["9","C","INC−","YBUF","与 pin8 短接（单位增益）"],
 ["10","C","INC+","SEL","U5 OUTA/OUTB；R11 50 → Y_SCOPE"],
 ["11","—","V−","−12 V","100 nF 到 GND；10 uF 入口"],
 ["12","D","IND+","GND","备用通道 + 输入接地"],
 ["13","D","IND−","OUTD","与 pin14 短接（备用跟随器）"],
 ["14","D","OUTD","NC","不接；备用"],
]
table(50, 670, ["脚","通道","名称","网络","外接 / 说明"], opa_rows, [28,36,62,92,330], rh=18, fs=9.6)
package(760, 260, 200, 280, "U4  TLV3502AID", "Dual comparator · SOT-23-8 · V+ pin8 / V− pin4")
tlv_left = [(300,1,"OUTA","A2 (R14)"),(355,2,"INA−","CMPN"),(410,3,"INA+","X_ZC+"),(465,4,"V−","GND",RED)]
tlv_right = [(300,8,"V+","+5 V",RED),(355,7,"OUTB","A3 (R25)"),(410,6,"INB−","CMPN2"),(465,5,"INB+","Y_ZC+")]
for y,n,nm,net,*col in tlv_left: pin_left(760,y,n,nm,net,col[0] if col else BLUE)
for y,n,nm,net,*col in tlv_right: pin_right(960,y,n,nm,net,col[0] if col else BLUE)
T(860, 560, "A = X 过零；B = Y 过零。无 SHDN 引脚。", 10.5, "middle", GRAY)
tlv_rows = [
 ["1","OUTA","A2 (R14)","R14 10k → A2；R20 20k A2→GND；STM32 A2 捕获"],
 ["2","INA−","CMPN","R17 10k 到 CMPN；R18/R19 10k + C13 10uF 2.5 V"],
 ["3","INA+","X_ZC+","XBUF → C12 10uF → R16 10k → 本脚；R17 10k 到 CMPN"],
 ["4","V−","GND","0 V；100 nF 到 V+"],
 ["5","INB+","Y_ZC+","Y_SCOPE → C15 10uF → R21 10k → 本脚；R22 10k 到 CMPN2"],
 ["6","INB−","CMPN2","R22 10k 到 CMPN2；R23/R24 10k + C16 10uF 2.5 V"],
 ["7","OUTB","A3 (R25)","R25 10k → A3；R26 20k A3→GND；STM32 A3 捕获"],
 ["8","V+","+5 V","100 nF 到 GND；5 V / 3.2 mA"],
]
table(630, 600, ["脚","名称","网络","外接 / 说明"], tlv_rows, [28,64,90,308], rh=20, fs=9.8)
package(1280, 220, 260, 480, "U5  ADG409BNZ", "4:1 differential mux · DIP-16 · A/B paralleled")
adg_left = [(250,1,"A0","MODE"),(305,2,"EN","+5 V",RED),(360,3,"A1","GND"),(415,4,"S1A","XBUF"),(470,5,"S1B","XBUF"),(525,6,"S2A","DDSG"),(580,7,"S2B","DDSG"),(635,8,"VSS","−12 V",RED)]
adg_right = [(250,16,"GND","0 V",RED),(305,15,"VDD","+12 V",RED),(360,14,"OUTA","SEL"),(415,13,"OUTB","SEL"),(470,12,"S4A","GND"),(525,11,"S4B","GND"),(580,10,"S3A","GND"),(635,9,"S3B","GND")]
for y,n,nm,net,*col in adg_left: pin_left(1280,y,n,nm,net,col[0] if col else BLUE)
for y,n,nm,net,*col in adg_right: pin_right(1540,y,n,nm,net,col[0] if col else BLUE)
T(1410, 718, "A/B 两组并联作 SPDT；Ron≈50 Ω；A1=GND，EN=+5 V。", 10.5, "middle", GRAY)
adg_rows = [
 ["1","A0","MODE","0=BUF 直通；3.3 V=DDSG；R15 100k 下拉"],
 ["2","EN","+5 V","高有效；低电平全关断"],
 ["3","A1","GND","只用通道 1/2"],
 ["4","S1A","XBUF","与 5 脚并联"],
 ["5","S1B","XBUF",""],
 ["6","S2A","DDSG","与 7 脚并联"],
 ["7","S2B","DDSG",""],
 ["8","VSS","−12 V","100 nF 到 GND"],
 ["9","S3B","GND","未用"],
 ["10","S3A","GND","未用"],
 ["11","S4B","GND","未用"],
 ["12","S4A","GND","未用"],
 ["13","OUTB","SEL","与 14 脚并联；U1C pin10"],
 ["14","OUTA","SEL",""],
 ["15","VDD","+12 V","100 nF 到 GND"],
 ["16","GND","0 V","数字/模拟地共点"],
]
table(1170, 745, ["脚","名称","网络","说明"], adg_rows, [28,64,76,300], rh=16.5, fs=9.2)
L(50, 1045, 1850, 1045, "#b9c2cc", 1.2)
T(50, 1072, "网络对照", 13, "start", INK, "bold")
notes = [
 ("X_SCOPE","J1 SIG → R1 50 → R2 1M // C1 15p // R3 10M → U1A pin3"),
 ("XBUF","U1A pin1/2；U5 S1A/S1B(4/5)；C12 10u → R16 10k → U4 pin3"),
 ("DDSF","AD9910 OUT → R4 50 → R5 100；C2 1n // R6 1M → U1B pin5"),
 ("FB / DDSG","U1B pin6 / pin7；R7 1k、R8 3k；DDSG→U5 S2A/S2B(6/7)"),
 ("SEL / YBUF","U5 OUTA/B(14/13) → U1C pin10；U1C pin8/9 → R11 50"),
 ("Y_SCOPE","R11 50 → J3；R12 1M // C4 15p；C15 10u → R21 → U4 pin5"),
 ("CMPN / CMPN2","R18/R19 与 R23/R24 10k 分压 + C13/C16 10u；U4 pin2/pin6"),
 ("A2 / A3 / MODE","U4 pin1→R14/R20→A2；pin7→R25/R26→A3；U5 pin1=MODE"),
]
colx=[50,480,910,1340]
for i,(n,d) in enumerate(notes):
    x=colx[i%4]; y=1100+(i//4)*42
    T(x,y,n,10.5,"start",BLUE,"bold"); T(x,y+15,d,9.6)
T(50,1200,"电源/去耦：OPA4228 pin4=+12 V、pin11=−12 V；TLV3502 pin8=+5 V、pin4=GND；ADG409 pin15=+12 V、pin8=−12 V、pin16=GND。每电源脚就近 100 nF，入口 10 uF。",10.2,"start",GRAY)
T(50,1218,"OPA4228 Ib≈10 nA，1 M 网络约 10 mV 偏置（Y 路 ×4 约 40 mV，0.08 div）；若必须保持 OPA192 的 5 pA，则保留 3 片单运放。TLV3502 与 TLV3501 同族（4.5 ns、6 mV、推挽），无 SHDN。",9.4,"start",GRAY)
svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="#ffffff"/>'+"".join(S)+"</svg>"
(OUT/"接线图_OPA4228_TLV3502_ADG409.svg").write_text(svg,encoding="utf-8")
cairosvg.svg2png(bytestring=svg.encode("utf-8"),write_to=str(OUT/"接线图_OPA4228_TLV3502_ADG409.png"),scale=2)
cairosvg.svg2pdf(bytestring=svg.encode("utf-8"),write_to=str(OUT/"接线图_OPA4228_TLV3502_ADG409.pdf"))
print("wrote wiring sheet")
