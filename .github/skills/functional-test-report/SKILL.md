---
name: functional-test-report
description: "Run the OpenXilEnv functional tests the same way as the CI workflow (.github/workflows/build.yml) and write a self-contained HTML test report under reports/. Use when asked to create, generate, or write a report for a test run, or to run tests with a report."
---

# Functional test report

Runs the pytest suite the same way as the **Test OpenXilEnv installation** step in `.github/workflows/build.yml` and saves a self-contained pytest-html report.

## 1. Choose the scope

Unless the user has already said, ask which tests to include. Do not run anything until they choose:

- **Changed cases**: only the test cases added or updated in this task. Select them by pytest node ID, even if other tests are in the same file.
- **All functional tests**: the whole suite, as in CI (`pytest -vv -n 1` with no selection).
- **Named tests**: specific files or cases the user names, for example the blackboard tests. Confirm the exact selection before running.

Choosing a scope authorizes running those tests, even ones that were not edited.

## 2. Choose the destination

- Changed cases or all functional tests: `reports/functional/functional-YYYYMMDD-HHMMSS.html`.
- Named subset: reuse a matching existing folder under `reports/` and use its name as the filename prefix, for example `reports/blackboard/blackboard-YYYYMMDD-HHMMSS.html`. If no existing folder matches, confirm a lowercase, hyphenated scope name with the user instead of inventing one.
- Use local date and time. Never overwrite or delete existing reports. The script adds a numeric suffix if the name is taken.

## 3. Run

From the repository root on Windows:

```powershell
.\.github\skills\functional-test-report\scripts\run-report.ps1 -Scope <scope> [-Tests "<node-id-or-path>,<node-id-or-path>"] [-InstallationPath <path>] [-SkipInstall]
```

Pass several tests as one comma-separated string.

The script mirrors the CI steps:

1. Sets `OPENXILENV_INSTALLATION_PATH`. It uses `-InstallationPath`, then the existing environment variable, then the `conftest.py` fallback `<source>/../../tools/openxilenv`. It fails if none of these exists.
2. Creates `.venv` if missing, then installs pip, `requirements.txt` and `./python-api`, as in CI. It also installs `pytest-html` into the venv only; `pytest-html` is not added to `requirements.txt`.
3. Runs `pytest -vv -n 1 [selection]` with `--html=<report> --self-contained-html --log-level=DEBUG -p html_duration_ms`. The plugin `scripts/html_duration_ms.py` makes the report show every duration, including the total, in milliseconds.
4. Prints `REPORT: <path>` and `PYTEST_EXIT_CODE: <code>`, and exits with pytest's exit code.

Native commands (pip, pytest) run so that stderr output, such as the harmless setuptools warning about the missing `python-api\Readme.md`, never aborts the script; only exit codes count. Call the script directly. Do not wrap it in extra output redirection, and do not start a second run because a warning appeared.

The report contains:

- A summary of passed, failed, skipped, xfailed and error counts.
- The duration of each test, in milliseconds.
- The captured stdout, stderr and log output of each test.
- Environment info: OS, Python version, packages and plugins, and the OpenXilEnv installation path.
- The reason for each skip and xfail.

Do not add Git information or the pytest command to the report.

Use `-SkipInstall` only when the venv was set up earlier in the same session. Do not build or install OpenXilEnv itself (the CMake/Ninja steps in CI) unless the user asks. If the installation is missing, report that instead.

On Linux, follow the `linux-build` test step of `build.yml` with the same pytest-html flags: `source .venv/bin/activate`, then `python3 -m pytest -vv -n 1 [selection] --html=<report> --self-contained-html`.

## 4. Report back

- Give the report path and the counts of passed, failed, skipped, xfailed and errors, taken from the pytest output.
- Name every failure and error with a one-line cause. List every skip or xfail with its reason.
- If collection, setup or native code prevented execution, state the exact blocker. Keep unrun, skipped, expected-failure and passing cases clearly separate. Never present a blocked run as passing.
- Do not rerun tests the report already covers. Run any remaining tests the task requires separately, without a report.
