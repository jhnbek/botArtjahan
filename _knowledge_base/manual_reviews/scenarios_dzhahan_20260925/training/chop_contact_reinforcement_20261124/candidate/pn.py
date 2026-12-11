"""Shared current PN class with an independently validated prior author scale."""
from knowledge_bot.detector_prototype import PARANORMAL_RANGE_ATR, is_paranormal_range
from knowledge_bot.paranormal_scale import prior_author_atr_observation


def paranormal_observation(bars, index, *, interval_ms=None):
    scale = prior_author_atr_observation(bars, index, interval_ms=interval_ms)
    if scale['value'] is None:
        return dict(confirmed=None, scale=scale, criterion='High-Low >= 1.8 prior closed author ATR')
    bar = bars[index]
    high = bar.get('high') if isinstance(bar, dict) else bar.high
    low = bar.get('low') if isinstance(bar, dict) else bar.low
    return dict(confirmed=is_paranormal_range(high, low, scale['value']), scale=scale,
                criterion='High-Low >= 1.8 prior closed author ATR')
