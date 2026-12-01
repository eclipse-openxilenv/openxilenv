# Functional Test Author Memory

Durable learnings for the `functional-test-author` skill. Keep entries short, verified, and cited (`path:line`). Remove entries that become outdated.

## Environment and setup

## Fixtures and cleanup conventions

## API and native-behavior pitfalls

- Blackboard property entries use `[Variables]` and serialize as type, unit, min/max, display width/precision, step type/value, conversion type/string, and `(red,green,blue)`; Python readback covers unit, limits, display format, and conversion (`Src/Blackboard/Blackboard.c:4006`, `python-api/openxilenv/xilEnv.py:2563`).

- `ContinueScheduler()` blocks (hits the 30 s pytest timeout) when the scheduler is already running; call it only after it was stopped.
- Misleading error returns: `GetVariType` on an unknown VID returns 0 (= BB_BYTE); `WrVariEnable/Disable` with an unknown process return 0; `SetVariUnit` with a too-long unit returns UNKNOWN_VARIABLE (`Src/Blackboard/Blackboard.c:1968`, `Src/Blackboard/Blackboard.c:2071`).
- `SetPhys` returns -2 when no conversion is set and -1 for an unknown VID (`Src/Blackboard/BlackboardAccess.c:1350`).

## Verified commands

- Run the focused import test with `.\.venv\Scripts\python.exe -m pytest test\functional\test_blackboard.py::test_import_vari_properties -q`.
