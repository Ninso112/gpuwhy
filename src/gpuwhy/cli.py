"""
Command-line interface for gpuwhy.

Copyright (C) 2024

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program.  If not, see <https://www.gnu.org/licenses/>.
"""

import argparse
import sys
from typing import Optional

from . import __version__
from .vendors import get_backend
from .core import collect_gpu_data, monitor_gpu_data, generate_summary
from .formatting import format_text_output, format_json_output


def parse_arguments() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description='gpuwhy - Understand why your GPU is idle or overloaded',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  gpuwhy                              # Single snapshot
  gpuwhy --duration 60 --interval 3  # Monitor for 60 seconds
  gpuwhy --json                       # Output as JSON
  gpuwhy --vendor nvidia --top 10     # Show top 10 processes
        """
    )
    
    parser.add_argument(
        '--interval',
        type=float,
        default=2.0,
        help='Sampling interval in seconds (default: 2.0, only used with --duration)'
    )
    
    parser.add_argument(
        '--duration',
        type=float,
        default=None,
        help='Monitoring duration in seconds (enables monitoring mode)'
    )
    
    parser.add_argument(
        '--top',
        type=int,
        default=5,
        help='Number of top processes to show (default: 5)'
    )
    
    parser.add_argument(
        '--show-temps',
        action='store_true',
        default=True,
        help='Always show temperature (default: True, shown if available)'
    )
    
    parser.add_argument(
        '--vendor',
        choices=['auto', 'nvidia', 'amd', 'intel'],
        default='auto',
        help='GPU vendor to use (default: auto)'
    )
    
    parser.add_argument(
        '--json',
        action='store_true',
        help='Output as JSON instead of human-readable text'
    )
    
    parser.add_argument(
        '--no-color',
        action='store_true',
        help='Disable colored output'
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version=f'gpuwhy {__version__}'
    )
    
    return parser.parse_args()


def main() -> int:
    """Main entry point."""
    args = parse_arguments()
    
    # Get GPU backend
    backend = get_backend(args.vendor)
    if backend is None:
        print("Error: No supported GPU detected.", file=sys.stderr)
        print("", file=sys.stderr)
        print("Please ensure:", file=sys.stderr)
        if args.vendor == 'nvidia':
            print("  - NVIDIA drivers are installed", file=sys.stderr)
            print("  - nvidia-smi is available in PATH", file=sys.stderr)
        elif args.vendor == 'amd':
            print("  - AMD GPU drivers are installed", file=sys.stderr)
            print("  - rocm-smi is available (optional)", file=sys.stderr)
        elif args.vendor == 'intel':
            print("  - Intel GPU is available", file=sys.stderr)
        else:
            print("  - GPU drivers are installed", file=sys.stderr)
            print("  - Vendor tools are available (nvidia-smi, rocm-smi, etc.)", file=sys.stderr)
        return 1
    
    try:
        # Collect GPU data
        if args.duration is not None:
            # Monitoring mode
            if args.duration <= 0:
                print("Error: --duration must be greater than 0", file=sys.stderr)
                return 1
            if args.interval <= 0:
                print("Error: --interval must be greater than 0", file=sys.stderr)
                return 1
            
            try:
                gpu_data = monitor_gpu_data(backend, args.interval, args.duration, args.top)
            except RuntimeError as e:
                print(f"Error: {e}", file=sys.stderr)
                return 1
            
            is_monitoring = True
        else:
            # Snapshot mode
            try:
                gpu_data = collect_gpu_data(backend, args.top)
            except RuntimeError as e:
                print(f"Error: Failed to collect GPU data: {e}", file=sys.stderr)
                return 1
            
            is_monitoring = False
        
        # Generate summary
        try:
            summary = generate_summary(gpu_data, is_monitoring)
        except Exception as e:
            print(f"Error: Failed to generate summary: {e}", file=sys.stderr)
            return 1
        
        # Format and output
        if args.json:
            output = format_json_output(gpu_data, summary)
            print(output)
        else:
            output = format_text_output(
                gpu_data,
                summary,
                show_temps=args.show_temps,
                no_color=args.no_color
            )
            print(output)
        
        return 0
    
    except KeyboardInterrupt:
        print("\nInterrupted by user", file=sys.stderr)
        return 130
    except Exception as e:
        print(f"Error: Unexpected error: {e}", file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
