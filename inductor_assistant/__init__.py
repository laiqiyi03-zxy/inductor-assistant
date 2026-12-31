"""平面螺旋电感与磁性薄膜电感设计助手。"""
from .core import DesignInput, DesignResult, estimate, fmt_l
from .scan import pareto_front, scan

__all__ = ["DesignInput", "DesignResult", "estimate", "fmt_l", "scan", "pareto_front"]
__version__ = "0.1.0"
