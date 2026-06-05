"""Base interface for mall chatbot workflows."""

from abc import ABC, abstractmethod

from langgraph.graph import StateGraph


class BaseWorkflow(ABC):
    """Abstract workflow definition.

    Workflows define graph structure but do NOT compile. Compilation with a
    checkpointer (conversation memory) is done by the repository, so the same
    graph can run with or without persistence.
    """

    @abstractmethod
    def build(self) -> StateGraph:
        """Build and return the uncompiled state graph."""
        ...
