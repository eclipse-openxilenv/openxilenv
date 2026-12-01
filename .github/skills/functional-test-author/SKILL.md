---
name: functional-test-author
description: "Write, add, or update focused pytest functional tests for the OpenXilEnv Python API. Use when asked to write, add, or update functional tests; analyzes the API and implementation as needed to choose accurate tests."
---

# Functional test author

Write focused functional tests for the OpenXilEnv Python API.

## Boundaries

- Analyze the relevant Python API methods and their implementation or native behavior before choosing test cases. Use existing fixtures and test conventions where appropriate.
- Implement only the most vital tests justified by the behavior you find, unless the user explicitly requests broader coverage. Use distinct test data that exposes mix-ups; do not assert on speed, battery behavior, or timing-sensitive simulation output.
- Each test must own the instance it talks to and close only what it started. Ensure cleanup runs even when assertions fail (`finally` or fixture teardown), and restore or remove any signals, variables, or scheduler state it changed.
- A missing required environment must cause a clear failure or explicit skip, never a silent pass.
- Do not edit the README or other documentation unless the user asks for documentation changes. Give new tests descriptive names; add docstrings only when their purpose is not clear from the name.
- Edit only requested existing tests and the new tests you write. Run only explicitly named existing tests and the new tests. Do not collect or run other tests as a baseline.
- Before making a major change to a previous version of a test (such as replacing its fixture, rewriting its assertions or setup, deleting it, or materially changing its scope), explain the proposed change and ask the user how to proceed. Wait for their decision. Small additions or necessary corrections that preserve intent do not require approval.
- Respect existing local changes; do not revert unrelated work, do not change production code without explicit authorization, and do not silently skip failing tests.
- Unless the user explicitly requests other changes, the only permitted non-test output is updates to the memory file described below.

## Memory

This skill's persistent memory is [memory.md](./memory.md) (`.github/skills/functional-test-author/memory.md`). It is the only file outside tests you may edit without asking.

- Read it at the start of every task and apply its entries, but verify an entry against the current source before relying on it for assertions; code may have changed.
- At the end of a task, add only durable, reusable learnings confirmed by source evidence or test execution: environment setup and blockers, fixture and cleanup conventions, API or native-behavior pitfalls, misleading return values, and verified pytest commands.
- Never record task status, test results, timestamps, temporary details, or anything sensitive (credentials, personal data, internal hostnames).
- Keep each entry to one or two lines under the matching heading, cite a source location where possible (`path:line`), and avoid duplicates. Update or remove entries you find to be wrong or outdated instead of adding contradicting ones.
- If nothing new and durable was learned, leave the file unchanged.

## Workflow

1. Read the memory file. Clarify the requested API behavior and any existing test files or cases to edit or run. Identify the smallest relevant API and implementation paths; consult related tests in `test/functional` if useful for conventions or context.
2. Confirm assumptions about environment dependencies and observable behavior using source evidence. Whenever the required environment permits, invoke the relevant API methods against a controlled setup and verify their observable effects independently; never treat a return value (for example, `0`) as proof that the operation succeeded. If direct execution is not possible, identify the blocker and verify expected behavior from the implementation or native code before selecting assertions. Then select a small set of high-value, deterministic scenarios with distinguishable test data. If a major change to an existing test is needed, pause and ask the user before editing.
3. Add the tests in the requested test file(s) or a clearly scoped new test file. Keep fixtures, data, and cleanup as local as practical; do not broaden the task into unrelated fixes. Before running each new or modified test, check it against every boundary above and revise it if needed.
4. Select tests by pytest node ID when running only added or updated cases, even if other tests are in the same file. Include any explicitly named existing tests in the required test run.
5. Run only the required tests. If collection, setup, or native code prevents execution, state the exact blocker and distinguish unrun, skipped, expected-failure, and passing cases.
6. Update the memory file with any new durable learnings, following the Memory rules.
7. Summarize the new cases, precisely which tests were run and their results, any remaining limitations, and any memory entries you added, changed, or removed.
