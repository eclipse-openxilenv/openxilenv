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

"""Functional tests for OpenXilEnv scheduler control."""


from pathlib import Path

from openxilenv.xilEnv import XilEnv

import pytest


def _restore_scheduler_state(xil: XilEnv, initial_scheduler_state: int) -> None:
    """
    Restore the scheduler to its state before the test and verify it.

    Args:
        xil (XilEnv): The XilEnv client.
        initial_scheduler_state (int): The scheduler state before the test (1 running, 0 stopped).
    """
    current_scheduler_state = xil.SchedulerRunning()
    if initial_scheduler_state == 1 and current_scheduler_state == 0:
        xil.ContinueScheduler()
    elif initial_scheduler_state == 0 and current_scheduler_state == 1:
        xil.StopScheduler()
    assert xil.SchedulerRunning() == initial_scheduler_state


def test_stop_and_resume_scheduler(owned_xil: tuple[XilEnv, str]) -> None:
    """
    Test stopping and resuming the scheduler.

    Args:
        owned_xil (tuple[XilEnv, str]): The XilEnv client and instance name.
    """
    xil, _ = owned_xil
    initial_scheduler_state = xil.SchedulerRunning()

    try:
        if xil.SchedulerRunning() == 0:
            xil.ContinueScheduler()
        assert xil.SchedulerRunning() == 1
        xil.StopScheduler()
        assert xil.SchedulerRunning() == 0
        xil.ContinueScheduler()
        assert xil.SchedulerRunning() == 1
    finally:
        _restore_scheduler_state(xil, initial_scheduler_state)


def test_advance_exact_number_of_cycles(owned_xil: tuple[XilEnv, str]) -> None:
    """
    Test advancing exact cycles.

    Args:
        owned_xil (tuple[XilEnv, str]): The XilEnv client and instance name.
    """
    xil, _ = owned_xil
    initial_scheduler_state = xil.SchedulerRunning()

    try:
        if xil.SchedulerRunning() == 1:
            xil.StopScheduler()
        assert xil.SchedulerRunning() == 0
        before = xil.readSignal("XilEnv.CycleCounter")
        xil.DoNextCyclesAndWait(3)
        after = xil.readSignal("XilEnv.CycleCounter")
        assert after - before == 3
        assert xil.SchedulerRunning() == 0
    finally:
        _restore_scheduler_state(xil, initial_scheduler_state)


@pytest.mark.parametrize("cycles", [0, -1])
def test_advance_invalid_number_of_cycles_does_not_change_state(
    owned_xil: tuple[XilEnv, str], cycles: int
) -> None:
    """
    Test that invalid cycle counts do not advance or restart the scheduler.

    Args:
        owned_xil (tuple[XilEnv, str]): The XilEnv client and instance name.
        cycles (int): A non-positive cycle count rejected by the scheduler.
    """
    xil, _ = owned_xil
    initial_scheduler_state = xil.SchedulerRunning()

    try:
        if xil.SchedulerRunning() == 1:
            xil.StopScheduler()
        assert xil.SchedulerRunning() == 0
        before = xil.readSignal("XilEnv.CycleCounter")
        xil.DoNextCyclesAndWait(cycles)
        after = xil.readSignal("XilEnv.CycleCounter")
        assert after == before
        assert xil.SchedulerRunning() == 0
    finally:
        _restore_scheduler_state(xil, initial_scheduler_state)


def test_scheduler_errors_for_repetition(owned_xil: tuple[XilEnv, str]) -> None:
    """
    Test scheduler errors for repeated stop/continue.

    Args:
        owned_xil (tuple[XilEnv, str]): The XilEnv client and instance name.
    """
    xil, _ = owned_xil
    initial_scheduler_state = xil.SchedulerRunning()

    try:
        if xil.SchedulerRunning() == 1:
            xil.StopScheduler()
        with pytest.raises(RuntimeError, match="already stopped"):
            xil.StopScheduler()
        assert xil.SchedulerRunning() == 0
        xil.ContinueScheduler()
        with pytest.raises(RuntimeError, match="already running"):
            xil.ContinueScheduler()
        assert xil.SchedulerRunning() == 1
    finally:
        _restore_scheduler_state(xil, initial_scheduler_state)


def test_wait_seconds_keeps_stopped_scheduler_stopped(owned_xil: tuple[XilEnv, str]) -> None:
    """
    Test that waitSeconds advances a stopped scheduler without raising or restarting it.

    Args:
        owned_xil (tuple[XilEnv, str]): The XilEnv client and instance name.
    """
    xil, _ = owned_xil
    initial_scheduler_state = xil.SchedulerRunning()

    try:
        if xil.SchedulerRunning() == 1:
            xil.StopScheduler()
        before = xil.readSignal("XilEnv.CycleCounter")
        xil.waitSeconds(0.05)
        assert xil.readSignal("XilEnv.CycleCounter") > before
        assert xil.SchedulerRunning() == 0
    finally:
        _restore_scheduler_state(xil, initial_scheduler_state)


def test_real_time_factor_switch_keeps_stopped_scheduler_stopped(owned_xil: tuple[XilEnv, str]) -> None:
    """
    Test that switching the real-time factor does not raise or restart a stopped scheduler.

    Args:
        owned_xil (tuple[XilEnv, str]): The XilEnv client and instance name.
    """
    xil, _ = owned_xil
    initial_scheduler_state = xil.SchedulerRunning()

    try:
        if xil.SchedulerRunning() == 1:
            xil.StopScheduler()
        xil.disableRealTimeFactorSwitch()
        assert xil.SchedulerRunning() == 0
        xil.enableRealTimeFactorSwitch()
        assert xil.SchedulerRunning() == 0
    finally:
        _restore_scheduler_state(xil, initial_scheduler_state)


def test_scheduler_errors_for_no_connection(xilEnv_installation_path: Path) -> None:
    """
    Test scheduler errors when not connected.

    Args:
        xilEnv_installation_path (Path): Path to XilEnv installation.
    """
    xil = XilEnv(xilEnv_installation_path)
    assert xil.SchedulerRunning() == -1
    with pytest.raises(RuntimeError, match="Not connected"):
        xil.StopScheduler()
    with pytest.raises(RuntimeError, match="Not connected"):
        xil.ContinueScheduler()
