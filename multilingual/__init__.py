__all__ = ["MultilingualLegalPipeline"]


def __getattr__(name):
    if name == "MultilingualLegalPipeline":
        from .pipeline import MultilingualLegalPipeline
        return MultilingualLegalPipeline

    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")