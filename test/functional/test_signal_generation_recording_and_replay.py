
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

"""
Functional tests for signal generation, recording and replay in openxilenv.

This module contains pytest-based tests for starting and stopping scripts, equations, the
generator, the recorder and the stimulus player using text (dat) files via the OpenXilEnv
Python API.
"""

from contextlib import contextmanager
from pathlib import Path
from typing import Generator
from uuid import uuid4
from openxilenv.xilEnv import XilEnv
from test.functional.enums import DataType, ErrorCode

import pytest

@contextmanager
def _temporary_variable(xil: XilEnv, prefix: str) -> Generator[tuple[str, int], None, None]:
    """
    Create a uniquely named double variable and release this client's attachments afterwards.

    Internal processes (e.g. Script) keep their own attachment after being stopped, so the
    variable is only released as far as the RPC client is concerned. The shared
    `helper_methods.temporary_variable` asserts a full release and therefore cannot be used here.

    Args:
        xil (XilEnv): The XilEnv RPC interface.
        prefix (str): The prefix for the generated variable name.

    Yields:
        tuple[str, int]: The generated variable name and ID.
    """
    name = f"InternalProcessTest.{prefix}.{uuid4().hex}"
    vid = xil.AddVari(name, DataType.BB_DOUBLE, "")
    assert vid > 0, f"Could not create {name}"
    try:
        yield name, vid
    finally:
        remaining = xil.RemoveVari(vid)
        while remaining > 0:
            next_remaining = xil.RemoveVari(vid)
            if next_remaining == ErrorCode.UNKNOWN_VARIABLE or next_remaining >= remaining:
                break
            remaining = next_remaining
        # no assert here: a positive count means an internal process still holds its own attachment


def _wait_until(xil: XilEnv, expression: str, cycles: int, description: str) -> None:
    """
    Wait until an equation becomes true.

    WaitUntil returns the remaining cycles, with 0 indicating a timeout.

    Args:
        xil (XilEnv): The XilEnv RPC interface.
        expression (str): The equation to wait for.
        cycles (int): The maximum number of cycles to wait.
        description (str): A description used in the timeout assertion.
    """
    assert xil.WaitUntil(expression, cycles) > 0, f"Timeout waiting for {description}"


def _wait_for_state(xil: XilEnv, process: str, state: str, cycles: int = 500) -> None:
    """
    Wait until a process reaches a state.

    Args:
        xil (XilEnv): The XilEnv RPC interface.
        process (str): The process whose state should be checked.
        state (str): The expected process state.
        cycles (int): The maximum number of cycles to wait.
    """
    _wait_until(
        xil,
        f"XilEnv.{process} == enum(XilEnv.{process}@{state})",
        cycles,
        f"XilEnv.{process} to become {state}",
    )


def _is_sleeping(xil: XilEnv, process: str) -> bool:
    """
    Check whether a process is in the Sleep state.

    Args:
        xil (XilEnv): The XilEnv RPC interface.
        process (str): The process whose state should be checked.

    Returns:
        bool: Whether the process is sleeping.
    """
    return xil.Equ(f"XilEnv.{process} == enum(XilEnv.{process}@Sleep)") == 1


def _assert_frozen(xil: XilEnv, vid: int, cycles: int = 20) -> float:
    """
    Assert that a variable no longer changes over the given number of cycles.

    Args:
        xil (XilEnv): The XilEnv RPC interface.
        vid (int): The variable ID to check.
        cycles (int): The number of cycles over which the value must remain unchanged.

    Returns:
        float: The value observed before waiting.
    """
    value = xil.Get(vid)
    xil.WaitUntil("0", cycles)
    assert xil.Get(vid) == value, "Variable still changes after the process was stopped"
    return value


def _write_stimulus_file(path: Path, signal_name: str, values: list[float]) -> None:
    """
    Write a text (dat) stimulus file with one sample per 10 ms cycle.

    Args:
        path (Path): The path of the stimulus file to write.
        signal_name (str): The signal name in the stimulus file.
        values (list[float]): The signal values to write.
    """
    rows = "".join(f"{i}\t{i * 0.01:.4f}\t{v}\t\n" for i, v in enumerate(values))
    path.write_text(
        "pytest stimulus\n"
        "FORMAT\n"
        "pytest\n"
        "0.010000\n"
        f"sample\ttime\t{signal_name}\t\n"
        "[count]\t[s]\t[]\t\n"
        "DATA\n" + rows,
        encoding="ascii",
    )


