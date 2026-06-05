"""Normalizer selector — maps schema logical types to normalizer modules."""

from src.libs.base.selector import BaseToolSelector


class NormalizerSelector(BaseToolSelector):
    """Selector for typed normalizer modules.

    Logical field types from ``schemas.<name>.fields.<col>.type`` resolve to a
    normalizer implementation. Unknown types fall back to ``text`` at the stage
    level.
    """

    _PROVIDERS = {
        "text": "src.ingestor.modules.normalizers.text.main.TextNormalizer",
        "category": "src.ingestor.modules.normalizers.text.main.TextNormalizer",
        "mall": "src.ingestor.modules.normalizers.mall.main.MallNormalizer",
        "time": "src.ingestor.modules.normalizers.time.main.TimeNormalizer",
        "floor": "src.ingestor.modules.normalizers.floor.main.FloorNormalizer",
    }
