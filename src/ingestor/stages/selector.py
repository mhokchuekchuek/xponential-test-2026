"""Stage selector — maps stage names to implementations."""

from src.libs.base.selector import BaseToolSelector


class StageSelector(BaseToolSelector):
    """Selector for ingestion pipeline stages.

    Stage order is declared in ``pipeline.yaml``; this only resolves a stage
    name to its implementing class.
    """

    _PROVIDERS = {
        "loader": "src.ingestor.stages.loader.main.LoaderStage",
        "validator": "src.ingestor.stages.validator.main.ValidatorStage",
        "normalizer": "src.ingestor.stages.normalizer.main.NormalizerStage",
        "feature_builder": "src.ingestor.stages.feature_builder.main.FeatureBuilderStage",
        "writer": "src.ingestor.stages.writer.main.WriterStage",
    }
