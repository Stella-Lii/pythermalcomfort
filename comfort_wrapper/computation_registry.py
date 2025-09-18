"""
Computation registry for comfort functions
Provides unified interface for SET comfort calculation function
"""

from typing import Dict, Any, Optional, Union
import numpy as np
from pythermalcomfort.models import set_tmp


class ComputationRegistry:
    """Registry for comfort calculation functions with unified signature"""
    
    @staticmethod
    def compute_set(tdb: Union[float, np.ndarray], 
                   rh: Union[float, np.ndarray], 
                   **fixed_params) -> Union[float, np.ndarray]:
        """
        Compute SET (Standard Effective Temperature)
        
        Parameters
        ----------
        tdb : Union[float, np.ndarray]
            Dry bulb temperature (°C)
        rh : Union[float, np.ndarray]
            Relative humidity (%)
        **fixed_params : 
            Additional parameters (tr, v, met, clo, etc.)
            
        Returns
        -------
        Union[float, np.ndarray]
            SET values
        """
        # Set default parameters
        default_params = {
            'tr': 25.0,
            'v': 0.15,
            'met': 1.2,
            'clo': 0.5,
            'wme': 0.0,
            'body_surface_area': 1.8258,
            'p_atm': 101325.0,
            'position': 'standing'
        }
        
        # Update with user parameters
        default_params.update(fixed_params)
        
        # Handle scalar vs array inputs
        if np.isscalar(tdb):
            result = set_tmp(
                tdb=tdb,
                rh=rh,
                **default_params
            )
            return result.set
        else:
            # Handle array inputs
            N = tdb.size
            args = {k: np.full(N, float(v)) for k, v in default_params.items() 
                   if k != 'position'}
            args['position'] = np.array([default_params['position']] * N, dtype=object)
            args['tdb'] = tdb.ravel().astype(float)
            args['rh'] = rh.ravel().astype(float)
            
            result = set_tmp(
                **args,
                round_output=False,
                limit_inputs=True
            )
            return np.asarray(result.set, dtype=float).reshape(tdb.shape)
    

    
    @classmethod
    def get_available_functions(cls) -> list:
        """Get list of available computation functions"""
        return ['compute_set']
    
    @classmethod
    def get_function(cls, func_name: str):
        """Get a computation function by name"""
        if hasattr(cls, func_name):
            return getattr(cls, func_name)
        else:
            raise ValueError(f"Unknown function: {func_name}")
    
    @classmethod
    def get_default_thresholds(cls, func_name: str) -> list:
        """Get default thresholds for a specific function"""
        thresholds_map = {
            'compute_set': [22, 24, 26, 28, 30]
        }
        return thresholds_map.get(func_name, [])
