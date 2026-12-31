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

"""Testcases for the scoreboard, many of which have to fail: see test_scoreboard.py"""

import dataclasses

from cocotb.triggers import ClockCycles, Event

from forastero import BaseBench, BaseIO, BaseMonitor, BaseTransaction, IORole, MonitorEvent
from forastero.scoreboard import DrainPolicy


@dataclasses.dataclass(kw_only=True)
class Packet(BaseTransaction):
    data: int = 0


class SilentMonitor(BaseMonitor):
    """Doesn't capture anything itself, the tests publish its events"""

    async def monitor(self, capture) -> None:
        await Event().wait()


class Bench(BaseBench):
    SCOREBOARD = {}

    def __init__(self, dut) -> None:
        super().__init__(dut, clk=dut.i_clk, rst=dut.i_rst)
        io = BaseIO(dut, None, IORole.INITIATOR, [], [])
        self.register("mon", SilentMonitor(self, io, self.clk, self.rst), **self.SCOREBOARD)

    def captured(self, *values: int) -> None:
        for value in values:
            self.mon.publish(MonitorEvent.CAPTURE, Packet(data=value))

    def expected(self, *values: int, queue: str | None = None) -> None:
        args = () if queue is None else (queue,)
        self.scoreboard.channels["mon"].push_reference(*args, *(Packet(data=v) for v in values))


class TimeoutBench(Bench):
    SCOREBOARD = {"sb_timeout_ns": 50, "sb_polling_ns": 10}


class FilterBench(Bench):
    """Drops 0, and adds 1 to the others"""

    SCOREBOARD = {
        "sb_filter": lambda mon, evt, obj: Packet(data=obj.data + 1) if obj.data else None
    }


class FunnelBench(Bench):
    SCOREBOARD = {"sb_queues": ["a", "b"]}


class WindowBench(Bench):
    SCOREBOARD = {"sb_match_window": 3}


class MonOnlyBench(Bench):
    SCOREBOARD = {"sb_drain_policy": DrainPolicy.MON_ONLY}


class NonBlockingBench(Bench):
    SCOREBOARD = {"sb_drain_policy": DrainPolicy.NON_BLOCKING}


class RefOnlyBench(Bench):
    SCOREBOARD = {"sb_drain_policy": DrainPolicy.REF_ONLY}


@Bench.testcase(timeout=1000)
async def match(tb, log):
    tb.expected(1, 2)
    tb.captured(1, 2)
    await ClockCycles(tb.clk, 10)
    # The model may also be later than the DUT
    tb.captured(3)
    await ClockCycles(tb.clk, 10)
    tb.expected(3)
    await ClockCycles(tb.clk, 10)
    assert tb.scoreboard.channels["mon"].matched == 3


@Bench.testcase(timeout=1000)
async def mismatch(tb, log):
    tb.expected(1, 2, 3)
    tb.captured(1, 5, 3)


@Bench.testcase(timeout=1000)
async def wrong_order(tb, log):
    tb.expected(1, 2)
    tb.captured(2, 1)


@Bench.testcase(timeout=1000)
async def missing(tb, log):
    tb.expected(1, 2)
    tb.captured(1)


@Bench.testcase(timeout=1000)
async def surplus(tb, log):
    tb.expected(1)
    tb.captured(1, 2)


@TimeoutBench.testcase(timeout=1000)
async def surplus_with_timeout(tb, log):
    tb.expected(1)
    tb.captured(1, 2)


@TimeoutBench.testcase(timeout=1000)
async def in_time(tb, log):
    tb.captured(1)
    await ClockCycles(tb.clk, 30)
    tb.expected(1)


@FilterBench.testcase(timeout=1000)
async def filtered(tb, log):
    tb.expected(2, 3)
    tb.captured(0, 1, 0, 2)


@FunnelBench.testcase(timeout=1000)
async def funnel(tb, log):
    """Any order of the queues, but not within one of them"""
    tb.expected(1, 2, queue="a")
    tb.expected(3, 4, queue="b")
    tb.captured(3, 1, 4, 2)


@FunnelBench.testcase(timeout=1000)
async def funnel_wrong_order(tb, log):
    tb.expected(1, 2, queue="a")
    tb.expected(3, 4, queue="b")
    tb.captured(2, 1, 3, 4)


@FunnelBench.testcase(timeout=1000)
async def funnel_mismatch(tb, log):
    tb.expected(1, queue="a")
    tb.expected(2, queue="b")
    tb.captured(3, 1)


@WindowBench.testcase(timeout=1000)
async def window(tb, log):
    tb.expected(1, 2, 3, 4)
    tb.captured(3, 1, 2, 4)


@WindowBench.testcase(timeout=1000)
async def outside_of_window(tb, log):
    tb.expected(1, 2, 3, 4)
    tb.captured(4, 1, 2, 3)


@MonOnlyBench.testcase(timeout=1000)
async def drain_monitor_only(tb, log):
    tb.expected(1, 2)
    tb.captured(1)


@NonBlockingBench.testcase(timeout=1000)
async def drain_nothing(tb, log):
    tb.captured(1)


@RefOnlyBench.testcase(timeout=1000)
async def drain_reference_only(tb, log):
    tb.expected(1)
    tb.captured(1, 2)
