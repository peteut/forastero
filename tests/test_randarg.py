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

from random import Random

import pytest

from forastero.sequence import SeqRandomVariable


def values(variable, **override):
    random = Random(1)
    return {variable.randomise(random, **override) for _ in range(500)}


# How to randomise, and all values it may give
RANGES = [
    ({"bit_width": 2}, {0, 1, 2, 3}),
    # As randrange: without the upper limit
    ({"range": (3, 6)}, {3, 4, 5}),
    ({"choices": ("a", "b")}, {"a", "b"}),
]


@pytest.mark.parametrize("definition,expected", RANGES)
def test_definition(definition, expected):
    assert values(SeqRandomVariable("x", **definition)) == expected


@pytest.mark.parametrize("override,expected", RANGES)
def test_override(override, expected):
    assert values(SeqRandomVariable("x", range=(100, 200)), **override) == expected


def test_float_range():
    assert all(0.5 <= x <= 1.5 for x in values(SeqRandomVariable("x", range=(0.5, 1.5))))


def test_varnames():
    names = SeqRandomVariable("x", bit_width=1).varnames
    assert names == ["x", "x_bit_width", "x_range", "x_choices"]


@pytest.mark.parametrize("suffix", SeqRandomVariable.SUFFIXES)
def test_reserved_names(suffix):
    """They would clash with the overrides of another variable"""
    with pytest.raises(AssertionError, match="must not end"):
        SeqRandomVariable(f"x_{suffix}", bit_width=1)


def test_only_one_definition():
    with pytest.raises(AssertionError, match="Only one"):
        SeqRandomVariable("x", bit_width=1, choices=(1, 2))
