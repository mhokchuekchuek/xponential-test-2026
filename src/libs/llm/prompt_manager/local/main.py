"""Local filesystem prompt manager."""

from pathlib import Path
from typing import Any, Optional

from src.libs.llm.prompt_manager.base import BasePromptManager


class LocalPromptManager(BasePromptManager):
    """Read prompt templates from a local directory."""

    _EXTENSIONS = (".txt", ".prompt")

    def __init__(self, prompt_dir: str | Path, **kwargs: Any):
        self.prompt_dir = Path(prompt_dir)

    def get_prompt(
        self,
        name: str,
        version: Optional[int] = None,
        label: Optional[str] = None,
    ) -> str:
        """Get a prompt template by name."""
        if version is not None or label is not None:
            raise ValueError("LocalPromptManager does not support version or label lookup.")

        prompt_path = self._resolve_prompt_path(name)
        return prompt_path.read_text(encoding="utf-8")

    def upload_prompt(
        self,
        name: str,
        prompt: str,
        config: Optional[dict] = None,
        labels: Optional[list] = None,
    ) -> Any:
        """Local prompt files are source-controlled, not uploaded at runtime."""
        raise NotImplementedError("LocalPromptManager does not support prompt upload.")

    def is_available(self) -> bool:
        """Check whether the prompt directory exists."""
        return self.prompt_dir.is_dir()

    def _resolve_prompt_path(self, name: str) -> Path:
        prompt_name = Path(name)
        if prompt_name.is_absolute() or ".." in prompt_name.parts:
            raise ValueError(f"Invalid prompt name: {name}")

        candidates = []
        if prompt_name.suffix:
            candidates.append(self.prompt_dir / prompt_name)
        else:
            candidates.extend(self.prompt_dir / f"{name}{suffix}" for suffix in self._EXTENSIONS)

        for candidate in candidates:
            if candidate.is_file():
                return candidate

        candidate_names = ", ".join(str(path) for path in candidates)
        raise FileNotFoundError(f"Prompt '{name}' not found. Checked: {candidate_names}")
