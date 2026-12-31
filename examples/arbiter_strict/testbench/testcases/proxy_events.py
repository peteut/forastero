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

from logging import Logger

from cocotb.triggers import ClockCycles
from common.io.stream import (
    StreamBackpressure,
    StreamInitiator,
    StreamMonitor,
    StreamTransaction,
)

import forastero
from forastero import MonitorEvent, SeqContext

from ..testbench import Testbench


@forastero.sequence()
@forastero.requires("monitor", StreamMonitor)
async def collect(ctx: SeqContext, monitor: StreamMonitor, seen: list, length: int):
    """Waits for events of a monitor without locking it"""
    for _ in range(length):
        seen.append(await monitor.wait_for(MonitorEvent.CAPTURE))


@forastero.sequence()
@forastero.requires("driver", StreamInitiator)
@forastero.requires("monitor", StreamMonitor)
async def drive_with_monitor_locked(
    ctx: SeqContext, driver: StreamInitiator, monitor: StreamMonitor, length: int
):
    """Only this sequence may see the events of the monitor"""
    async with ctx.lock(driver, monitor):
        for _ in range(length):
            driver.enqueue(StreamTransaction(data=ctx.random.getrandbits(32)))
        for _ in range(length):
            await monitor.wait_for(MonitorEvent.CAPTURE)


@Testbench.testcase(timeout=1000)
async def proxy_events_without_lock(tb: Testbench, log: Logger) -> None:
    """A sequence gets the events of a component which nobody has locked"""
    tb.x_resp.enqueue(StreamBackpressure(ready=True))
    seen = []
    tb.schedule(collect(monitor=tb.x_mon, seen=seen, length=10))
    # Sequences only start with the next cycle
    await ClockCycles(tb.clk, 2)
    for _ in range(10):
        tb.a_init.enqueue(StreamTransaction(data=tb.random.getrandbits(32)))
    await ClockCycles(tb.clk, 50)
    assert len(seen) == 10


@Testbench.testcase(timeout=1000)
async def proxy_events_masked(tb: Testbench, log: Logger) -> None:
    """A sequence doesn't get them while another one holds the lock"""
    tb.x_resp.enqueue(StreamBackpressure(ready=True))
    seen = []
    tb.schedule(collect(monitor=tb.x_mon, seen=seen, length=10), blocking=False)
    tb.schedule(drive_with_monitor_locked(driver=tb.a_init, monitor=tb.x_mon, length=10))
    await ClockCycles(tb.clk, 50)
    assert not seen
