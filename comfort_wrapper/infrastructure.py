"""
Infrastructure layer for comfort wrapper
Provides grid generation, style management, caching, and threshold mapping
"""

import numpy as np
from typing import Dict, Any, Tuple, Optional
from functools import lru_cache
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors


class GridGenerator:
    """Grid generator for comfort analysis"""
    
    @staticmethod
    def create_grid(axes_config: Dict[str, Any], resolution: Tuple[int, int] = (100, 100)) -> Dict[str, np.ndarray]:
        """
        Create a regular grid for comfort analysis
        
        Parameters
        ----------
        axes_config : Dict[str, Any]
            Configuration for axes including ranges and variable names
        resolution : Tuple[int, int]
            Grid resolution (nx, ny)
            
        Returns
        -------
        Dict[str, np.ndarray]
            Dictionary containing X, Y grids and flattened coordinates
        """
        nx, ny = resolution
        
        # Extract ranges
        x_var = axes_config.get('x', 'tdb')
        y_var = axes_config.get('y', 'rh')
        x_range = axes_config['range'].get(x_var, (15, 40))
        y_range = axes_config['range'].get(y_var, (20, 90))
        
        # Create grid
        xv = np.linspace(x_range[0], x_range[1], nx)
        yv = np.linspace(y_range[0], y_range[1], ny)
        X, Y = np.meshgrid(xv, yv)
        
        return {
            'X': X,
            'Y': Y,
            'x_coords': xv,
            'y_coords': yv,
            'x_var': x_var,
            'y_var': y_var,
            'resolution': resolution
        }


class StyleManager:
    """Style theme manager for charts"""
    
    _themes = {
        'default': {
            'colors': {
                'set': ["#08519c", "#3182bd", "#74c476", "#feb24c", "#fd8d3c", "#d7301f"]
            },
            'background_color': '#f0f8ff',
            'grid_color': 'white',
            'line_width': 1.4,
            'alpha': 0.85
        },
        'professional': {
            'colors': {
                'set': ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b"]
            },
            'background_color': 'white',
            'grid_color': '#e0e0e0',
            'line_width': 2.0,
            'alpha': 0.9
        }
    }
    
    @classmethod
    def get_theme(cls, theme_name: str = 'default') -> Dict[str, Any]:
        """Get a style theme by name"""
        return cls._themes.get(theme_name, cls._themes['default'])
    
    @classmethod
    def get_colors(cls, theme_name: str, function_name: str = 'set') -> list:
        """Get colors for a specific function and theme"""
        theme = cls.get_theme(theme_name)
        return theme['colors']['set']
    
    @classmethod
    def get_background_color(cls, theme_name: str = 'default') -> str:
        """Get background color for a theme"""
        theme = cls.get_theme(theme_name)
        return theme['background_color']
    
    @classmethod
    def get_grid_color(cls, theme_name: str = 'default') -> str:
        """Get grid color for a theme"""
        theme = cls.get_theme(theme_name)
        return theme['grid_color']


class CacheManager:
    """LRU cache manager for computation results"""
    
    def __init__(self, max_size: int = 1000):
        self.max_size = max_size
        self._cache = {}
        self._access_order = []
    
    def get_cache_key(self, func_name: str, axes_config: Dict, fixed_params: Dict) -> str:
        """Generate a cache key for the given parameters"""
        import hashlib
        import json
        
        # Create a hashable representation of the configuration
        config_str = json.dumps({
            'func': func_name,
            'axes': axes_config,
            'params': fixed_params
        }, sort_keys=True)
        
        return hashlib.md5(config_str.encode()).hexdigest()
    
    def get(self, key: str) -> Optional[Any]:
        """Get a value from cache"""
        if key in self._cache:
            # Update access order
            self._access_order.remove(key)
            self._access_order.append(key)
            return self._cache[key]
        return None
    
    def put(self, key: str, value: Any):
        """Put a value in cache"""
        if key in self._cache:
            # Update access order
            self._access_order.remove(key)
        else:
            # Check if cache is full
            if len(self._cache) >= self.max_size:
                # Remove least recently used item
                lru_key = self._access_order.pop(0)
                del self._cache[lru_key]
        
        self._cache[key] = value
        self._access_order.append(key)
    
    def clear(self):
        """Clear the cache"""
        self._cache.clear()
        self._access_order.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        return {
            'size': len(self._cache),
            'max_size': self.max_size,
            'hit_rate': 0.0  # Could be implemented with hit/miss counters
        }


class ThresholdMapper:
    """Threshold mapping manager for different comfort functions"""
    
    _default_thresholds = {
        'compute_set': [22, 24, 26, 28, 30]
    }
    
    _default_labels = {
        'compute_set': ["Cold", "Cool", "Comfort", "Warm", "Hot", "Very Hot"]
    }
    
    @classmethod
    def get_default_thresholds(cls, func_name: str) -> list:
        """Get default thresholds for a function"""
        return cls._default_thresholds.get(func_name, [])
    
    @classmethod
    def get_default_labels(cls, func_name: str) -> list:
        """Get default labels for a function"""
        return cls._default_labels.get(func_name, [])
    
    @classmethod
    def validate_thresholds(cls, thresholds: list) -> bool:
        """Validate that thresholds are strictly increasing"""
        if not thresholds or len(thresholds) < 1:
            return False
        
        for i in range(1, len(thresholds)):
            if thresholds[i] <= thresholds[i-1]:
                return False
        
        return True
    
    @classmethod
    def get_band_count(cls, thresholds: list) -> int:
        """Get the number of bands based on thresholds"""
        return len(thresholds) + 1


# Global instances
grid_generator = GridGenerator()
style_manager = StyleManager()
cache_manager = CacheManager()
threshold_mapper = ThresholdMapper()
