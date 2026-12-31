# gpuwhy

> [!IMPORTANT]
> **This project is archived and no longer maintained.** Its successor is [RustWhy](https://github.com/Ninso112/rustwhy), which combines this and other diagnostic tools in a single binary. Use `rustwhy gpu` instead of `gpuwhy`.

`gpuwhy` is a lightweight Linux command-line tool that helps you understand why your GPU is idle or overloaded. It samples GPU utilization, memory usage, temperature, and per-process activity (where available), then prints a concise overview so you can see which applications are using your GPU and whether it is a performance bottleneck.

## Problem

When working with GPU-accelerated applications, it can be difficult to diagnose performance issues:
- Is the GPU the bottleneck, or is it the CPU?
- Which processes are actually using GPU resources?
- Why is the GPU idle when you expect it to be busy?

`gpuwhy` answers these questions by providing a clear, human-readable snapshot of your GPU's state.

## Features

- **Multi-vendor support**: NVIDIA (via `nvidia-smi`), AMD (via `rocm-smi` or `/sys` fallback), and Intel iGPU (via `/sys`)
- **Two modes**: Single snapshot (default) or continuous monitoring
- **Process tracking**: Identifies which processes are using GPU resources
- **Bottleneck detection**: Assesses whether GPU or CPU is the limiting factor
- **Multiple output formats**: Human-readable text or JSON for scripting
- **Zero dependencies**: Uses only Python standard library and system tools

## Requirements

- Linux operating system
- Python 3.7 or higher
- GPU driver and vendor tools (optional, depending on GPU type):
  - **NVIDIA**: `nvidia-smi` (typically included with NVIDIA drivers)
  - **AMD**: `rocm-smi` (optional, falls back to `/sys` interface)
  - **Intel**: No additional tools required (uses `/sys` interface)

## Installation

### From PyPI (when available)

```bash
pip install gpuwhy
```

### From Source

```bash
git clone https://github.com/Ninso112/gpuwhy.git
cd gpuwhy
pip install .
```

### Development Installation

```bash
git clone https://github.com/Ninso112/gpuwhy.git
cd gpuwhy
pip install -e .
```

## Usage

### Basic Snapshot

Get a single snapshot of your GPU's current state:

```bash
gpuwhy
```

Example output:

```
GPU Overview:
  Vendor: NVIDIA
  Model:  GeForce RTX 3060
  Util:   72.5 %
  Mem:    4123 / 12043 MiB
  Temp:   71.2 °C

Top GPU processes:
  PID      User         Process              GPU Mem (MiB)
  ------------------------------------------------------------
  1234     alice        python               3200
  5678     alice        Xorg                 200

Summary:
  GPU load is heavily loaded (~72.5%).
  GPU memory usage: 4123 MiB / 12043 MiB (34.2%).
  Most GPU memory is used by: python (3200 MiB).
  GPU appears to be the main bottleneck.
```

### Monitoring Mode

Monitor GPU usage over time:

```bash
gpuwhy --duration 60 --interval 3
```

This monitors for 60 seconds, sampling every 3 seconds, and provides aggregated statistics at the end.

### JSON Output

Get output in JSON format for scripting:

```bash
gpuwhy --json
```

### Vendor Selection

Force a specific GPU vendor backend:

```bash
gpuwhy --vendor nvidia
gpuwhy --vendor amd
gpuwhy --vendor intel
```

By default, `gpuwhy` auto-detects the available GPU.

### Show More Processes

Display the top 10 processes instead of the default 5:

```bash
gpuwhy --top 10
```

### Disable Colors

Disable colored output:

```bash
gpuwhy --no-color
```

### Command-Line Options

```
usage: gpuwhy [-h] [--interval SECONDS] [--duration SECONDS] [--top N]
              [--show-temps] [--vendor {auto,nvidia,amd,intel}] [--json]
              [--no-color] [--version]

optional arguments:
  -h, --help            show this help message and exit
  --interval SECONDS    Sampling interval in seconds (default: 2.0, only
                        used with --duration)
  --duration SECONDS    Monitoring duration in seconds (enables monitoring
                        mode)
  --top N               Number of top processes to show (default: 5)
  --show-temps          Always show temperature (default: True, shown if
                        available)
  --vendor {auto,nvidia,amd,intel}
                        GPU vendor to use (default: auto)
  --json                Output as JSON instead of human-readable text
  --no-color            Disable colored output
  --version             show program's version number and exit
```

## Limitations

- **Depends on vendor tools**: The quality of information depends on available system tools (`nvidia-smi`, `rocm-smi`) and kernel interfaces (`/sys/class/drm`, `/sys/class/hwmon`)
- **Diagnostic tool, not a profiler**: `gpuwhy` provides an overview, not deep profiling capabilities
- **Limited process tracking on AMD/Intel**: Process-level information may be limited or unavailable on some GPU types
- **Single GPU focus**: Currently focuses on the first/primary GPU (multi-GPU support may be added in future versions)

## How It Works

1. **Backend Detection**: Automatically detects available GPU vendor (NVIDIA, AMD, or Intel)
2. **Data Collection**: Queries GPU metrics via vendor-specific tools or `/sys` interfaces
3. **Process Identification**: Attempts to identify processes using GPU resources (availability varies by vendor)
4. **Analysis**: Assesses utilization levels and identifies potential bottlenecks
5. **Summary**: Generates a human-readable summary with actionable insights

## License

This program is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version.

This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General Public License for more details.

You should have received a copy of the GNU General Public License along with this program. If not, see <https://www.gnu.org/licenses/>.

## Contributing

Contributions are welcome! Please feel free to submit issues, feature requests, or pull requests.

## See Also

- `nvidia-smi` - NVIDIA System Management Interface
- `rocm-smi` - ROCm System Management Interface
- `intel_gpu_top` - Intel GPU monitoring tool (not used by gpuwhy, but related)
