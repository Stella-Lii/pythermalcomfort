"""
Comfort Wrapper Package
A unified interface for thermal comfort analysis and visualization
"""

from .main_wrapper import (
    generate_chart,
    analyze_comfort,
    get_available_options,
    save_to_dataframe,
    generate_set_bands,
    generate_set_scatter
)

from .core_engine import comfort_engine
from .base_renderer import ComfortRenderer, RendererRegistry
from .renderers import TdbRhBandRenderer, ScatterRenderer
from .infrastructure import (
    grid_generator,
    style_manager,
    cache_manager,
    threshold_mapper
)

__version__ = "1.0.0"
__author__ = "Comfort Wrapper Team"

__all__ = [
    # Main functions
    'generate_chart',
    'analyze_comfort', 
    'get_available_options',
    'save_to_dataframe',
    
    # Convenience functions
    'generate_set_bands',
    'generate_set_scatter',
    
    # Core components
    'comfort_engine',
    
    # Renderer classes
    'ComfortRenderer',
    'RendererRegistry',
    'TdbRhBandRenderer',
    'ScatterRenderer',
    
    # Infrastructure
    'grid_generator',
    'style_manager',
    'cache_manager',
    'threshold_mapper'
]
