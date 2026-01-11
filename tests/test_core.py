"""
Tests for core logic.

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
from unittest.mock import MagicMock
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from gpuwhy.core import collect_gpu_data, monitor_gpu_data, generate_summary


class TestCollectGpuData(unittest.TestCase):
    """Test collect_gpu_data function."""
    
    def test_collect_gpu_data_success(self):
        """Test successful data collection."""
        mock_backend = MagicMock()
        mock_backend.get_gpu_info.return_value = {
            'vendor': 'NVIDIA',
            'model': 'GeForce RTX 3060',
            'memory_total': 12288.0,
            'memory_used': 4096.0,
            'utilization': 72.5,
            'temperature': 71.0,
            'power': 150.0
        }
        mock_backend.get_processes.return_value = [
            {'pid': 1234, 'name': 'python', 'user': 'alice', 'memory': 3200.0, 'utilization': None},
            {'pid': 5678, 'name': 'Xorg', 'user': 'alice', 'memory': 200.0, 'utilization': None}
        ]
        
        result = collect_gpu_data(mock_backend, top_n=5)
        
        self.assertIn('gpu', result)
        self.assertIn('processes', result)
        self.assertIn('timestamp', result)
        self.assertEqual(len(result['processes']), 2)
        self.assertEqual(result['processes'][0]['pid'], 1234)
        self.assertEqual(result['processes'][0]['memory'], 3200.0)
    
    def test_collect_gpu_data_top_n(self):
        """Test top_n limit."""
        mock_backend = MagicMock()
        mock_backend.get_gpu_info.return_value = {
            'vendor': 'NVIDIA',
            'model': 'Test GPU',
            'utilization': 50.0
        }
        mock_backend.get_processes.return_value = [
            {'pid': i, 'name': f'proc{i}', 'user': 'user', 'memory': 1000.0 - i * 100, 'utilization': None}
            for i in range(10)
        ]
        
        result = collect_gpu_data(mock_backend, top_n=5)
        
        self.assertEqual(len(result['processes']), 5)


class TestGenerateSummary(unittest.TestCase):
    """Test generate_summary function."""
    
    def test_generate_summary_idle(self):
        """Test summary for idle GPU."""
        gpu_data = {
            'gpu': {
                'vendor': 'NVIDIA',
                'model': 'Test GPU',
                'utilization': 5.0,
                'memory_used': 100.0,
                'memory_total': 12000.0,
                'temperature': 40.0
            },
            'processes': []
        }
        
        summary = generate_summary(gpu_data, is_monitoring=False)
        
        self.assertEqual(summary['load_level'], 'idle')
        self.assertEqual(summary['bottleneck'], 'cpu')
        self.assertIn('idle', summary['text'].lower())
    
    def test_generate_summary_moderate(self):
        """Test summary for moderately loaded GPU."""
        gpu_data = {
            'gpu': {
                'vendor': 'NVIDIA',
                'model': 'Test GPU',
                'utilization': 50.0,
                'memory_used': 6000.0,
                'memory_total': 12000.0,
                'temperature': 60.0
            },
            'processes': [
                {'pid': 1234, 'name': 'python', 'user': 'alice', 'memory': 4000.0, 'utilization': None}
            ]
        }
        
        summary = generate_summary(gpu_data, is_monitoring=False)
        
        self.assertEqual(summary['load_level'], 'moderate')
        self.assertEqual(summary['bottleneck'], 'balanced')
        self.assertIn('moderately', summary['text'].lower())
    
    def test_generate_summary_heavy(self):
        """Test summary for heavily loaded GPU."""
        gpu_data = {
            'gpu': {
                'vendor': 'NVIDIA',
                'model': 'Test GPU',
                'utilization': 90.0,
                'memory_used': 11000.0,
                'memory_total': 12000.0,
                'temperature': 80.0
            },
            'processes': [
                {'pid': 1234, 'name': 'python', 'user': 'alice', 'memory': 8000.0, 'utilization': None}
            ]
        }
        
        summary = generate_summary(gpu_data, is_monitoring=False)
        
        self.assertEqual(summary['load_level'], 'heavy')
        self.assertEqual(summary['bottleneck'], 'gpu')
        self.assertIn('heavily', summary['text'].lower())
    
    def test_generate_summary_monitoring(self):
        """Test summary for monitoring mode."""
        gpu_data = {
            'gpu': {
                'vendor': 'NVIDIA',
                'model': 'Test GPU',
                'utilization_avg': 50.0,
                'utilization_max': 80.0,
                'memory_used_avg': 6000.0,
                'memory_used_max': 8000.0,
                'memory_total': 12000.0,
                'temperature_avg': 60.0,
                'temperature_max': 70.0
            },
            'processes': []
        }
        
        summary = generate_summary(gpu_data, is_monitoring=True)
        
        self.assertEqual(summary['load_level'], 'moderate')
        self.assertIn('average', summary['text'].lower())


if __name__ == '__main__':
    unittest.main()
