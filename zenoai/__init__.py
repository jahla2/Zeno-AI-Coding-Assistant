"""
ZenoAI - Interactive Coding Assistant

A clean, well-architected AI coding assistant following clean architecture principles.

Architecture:
- app/: Application layer (CLI, main entry points)
- domain/: Domain layer (business logic, services, entities)
- infrastructure/: Infrastructure layer (external concerns like UI, LLM, storage)
- shared/: Shared utilities, constants, exceptions
"""

__version__ = "1.0.0"
__author__ = "ReyLabX"

# Main exports
from .app.main import CleanAgent
from .shared.exceptions import ZenoAIError
from .shared.constants import DEFAULT_MODEL

__all__ = [
    "CleanAgent",
    "ZenoAIError", 
    "DEFAULT_MODEL"
]