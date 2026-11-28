#!/usr/bin/env python3
from pathlib import Path
import cairosvg
OUT = Path(r"G:/学习/电赛/elec_proj/2026F/docs/多通道芯片方案")
OUT.mkdir(parents=True, exist_ok=True)
W, H = 1900, 1200
FONT = "Microsoft YaHei, SimHei, Arial, sans-serif"
INK, BLUE, RED, GRAY, GREEN = "#15181c", "#135fa8", "#b3261e", "#6b7280", "#2e6b3a"
S=[]
def T(x,y,s,size=12,anchor="start",fill=INK,weight="normal"):
    S.append(f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" text-anchor="{anchor}" fill="{fill}" font-weight="{weight}">{s}</text>')
def L(x1,y1,x2,y2,stroke=INK,w=1.7,dash=None):
    d=f' stroke-dasharray="{dash}"' if dash else ""
    S.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{w}"{d}/>')
def R(x,y,w,h,fill="#ffffff",stroke=INK,sw=2,rx=6):
    S.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
def card(x,y,w,h,title,sub=""):
    R(x,y,w,h,"#ffffff","#20242a",1.8,8)
    T(x+20,y+28,title,15,"start",INK,"bold")
    if sub: T(x+20,y+48,sub,10.2,"start",GRAY)
def channel(x,y,label,plus,minus,out,pp,pm,po,ext):
    L(x,y-32,x,y+32,INK,1.8); L(x,y-32,x+80,y); L(x,y+32,x+80,y)
    L(x-32,y-16,x,y-16); L(x-32,y+16,x,y+16); L(x+80,y,x+112,y)
    T(x+10,y-10,"+",14,"middle"); T(x+10,y+24,"−",14,"middle")
    T(x+40,y+4,"OPA4228" if "U1" in label else "TLV3502",8.3,"middle",GRAY)
    T(x-18,y-20,pp,8.2,"middle",GRAY); T(x-18,y+24,pm,8.2,"middle",GRAY); T(x+96,y-7,po,8.2,"middle",GRAY)
    T(x+40,y-44,label,11.5,"middle",INK,"bold")
    T(x-38,y-20,plus,10,"end",BLUE,"bold"); T(x-38,y+24,minus,10,"end",BLUE,"bold")
    T(x+120,y+4,out,10,"start",BLUE,"bold")
    for i,line in enumerate(ext): T(x+170,y-22+i*16,line,9.6,"start",GREEN)
# header
T(40,40,"2026F 模拟前端 · 多通道封装原理图",24,"start",INK,"bold")
T(40,68,"U1 = OPA4228 四运放（A/B/C/D）   ·   U4 = TLV3502 双比较器（A/B）   ·   U5 = ADG409BNZ 双路并联 SPDT",12.5)
T(40,90,"外接阻容值与单运放方案完全一致，只合并封装。图示为通道分配/理解图；逐器件节点见 board_a2.asc，逐引脚见接线图。",10.2,"start",GRAY)
L(40,102,1860,102,"#b9c2cc",1.2)
# OPA card
card(40,120,640,520,"U1  OPA4228PA — 14-DIP 四运放","A/B/C = U1/U2/U3，D = 备用；V+ pin4=+12 V，V− pin11=−12 V；各 100 nF。")
channel(120,230,"U1A  X 缓冲","X_SCOPE","XBUF","XBUF","3","2","1",
        ["J1 SIG_IN → R1 50 → X_SCOPE","R2 1M // C1 15p // R3 10M → GND","pin2=pin1（单位增益）；输出 XBUF"])
channel(120,330,"U1B  DDS ×4","DDSF","FB","DDSG","5","6","7",
        ["AD9910 OUT → R4 50 → R5 100 → C2 1n // R6 1M","R7 1k FB→GND；R8 3k DDSG→FB","输出 DDSG；pin6=FB"])
channel(120,430,"U1C  输出缓冲","SEL","YBUF","YBUF","10","9","8",
        ["U5 OUTA/B → SEL；pin9=pin8（单位增益）","R11 50 → Y_SCOPE；R12 1M // C4 15p","J3 Y BNC；输出 YBUF"])
channel(120,530,"U1D  备用","GND","OUTD","NC","12","13","14",
        ["+IN(12) → GND；−IN(13) → OUT(14)","OUT 不接；防止空闲通道振荡","不用的通道必须这样端接"])
# TLV card
card(720,120,640,520,"U4  TLV3502AID — SOT-23-8 双比较器","A = X 过零；B = Y 过零；V+ pin8=+5 V，V− pin4=GND；100 nF；无 SHDN。")
channel(800,280,"U4A  X 过零","X_ZC+","CMPN","A2","3","2","1",
        ["XBUF → C12 10u → R16 10k → X_ZC+","R17 10k X_ZC+→CMPN；R18/R19 10k + C13 10u 2.5 V","OUTA → R14 10k → A2；R20 20k A2→GND"])
channel(800,480,"U4B  Y 过零","Y_ZC+","CMPN2","A3","5","6","7",
        ["Y_SCOPE → C15 10u → R21 10k → Y_ZC+","R22 10k Y_ZC+→CMPN2；R23/R24 10k + C16 10u 2.5 V","OUTB → R25 10k → A3；R26 20k A3→GND"])
