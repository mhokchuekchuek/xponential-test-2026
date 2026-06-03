"""Parser selector."""

from src.libs.base.selector import BaseToolSelector


class ParserSelector(BaseToolSelector):
    """Selector for document parser providers.

    Available providers:
        - pypdf2: Simple text extraction (fast, lightweight)
    """

    _PROVIDERS = {
        "pypdf2": "src.libs.llm.parser.pypdf2.main.PDFParser",
    }
