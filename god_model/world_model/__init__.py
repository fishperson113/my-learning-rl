"""Train and load the action-conditioned spatial JEPA."""

from .model import JEPA, load_jepa
from .training import JEPASettings, fit_jepa

__all__ = ["JEPA", "JEPASettings", "fit_jepa", "load_jepa"]
