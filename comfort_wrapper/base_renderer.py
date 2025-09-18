"""
Base renderer class for comfort charts
Defines the interface that all renderers must implement
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, Union
import numpy as np


class ComfortRenderer(ABC):
    """Abstract base class for all comfort chart renderers"""
    
    @abstractmethod
    def render(self, data: Dict[str, np.ndarray], axes: Dict[str, Any], 
               fixed_params: Optional[Dict[str, Any]] = None, **kwargs) -> Any:
        """
        Render the comfort chart
        
        Parameters
        ----------
        data : Dict[str, np.ndarray]
            Dictionary containing computed comfort values and grid data
        axes : Dict[str, Any]
            Axes configuration including ranges and variable names
        fixed_params : Optional[Dict[str, Any]]
            Fixed parameters used in computation
        **kwargs : 
            Renderer-specific parameters
            
        Returns
        -------
        Any
            The rendered chart object (matplotlib figure, plotly figure, etc.)
        """
        pass
    
    @abstractmethod
    def get_supported_functions(self) -> list:
        """Get list of comfort functions this renderer supports"""
        pass
    
    @abstractmethod
    def get_required_axes(self) -> Dict[str, Any]:
        """Get required axes configuration for this renderer"""
        pass
    
    @abstractmethod
    def get_renderer_name(self) -> str:
        """Get the name of this renderer"""
        pass


class RendererRegistry:
    """Registry for managing all available renderers"""
    
    def __init__(self):
        self._renderers = {}
    
    def register(self, renderer: ComfortRenderer):
        """Register a new renderer"""
        name = renderer.get_renderer_name()
        self._renderers[name] = renderer
    
    def get_renderer(self, name: str) -> Optional[ComfortRenderer]:
        """Get a renderer by name"""
        return self._renderers.get(name)
    
    def list_renderers(self) -> list:
        """List all available renderers"""
        return list(self._renderers.keys())
    
    def get_supported_functions(self, renderer_name: str) -> list:
        """Get supported functions for a specific renderer"""
        renderer = self.get_renderer(renderer_name)
        if renderer:
            return renderer.get_supported_functions()
        return []
