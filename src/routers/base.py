"""Common router interface: every algorithm plugs into FabEnvironment the same way."""
from abc import ABC, abstractmethod


class BaseRouter(ABC):
    name = "Base"

    def reset(self, env):
        """Called once when attached to an environment."""

    @abstractmethod
    def plan(self, env, oht_ids) -> dict:
        """Return {oht_id: path} for vehicles that currently have no valid path."""

    def periodic(self, env) -> dict:
        """Called every tick before `plan`; may return re-routes for any vehicle."""
        return {}
