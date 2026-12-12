#!/bin/sh
# Import + analyse the decrypted program (work/eboot/EBOOT.elf) in Ghidra, headless, with the PS3 scripts.
# usage: sh tools/re_ghidra.sh   -> project out/ghidra/mz23.gpr, log out/ghidra/*.log
P="$(cd "$(dirname "$0")/.." && pwd)"
export JAVA_HOME="/c/Users/Tim/Downloads/claude/Space Griffon/tools/ext/jdk-21.0.13+9"
G="$P/devtools/ghidra_12.1.4_PUBLIC/support/analyzeHeadless.bat"
S="$P/dl/ghidra_ps3/ghidra_scripts"
"$G" "$P/out/ghidra" mz23 -import "$P/work/eboot/EBOOT.elf" -processor PowerPC:BE:64:A2ALT-32addr -cspec default \
  -noanalysis -scriptPath "$S" -postScript AnalyzePs3Binary.java > "$P/out/ghidra/import.log" 2>&1
"$G" "$P/out/ghidra" mz23 -process EBOOT.elf -scriptPath "$S" -preScript Ps3DisableNoReturnDiscovery.java \
  -postScript DefinePS3Syscalls.java > "$P/out/ghidra/analyze.log" 2>&1
echo done
