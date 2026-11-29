"""Copy installed STM32CubeF1 dependencies and generate a portable Keil project.
Uses only selected official HAL/CMSIS files; retains their licenses and hashes.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
HAL_SOURCES = [f"stm32f1xx_hal{suffix}.c" for suffix in
               ["", "_cortex", "_dma", "_flash", "_flash_ex", "_gpio", "_gpio_ex",
                "_pwr", "_rcc", "_rcc_ex", "_tim", "_tim_ex", "_uart", "_sram"]]
HAL_SOURCES.append("stm32f1xx_ll_fsmc.c")
APP_SOURCES = ["core/ec_control.c", "core/lcd_dashboard.c", "core/ec_vision_input.c", "firmware/main.c",
               "firmware/board_port.c", "firmware/lcd_panel.c", "firmware/lcd_view.c",
               "firmware/ad9910.c", "firmware/dpll.c", "firmware/touch.c"]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cube", default=os.environ.get("STM32CUBE_F1_ROOT"))
    args=parser.parse_args()
    cube=Path(args.cube or Path.home()/"STM32Cube/Repository/STM32Cube_FW_F1_V1.8.6")
    drivers=cube/"Drivers"
    if not drivers.is_dir(): raise SystemExit("Set --cube to an installed STM32CubeF1 package.")
    vendor=ROOT/"vendor"
    def copy(src,dest):
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(src,dest)
    for file in (drivers/"STM32F1xx_HAL_Driver/Inc").rglob("*.h"):
        copy(file,vendor/"HAL/Inc"/file.relative_to(drivers/"STM32F1xx_HAL_Driver/Inc"))
    for file in HAL_SOURCES:
        copy(drivers/"STM32F1xx_HAL_Driver/Src"/file,vendor/"HAL/Src"/file)
    copy(drivers/"STM32F1xx_HAL_Driver/LICENSE.txt",vendor/"HAL/LICENSE.txt")
    for file in (drivers/"CMSIS/Include").glob("*.h"):
        copy(file,vendor/"CMSIS/Include"/file.name)
    copy(drivers/"CMSIS/LICENSE.txt",vendor/"CMSIS/LICENSE.txt")
    device=drivers/"CMSIS/Device/ST/STM32F1xx"
    for file in ["stm32f1xx.h","stm32f103xe.h","system_stm32f1xx.h"]:
        copy(device/"Include"/file,vendor/"Device/Include"/file)
    copy(device/"Source/Templates/system_stm32f1xx.c",vendor/"Device/system_stm32f1xx.c")
    for tool in ["arm","gcc"]:
        copy(device/"Source/Templates"/tool/"startup_stm32f103xe.s",
             vendor/"Device"/tool/"startup_stm32f103xe.s")
    if (device/"LICENSE.txt").exists(): copy(device/"LICENSE.txt",vendor/"Device/LICENSE.txt")
    manifest={"package":cube.name,"source":"official installed STM32CubeF1 package",
              "files":{str(p.relative_to(vendor)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest()
                       for p in sorted(vendor.rglob('*')) if p.is_file() and p.name!='manifest.json'}}
    (vendor/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")

    template=cube/"Projects/STM32F103RB-Nucleo/Templates/MDK-ARM/Project.uvprojx"
    tree=ET.parse(template)
    target=tree.find("./Targets/Target")
    targets=tree.find("Targets")
    for extra in list(targets)[1:]: targets.remove(extra)
    for rte in list(tree.getroot().findall("RTE")): tree.getroot().remove(rte)
    def set_value(path,value):
        node=target.find(path)
        if node is None: raise ValueError(path)
        node.text=value
    set_value("TargetName","F103_Guide_HAL")
    set_value("pCCUsed","6240000::V6.24::ARMCLANG")
    set_value("uAC6","1")
    common="TargetOption/TargetCommonOption/"
    for key,value in {
        "Device":"STM32F103VE","PackID":"Keil.STM32F1xx_DFP.2.4.1",
        "Cpu":'IRAM(0x20000000-0x2000FFFF) IROM(0x08000000-0x0807FFFF) CLOCK(8000000) CPUTYPE("Cortex-M3")',
        "SFDFile":"$$Device:STM32F103VE$SVD\\STM32F103xx.svd",
        "OutputDirectory":"Objects\\","OutputName":"ec_f103_hal",
        "CreateHexFile":"1","ListingPath":"Listings\\","BrowseInformation":"0"
    }.items(): set_value(common+key,value)
    set_value("TargetOption/Utilities/Flash2", r"STLink\ST-LINKIII-KEIL_SWO.dll")
    ads="TargetOption/TargetArmAds/"
    set_value(ads+"Cads/VariousControls/Define","USE_HAL_DRIVER,STM32F103xE")
    includes=["core","firmware","vendor/HAL/Inc","vendor/CMSIS/Include","vendor/Device/Include"]
    include_text=';'.join('..\\'+p.replace('/','\\') for p in includes)
    set_value(ads+"Cads/VariousControls/IncludePath",include_text)
    set_value(ads+"Aads/VariousControls/IncludePath",include_text)
    for node in target.findall(".//uC99"): node.text="1"
    for node in target.findall(".//useUlib"): node.text="1"
    for node in target.findall(".//ScatterFile"): node.text=""
    groups=target.find("Groups")
    for child in list(groups): groups.remove(child)
    def group(name,files):
        item=ET.SubElement(groups,"Group")
        ET.SubElement(item,"GroupName").text=name
        entries=ET.SubElement(item,"Files")
        for file in files:
            entry=ET.SubElement(entries,"File")
            ET.SubElement(entry,"FileName").text=Path(file).name
            ET.SubElement(entry,"FileType").text="2" if file.endswith('.s') else "1"
            ET.SubElement(entry,"FilePath").text='..\\'+file.replace('/','\\')
    group("Application", APP_SOURCES)
    group("CMSIS",["vendor/Device/arm/startup_stm32f103xe.s","vendor/Device/system_stm32f1xx.c"])
    group("STM32 HAL",['vendor/HAL/Src/'+p for p in HAL_SOURCES])
    # Update linker memory entries inherited from the 128KB/20KB RB template.
    for region in target.findall(".//OnChipMemories/*"):
        start=region.find("StartAddress"); size=region.find("Size")
        if start is not None and size is not None:
            if int(start.text,0)==0x20000000: size.text="0x10000"
            if int(start.text,0)==0x08000000: size.text="0x80000"
    mdk=ROOT/"MDK-ARM"; mdk.mkdir(exist_ok=True)
    ET.indent(tree,space="  ")
    tree.write(mdk/"ec_f103_hal.uvprojx",encoding="utf-8",xml_declaration=True)
    print(f"Prepared {len(manifest['files'])} official dependency files and Keil project.")


if __name__=="__main__": main()
