"""Seyir: which moving objects are certainly in a zone, and which possibly, if every place grows less certain since the last report."""
from .fleet import METHODS, Answer, Fleet, gulf

__all__ = ["Fleet", "Answer", "METHODS", "gulf"]
__version__ = "0.1.0"