def _write_player_config(path: Path, stimulus_file: Path, signal_name: str) -> None:
    """
    Write a stimulus player configuration file.

    Args:
        path (Path): The path of the configuration file to write.
        stimulus_file (Path): The stimulus file to play.
        signal_name (str): The signal to play.
    """
    path.write_text(
        "HDPLAYER_CONFIG_FILE\n"
        f"HDPLAYER_FILE {stimulus_file}\n"
        "STARTVARLIST\n"
        f"  VARIABLE {signal_name}\n"
        "ENDVARLIST\n",
        encoding="ascii",
    )


def _read_recorded_column(path: Path, signal_name: str) -> list[float]:
    """
    Return all recorded values of one signal from a text (dat) recording.

    Args:
        path (Path): The path of the recording file to read.
        signal_name (str): The signal whose values should be returned.

    Returns:
        list[float]: The recorded signal values.
    """
    lines = path.read_text(encoding="ascii").splitlines()
    names = lines[4].split("\t")
    column = names.index(signal_name)
    data_start = lines.index("DATA") + 1
    return [float(line.split("\t")[column]) for line in lines[data_start:] if line.strip()]


def test_start_and_stop_script(owned_xil: tuple[XilEnv, str], tmp_path: Path) -> None:
    """
    Test starting a cyclic script and stopping it while it is still looping.

    Args:
        owned_xil (tuple[XilEnv, str]): The XilEnv client and instance name.
        tmp_path (Path): The temporary directory for the script file.
    """
    xil, _ = owned_xil
    with _temporary_variable(xil, "ScriptCounter") as (counter, counter_id):
        xil.Set(counter_id, 0)
        script_file = tmp_path / "endless_counter.scr"
        script_file.write_text(
            "WHILE (1)\n"
            f"    SET_BBVARI({counter} = {counter} + 1)\n"
            "    DELAY (1)\n"
            "ENDWHILE\n",
            encoding="ascii",
        )
        try:
            assert xil.StartScript(str(script_file)) == 0
            _wait_for_state(xil, "Script", "Running")
            _wait_until(xil, f"{counter} >= 10", 500, "the script to count")
        finally:
            assert xil.StopScript() == 0
        # an endless script can only end through StopScript; a natural end would report "Ready"
        _wait_for_state(xil, "Script", "Stop")
        _assert_frozen(xil, counter_id)


def test_start_and_stop_equations(owned_xil: tuple[XilEnv, str], tmp_path: Path) -> None:
    """
    Test starting equations that calculate every cycle and stopping the calculation.

    Args:
        owned_xil (tuple[XilEnv, str]): The XilEnv client and instance name.
        tmp_path (Path): The temporary directory for the equation file.
    """
    xil, _ = owned_xil
    with _temporary_variable(xil, "EquationCounter") as (counter, counter_id):
        xil.Set(counter_id, 0)
        equation_file = tmp_path / "counter.equ"
        equation_file.write_text(f"{counter} = {counter} + 1;\n", encoding="ascii")
        try:
            assert xil.StartEquations(str(equation_file)) == 0
            _wait_for_state(xil, "EquationCalculator", "Active")
            _wait_until(xil, f"{counter} >= 10", 500, "the equation to count")
        finally:
            assert xil.StopEquations() == 0
        _wait_for_state(xil, "EquationCalculator", "Sleep")
        _assert_frozen(xil, counter_id)


def test_generator_runs_ramp_to_end(owned_xil: tuple[XilEnv, str], tmp_path: Path) -> None:
    """
    Test that StartGenerator drives a ramp to its final point and returns to Sleep.

    Args:
        owned_xil (tuple[XilEnv, str]): The XilEnv client and instance name.
        tmp_path (Path): The temporary directory for the generator file.
    """
    xil, _ = owned_xil
    with _temporary_variable(xil, "GeneratorRamp") as (signal, signal_id):
        xil.Set(signal_id, -1)
        generator_file = tmp_path / "short_ramp.gen"
        generator_file.write_text(f"RAMPE {signal} 0/0 250/0.5\n", encoding="ascii")
        try:
            assert xil.StartGenerator(str(generator_file)) == 0
            _wait_for_state(xil, "Generator", "Play")
            _wait_for_state(xil, "Generator", "Sleep")
        finally:
            # StopGenerator on an idle generator crashes XilEnv at the next ramp start
            if not _is_sleeping(xil, "Generator"):
                xil.StopGenerator()
        assert xil.Get(signal_id) == 250


