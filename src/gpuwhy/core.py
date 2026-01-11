"""
Core data collection and aggregation logic.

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

import time
from typing import Dict, List, Optional
from .vendors import GPUBackend


def collect_gpu_data(backend: GPUBackend, top_n: int = 5) -> Dict:
    """
    Collect a single snapshot of GPU data.
    
    Args:
        backend: GPU backend instance
        top_n: Number of top processes to include
    
    Returns:
        Dictionary with GPU info, processes, and metadata
    """
    try:
        gpu_info = backend.get_gpu_info()
        processes = backend.get_processes()
    except RuntimeError as e:
        raise RuntimeError(f"Failed to collect GPU data: {e}")
    
    # Sort processes by memory usage (descending)
    processes_sorted = sorted(
        processes,
        key=lambda p: p.get('memory', 0) or 0,
        reverse=True
    )
    
    # Limit to top_n processes
    top_processes = processes_sorted[:top_n]
    
    return {
        'gpu': gpu_info,
        'processes': top_processes,
        'timestamp': time.time()
    }


def monitor_gpu_data(backend: GPUBackend, interval: float, duration: float, top_n: int = 5) -> Dict:
    """
    Monitor GPU data over a period of time.
    
    Args:
        backend: GPU backend instance
        interval: Sampling interval in seconds
        duration: Total monitoring duration in seconds
        top_n: Number of top processes to include
    
    Returns:
        Dictionary with aggregated GPU data and statistics
    """
    samples = []
    process_memory = {}  # Track process memory usage over time
    process_count = {}   # Track how often each process appears
    
    start_time = time.time()
    end_time = start_time + duration
    
    while time.time() < end_time:
        try:
            sample = collect_gpu_data(backend, top_n)
            samples.append(sample)
            
            # Track processes
            for proc in sample['processes']:
                pid = proc['pid']
                name = proc['name']
                key = f"{pid}:{name}"
                
                if key not in process_memory:
                    process_memory[key] = []
                    process_count[key] = 0
                
                process_memory[key].append(proc.get('memory', 0) or 0)
                process_count[key] += 1
            
            # Sleep for interval (account for execution time)
            elapsed = time.time() - start_time
            next_sample_time = len(samples) * interval
            sleep_time = next_sample_time - elapsed
            if sleep_time > 0:
                time.sleep(sleep_time)
        except RuntimeError:
            # Continue on errors
            time.sleep(interval)
    
    if not samples:
        raise RuntimeError("No GPU data collected during monitoring period")
    
    # Aggregate GPU info
    gpu_samples = [s['gpu'] for s in samples]
    
    utilization_values = [g.get('utilization') for g in gpu_samples if g.get('utilization') is not None]
    temp_values = [g.get('temperature') for g in gpu_samples if g.get('temperature') is not None]
    memory_used_values = [g.get('memory_used') for g in gpu_samples if g.get('memory_used') is not None]
    
    avg_utilization = sum(utilization_values) / len(utilization_values) if utilization_values else None
    max_utilization = max(utilization_values) if utilization_values else None
    min_utilization = min(utilization_values) if utilization_values else None
    
    avg_temp = sum(temp_values) / len(temp_values) if temp_values else None
    max_temp = max(temp_values) if temp_values else None
    
    avg_memory_used = sum(memory_used_values) / len(memory_used_values) if memory_used_values else None
    max_memory_used = max(memory_used_values) if memory_used_values else None
    
    # Get most recent GPU info for base data
    latest_gpu = gpu_samples[-1]
    
    # Aggregate processes (most frequently seen, average memory)
    aggregated_processes = []
    for key, memory_list in process_memory.items():
        pid, name = key.split(':', 1)
        avg_memory = sum(memory_list) / len(memory_list) if memory_list else 0
        frequency = process_count[key] / len(samples)
        
        # Get user from last sample if available
        user = 'unknown'
        for sample in reversed(samples):
            for proc in sample['processes']:
                if proc['pid'] == int(pid) and proc['name'] == name:
                    user = proc.get('user', 'unknown')
                    break
            else:
                continue
            break
        
        aggregated_processes.append({
            'pid': int(pid),
            'name': name,
            'user': user,
            'memory': avg_memory,
            'frequency': frequency  # Fraction of samples where process was seen
        })
    
    # Sort by average memory
    aggregated_processes.sort(key=lambda p: p.get('memory', 0), reverse=True)
    top_processes = aggregated_processes[:top_n]
    
    return {
        'gpu': {
            **latest_gpu,
            'utilization_avg': avg_utilization,
            'utilization_max': max_utilization,
            'utilization_min': min_utilization,
            'temperature_avg': avg_temp,
            'temperature_max': max_temp,
            'memory_used_avg': avg_memory_used,
            'memory_used_max': max_memory_used
        },
        'processes': top_processes,
        'samples': len(samples),
        'duration': duration,
        'timestamp': time.time()
    }


def generate_summary(gpu_data: Dict, is_monitoring: bool = False) -> Dict:
    """
    Generate a human-readable summary of GPU status.
    
    Args:
        gpu_data: GPU data dictionary from collect_gpu_data or monitor_gpu_data
        is_monitoring: Whether this is monitoring mode data
    
    Returns:
        Dictionary with summary text and assessment flags
    """
    gpu_info = gpu_data['gpu']
    processes = gpu_data.get('processes', [])
    
    vendor = gpu_info.get('vendor', 'Unknown')
    model = gpu_info.get('model', 'Unknown GPU')
    
    # Determine utilization
    if is_monitoring:
        utilization = gpu_info.get('utilization_avg')
        utilization_display = gpu_info.get('utilization_avg')
        utilization_max = gpu_info.get('utilization_max')
    else:
        utilization = gpu_info.get('utilization')
        utilization_display = utilization
        utilization_max = None
    
    # Assess load level
    if utilization is None:
        load_level = 'unknown'
        load_description = 'Utilization data not available'
    elif utilization < 10:
        load_level = 'idle'
        load_description = 'mostly idle'
    elif utilization < 70:
        load_level = 'moderate'
        load_description = 'moderately loaded'
    else:
        load_level = 'heavy'
        load_description = 'heavily loaded'
    
    # Memory info
    memory_used = gpu_info.get('memory_used')
    memory_total = gpu_info.get('memory_total')
    memory_percent = None
    if memory_used is not None and memory_total is not None and memory_total > 0:
        memory_percent = (memory_used / memory_total) * 100
    
    # Temperature
    temp = gpu_info.get('temperature')
    if is_monitoring:
        temp = gpu_info.get('temperature_avg')
        temp_max = gpu_info.get('temperature_max')
    
    # Build summary text
    summary_lines = []
    
    # Main assessment
    if utilization is not None:
        if is_monitoring and utilization_max:
            summary_lines.append(
                f"GPU load is {load_description} (~{utilization:.1f}% average, peak {utilization_max:.1f}%)."
            )
        else:
            summary_lines.append(
                f"GPU load is {load_description} (~{utilization:.1f}%)."
            )
    else:
        summary_lines.append(f"GPU utilization data is not available.")
    
    # Memory
    if memory_used is not None:
        if memory_total is not None:
            summary_lines.append(
                f"GPU memory usage: {memory_used:.0f} MiB / {memory_total:.0f} MiB ({memory_percent:.1f}%)."
            )
        else:
            summary_lines.append(f"GPU memory usage: {memory_used:.0f} MiB.")
    
    # Processes
    if processes:
        top_process = processes[0]
        top_memory = top_process.get('memory', 0) or 0
        top_name = top_process.get('name', 'unknown')
        
        if top_memory > 0:
            summary_lines.append(
                f"Most GPU memory is used by: {top_name} ({top_memory:.0f} MiB)."
            )
        
        if len(processes) > 1:
            total_memory = sum(p.get('memory', 0) or 0 for p in processes)
            summary_lines.append(
                f"Top {len(processes)} processes are using GPU resources."
            )
    else:
        summary_lines.append("No processes detected using GPU resources.")
    
    # Bottleneck assessment
    if utilization is not None:
        if utilization < 30:
            bottleneck = 'cpu'
            summary_lines.append("CPU is likely the bottleneck; GPU has low utilization.")
        elif utilization > 80:
            bottleneck = 'gpu'
            summary_lines.append("GPU appears to be the main bottleneck.")
        else:
            bottleneck = 'balanced'
            summary_lines.append("GPU and CPU load appear balanced.")
    else:
        bottleneck = 'unknown'
    
    summary_text = ' '.join(summary_lines)
    
    return {
        'text': summary_text,
        'load_level': load_level,
        'utilization': utilization,
        'bottleneck': bottleneck,
        'temperature': temp,
        'memory_percent': memory_percent
    }
