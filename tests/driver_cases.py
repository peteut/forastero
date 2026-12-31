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
"""Testcases for BaseDriver, see test_driver.py"""

import dataclasses

from cocotb.triggers import ClockCycles

from forastero import BaseBench, BaseDriver, BaseIO, BaseTransaction, DriverEvent, IORole

PRE, POST = DriverEvent.PRE_DRIVE, DriverEvent.POST_DRIVE


@dataclasses.dataclass(kw_only=True)
class Packet(BaseTransaction):
    data: int


class SlowDriver(BaseDriver[Packet]):
    """Takes 10 cycles for each transaction"""

    async def drive(self, obj: Packet) -> None:
        await ClockCycles(self.clk, 10)


class Bench(BaseBench):
    def __init__(self, dut) -> None:
        super().__init__(dut, clk=dut.i_clk, rst=dut.i_rst)
        io = BaseIO(dut, None, IORole.INITIATOR, [], [])
        self.drv = SlowDriver(self, io, self.clk, self.rst)
        self.register("drv", self.drv)
        # What the driver has done so far
        self.seen: list[tuple[DriverEvent, int]] = []
        for event in PRE, POST:
            self.drv.subscribe(event, lambda _drv, evt, obj: self.seen.append((evt, obj.data)))

    async def drive(self, transaction, wait_for: DriverEvent) -> None:
        event = self.drv.enqueue(transaction, wait_for=wait_for)
        assert event is not None
        await event.wait()


def packets(*values: int) -> list[Packet]:
    return [Packet(data=value) for value in values]


@Bench.testcase(timeout=1000)
async def single_pre_drive(tb, log):
    await tb.drive(Packet(data=1), PRE)
    assert tb.seen == [(PRE, 1)]


@Bench.testcase(timeout=1000)
async def single_post_drive(tb, log):
    await tb.drive(Packet(data=1), POST)
    assert tb.seen == [(PRE, 1), (POST, 1)]


@Bench.testcase(timeout=1000)
async def enqueued(tb, log):
    """Doesn't wait for the driver, which is still busy w/ the first one"""
    await tb.drive(Packet(data=1), DriverEvent.ENQUEUE)
    await tb.drive(packets(2, 3), DriverEvent.ENQUEUE)
    assert tb.seen == [(PRE, 1)]


@Bench.testcase(timeout=1000)
async def iterable_pre_drive(tb, log):
    """Before the first one"""
    await tb.drive(packets(1, 2, 3), PRE)
    assert tb.seen == [(PRE, 1)]


@Bench.testcase(timeout=1000)
async def iterable_post_drive(tb, log):
    """After the last one"""
    await tb.drive(packets(1, 2, 3), POST)
    assert tb.seen == [(PRE, 1), (POST, 1), (PRE, 2), (POST, 2), (PRE, 3), (POST, 3)]


@Bench.testcase(timeout=1000)
async def iterable_of_one(tb, log):
    await tb.drive(packets(1), POST)
    assert tb.seen == [(PRE, 1), (POST, 1)]


@Bench.testcase(timeout=1000)
async def iterable_empty(tb, log):
    """Doesn't block, and the driver goes on"""
    for event in PRE, POST:
        await tb.drive([], event)
    assert not tb.seen
    await tb.drive(Packet(data=1), POST)


@Bench.testcase(timeout=1000)
async def iterable_is_lazy(tb, log):
    """A transaction is only generated when it's its turn"""

    def _generate():
        for value in range(3):
            assert len(tb.seen) == 2 * value
            yield Packet(data=value)

    await tb.drive(_generate(), POST)
    assert len(tb.seen) == 6


@Bench.testcase(timeout=1000)
async def order(tb, log):
    """Iterables and transactions in the order in which they were queued"""
    tb.drv.enqueue(Packet(data=1))
    tb.drv.enqueue(packets(2, 3))
    tb.drv.enqueue(iter(packets(4)))
    await tb.drive(Packet(data=5), POST)
    assert [data for event, data in tb.seen if event is PRE] == [1, 2, 3, 4, 5]
