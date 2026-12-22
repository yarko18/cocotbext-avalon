<!--
Copyright 2026 Yaroslav Mariukha
SPDX-License-Identifier: Apache-2.0
-->

# cocotbext-avalon

Reusable Avalon Streaming (Avalon-ST) and Avalon Memory-Mapped (Avalon-MM)
bus functional models for cocotb.

## Install

```bash
python -m pip install cocotbext-avalon
```

For local development:

```bash
python -m pip install -e .
```

## Usage

```python
from cocotbext.avalon import (
    AvalonFormat,
    AvalonMMBus,
    AvalonMMMasterBFM,
    AvalonMMMemoryBFM,
    AvalonMMSlaveBFM,
    AvalonMMTransaction,
    AvalonSTBeat,
    AvalonSTBus,
    AvalonSTFrame,
    AvalonSTMonitor,
    AvalonSTSink,
    AvalonSTSource,
)
```

`AvalonSTSource`, `AvalonSTSink`, and `AvalonSTMonitor` support packetized and
non-packetized streams, pause generators, sideband signals, and ready modes
`ready_latency=0, ready_allowance=0` and
`ready_latency=1, ready_allowance=1`.

`AvalonMMMasterBFM`, `AvalonMMSlaveBFM`, and `AvalonMMMemoryBFM` support
register-style accesses, bursts, byte enables, wait-request backpressure,
variable-latency reads, and optional transaction recording.

For a control slave without `waitrequest`, configure the master's fixed wait
times from the interface's `readWaitTime` and `writeWaitTime` (in clock cycles):

```python
master = AvalonMMMasterBFM(
    bus, clock, reset,
    read_wait_time=5,
    write_wait_time=1,
    read_response_latency=0,
)
```

A wait time of N holds the request for N waiting edges plus the acceptance
edge. Both wait times default to zero; nonzero values cannot be combined with
a `waitrequest` signal. `read_response_latency` separately controls the delay
after acceptance when `readdatavalid` is absent. Fixed waiting participates
in the access timeout, which releases the request on failure.

## License

Apache-2.0. See `LICENSE` and `NOTICE`.
