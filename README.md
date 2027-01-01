# Dcu32IntToPas: rebuilding a `.pas` from a `.dcu` (with AI help)

**This repository is only a thin console wrapper**, plus a few Python scripts and a guide to reconstructing lost Delphi source code from a `.dcu`, with or without an AI assistant with help of  **DCU32INT** by Alexei Hmelnov - the classic Delphi library for parsing `.dcu` files. Its up-to-date version, which supports current Delphi releases, is maintained in [CnWizards](https://github.com/cnpack/cnwizards) as `DCU32_110`.  The library itself is not included.

> **Compiler switches matter, twice:**
>
> 1. **Building this tool** requires the `I64` define, with overflow and range checking off. The `.dproj` sets all of this; if you call `dcc32` directly, pass `-DI64 -$Q- -$R-` yourself. See [section 2](#2-building-the-tool).
> 2. **Compiling your reconstructed unit** requires the same switches as the original (`$O`, `$W`, `$D`, `$L`, `$Y`, `$Q`, `$R` and others). With a wrong switch even perfectly correct source will not match. See [section 5](#5-finding-the-compiler-options).

**This is not a decompiler.** The tool prints a listing: declarations, disassembled code, and whatever metadata the compiler left behind. **The source is reconstructed by writing a candidate unit, compiling it with the same compiler and comparing the result with the original**:

```
 original.dcu --> Dcu32Int --> original.int ----+
                                                +--> compare --> fix the .pas --+
 candidate.pas --> dcc32/dcc64 --> new.dcu      |                               |
        ^                 \--> Dcu32Int --> new.int                             |
        +-----------------------------------------------------------------------+
```

The compiler acts as the judge. When it produces the same bytes from your source, your source is equivalent to the lost one. This is also why the method suits AI: a wrong guess is caught by the comparison.

With this workflow, whole units compiled with Delphi 12 (Win64) and Delphi 13 (Win32) were rebuilt so that the `.dcu` matched byte for byte, except for timestamps and a header hash.

> Use this on your own lost sources, or on code you have the right to analyse. Check the licence of any third-party `.dcu` first, and do not publish reconstructed code you do not own.

## 1. What you need

| Item | Notes |
|---|---|
| `Dcu32Int.dpr`, `.dproj`, `.res` | This repository. |
| `tools\*.py` | This repository; see [section 8](#8-helper-scripts). Python 3, standard library only. |
| `DCU32_110` sources | **Not included here.** Take them from the [CnWizards](https://github.com/cnpack/cnwizards) source tree: find the directory named `DCU32_110`. The older `DCU32` directory is a different version and will not work with this project. - https://github.com/cnpack/cnwizards/tree/master/Source/ThirdParty/DCU32_110 |
| Delphi to build the tool | Built with Delphi 13 Florence; Delphi 12 Athens works too. This can be a different version from the one that compiled your `.dcu`. |
| **The exact compiler that produced the original `.dcu`** | Same major version and, ideally, the same update. Without it you can still read listings, but you cannot verify anything. |
| The units the original used | Third-party libraries in the same version, as source or `.dcu`. |
| Optional: `objdump` (binutils) | Only for Win64 code, used by `showx.py`. Available in MSYS2, MinGW or WSL. |

The parser knows Delphi versions up to 13 Florence. `.dcu` files for mobile targets do not contain the machine code.

## 2. Building the tool

1. Copy the `DCU32_110` directory from CnWizards.
2. Put `Dcu32Int.dpr`, `Dcu32Int.dproj` and `Dcu32Int.res` **into that directory**, next to `DCU32.pas`. All paths in the project are relative to it.
3. Open the project and build it for **Win32**, or use the command line:

```bat
rem Delphi 13 = Studio\37.0, Delphi 12 = Studio\23.0
call "C:\Program Files (x86)\Embarcadero\Studio\37.0\bin\rsvars.bat"
msbuild Dcu32Int.dproj /t:Build /p:Config=Release /p:Platform=Win32
```

The result is `bin\Dcu32Int.exe`.

Things to watch:

- **The `I64` define is required** for Win64 units. It enables the x86/x64 disassembler. The `.dproj` already sets it; add `-DI64` if you call `dcc32` directly.
- Overflow and range checking must stay **off** for the parser sources. The project sets this.

## 3. Using the tool

```
Dcu32Int <file.dcu> <output.int> [-i] [-a]
```

| Switch | Meaning |
|---|---|
| *(none)* | Declarations and disassembled code. Use this for everyday work. |
| `-i` | Interface section only. A good first look. |
| `-a` | Everything: type and address tables, fixups, data blocks, file offsets, VMT, auxiliary values. Use this for the final details. |

Exit codes: `0` ok, `1` unit not loaded, `2` exception. On an exception the message is written into the output as `!!! ...` and the partial listing is kept.

Example:

```bat
Dcu32Int orig\MyUnit.dcu orig\MyUnit.int
Dcu32Int orig\MyUnit.dcu orig\MyUnit.all.int -a
```

## 4. Suggested layout

```
orig\      original .dcu files and their listings (read only!)
src\       reconstructed .pas files
bin\dcu\   rebuilt .dcu files
Host.dpr   minimal program that only uses the reconstructed units
build.bat  compile + dump, one command
```

A host program is enough; it does not have to do anything:

```pascal
program Host;

uses
  MyUnit in 'src\MyUnit.pas';

begin
end.
```

Build script, here for Delphi 12 Win32:

```bat
@echo off
cd /d "%~dp0"
set BDS=C:\Program Files (x86)\Embarcadero\Studio\23.0
if not exist bin\dcu mkdir bin\dcu
"%BDS%\bin\dcc32.exe" -B -Q -$O+ -$W- -$D- -$L+ -$Q- -$R- -$C+ ^
  -NSSystem;Winapi;System.Win;Data;Vcl ^
  -U"%BDS%\lib\win32\release" -I"%BDS%\include" ^
  -E"bin" -NU"bin\dcu" Host.dpr > bin\build.log
if errorlevel 1 exit /b 1
Dcu32Int.exe bin\dcu\MyUnit.dcu bin\MyUnit.int
Dcu32Int.exe bin\dcu\MyUnit.dcu bin\MyUnit.all.int -a
```

`-B` matters: always rebuild everything, otherwise you may compare a stale file. For Win64 use `dcc64.exe` and `lib\win64\release`. Delphi 13 is `Studio\37.0`.

Call the compiler directly rather than through a `.dproj` while searching for the right options. Nothing is then hidden in project settings.

## 5. Finding the compiler options

Get these right **before** polishing any code. With a wrong option every routine differs and you will chase ghosts.

| Option | What to look for in the original |
|---|---|
| `$O` optimization | Off: variables are constantly stored to and reloaded from the stack. On: they live in registers. |
| `$W` stack frames | On: even trivial routines start with `push ebp / mov ebp, esp`. |
| `$Q` overflow checks | Calls to `_IntOver` after arithmetic. |
| `$R` range checks | Calls to `_BoundErr` near array and string indexing. |
| `$I` I/O checks | Calls to `_IOTest` after file operations. |
| `$C` assertions | Visible only if the unit uses `Assert`. Otherwise it may be impossible to tell. |
| `$D` debug information | Line number table is present. |
| `$L` local symbols | Hard to see directly: names of local variables may be listed even with `$D- $L-`. Try both and compare the `-a` listings. |
| `$Y` symbol references | Symbol reference table is present. `$YD` records definitions only. |
| `$INLINE` | Small RTL or own routines are called instead of expanded, or the other way round. |
| `--codepage` | Non-ASCII string literals differ. |
| `-NS` | Unit names in `uses`; see below. |

Options can also be changed by directives inside the unit, so one routine may behave differently from the rest.

Two real combinations, as a starting point:

- Win32 release-style library: `-$O+ -$W- -$D- -$L+ --codepage:1254` with `{$INLINE OFF}` in the source
- Win32 debug build: `-$O- -$W+ -$D+ -$L+ -$YD -$Q+ -$R+`

## 6. What a `.dcu` reveals

More than you might expect:

- **Names of local variables and implementation routines.** In the Delphi 12 and 13 units examined here they were present even with `$D- $L-`. The `-a` listing also shows the register each local lives in, for example `local k: Integer {...=RCX}`.
- **Order of first use.** Imported symbols are listed in the order in which the source first used them, including `Exit`, `Break`, `Inc` or `SizeOf`. This is a strong hint about which construct the author wrote.
- **`uses` as typed.** `uses Sysutils;` resolved through `-NS` leaves a different trace than `uses System.SysUtils;`, including the letter case.
- **Source line count.** Stored in the file, so even the length of the `.pas` can be matched.
- **Line numbers (`$D+`).** Every statement has a line. A line is attributed by the token that *ended* the statement, so `Append(F)` followed by `else` on the next line is reported on the `else` line.
- **Declaration lines (`$YD`).** Lines of types, fields, methods and variables. You can restore even the layout of the interface, such as `A, B: Integer` on one line versus two.
- **Typed constant or initialized variable.** Distinguished in the `-a` listing.
- **Virtual or static call.** `CreateNew(AOwner)` goes through the VMT, `inherited CreateNew(AOwner)` does not.
- **Text after `{$ENDIF}`.** In some cases (a block with `{$ELSE}`) a remark such as `{$ENDIF XXX}` survives, shown as `///XXX`.

What is lost for good:

- comments and the contents of inactive `{$IFDEF}` branches
- constant expressions: `WM_USER + 100` is stored only as its value
- in units from older compilers, possibly the names of local and implementation-only identifiers (the DCU32INT documentation lists this as a limitation when debug information is off)
- the choice between spellings that compile the same, such as `Assigned(X)` and `X <> nil`

## 7. Comparing

Work from coarse to fine:

1. **Interface.** Compare the `-i` listings with any diff tool until types, fields, method order and visibility match.
2. **Code, routine by routine** (`cmpint.py`). Compares the code bytes of each procedure.
3. **Full `-a` listing** (`cmpfull.py`). Strips symbol indexes and addresses, then diffs. This shows import order, line numbers and missing references.
4. **Raw bytes of the `.dcu`** (`cmpbin.py`). The final check.

These header fields can differ even when everything else is right (offsets observed in Delphi 12/13):

| Offset | Content |
|---|---|
| `0x08` | DOS timestamp of the compilation |
| `0x0C` | Hash; its algorithm was not identified, and it can also be zero |
| `0x28` or `0x30` | Timestamp of the source file; set the file time of your `.pas` to the original value and it matches too |

Timestamps of other units can also be embedded, so a different RTL update shows up here too.

**Win64:** the built-in disassembler does not handle SSE instructions and some REX prefixes correctly, so floating-point code looks like garbage and some registers are named wrongly (`41 56` is listed as `PUSH RSI`, but it is `push r14`). The code bytes in the listing are right; only their decoding is not. Use `showx.py`, which cuts the bytes out of the `.dcu` and passes them to `objdump`.

## 8. Helper scripts

All scripts are in `tools\`. Run any of them without arguments to see its usage.

| Script | Purpose |
|---|---|
| `cmpint.py orig.int new.int [Proc]` | **The main one.** One line per routine with a verdict. With a routine name it prints the instruction diff. |
| `cmpfull.py orig.all.int new.all.int` | Diff of two `-a` listings with address and index noise removed. |
| `cmpbin.py orig.dcu new.dcu` | Differing byte regions of two `.dcu` files. |
| `showw.py file.int Proc` | Win32: compact code of one routine, without raw bytes. Saves a lot of AI context. |
| `cond.py file.int Proc` | Win32 with `$D+`: one output line per source line, showing only constants, strings and calls. Needs `showw.py` next to it. |
| `showx.py file.int file.dcu [Proc]` | Win64: correct disassembly through `objdump`. |
| `strs.py file.dcu` | String literals stored in the unit. Good for a first look and for web searches. |
| `layout.py draft.txt out.pas` | Places code on given line numbers: `@120` in the draft means "the next line must be line 120". |

Verdicts of `cmpint.py`:

| Verdict | Meaning |
|---|---|
| `BYTES` | Code bytes are identical. Done. |
| `INSTR` | Instructions look the same but the bytes differ. |
| `DIFF a/b (ratio r)` | Different code: number of instructions in each version and their similarity, where 1.00 means equal. |
| `ONLY IN ORIG` / `ONLY IN NEW` | The routine is missing on one side. |

`cond.py` often shows the shape of the source at a glance:

```
L113 call ParamStr ; '.' ; call ChangeFileExt
L115 #65001 ; call @AssignText ; call @_IOTest
L116 #1 ; call FileExists
L118 call @Append ; call @_IOTest
L119 call @RewritText ; call @_IOTest
```

This is `AssignFile(F, FileName, CP_UTF8)` followed by `if FileExists(FileName) then Append(F) else Rewrite(F)`.

The scripts parse the text of the listing with regular expressions. They were written for Delphi 12 and 13 units, so check the results if you use them on something much older.

## 9. Recognise the code? Search for it

Much of any code base is not original: ports of C libraries, textbook algorithms, snippets from forums. If a routine looks familiar, a few minutes of searching can save hours of reading assembly.

Good search terms survive compilation:

- string literals, especially error messages, even with their typos (`strs.py`)
- names of units, types, exported routines and local variables
- unusual numeric constants and lookup tables: CRC polynomials, hash seeds, magic numbers

### Example: SciMark2

One of the test units for this method was `FFT.dcu`, a Win64 unit without debug information. The listing contained these clues:

```
string:    'FFT: Data length is not a power of 2!: '
routines:  FFT_bitreverse, FFT_transform_internal, FFT_num_flops, int_log2
uses:      Array2D  (new_Array2D_double, Array2D_double_copy)
locals:    w_real, w_imag, theta, s, t, s2, wd_real, z1_imag
```

They point to **SciMark 2.0**, the numerical benchmark published by NIST (<https://math.nist.gov/scimark2/>), and its C files `FFT.c` and `array.c`. The unit is a Pascal port of them. With the algorithm known, the Win64 floating-point code no longer has to be understood from scratch. What is left is to find out *how the author wrote it in Pascal*: `for` or `while`, `Inc(j, k)` or `j := j + k`, the order of the operands.

Both units were rebuilt so that the whole `.dcu` is identical except for the compilation time and the header hash:

```
> python tools\cmpint.py orig\FFT.int bin\FFT.int
FFT_bitreverse                                BYTES
FFT_inverse                                   BYTES
FFT_num_flops                                 BYTES
FFT_transform                                 BYTES
FFT_transform_internal                        BYTES
int_log2                                      BYTES

> python tools\cmpbin.py orig\FFT.dcu bin\dcu\FFT.dcu
size 4344 / 4344, differing regions: 2
  replace $8..$A / $8..$A      (compilation time)
  replace $C..$10 / $C..$10    (hash)
```

**The source you find is a hint, not the answer.** The same unit shows why. In C, `exit(1)` ends the whole program. The Pascal port contains `Exit(1)`, which only returns 1 from the function. A reconstruction translated "correctly" from the C original would use `Halt(1)` and would not match. Always let the comparison decide, and check the licence of whatever you find.

## 10. Doing it with an AI assistant

Use an assistant that can **run the compiler itself** and read files. Pasting listings into a chat window works for one routine, not for a unit. A loop of edit, build, dump and compare with no human in between makes the biggest difference.

### Starter prompt

```text
Reconstruct the Delphi unit orig\MyUnit.dcu as src\MyUnit.pas.

Compiler: Delphi 12, dcc32, Win32. build.bat compiles Host.dpr and writes
listings of the rebuilt unit to bin\. The original listings are in orig\:
MyUnit.int (code) and MyUnit.all.int (all tables). Never modify orig\.
Helper scripts are in tools\; run them without arguments for usage.

Work in this order:
1. Write a complete interface. Stub the bodies until the unit compiles.
2. Determine the compiler options from the code before refining anything.
3. List strings, names and unusual constants. If they point to a known
   public source, tell me what it is and use it only as a hint.
4. Reconstruct routines one by one, smallest first. Build and run
   cmpint.py after every change.
5. Then match the import order, line numbers and the remaining tables.

Rules:
- The compiler output is the only proof. Never claim a match you have not
  measured.
- Do not use asm blocks or hard-coded bytes to force a match.
- The listing decides, not a public source or your memory of one. Mark
  anything that cannot be proven from the .dcu with a comment.
- Keep notes of every finding in NOTES.md and read them at the start.

After each round report: routines identical / different / missing.
```

### Tricks that helped

- **Give it a clear score.** The short table from `cmpint.py` is a far better progress signal than a raw diff.
- **Feed it compact listings.** Listings are huge: a 16 KB source file produced a 300 KB listing. Use `showw.py` and `cond.py` on one routine at a time.
- **Let it extend the tools.** Most of these scripts were written along the way. If a unit uses one record everywhere, ask for a filter that replaces `[EAX+16]` with the field name.
- **Ask it what the code reminds it of.** Models are good at recognising known algorithms and libraries. Then look up the real source instead of trusting the model's recollection of it.
- **Small routines first.** They settle the compiler options and the author's style, which you then reuse in the large ones.
- **One change at a time.** Otherwise you cannot tell which edit changed the code.
- **Run experiments.** When unsure whether the author wrote `for`, `while` or `repeat`, or `case` versus `if`, compile every variant and look at the bytes.
- **When only registers or the order of instructions differ**, the logic is usually right. Try the order of local variable declarations, an extra temporary variable, swapped operands, `with`, or `Exit` versus nested `if`.
- **When a call is missing or extra**, check inlining, hidden string temporaries, `const` parameters and implicit `try..finally` blocks.
- **Use the line table as a skeleton.** With `$D+`, ask for a draft with `@120` markers and let `layout.py` fill in the blank lines.
- **Beware of memory.** If the unit comes from a public library, the model may recall the original. That can help, but it may be another version, and the recalled comments and `{$IFDEF}` branches are not evidence from your `.dcu`.
- **Keep a notes file.** Long sessions lose context. Options, known quirks and the status of each routine belong in a file, not in the chat.
- **Decide when to stop.** Identical code bytes are enough for a working, maintainable source. Matching the complete `.dcu` is mostly sport, although it also proves the declarations.

### Typical mistakes

- refining code while a compiler option is still wrong
- comparing against a stale `.dcu` after a failed build; always check the exit code
- using a different compiler update or a different version of a third-party library
- accepting "functionally equivalent" from the AI without a byte comparison

After a match, rename the meaningless identifiers, add comments and compile again. Names of locals do not affect the generated code, so the code comparison still protects you.

## Credits and licence

- The console driver, the helper scripts and this guide are released under the **MIT License**; see [LICENSE](LICENSE). This does not cover the DCU32 parser, which is not part of this repository.
- The DCU32INT parser is the work of **Alexei Hmelnov** (<http://hmelnov.icc.ru/DCU/>). It has its own permissive licence, found in the header of `DCU32.pas`; keep that notice if you redistribute the sources.
- The `DCU32_110` version is maintained in [CnWizards](https://github.com/cnpack/cnwizards) by the CnPack team.
- This repository contains only the console driver, the helper scripts and this guide. It is not affiliated with either project or with Embarcadero.
