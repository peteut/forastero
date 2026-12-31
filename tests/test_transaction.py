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

import dataclasses
from enum import Enum, IntEnum

import pytest

from forastero.transaction import BaseTransaction


class Colour(Enum):
    RED = 1
    BLUE = "blue"


class Size(IntEnum):
    SMALL = 3


@dataclasses.dataclass(kw_only=True)
class Packet(BaseTransaction):
    # The default is the time of the simulation
    timestamp: float = dataclasses.field(default=0, compare=False)
    data: int = 0
    colour: Colour = Colour.RED
    note: str = dataclasses.field(default="", compare=False)


@pytest.mark.parametrize(
    "value,expected",
    [
        (255, "0xFF"),
        (Size.SMALL, "SMALL (3)"),
        (Colour.RED, "RED (1)"),
        (Colour.BLUE, "BLUE (blue)"),
        ("text", "text"),
        (None, "None"),
    ],
)
def test_format(value, expected):
    assert Packet().format("field", value) == expected


def test_format_timestamp():
    assert Packet().format("timestamp", 1.5) == "1.5 ns"


def test_equality():
    assert Packet(data=1) == Packet(data=1)
    assert Packet(data=1) != Packet(data=2)
    # Not compared
    assert Packet(timestamp=1, note="a") == Packet(timestamp=2, note="b")


def test_tabulate():
    """Only the fields which are compared and differ are flagged"""
    table = Packet(data=1, note="a").tabulate(Packet(data=2, note="b"))
    flagged = [row.split("|")[1].strip() for row in table.splitlines() if "!!!" in row]
    assert flagged == ["data"]
    assert "_c_event" not in table
