"""Provider-independent trusted invocation routes and independence policy."""

from dataclasses import dataclass
from pathlib import Path

from .contract import VERSION, require, validate_type


@dataclass(frozen=True)
class SemanticResponse:
    """Trusted adapter envelope. The model supplies only the payload bytes."""

    payload: bytes
    native_trace: dict


class RouteUnavailable(Exception):
    """The configured capability could not complete its invocation."""


@dataclass(frozen=True)
class SemanticRoute:
    route_id: str
    level: str
    model: str
    configuration: str
    invoke: object
    separate_context: bool = False
    test_double: bool = False
    zero_incremental_cost: bool = False

    def describe(self):
        require(self.zero_incremental_cost and callable(self.invoke), "E_ROUTE")
        result = {
            "id": self.route_id, "level": self.level, "model": self.model,
            "configuration": self.configuration, "separate_context": self.separate_context,
            "test_double": self.test_double, "incremental_cost": 0,
        }
        validate_type(result, "route")
        return result


def independent(generator, verifier, test_mode):
    if (not generator or not verifier or generator["id"] == verifier["id"]
            or not verifier["separate_context"]
            or not test_mode and (generator["test_double"] or verifier["test_double"])):
        return False
    if verifier["level"] == "V4":
        return verifier["model"] is None
    return (verifier["level"] == "V3" and verifier["model"] is not None
            and generator["model"] is not None and
            verifier["model"].casefold() != generator["model"].casefold())


def load_prompts(skill_root):
    """Load reviewed prompts through the host integration, never through model output."""
    from .contract import OPERATIONS
    return {operation: (Path(skill_root) / "prompts" / f"{operation}-{VERSION}.md").read_text(
        encoding="utf-8") for operation in OPERATIONS}
