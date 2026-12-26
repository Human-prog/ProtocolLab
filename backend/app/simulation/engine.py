"""Base protocol simulation engine interface."""

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

TRequest = TypeVar("TRequest")
TResponse = TypeVar("TResponse")


class SimulationEngine(ABC, Generic[TRequest, TResponse]):
    """Base interface for protocol simulation engines.

    Engines are usable independently of the frontend. They produce structured
    simulation events deterministically.
    """

    @abstractmethod
    def simulate(self, request: TRequest, simulation_id: str) -> TResponse:
        """Run a simulation and return structured results."""
        raise NotImplementedError
