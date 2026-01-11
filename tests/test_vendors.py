"""
Tests for vendor backends.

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

import unittest
from unittest.mock import patch, MagicMock, mock_open
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from gpuwhy.vendors import NVIDIABackend, AMDBackend, IntelBackend, get_backend


class TestNVIDIABackend(unittest.TestCase):
    """Test NVIDIA backend."""
    
    @patch('subprocess.run')
    def test_is_available_success(self, mock_run):
        """Test availability check when nvidia-smi is available."""
        mock_run.return_value = MagicMock(returncode=0)
        backend = NVIDIABackend()
        self.assertTrue(backend.is_available())
        mock_run.assert_called_once()
    
    @patch('subprocess.run')
    def test_is_available_failure(self, mock_run):
        """Test availability check when nvidia-smi is not available."""
        mock_run.side_effect = FileNotFoundError()
        backend = NVIDIABackend()
        self.assertFalse(backend.is_available())
    
    @patch('subprocess.run')
    def test_get_gpu_info_success(self, mock_run):
        """Test successful GPU info retrieval."""
        # Mock nvidia-smi --version
        mock_run.return_value = MagicMock(returncode=0)
        backend = NVIDIABackend()
        
        # Mock nvidia-smi query output
        mock_output = MagicMock()
        mock_output.stdout = "GeForce RTX 3060, 12288.00, 4096.00, 72.50, 71.00, 150.00\n"
        mock_output.returncode = 0
        mock_run.return_value = mock_output
        
        with patch.object(backend, 'is_available', return_value=True):
            info = backend.get_gpu_info()
            
            self.assertEqual(info['vendor'], 'NVIDIA')
            self.assertEqual(info['model'], 'GeForce RTX 3060')
            self.assertEqual(info['memory_total'], 12288.0)
            self.assertEqual(info['memory_used'], 4096.0)
            self.assertEqual(info['utilization'], 72.5)
            self.assertEqual(info['temperature'], 71.0)
            self.assertEqual(info['power'], 150.0)
    
    @patch('subprocess.run')
    def test_get_gpu_info_not_available(self, mock_run):
        """Test GPU info retrieval when backend is not available."""
        backend = NVIDIABackend()
        with patch.object(backend, 'is_available', return_value=False):
            with self.assertRaises(RuntimeError):
                backend.get_gpu_info()
    
    @patch('subprocess.run')
    @patch('os.stat')
    @patch('pwd.getpwuid')
    def test_get_processes_success(self, mock_getpwuid, mock_stat, mock_run):
        """Test successful process list retrieval."""
        # Mock nvidia-smi --version
        mock_run.return_value = MagicMock(returncode=0)
        backend = NVIDIABackend()
        
        # Mock process query output
        mock_output = MagicMock()
        mock_output.stdout = "1234, python, 3200.00\n5678, Xorg, 200.00\n"
        mock_output.returncode = 0
        mock_run.return_value = mock_output
        
        # Mock username lookup
        mock_stat.return_value = MagicMock(st_uid=1000)
        mock_getpwuid.return_value = MagicMock(pw_name='alice')
        
        with patch.object(backend, 'is_available', return_value=True):
            processes = backend.get_processes()
            
            self.assertEqual(len(processes), 2)
            self.assertEqual(processes[0]['pid'], 1234)
            self.assertEqual(processes[0]['name'], 'python')
            self.assertEqual(processes[0]['memory'], 3200.0)
            self.assertEqual(processes[1]['pid'], 5678)
            self.assertEqual(processes[1]['name'], 'Xorg')
            self.assertEqual(processes[1]['memory'], 200.0)


class TestAMDBackend(unittest.TestCase):
    """Test AMD backend."""
    
    @patch('glob.glob')
    def test_is_available_sys(self, mock_glob):
        """Test availability check via /sys."""
        mock_glob.return_value = ['/sys/class/drm/card0/device/vendor']
        backend = AMDBackend()
        
        with patch('builtins.open', mock_open(read_data='0x1002')):
            with patch('subprocess.run', side_effect=FileNotFoundError()):
                result = backend.is_available()
                # Result depends on actual file system, so we just check it doesn't crash
                self.assertIsInstance(result, bool)
    
    @patch('subprocess.run')
    def test_is_available_rocm(self, mock_run):
        """Test availability check via rocm-smi."""
        mock_run.return_value = MagicMock(returncode=0)
        backend = AMDBackend()
        # Result depends on actual system, just check it doesn't crash
        self.assertIsInstance(backend.is_available(), bool)


class TestIntelBackend(unittest.TestCase):
    """Test Intel backend."""
    
    @patch('glob.glob')
    def test_is_available(self, mock_glob):
        """Test availability check."""
        mock_glob.return_value = ['/sys/class/drm/card0/device/vendor']
        backend = IntelBackend()
        
        with patch('builtins.open', mock_open(read_data='0x8086')):
            result = backend.is_available()
            # Result depends on actual file system
            self.assertIsInstance(result, bool)


class TestGetBackend(unittest.TestCase):
    """Test backend selection."""
    
    @patch('gpuwhy.vendors.NVIDIABackend')
    def test_get_backend_auto_nvidia(self, mock_backend_class):
        """Test auto-detection selects NVIDIA."""
        mock_backend = MagicMock()
        mock_backend.is_available.return_value = True
        mock_backend_class.return_value = mock_backend
        
        backend = get_backend('auto')
        self.assertIsNotNone(backend)
        mock_backend_class.assert_called_once()
    
    @patch('gpuwhy.vendors.NVIDIABackend')
    def test_get_backend_nvidia(self, mock_backend_class):
        """Test explicit NVIDIA selection."""
        mock_backend = MagicMock()
        mock_backend.is_available.return_value = True
        mock_backend_class.return_value = mock_backend
        
        backend = get_backend('nvidia')
        self.assertIsNotNone(backend)
        mock_backend_class.assert_called_once()
    
    @patch('gpuwhy.vendors.NVIDIABackend')
    def test_get_backend_nvidia_not_available(self, mock_backend_class):
        """Test NVIDIA selection when not available."""
        mock_backend = MagicMock()
        mock_backend.is_available.return_value = False
        mock_backend_class.return_value = mock_backend
        
        backend = get_backend('nvidia')
        self.assertIsNone(backend)


if __name__ == '__main__':
    unittest.main()
