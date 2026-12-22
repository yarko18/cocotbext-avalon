# Copyright 2026 Yaroslav Mariukha
# SPDX-License-Identifier: Apache-2.0

"""Check request duration independently of the master's acceptance logic."""

import asyncio

import pytest

from cocotbext.avalon import AvalonMMBus, AvalonMMMasterBFM
from cocotbext.avalon import avalon_mm


class Signal:
    def __init__(self, width=1):
        self.value = 0
        self.width = width

    def __len__(self):
        return self.width


def make_bus():
    return AvalonMMBus(
        address=Signal(8), writedata=Signal(32), readdata=Signal(32),
        read=Signal(), write=Signal(), byteenable=Signal(4),
    )


@pytest.mark.parametrize("wait_time", [0, 1, 5])
@pytest.mark.parametrize("kind", ["read", "write"])
def test_fixed_request_duration(monkeypatch, kind, wait_time):
    """Keep the complete request stable for N wait edges plus acceptance."""
    bus = make_bus()
    requests = []

    async def edge(clock):
        if bus.read.value or bus.write.value:
            requests.append((
                bus.address.value, bus.writedata.value, bus.byteenable.value,
                bus.read.value, bus.write.value,
            ))
            if len(requests) == wait_time + 1:
                bus.readdata.value = 0x1234

    monkeypatch.setattr(avalon_mm, "RisingEdge", edge)
    master = AvalonMMMasterBFM(
        bus, object(), **{f"{kind}_wait_time": wait_time},
    )
    master.start()
    if kind == "read":
        assert asyncio.run(master.read(7, byteenable=3)) == 0x1234
        expected = (7, 0, 3, 1, 0)
    else:
        asyncio.run(master.write(7, 0xABCD, byteenable=3))
        expected = (7, 0xABCD, 3, 0, 1)
    assert requests == [expected] * (wait_time + 1)
    assert bus.read.value == bus.write.value == 0


def test_read_response_latency_follows_acceptance(monkeypatch):
    """Response latency adds idle request cycles after the fixed wait."""
    bus = make_bus()
    samples = []

    async def edge(clock):
        samples.append(bus.read.value)
        if len(samples) == 5:
            bus.readdata.value = 0xCAFE

    monkeypatch.setattr(avalon_mm, "RisingEdge", edge)
    master = AvalonMMMasterBFM(
        bus, object(), read_wait_time=1, read_response_latency=2,
    )
    master.start()
    assert asyncio.run(master.read(4)) == 0xCAFE
    assert samples == [0, 1, 1, 0, 0]


@pytest.mark.parametrize("kind", ["read", "write"])
def test_fixed_wait_timeout_releases_request(monkeypatch, kind):
    bus = make_bus()
    active_edges = []

    async def edge(clock):
        if bus.read.value or bus.write.value:
            active_edges.append(1)

    monkeypatch.setattr(avalon_mm, "RisingEdge", edge)
    master = AvalonMMMasterBFM(
        bus, object(), read_wait_time=5, write_wait_time=5,
    )
    master.start()
    request = (
        master.read(4, timeout_cycles=2) if kind == "read"
        else master.write(4, 17, timeout_cycles=2)
    )
    with pytest.raises(TimeoutError, match="acceptance timeout"):
        asyncio.run(request)
    assert len(active_edges) == 2
    assert bus.read.value == bus.write.value == 0


def test_waitrequest_still_controls_acceptance(monkeypatch):
    bus = make_bus()
    bus.waitrequest = Signal()
    active_edges = []

    async def edge(clock):
        if bus.write.value:
            active_edges.append(bus.writedata.value)
            bus.waitrequest.value = int(len(active_edges) < 3)

    monkeypatch.setattr(avalon_mm, "RisingEdge", edge)
    master = AvalonMMMasterBFM(bus, object())
    master.start()
    asyncio.run(master.write(4, 17))
    assert active_edges == [17, 17, 17]


@pytest.mark.parametrize("parameter", ["read_wait_time", "write_wait_time"])
def test_invalid_fixed_wait_configuration(parameter):
    bus = make_bus()
    with pytest.raises(ValueError, match="non-negative"):
        AvalonMMMasterBFM(bus, object(), **{parameter: -1})
    with pytest.raises(TypeError):
        AvalonMMMasterBFM(bus, object(), **{parameter: 1.5})
    bus.waitrequest = Signal()
    with pytest.raises(ValueError, match="without waitrequest"):
        AvalonMMMasterBFM(bus, object(), **{parameter: 1})
