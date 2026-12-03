"""roofline-router: OpenAI-compatible reverse proxy with prefix-affinity routing and speculation hysteresis."""

from roofline_router.hysteresis import PrefixAffinityRing, RouteDecision, SpeculationHysteresis
from roofline_router.metrics import RouterMetrics
from roofline_router.proxy import RouterConfig, RouterState, create_app

__all__ = [
    "PrefixAffinityRing",
    "RouteDecision",
    "RouterConfig",
    "RouterMetrics",
    "RouterState",
    "SpeculationHysteresis",
    "create_app",
]
__version__ = "0.1.0"
