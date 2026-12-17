# Copyright (c) 2024 Contributors to the Eclipse Foundation
#
# This program and the accompanying materials are made available under the
# terms of the Apache License, Version 2.0 which is available at
# https://www.apache.org/licenses/LICENSE-2.0.
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
# License for the specific language governing permissions and limitations
# under the License.
#
# SPDX-License-Identifier: Apache-2.0

"""Helpers for stopping XilEnv processes before temporary directories are removed."""

import subprocess
import time
from typing import Optional
from typing import Generator
from uuid import uuid4
from contextlib import contextmanager
from openxilenv.xilEnv import XilEnv
from test.functional.enums import ErrorCode, DataType

@contextmanager
def temporary_variable(
    xil: XilEnv,
    variable_name: str | None = None,
) -> Generator[tuple[str, int], None, None]:
    """Create a temporary variable, yield it and remove it when finished.

    Any "trace" of the created variable (additional attachments) will be cleaned up.

    Args:
        xil (XilEnv): The XilEnv client.
        variable_name (str | None): Optional variable name.

    Yields:
        tuple[str, int]: The variable name and ID.
    """
    if variable_name is None:
        variable_name = f"TemporaryVariable.{uuid4().hex}"
    variable_id = xil.AddVari(variable_name, DataType.BB_DOUBLE, "test")
    assert variable_id > 0, f"Failed to add {variable_name}"
    try:
        yield variable_name, variable_id
    finally:
        remaining = xil.RemoveVari(variable_id)
        if remaining != ErrorCode.UNKNOWN_VARIABLE:
            while remaining > 0:
                next_remaining = xil.RemoveVari(variable_id)
                assert 0 <= next_remaining < remaining
                remaining = next_remaining
            assert remaining == 0


def ensure_process_stopped(process: Optional[subprocess.Popen], timeout: float = 10.0) -> None:
    """Make sure a process has exited, terminating and then killing it if necessary.

    Args:
        process: Process to stop; None or an already exited process is ignored.
        timeout: Seconds to wait after terminate before killing.
    """
    if process is None or process.poll() is not None:
        return
    try:
        process.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        process.terminate()
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def wait_for_variable(xil, variable_id: int, value: float, description: str,
                      timeout: float = 10.0) -> None:
    """Poll a blackboard variable until it has the expected value.

    Args:
        xil: The XilEnv client.
        variable_id: Id of the variable to poll.
        value: Value to wait for.
        description: What is being waited for, used in the timeout message.
        timeout: Seconds to wait before failing.
    """
    deadline = time.monotonic() + timeout
    while xil.Get(variable_id) != value:
        assert time.monotonic() < deadline, f"Timeout waiting for {description}"
        time.sleep(0.01)
