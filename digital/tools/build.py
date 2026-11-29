"""Build and test the host control core; optionally cross-build STM32 HAL firmware.
Usage: python digital/tools/build.py [--firmware] [--keil]
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Path(__file__).resolve().parent))
from setup_project import APP_SOURCES, HAL_SOURCES


def run(command,**kwargs):
    result=subprocess.run([str(x) for x in command],cwd=ROOT,capture_output=True,text=True,
                          errors="replace",timeout=180,
                          creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),**kwargs)
    if result.stdout.strip(): print(result.stdout.strip(),flush=True)
    if result.stderr.strip(): print(result.stderr.strip(),flush=True)
    if result.returncode: raise SystemExit(f"Failed ({result.returncode}): {command[0]}")
    return result.stdout


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--firmware",action="store_true")
    parser.add_argument("--keil",action="store_true")
    args=parser.parse_args()
    out=ROOT/"build"; out.mkdir(exist_ok=True)
    gcc=shutil.which("gcc")
    if not gcc: raise SystemExit("Host GCC is required for the native tests.")
    exe=out/("test_control.exe" if os.name=='nt' else "test_control")
    run([gcc,"-std=c99","-Wall","-Wextra","-Werror","-pedantic","-O2","-Icore",
         "core/ec_control.c","tests/test_control.c","-o",exe])
    output=run([exe])
    lcd_exe=out/("test_lcd_dashboard.exe" if os.name=='nt' else "test_lcd_dashboard")
    run([gcc,"-std=c99","-Wall","-Wextra","-Werror","-pedantic","-O2","-Icore",
         "core/ec_control.c","core/lcd_dashboard.c","tests/test_lcd_dashboard.c","-o",lcd_exe])
    output += run([lcd_exe])
    vision_exe=out/("test_vision_input.exe" if os.name=='nt' else "test_vision_input")
    run([gcc,"-std=c99","-Wall","-Wextra","-Werror","-pedantic","-O2","-Icore",
         "core/ec_vision_input.c","tests/test_vision_input.c","-o",vision_exe])
    output += run([vision_exe])
    dpll_exe=out/("test_dpll.exe" if os.name=='nt' else "test_dpll")
    run([gcc,"-std=c99","-Wall","-Wextra","-Werror","-pedantic","-O2",
         "-DDPLL_HOST_TEST","-Ifirmware","firmware/dpll.c","tests/test_dpll.c","-lm","-o",dpll_exe])
    output += run([dpll_exe])
    (out/"host_test_results.txt").write_text(output,encoding='utf-8')
    if args.firmware:
        if not (ROOT/"vendor/manifest.json").exists():
            raise SystemExit("Run setup_project.py to prepare official HAL dependencies.")
        arm=shutil.which("arm-none-eabi-gcc")
        if not arm: raise SystemExit("arm-none-eabi-gcc not found")
        includes=["core","firmware","vendor/HAL/Inc","vendor/CMSIS/Include","vendor/Device/Include"]
        common=["-mcpu=cortex-m3","-mthumb","-Os","-g3","-ffunction-sections","-fdata-sections",
                "-DSTM32F103xE","-DUSE_HAL_DRIVER"]
        common += ['-I'+p for p in includes]
        sources=APP_SOURCES+["vendor/Device/system_stm32f1xx.c"]+['vendor/HAL/Src/'+p for p in HAL_SOURCES]
        objects=[]
        for source in sources:
            obj=out/(Path(source).stem+'.o')
            run([arm,*common,"-std=c99","-Wall","-Wextra","-Werror","-c",source,"-o",obj])
            objects.append(obj)
        startup=out/"startup.o"
        run([arm,*common,"-c","vendor/Device/gcc/startup_stm32f103xe.s","-o",startup])
        elf=out/"ec_f103_hal.elf"
        run([arm,*common,*objects,startup,"--specs=nano.specs","--specs=nosys.specs",
             "-Tfirmware/stm32f103ve.ld","-Wl,--gc-sections","-Wl,-Map="+str(out/"ec_f103_hal.map"),
             "-o",elf])
        for fmt,suffix in [("ihex","hex"),("binary","bin")]:
            run([str(Path(arm).with_name('arm-none-eabi-objcopy.exe' if os.name=='nt' else 'arm-none-eabi-objcopy')),
                 '-O',fmt,elf,out/('ec_f103_hal.'+suffix)])
        size=run([str(Path(arm).with_name('arm-none-eabi-size.exe' if os.name=='nt' else 'arm-none-eabi-size')),elf])
        (out/"firmware_size.txt").write_text(size,encoding='utf-8')
    if args.keil:
        uv=os.environ.get('KEIL_UV4','E:/program/Keil5/core/UV4/UV4.exe')
        log=out/"keil_build.log"
        result=subprocess.run([uv,"-b",str(ROOT/"MDK-ARM/ec_f103_hal.uvprojx"),
                               "-t","F103_Guide_HAL","-o",str(log)],
                              cwd=ROOT,capture_output=True,timeout=180,
                              creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        content=log.read_text(encoding='utf-8',errors='replace') if log.exists() else repr(result.stderr)
        print(content)
        if result.returncode not in (0,1) or '0 Error(s)' not in content:
            raise SystemExit(f"Keil build failed ({result.returncode})")
    print("Requested build and test steps completed.")


if __name__=='__main__': main()