def test_stop_generator_interrupts_ramp(owned_xil: tuple[XilEnv, str], tmp_path: Path) -> None:
    """
    Test that StopGenerator stops a running ramp before it reaches its end.

    Args:
        owned_xil (tuple[XilEnv, str]): The XilEnv client and instance name.
        tmp_path (Path): The temporary directory for the generator file.
    """
    xil, _ = owned_xil
    with _temporary_variable(xil, "GeneratorStop") as (signal, signal_id):
        xil.Set(signal_id, 0)
        generator_file = tmp_path / "long_ramp.gen"
        generator_file.write_text(f"RAMPE {signal} 0/0 1000000/1000\n", encoding="ascii")
        try:
            assert xil.StartGenerator(str(generator_file)) == 0
            _wait_until(xil, f"{signal} > 0", 500, "the ramp to start")
        finally:
            assert xil.StopGenerator() == 0
        _wait_for_state(xil, "Generator", "Sleep")
        stopped_value = _assert_frozen(xil, signal_id)
        assert 0 < stopped_value < 1000000


def test_start_and_stop_recorder(owned_xil: tuple[XilEnv, str], tmp_path: Path) -> None:
    """
    Test recording live values each cycle and stopping the recorder.

    Args:
        owned_xil (tuple[XilEnv, str]): The XilEnv client and instance name.
        tmp_path (Path): The temporary directory for the recorder files.
    """
    xil, _ = owned_xil
    with _temporary_variable(xil, "Recorded") as (signal, signal_id):
        recording = tmp_path / "recording.dat"
        config_file = tmp_path / "recorder.cfg"
        config_file.write_text(
            "HDRECORDER_CONFIG_FILE\n"
            f"HDRECORDER_FILE {recording}\n"
            "HDRECORDER_SAMPLERATE = 1\n"
            "HDRECORDER_SAMPLELENGTH = 100000\n"
            "TEXT_FORMAT\n"
            "STARTVARLIST\n"
            f"  VARIABLE {signal}\n"
            "ENDVARLIST\n",
            encoding="ascii",
        )
        xil.Set(signal_id, 1.5)
        try:
            assert xil.StartRecorder(str(config_file)) == 0
            _wait_for_state(xil, "TraceRecorder", "Rec")
            xil.WaitUntil("0", 10)
            xil.Set(signal_id, 2.75)
            xil.WaitUntil("0", 10)
        finally:
            assert xil.StopRecorder() == 0
        _wait_for_state(xil, "TraceRecorder", "Sleep")

        values = _read_recorded_column(recording, signal)
        assert values.index(1.5) < values.index(2.75)
        assert set(values) == {1.5, 2.75}

        xil.Set(signal_id, 9.0)
        xil.WaitUntil("0", 10)
        assert _read_recorded_column(recording, signal) == values


def test_player_replays_stimulus_to_end(owned_xil: tuple[XilEnv, str], tmp_path: Path) -> None:
    """
    Test that StartPlayer writes stimulus samples and returns to Sleep at file end.

    Args:
        owned_xil (tuple[XilEnv, str]): The XilEnv client and instance name.
        tmp_path (Path): The temporary directory for the player files.
    """
    xil, _ = owned_xil
    with _temporary_variable(xil, "Played") as (signal, signal_id):
        stimulus_file = tmp_path / "stimulus.dat"
        _write_stimulus_file(stimulus_file, signal, [11.0, 22.0, 33.0, 44.0, 555.25])
        config_file = tmp_path / "player.cfg"
        _write_player_config(config_file, stimulus_file, signal)
        xil.Set(signal_id, -1)
        try:
            assert xil.StartPlayer(str(config_file)) == 0
            _wait_until(xil, f"{signal} == 555.25", 500, "the last stimulus sample")
            _wait_for_state(xil, "StimulusPlayer", "Sleep")
        finally:
            if not _is_sleeping(xil, "StimulusPlayer"):
                xil.StopPlayer()
        assert xil.Get(signal_id) == 555.25


def test_stop_player_interrupts_stimulus(owned_xil: tuple[XilEnv, str], tmp_path: Path) -> None:
    """
    Test that StopPlayer stops replaying before the end of the stimulus file.

    Args:
        owned_xil (tuple[XilEnv, str]): The XilEnv client and instance name.
        tmp_path (Path): The temporary directory for the player files.
    """
    xil, _ = owned_xil
    sample_count = 2000
    with _temporary_variable(xil, "PlayedStop") as (signal, signal_id):
        stimulus_file = tmp_path / "long_stimulus.dat"
        _write_stimulus_file(stimulus_file, signal, [float(i) for i in range(1, sample_count + 1)])
        config_file = tmp_path / "player.cfg"
        _write_player_config(config_file, stimulus_file, signal)
        xil.Set(signal_id, 0)
        try:
            assert xil.StartPlayer(str(config_file)) == 0
            _wait_until(xil, f"{signal} >= 10", 500, "the player to replay samples")
        finally:
            assert xil.StopPlayer() == 0
        _wait_for_state(xil, "StimulusPlayer", "Sleep")
        stopped_value = _assert_frozen(xil, signal_id)
        assert 10 <= stopped_value < sample_count