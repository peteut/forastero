# Copyright 2023, Peter Birch, mailto:peter@lightlogic.co.uk
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from cocotb_tools.runner import get_runner

HERE = Path(__file__).parent

# Which exception makes the testcase in cases.py fail, None if it has to pass
EXPECTED = {
    "match": None,
    "mismatch": "AssertionError",
    "wrong_order": "AssertionError",
    "missing": "SimTimeoutError",
    "surplus": "SimTimeoutError",
    "surplus_with_timeout": "ChannelTimeoutError",
    "in_time": None,
    "filtered": None,
    "funnel": None,
    "funnel_mismatch": "AssertionError",
    # These don't get back in step, so some transactions are left
    "funnel_wrong_order": "SimTimeoutError",
    "outside_of_window": "SimTimeoutError",
    "window": None,
    "drain_monitor_only": None,
    "drain_reference_only": None,
    "drain_nothing": None,
}


@pytest.fixture(scope="module")
def results(tmp_path_factory) -> dict[str, ET.Element]:
    """All testcases, from a single simulation"""
    build_dir = tmp_path_factory.mktemp("scoreboard")
    runner = get_runner(os.environ.get("SIM", "verilator"))
    runner.build(sources=[HERE / "empty.sv"], hdl_toplevel="empty", build_dir=build_dir)
    results_xml = build_dir / "results.xml"
    # For the simulator: a process of its own, without pytest's pythonpath
    python_path = os.pathsep.join(
        [str(HERE), str(HERE.parents[1]), os.environ.get("PYTHONPATH", "")]
    )
    try:
        runner.test(
            hdl_toplevel="empty",
            test_module="cases",
            test_dir=build_dir,
            results_xml=str(results_xml),
            extra_env={"PYTHONPATH": python_path},
        )
    except (SystemExit, RuntimeError):
        # Some have to fail
        pass
    return {case.get("name", ""): case for case in ET.parse(results_xml).iter("testcase")}


def test_all_ran(results):
    assert {name.split(".")[-1] for name in results} == set(EXPECTED)


@pytest.mark.parametrize("name", EXPECTED)
def test_scoreboard(results, name):
    failure = results[name].find("failure")
    if failure is None:
        failure = results[name].find("error")
    error = None if failure is None else ET.tostring(failure, encoding="unicode")
    if EXPECTED[name] is None:
        assert error is None
    else:
        assert error is not None and EXPECTED[name] in error
