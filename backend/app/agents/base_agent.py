from abc import ABC, abstractmethod
from typing import Any, Dict, Tuple, Union


AgentResult = Union[
    str,                     # simple response
    Tuple[str, Dict[str, Any] | None]  # response + optional session/state
]


class BaseAgent(ABC):


    @abstractmethod
    async def handle(
        self,
        message: str,
        history: list,
        context: dict
    ) -> AgentResult:
        pass