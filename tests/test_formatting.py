"""
Tests for formatting functions.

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
import json
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from gpuwhy.formatting import format_text_output, format_json_output, format_process_table


class TestFormatProcessTable(unittest.TestCase):
    """Test format_process_table function."""
    
    def test_format_process_table_empty(self):
        """Test formatting with empty process list."""
        result = format_process_table([], no_color=True)
        self.assertIn('No processes', result)
    
    def test_format_process_table_with_processes(self):
        """Test formatting with processes."""
        processes = [
            {'pid': 1234, 'name': 'python', 'user': 'alice', 'memory': 3200.0, 'utilization': None},
            {'pid': 5678, 'name': 'Xorg', 'user': 'bob', 'memory': 200.0, 'utilization': None}
        ]
        
        result = format_process_table(processes, no_color=True)
        
        self.assertIn('PID', result)
        self.assertIn('1234', result)
        self.assertIn('python', result)
        self.assertIn('3200', result)
        self.assertIn('5678', result)
        self.assertIn('Xorg', result)


class TestFormatTextOutput(unittest.TestCase):
    """Test format_text_output function."""
    
    def test_format_text_output_basic(self):
        """Test basic text output formatting."""
        gpu_data = {
            'gpu': {
                'vendor': 'NVIDIA',
                'model': 'GeForce RTX 3060',
                'utilization': 72.5,
                'memory_used': 4096.0,
                'memory_total': 12288.0,
                'temperature': 71.0,
                'power': 150.0
            },
            'processes': [
                {'pid': 1234, 'name': 'python', 'user': 'alice', 'memory': 3200.0, 'utilization': None}
            ]
        }
        
        summary = {
            'text': 'GPU load is heavily loaded (~72.5%).',
            'load_level': 'heavy',
            'utilization': 72.5,
            'bottleneck': 'gpu',
            'temperature': 71.0,
            'memory_percent': 33.3
        }
        
        result = format_text_output(gpu_data, summary, show_temps=True, no_color=True)
        
        self.assertIn('GPU Overview', result)
        self.assertIn('NVIDIA', result)
        self.assertIn('GeForce RTX 3060', result)
        self.assertIn('72.5', result)
        self.assertIn('4096', result)
        self.assertIn('12288', result)
        self.assertIn('71.0', result)
        self.assertIn('Summary', result)
    
    def test_format_text_output_monitoring(self):
        """Test text output for monitoring mode."""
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
            'processes': [],
            'samples': 10,
            'duration': 20.0
        }
        
        summary = {
            'text': 'GPU load is moderately loaded (~50.0%).',
            'load_level': 'moderate',
            'utilization': 50.0,
            'bottleneck': 'balanced',
            'temperature': 60.0,
            'memory_percent': 50.0
        }
        
        result = format_text_output(gpu_data, summary, show_temps=True, no_color=True)
        
        self.assertIn('peak', result)
        self.assertIn('Samples', result)
        self.assertIn('10', result)


class TestFormatJsonOutput(unittest.TestCase):
    """Test format_json_output function."""
    
    def test_format_json_output_basic(self):
        """Test basic JSON output formatting."""
        gpu_data = {
            'gpu': {
                'vendor': 'NVIDIA',
                'model': 'GeForce RTX 3060',
                'utilization': 72.5,
                'memory_used': 4096.0,
                'memory_total': 12288.0
            },
            'processes': [
                {'pid': 1234, 'name': 'python', 'user': 'alice', 'memory': 3200.0}
            ],
            'timestamp': 1234567890.0
        }
        
        summary = {
            'text': 'GPU load is heavily loaded (~72.5%).',
            'load_level': 'heavy',
            'utilization': 72.5,
            'bottleneck': 'gpu'
        }
        
        result = format_json_output(gpu_data, summary)
        
        # Should be valid JSON
        parsed = json.loads(result)
        
        self.assertIn('gpu', parsed)
        self.assertIn('processes', parsed)
        self.assertIn('summary', parsed)
        self.assertEqual(parsed['gpu']['vendor'], 'NVIDIA')
        self.assertEqual(len(parsed['processes']), 1)
        self.assertEqual(parsed['summary']['load_level'], 'heavy')
    
    def test_format_json_output_monitoring(self):
        """Test JSON output for monitoring mode."""
        gpu_data = {
            'gpu': {
                'vendor': 'NVIDIA',
                'model': 'Test GPU',
                'utilization_avg': 50.0
            },
            'processes': [],
            'samples': 10,
            'duration': 20.0
        }
        
        summary = {
            'text': 'Test summary',
            'load_level': 'moderate'
        }
        
        result = format_json_output(gpu_data, summary)
        parsed = json.loads(result)
        
        self.assertIn('monitoring', parsed)
        self.assertEqual(parsed['monitoring']['samples'], 10)
        self.assertEqual(parsed['monitoring']['duration'], 20.0)


if __name__ == '__main__':
    unittest.main()
