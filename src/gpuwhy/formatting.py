"""
Output formatting for text and JSON.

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

import json
from typing import Dict, List, Optional


# ANSI color codes
class Colors:
    """ANSI color codes for terminal output."""
    RESET = '\033[0m'
    BOLD = '\033[1m'
    GREEN = '\033[32m'
    YELLOW = '\033[33m'
    RED = '\033[31m'
    CYAN = '\033[36m'
    BLUE = '\033[34m'


def get_utilization_color(utilization: Optional[float], no_color: bool = False) -> str:
    """Get color code based on utilization level."""
    if no_color or utilization is None:
        return ''
    
    if utilization < 30:
        return Colors.GREEN
    elif utilization < 70:
        return Colors.YELLOW
    else:
        return Colors.RED


def format_process_table(processes: List[Dict], no_color: bool = False) -> str:
    """Format process list as a table."""
    if not processes:
        return "  No processes detected using GPU resources."
    
    # Build table
    lines = []
    header = f"  {'PID':<8} {'User':<12} {'Process':<20} {'GPU Mem (MiB)':<15}"
    if not no_color:
        header = Colors.BOLD + header + Colors.RESET
    lines.append(header)
    lines.append("  " + "-" * 60)
    
    for proc in processes:
        pid = str(proc.get('pid', 'N/A'))
        user = proc.get('user', 'unknown')[:12]
        name = proc.get('name', 'unknown')[:20]
        memory = proc.get('memory', 0) or 0
        memory_str = f"{memory:.0f}" if memory > 0 else "N/A"
        
        line = f"  {pid:<8} {user:<12} {name:<20} {memory_str:<15}"
        lines.append(line)
    
    return '\n'.join(lines)


def format_text_output(gpu_data: Dict, summary: Dict, show_temps: bool = True, no_color: bool = False) -> str:
    """Format GPU data as human-readable text output."""
    gpu_info = gpu_data['gpu']
    processes = gpu_data.get('processes', [])
    is_monitoring = 'samples' in gpu_data
    
    lines = []
    
    # Header
    header = "GPU Overview:"
    if not no_color:
        header = Colors.BOLD + Colors.CYAN + header + Colors.RESET
    lines.append(header)
    
    # GPU info
    vendor = gpu_info.get('vendor', 'Unknown')
    model = gpu_info.get('model', 'Unknown GPU')
    lines.append(f"  Vendor: {vendor}")
    lines.append(f"  Model:  {model}")
    
    # Utilization
    if is_monitoring:
        util = gpu_info.get('utilization_avg')
        util_str = f"{util:.1f}" if util is not None else "N/A"
        util_max = gpu_info.get('utilization_max')
        if util_max is not None:
            util_str += f" (peak: {util_max:.1f}%)"
    else:
        util = gpu_info.get('utilization')
        util_str = f"{util:.1f}" if util is not None else "N/A"
    
    util_color = get_utilization_color(util, no_color)
    util_line = f"  Util:   {util_str} %"
    if util_color:
        util_line = util_color + util_line + Colors.RESET
    lines.append(util_line)
    
    # Memory
    memory_used = gpu_info.get('memory_used')
    memory_total = gpu_info.get('memory_total')
    if memory_used is not None and memory_total is not None:
        if is_monitoring:
            memory_used_avg = gpu_info.get('memory_used_avg', memory_used)
            memory_used_max = gpu_info.get('memory_used_max')
            mem_str = f"{memory_used_avg:.0f} / {memory_total:.0f} MiB"
            if memory_used_max:
                mem_str += f" (peak: {memory_used_max:.0f} MiB)"
        else:
            mem_str = f"{memory_used:.0f} / {memory_total:.0f} MiB"
        lines.append(f"  Mem:    {mem_str}")
    elif memory_used is not None:
        lines.append(f"  Mem:    {memory_used:.0f} MiB")
    
    # Temperature
    if show_temps:
        temp = gpu_info.get('temperature')
        if is_monitoring:
            temp_avg = gpu_info.get('temperature_avg')
            temp_max = gpu_info.get('temperature_max')
            if temp_avg is not None:
                temp_str = f"{temp_avg:.1f} °C"
                if temp_max is not None:
                    temp_str += f" (max: {temp_max:.1f} °C)"
                lines.append(f"  Temp:   {temp_str}")
        else:
            if temp is not None:
                lines.append(f"  Temp:   {temp:.1f} °C")
    
    # Power (if available)
    power = gpu_info.get('power')
    if power is not None:
        lines.append(f"  Power:  {power:.1f} W")
    
    # Monitoring stats
    if is_monitoring:
        samples = gpu_data.get('samples', 0)
        duration = gpu_data.get('duration', 0)
        lines.append(f"  Samples: {samples} over {duration:.1f} seconds")
    
    lines.append("")  # Empty line
    
    # Processes
    proc_header = "Top GPU processes:"
    if not no_color:
        proc_header = Colors.BOLD + Colors.CYAN + proc_header + Colors.RESET
    lines.append(proc_header)
    lines.append(format_process_table(processes, no_color))
    lines.append("")  # Empty line
    
    # Summary
    summary_header = "Summary:"
    if not no_color:
        summary_header = Colors.BOLD + Colors.CYAN + summary_header + Colors.RESET
    lines.append(summary_header)
    summary_text = summary.get('text', 'No summary available.')
    lines.append(f"  {summary_text}")
    
    return '\n'.join(lines)


def format_json_output(gpu_data: Dict, summary: Dict) -> str:
    """Format GPU data as JSON output."""
    output = {
        'gpu': gpu_data['gpu'],
        'processes': gpu_data.get('processes', []),
        'summary': summary
    }
    
    # Add metadata
    if 'timestamp' in gpu_data:
        output['timestamp'] = gpu_data['timestamp']
    if 'samples' in gpu_data:
        output['monitoring'] = {
            'samples': gpu_data.get('samples'),
            'duration': gpu_data.get('duration')
        }
    
    return json.dumps(output, indent=2)
