"""
Core computation engine for comfort analysis
Handles grid generation and comfort value calculation
"""

import numpy as np
from typing import Dict, Any, Tuple, Optional, Union
from .computation_registry import ComputationRegistry
from .infrastructure import grid_generator, cache_manager


class ComfortComputationEngine:
    """Core engine for computing comfort values on grids"""
    
    def __init__(self):
        self.computation_registry = ComputationRegistry()
        self.cache_manager = cache_manager
    
    def compute_comfort_grid(self, 
                           func_name: str,
                           axes_config: Dict[str, Any],
                           resolution: Tuple[int, int] = (100, 100),
                           fixed_params: Optional[Dict[str, Any]] = None,
                           use_cache: bool = True) -> Dict[str, np.ndarray]:
        """
        Compute comfort values on a regular grid
        
        Parameters
        ----------
        func_name : str
            Name of the comfort function to use
        axes_config : Dict[str, Any]
            Configuration for axes including ranges and variable names
        resolution : Tuple[int, int]
            Grid resolution (nx, ny)
        fixed_params : Optional[Dict[str, Any]]
            Fixed parameters for the comfort function
        use_cache : bool
            Whether to use caching for results
            
        Returns
        -------
        Dict[str, np.ndarray]
            Dictionary containing X, Y grids and Z comfort values
        """
        # Set default fixed parameters
        if fixed_params is None:
            fixed_params = {}
        
        # Check cache first
        if use_cache:
            cache_key = self.cache_manager.get_cache_key(func_name, axes_config, fixed_params)
            cached_result = self.cache_manager.get(cache_key)
            if cached_result is not None:
                return cached_result
        
        # Generate grid
        grid_data = grid_generator.create_grid(axes_config, resolution)
        X = grid_data['X']
        Y = grid_data['Y']
        
        # Get computation function
        try:
            compute_func = self.computation_registry.get_function(func_name)
        except ValueError as e:
            raise ValueError(f"Unknown comfort function: {func_name}. "
                           f"Available functions: {self.computation_registry.get_available_functions()}")
        
        # Extract variable names and ranges
        x_var = grid_data['x_var']
        y_var = grid_data['y_var']
        
        # Prepare parameters for computation
        compute_params = {**fixed_params}
        compute_params[x_var] = X.ravel()
        compute_params[y_var] = Y.ravel()
        
        # Compute comfort values
        try:
            Z = compute_func(**compute_params)
            Z = np.asarray(Z, dtype=float).reshape(X.shape)
        except Exception as e:
            raise RuntimeError(f"Error computing comfort values with {func_name}: {str(e)}")
        
        # Prepare result
        result = {
            'X': X,
            'Y': Y,
            'Z': Z,
            'x_var': x_var,
            'y_var': y_var,
            'resolution': resolution,
            'func_name': func_name,
            'fixed_params': fixed_params
        }
        
        # Cache result
        if use_cache:
            self.cache_manager.put(cache_key, result)
        
        return result
    
    def compute_comfort_points(self, 
                             func_name: str,
                             points: Dict[str, np.ndarray],
                             fixed_params: Optional[Dict[str, Any]] = None) -> np.ndarray:
        """
        Compute comfort values for specific points
        
        Parameters
        ----------
        func_name : str
            Name of the comfort function to use
        points : Dict[str, np.ndarray]
            Dictionary containing point coordinates (e.g., {'tdb': [...], 'rh': [...]})
        fixed_params : Optional[Dict[str, Any]]
            Fixed parameters for the comfort function
            
        Returns
        -------
        np.ndarray
            Array of comfort values
        """
        # Set default fixed parameters
        if fixed_params is None:
            fixed_params = {}
        
        # Get computation function
        try:
            compute_func = self.computation_registry.get_function(func_name)
        except ValueError as e:
            raise ValueError(f"Unknown comfort function: {func_name}")
        
        # Prepare parameters
        compute_params = {**fixed_params}
        for key, value in points.items():
            compute_params[key] = value
        
        # Compute comfort values
        try:
            result = compute_func(**compute_params)
            return np.asarray(result, dtype=float)
        except Exception as e:
            raise RuntimeError(f"Error computing comfort values with {func_name}: {str(e)}")
    
    def get_available_functions(self) -> list:
        """Get list of available comfort functions"""
        return self.computation_registry.get_available_functions()
    
    def get_function_info(self, func_name: str) -> Dict[str, Any]:
        """Get information about a specific function"""
        try:
            func = self.computation_registry.get_function(func_name)
            default_thresholds = self.computation_registry.get_default_thresholds(func_name)
            
            return {
                'name': func_name,
                'function': func,
                'default_thresholds': default_thresholds,
                'description': func.__doc__ or f"Comfort function: {func_name}"
            }
        except ValueError:
            return None
    
    def validate_axes_config(self, axes_config: Dict[str, Any]) -> bool:
        """Validate axes configuration"""
        required_keys = ['x', 'y', 'range']
        
        # Check required keys
        for key in required_keys:
            if key not in axes_config:
                return False
        
        # Check range configuration
        range_config = axes_config['range']
        x_var = axes_config['x']
        y_var = axes_config['y']
        
        if x_var not in range_config or y_var not in range_config:
            return False
        
        # Check range values
        x_range = range_config[x_var]
        y_range = range_config[y_var]
        
        if not (isinstance(x_range, (list, tuple)) and len(x_range) == 2):
            return False
        if not (isinstance(y_range, (list, tuple)) and len(y_range) == 2):
            return False
        
        if x_range[0] >= x_range[1] or y_range[0] >= y_range[1]:
            return False
        
        return True
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        return self.cache_manager.get_stats()
    
    def clear_cache(self):
        """Clear the computation cache"""
        self.cache_manager.clear()


# Global instance
comfort_engine = ComfortComputationEngine()
