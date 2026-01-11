"""
Vendor-specific GPU backend implementations.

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

import subprocess
import os
import glob
import re
from typing import Dict, List, Optional, Tuple


class GPUBackend:
    """Base class for GPU backends."""
    
    def get_gpu_info(self) -> Dict:
        """Get GPU information."""
        raise NotImplementedError
    
    def get_processes(self) -> List[Dict]:
        """Get list of processes using the GPU."""
        raise NotImplementedError
    
    def is_available(self) -> bool:
        """Check if this backend is available."""
        raise NotImplementedError


class NVIDIABackend(GPUBackend):
    """NVIDIA GPU backend using nvidia-smi."""
    
    def is_available(self) -> bool:
        """Check if nvidia-smi is available."""
        try:
            result = subprocess.run(
                ['nvidia-smi', '--version'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=5
            )
            return result.returncode == 0
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False
    
    def _run_nvidia_smi_query(self, query: str) -> Optional[str]:
        """Run nvidia-smi query and return output."""
        try:
            result = subprocess.run(
                ['nvidia-smi', f'--query-gpu={query}', '--format=csv,noheader,nounits'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=5,
                check=True,
                text=True
            )
            return result.stdout.strip()
        except (FileNotFoundError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
            return None
    
    def _run_nvidia_smi_compute_apps(self) -> Optional[str]:
        """Query compute applications/processes."""
        try:
            result = subprocess.run(
                ['nvidia-smi', '--query-compute-apps=pid,process_name,used_memory', '--format=csv,noheader,nounits'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=5,
                check=True,
                text=True
            )
            return result.stdout.strip()
        except (FileNotFoundError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
            return None
    
    def get_gpu_info(self) -> Dict:
        """Get NVIDIA GPU information."""
        if not self.is_available():
            raise RuntimeError("nvidia-smi not available")
        
        # Query GPU info
        query = "name,memory.total,memory.used,utilization.gpu,temperature.gpu,power.draw"
        output = self._run_nvidia_smi_query(query)
        
        if not output:
            raise RuntimeError("Failed to query GPU information from nvidia-smi")
        
        # Parse CSV output (first GPU only for simplicity)
        parts = output.split('\n')[0].split(', ')
        if len(parts) < 6:
            raise RuntimeError("Unexpected nvidia-smi output format")
        
        try:
            name = parts[0].strip()
            memory_total = float(parts[1].strip())
            memory_used = float(parts[2].strip())
            utilization = float(parts[3].strip())
            temperature = float(parts[4].strip()) if parts[4].strip() != '[Not Supported]' else None
            power = float(parts[5].strip()) if len(parts) > 5 and parts[5].strip() != '[Not Supported]' else None
        except (ValueError, IndexError) as e:
            raise RuntimeError(f"Failed to parse nvidia-smi output: {e}")
        
        return {
            'vendor': 'NVIDIA',
            'model': name,
            'memory_total': memory_total,  # MiB
            'memory_used': memory_used,    # MiB
            'utilization': utilization,    # %
            'temperature': temperature,    # °C
            'power': power                 # W
        }
    
    def get_processes(self) -> List[Dict]:
        """Get processes using NVIDIA GPU."""
        if not self.is_available():
            return []
        
        output = self._run_nvidia_smi_compute_apps()
        if not output:
            return []
        
        processes = []
        for line in output.strip().split('\n'):
            if not line.strip():
                continue
            parts = line.split(', ')
            if len(parts) >= 3:
                try:
                    pid = int(parts[0].strip())
                    name = parts[1].strip()
                    memory = float(parts[2].strip())
                    
                    # Get username for PID
                    username = self._get_username(pid)
                    
                    processes.append({
                        'pid': pid,
                        'name': name,
                        'user': username,
                        'memory': memory,  # MiB
                        'utilization': None  # Not available from this query
                    })
                except (ValueError, IndexError):
                    continue
        
        return processes
    
    def _get_username(self, pid: int) -> str:
        """Get username for a given PID."""
        try:
            import pwd
            stat_info = os.stat(f'/proc/{pid}')
            uid = stat_info.st_uid
            return pwd.getpwuid(uid).pw_name
        except (OSError, KeyError):
            return 'unknown'


class AMDBackend(GPUBackend):
    """AMD GPU backend using rocm-smi or /sys fallback."""
    
    def is_available(self) -> bool:
        """Check if AMD GPU is available."""
        # Check for rocm-smi first
        try:
            result = subprocess.run(
                ['rocm-smi', '--version'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=5
            )
            if result.returncode == 0:
                return True
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass
        
        # Fallback: check /sys/class/drm for AMD cards
        drm_cards = glob.glob('/sys/class/drm/card*/device/vendor')
        for vendor_file in drm_cards:
            try:
                with open(vendor_file, 'r') as f:
                    vendor_id = f.read().strip()
                    # AMD vendor ID is 0x1002
                    if vendor_id == '0x1002':
                        return True
            except (OSError, ValueError):
                continue
        
        return False
    
    def _get_rocm_smi_info(self) -> Optional[Dict]:
        """Try to get info via rocm-smi."""
        try:
            # Try to get GPU name
            result = subprocess.run(
                ['rocm-smi', '--showproductname'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=5,
                text=True
            )
            if result.returncode == 0:
                name = result.stdout.strip().split('\n')[-1].strip()
            else:
                name = "AMD GPU"
            
            # Try to get memory info (may not be available)
            memory_total = None
            memory_used = None
            try:
                result = subprocess.run(
                    ['rocm-smi', '--showmemuse', 'vram'],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    timeout=5,
                    text=True
                )
                # Parse output (format varies)
                if result.returncode == 0:
                    # Basic parsing attempt
                    pass
            except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
                pass
            
            # Try to get utilization
            utilization = None
            try:
                result = subprocess.run(
                    ['rocm-smi', '--showuse'],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    timeout=5,
                    text=True
                )
                if result.returncode == 0:
                    # Parse output (format varies)
                    pass
            except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
                pass
            
            # Try to get temperature
            temperature = None
            try:
                result = subprocess.run(
                    ['rocm-smi', '--showtemp'],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    timeout=5,
                    text=True
                )
                if result.returncode == 0:
                    # Parse temperature from output
                    lines = result.stdout.strip().split('\n')
                    for line in lines:
                        if 'temperature' in line.lower() or 'temp' in line.lower():
                            # Try to extract number
                            match = re.search(r'(\d+\.?\d*)', line)
                            if match:
                                temperature = float(match.group(1))
                                break
            except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
                pass
            
            return {
                'vendor': 'AMD',
                'model': name,
                'memory_total': memory_total,
                'memory_used': memory_used,
                'utilization': utilization,
                'temperature': temperature,
                'power': None
            }
        except FileNotFoundError:
            return None
    
    def _get_sys_info(self) -> Optional[Dict]:
        """Get basic info from /sys filesystem."""
        drm_cards = glob.glob('/sys/class/drm/card*/device')
        for card_path in drm_cards:
            vendor_file = os.path.join(card_path, 'vendor')
            try:
                with open(vendor_file, 'r') as f:
                    vendor_id = f.read().strip()
                    if vendor_id != '0x1002':  # AMD vendor ID
                        continue
            except (OSError, ValueError):
                continue
            
            # Try to get model name
            model_file = os.path.join(card_path, 'uevent')
            model = "AMD GPU"
            try:
                with open(model_file, 'r') as f:
                    for line in f:
                        if line.startswith('PCI_ID='):
                            model = f"AMD GPU ({line.split('=')[1].strip()})"
                            break
            except OSError:
                pass
            
            # Try to get temperature from hwmon
            temperature = None
            hwmon_dirs = glob.glob('/sys/class/hwmon/hwmon*/temp*_input')
            for temp_file in hwmon_dirs:
                try:
                    with open(temp_file, 'r') as f:
                        temp_millidegrees = int(f.read().strip())
                        temperature = temp_millidegrees / 1000.0  # Convert to Celsius
                        break
                except (OSError, ValueError):
                    continue
            
            return {
                'vendor': 'AMD',
                'model': model,
                'memory_total': None,
                'memory_used': None,
                'utilization': None,
                'temperature': temperature,
                'power': None
            }
        
        return None
    
    def get_gpu_info(self) -> Dict:
        """Get AMD GPU information."""
        if not self.is_available():
            raise RuntimeError("AMD GPU not available")
        
        # Try rocm-smi first
        info = self._get_rocm_smi_info()
        if info:
            return info
        
        # Fallback to /sys
        info = self._get_sys_info()
        if info:
            return info
        
        raise RuntimeError("Failed to query AMD GPU information")
    
    def get_processes(self) -> List[Dict]:
        """Get processes using AMD GPU (limited support)."""
        # Process info is not easily available for AMD GPUs
        return []


class IntelBackend(GPUBackend):
    """Intel iGPU backend using /sys filesystem."""
    
    def is_available(self) -> bool:
        """Check if Intel iGPU is available."""
        drm_cards = glob.glob('/sys/class/drm/card*/device/vendor')
        for vendor_file in drm_cards:
            try:
                with open(vendor_file, 'r') as f:
                    vendor_id = f.read().strip()
                    # Intel vendor ID is 0x8086
                    if vendor_id == '0x8086':
                        return True
            except (OSError, ValueError):
                continue
        return False
    
    def get_gpu_info(self) -> Dict:
        """Get Intel iGPU information."""
        if not self.is_available():
            raise RuntimeError("Intel GPU not available")
        
        drm_cards = glob.glob('/sys/class/drm/card*/device')
        for card_path in drm_cards:
            vendor_file = os.path.join(card_path, 'vendor')
            try:
                with open(vendor_file, 'r') as f:
                    vendor_id = f.read().strip()
                    if vendor_id != '0x8086':  # Intel vendor ID
                        continue
            except (OSError, ValueError):
                continue
            
            # Get model name
            model_file = os.path.join(card_path, 'uevent')
            model = "Intel GPU"
            try:
                with open(model_file, 'r') as f:
                    for line in f:
                        if 'PCI_ID' in line or 'PCI_SUBSYS_ID' in line:
                            model = f"Intel iGPU ({line.split('=')[1].strip()})"
                            break
            except OSError:
                pass
            
            # Try to get temperature from hwmon
            temperature = None
            hwmon_dirs = glob.glob('/sys/class/hwmon/hwmon*/temp*_input')
            for temp_file in hwmon_dirs:
                try:
                    with open(temp_file, 'r') as f:
                        temp_millidegrees = int(f.read().strip())
                        temperature = temp_millidegrees / 1000.0
                        break
                except (OSError, ValueError):
                    continue
            
            # Try to get frequency/utilisation from gt directories
            utilization = None
            gt_dirs = glob.glob(os.path.join(card_path, 'gt/gt*/rps_act_freq_mhz'))
            if gt_dirs:
                # Basic utilization estimate based on frequency (very rough)
                # This is not a real utilization percentage
                pass
            
            return {
                'vendor': 'Intel',
                'model': model,
                'memory_total': None,  # Not easily accessible for iGPU
                'memory_used': None,
                'utilization': utilization,
                'temperature': temperature,
                'power': None
            }
        
        raise RuntimeError("Failed to query Intel GPU information")
    
    def get_processes(self) -> List[Dict]:
        """Get processes using Intel iGPU (minimal support)."""
        # Process tracking not easily available for Intel iGPUs
        return []


def get_backend(vendor: str = 'auto') -> Optional[GPUBackend]:
    """
    Get appropriate GPU backend.
    
    Args:
        vendor: 'auto', 'nvidia', 'amd', or 'intel'
    
    Returns:
        GPUBackend instance or None if no GPU available
    """
    if vendor == 'nvidia':
        backend = NVIDIABackend()
        if backend.is_available():
            return backend
        return None
    elif vendor == 'amd':
        backend = AMDBackend()
        if backend.is_available():
            return backend
        return None
    elif vendor == 'intel':
        backend = IntelBackend()
        if backend.is_available():
            return backend
        return None
    else:  # auto
        # Try in order: NVIDIA, AMD, Intel
        for backend_class in [NVIDIABackend, AMDBackend, IntelBackend]:
            backend = backend_class()
            if backend.is_available():
                return backend
        return None
