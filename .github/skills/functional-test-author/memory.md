# Functional Test Author Memory

Durable learnings for the `functional-test-author` skill. Keep entries short, verified, and cited (`path:line`). Remove entries that become outdated.

## Environment and setup

## Fixtures and cleanup conventions

## API and native-behavior pitfalls

- Blackboard property entries use `[Variables]` and serialize as type, unit, min/max, display width/precision, step type/value, conversion type/string, and `(red,green,blue)`; Python readback covers unit, limits, display format, and conversion (`Src/Blackboard/Blackboard.c:4006`, `python-api/openxilenv/xilEnv.py:2563`).

- `StopScheduler()`/`ContinueScheduler()` raise `RuntimeError` when not connected or the scheduler is already in the target state; check `SchedulerRunning()` first and restore both directions in `finally` (`python-api/openxilenv/xilEnv.py:1345`).
- Misleading error returns: `GetVariType` on an unknown VID returns 0 (= BB_BYTE); `WrVariEnable/Disable` with an unknown process return 0; `SetVariUnit` with a too-long unit returns UNKNOWN_VARIABLE (`Src/Blackboard/Blackboard.c:1968`, `Src/Blackboard/Blackboard.c:2071`).
- `SetPhys` returns -2 when no conversion is set and -1 for an unknown VID (`Src/Blackboard/BlackboardAccess.c:1350`).
- `DoNextCyclesAndWait` rejects non-positive cycle counts without advancing the cycle counter; its Python wrapper exposes no failure return (`src/RpcInterface/RpcServerFuncSched.c:330`, `python-api/openxilenv/xilEnv.py:1646`).

- Internal-process lifecycle tests can verify start/stop through `XilEnv.Script` (`Running`/`Stop`), `XilEnv.TraceRecorder` (`Rec`/`Sleep`), `XilEnv.StimulusPlayer` (`Play`/`Sleep`), `XilEnv.EquationCalculator` (`Active`/`Sleep`), and `XilEnv.Generator` (`Play`/`Sleep`) (`Src/Script/Script.cpp:50`, `Src/TraceRecorder/TraceRecorder.c:722`, `Src/StimulusPlayer/StimulusPlayer.c:424`, `Src/Equations/EquationsSingle.c:148`, `Src/Ramps/RampsSplitExecute.c:362`). State flags alone are weak evidence; also assert the driven/recorded values.
- `StopGenerator()` on an idle generator makes XilEnv crash when the next ramp plays; only stop a generator that is not `Sleep` (`Src/RpcInterface/RpcServerFuncInternalProcesses.c:242`, `Src/Ramps/RampsSingle.c:98`).
- `WaitUntil` returns the remaining cycles: 0 on timeout, -1 when the connection is lost; assert `> 0` (`Src/RpcInterface/RpcServerFuncSched.c:522`).
- Internal processes (e.g. Script) keep their blackboard attachment after being stopped, so `RemoveVari` loops stop decreasing at their count.
- Text (`.dat`) stimulus files: comment line, `FORMAT`, name, sample period, tab-separated `sample time <vars>`, `[units]`, `DATA`, rows (`Src/StimulusPlayer/StimulusReadDatFile.c:107`).

## Verified commands

- Run the focused import test with `.\.venv\Scripts\python.exe -m pytest test\functional\test_blackboard.py::test_import_vari_properties -q`.
- Run skip-marked tests for diagnosis without editing them via `-p no:skipping`.
