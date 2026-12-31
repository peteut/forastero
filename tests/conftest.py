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


def failure(testcase: ET.Element) -> str | None:
    """Why a testcase has failed, None if it passed"""
    for tag in "failure", "error":
        if (element := testcase.find(tag)) is not None:
            return ET.tostring(element, encoding="unicode")
    return None


@pytest.fixture(scope="session")
def simulate(tmp_path_factory):
    """Simulates all testcases of a module with the empty DUT, returns the results by name"""
    build_dir = tmp_path_factory.mktemp("build")
    runner = get_runner(os.environ.get("SIM", "verilator"))
    runner.build(sources=[HERE / "empty.sv"], hdl_toplevel="empty", build_dir=build_dir)
    # For the simulator: a process of its own, without pytest's pythonpath
    python_path = os.pathsep.join([str(HERE), str(HERE.parent), os.environ.get("PYTHONPATH", "")])

    def _simulate(module: str) -> dict[str, ET.Element]:
        results_xml = tmp_path_factory.mktemp(module) / "results.xml"
        try:
            runner.test(
                hdl_toplevel="empty",
                test_module=module,
                build_dir=build_dir,
                test_dir=results_xml.parent,
                results_xml=str(results_xml),
                extra_env={"PYTHONPATH": python_path},
            )
        except (SystemExit, RuntimeError):
            # Testcases have failed, it's up to the test whether they should
            pass
        return {case.get("name", ""): case for case in ET.parse(results_xml).iter("testcase")}

    return _simulate
