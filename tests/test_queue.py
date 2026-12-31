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

import pytest

from forastero.queue import Queue, QueueEmptyError


def run(coro):
    """Run a coroutine which doesn't have to wait, so that no simulator is needed"""
    with pytest.raises(StopIteration) as result:
        coro.send(None)
    return result.value.value


def test_order():
    queue = Queue()
    for value in 1, 2, 3:
        queue.push(value)
    assert queue.level == len(queue) == 3
    assert [run(queue.pop()) for _ in range(3)] == [1, 2, 3]
    assert queue.empty


def test_pop_index():
    queue = Queue()
    for value in 1, 2, 3:
        queue.push(value)
    assert run(queue.pop(1)) == 2
    assert queue[:2] == [1, 3]


def test_peek():
    queue = Queue()
    with pytest.raises(QueueEmptyError):
        queue.peek()
    queue.push(1)
    assert queue.peek() == queue[0] == 1
    assert queue.level == 1
