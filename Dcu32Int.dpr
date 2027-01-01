program Dcu32Int;

{$APPTYPE CONSOLE}

{$R *.res}

// Minimal console driver for the DCU32 parser (Alexei Hmelnov, CnWizards copy DCU32_110).
// Usage: Dcu32Int <file.dcu> <output.int> [-i] [-a]
//   -i  interface only
//   -a  show all tables (types, addresses, fixups, data blocks...)
// Exit code: 0 = ok, 1 = load failed, 2 = exception.

uses
  System.SysUtils,
  DCU_In in 'DCU_In.pas',
  DCU_Out in 'DCU_Out.pas',
  DCU32 in 'DCU32.pas',
  DCUTbl in 'DCUTbl.pas',
  DCP in 'DCP.pas',
  DCURecs in 'DCURecs.pas',
  FixUp in 'FixUp.pas',
  DasmDefs in 'DasmDefs.pas',
  DasmUtil in 'DAsmUtil.pas',
  DasmCF in 'DasmCF.pas',
  DasmX86 in 'DasmX86.pas',
  DasmOpT in 'DasmOpT.pas',
  DasmMSIL in 'DasmMSIL.pas',
  DasmProc in 'DasmProc.pas',
  InlineOp in 'InlineOp.pas',
  Win64SEH in 'Win64SEH.pas',
  op in 'op.pas';

var
  FN, OutFN: String;
  U: TUnit;
  i: Integer;
begin
  if ParamCount < 2 then begin
    Writeln('Usage: Dcu32Int <file.dcu> <output.int> [-i] [-a]');
    Halt(1);
  end;
  FN := ParamStr(1);
  OutFN := ParamStr(2);
  for i := 3 to ParamCount do begin
    if SameText(ParamStr(i), '-i') then
      InterfaceOnly := True
    else if SameText(ParamStr(i), '-a') then
      SetShowAll;
  end;
  try
    InitOut(OutFN);
    try
      U := GetDCUByName(FN, '', 0, False, dcuplWin32, 0);
      if U = nil then begin
        ReportExc('Unit not loaded: ' + AnsiString(FN));
        ExitCode := 1;
      end
      else
        U.Show;
    except
      on E: Exception do begin
        // Write the exception into the output so partial results stay usable
        ReportExc(AnsiString(Format('!!! %s: %s', [E.ClassName, E.Message])));
        ExitCode := 2;
      end;
    end;
    try
    finally
      FlushOut;
      FreeAndNil(Writer);
      FreeDCU;
    end;
  except
    on E: Exception do begin
      Writeln(ErrOutput, E.ClassName, ': ', E.Message);
      ExitCode := 2;
    end;
  end;
end.
