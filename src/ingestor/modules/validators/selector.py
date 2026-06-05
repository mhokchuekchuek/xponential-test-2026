"""Validator selector — maps schema logical types to validator modules."""

from src.libs.base.selector import BaseToolSelector


class ValidatorSelector(BaseToolSelector):
    """Selector for typed validator modules.

    Logical field types from ``schemas.<name>.fields.<col>.type`` resolve to a
    validator implementation. Unknown types fall back to ``text`` at the stage
    level.
    """

    _PROVIDERS = {
        "text": "src.ingestor.modules.validators.text.main.TextValidator",
        "category": "src.ingestor.modules.validators.text.main.TextValidator",
        "mall": "src.ingestor.modules.validators.mall.main.MallValidator",
        "time": "src.ingestor.modules.validators.time.main.TimeValidator",
        "floor": "src.ingestor.modules.validators.floor.main.FloorValidator",
    }
