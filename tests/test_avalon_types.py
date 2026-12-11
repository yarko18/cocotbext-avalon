# Copyright 2026 Yaroslav Mariukha
# SPDX-License-Identifier: Apache-2.0

import logging
from random import Random
from types import SimpleNamespace

import pytest

from cocotbext.avalon import (
    AvalonFormat,
    AvalonMMBus,
    AvalonMMMasterBFM,
    AvalonMMMemoryBFM,
    AvalonSTFrame,
    AvalonSTSource,
)


class _Signal:
    def __init__(self, width):
        self.width = width
        self.value = 0

    def __len__(self):
        return self.width


def _bus():
    return AvalonMMBus(
        address=_Signal(8),
        writedata=_Signal(32),
        write=_Signal(1),
        read=_Signal(1),
        readdata=_Signal(32),
        byteenable=_Signal(4),
        label="test_mm",
    )


def test_avalon_format_payload_width():
    assert AvalonFormat(bits_per_symbol=10, symbols_per_beat=3).payload_width == 30


def test_avalon_st_frame_copy():
    original = AvalonSTFrame([1, 2, 3], channel=4, error=0)
    assert AvalonSTFrame(original) == original


def test_master_packet_log_level_accepts_string():
    bfm = AvalonMMMasterBFM(
        _bus(),
        clock=object(),
        packet_logging=True,
        packet_log_level="debug",
    )

    assert bfm.packet_logging is True
    assert bfm.packet_log_level == logging.DEBUG


def test_master_packet_log_level_rejects_unknown_string():
    with pytest.raises(ValueError, match="Unknown log level"):
        AvalonMMMasterBFM(_bus(), clock=object(), packet_log_level="verbose")


def test_memory_rng():
    """An explicit memory RNG continues its stream after pauses are re-enabled."""
    memory = SimpleNamespace(
        read=lambda address, count: bytes(count),
        write=lambda address, data: None,
    )
    bfm = AvalonMMMemoryBFM(
        _bus(), clock=object(), memory=memory, randomize=True, rng=Random(123),
    )
    expected = Random(123)

    assert [bfm._next_waitrequest() for _ in range(32)] == [
        expected.random() < 0.25 for _ in range(32)
    ]
    bfm.set_randomize(False)
    bfm.set_randomize(True)
    assert [bfm._next_waitrequest() for _ in range(32)] == [
        expected.random() < 0.25 for _ in range(32)
    ]


def test_source_rng():
    """Random idle data and every sideband come from the supplied stream."""
    bus = SimpleNamespace(
        data=_Signal(16), valid=_Signal(1), startofpacket=_Signal(1),
        endofpacket=_Signal(1), empty=_Signal(2), error=_Signal(2), channel=_Signal(3),
    )
    source = SimpleNamespace(
        bus=bus, width=16, symbols_per_beat=4, idle_value="random", rng=Random(123),
        has_valid=True, has_sop=True, has_eop=True, has_empty=True,
        has_error=True, has_channel=True,
    )
    expected = Random(123)

    for _ in range(8):
        AvalonSTSource._drive_idle(source)
        assert bus.valid.value == 0
        assert bus.data.value == expected.getrandbits(16)
        assert bus.startofpacket.value == expected.getrandbits(1)
        assert bus.endofpacket.value == expected.getrandbits(1)
        assert bus.empty.value == expected.randrange(0, 4)
        assert bus.error.value == expected.getrandbits(2)
        assert bus.channel.value == expected.getrandbits(3)
