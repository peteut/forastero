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

import xml.etree.ElementTree as ET

import pytest
from conftest import failure

# Which exception makes the testcase in scoreboard_cases.py fail, None if it has to pass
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
def results(simulate) -> dict[str, ET.Element]:
    """All testcases, from a single simulation"""
    return simulate("scoreboard_cases")


def test_all_ran(results):
    assert {name.split(".")[-1] for name in results} == set(EXPECTED)


@pytest.mark.parametrize("name", EXPECTED)
def test_scoreboard(results, name):
    error = failure(results[name])
    if EXPECTED[name] is None:
        assert error is None
    else:
        assert error is not None and EXPECTED[name] in error
