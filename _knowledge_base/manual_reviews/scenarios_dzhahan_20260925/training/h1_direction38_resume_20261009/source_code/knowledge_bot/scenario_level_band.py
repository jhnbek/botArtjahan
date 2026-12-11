"""Pixel support of an author's supplied line under historical calibration.

This is an observation interval, not a guaranteed bound on the true market
level. The existing image-to-price transform uses the historical screenshot;
it is retrospective calibration, never a claim of a live level detector.
No entry labels, decisions, future candle geometry, or ATR buffer select it.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path

import numpy as np
from PIL import Image

from .scenario_chart_geometry import chart_color_masks
from .scenario_market_match import price_at_y


def _unavailable(reason):
    return dict(lower=None, upper=None, status='unavailable', reason=reason,
                source=None, guaranteed_true_level_interval=False,
                calibration_is_retrospective=True)


def _finite_number(value, *, positive=False):
    return (not isinstance(value, bool) and isinstance(value, (int, float))
            and math.isfinite(value) and (not positive or value > 0))


def level_band_from_alignment(collection, case, row):
    """Return the selected blue line's pixel-cell support in price units.

    Unsupported or absent calibration explicitly returns ``unavailable`` with
    null bounds. Inconsistent identities, hashes, levels, or image geometry
    raise ValueError: source corruption cannot become an exact-level fallback.
    ``row`` is the matching hourly (or explicitly daily-level) alignment row.
    """
    if not isinstance(case, dict):
        raise ValueError('level_band_invalid_case')
    methods = {'reviewed_existing_blue_level', 'single_existing_blue_level',
               'daily_single_existing_blue_level'}
    if case.get('level_method') not in methods:
        return _unavailable('unsupported_level_source')
    if row is None:
        return _unavailable('alignment_missing')
    if not isinstance(row, dict):
        raise ValueError('level_band_invalid_alignment')
    if row.get('accepted') is not True:
        return _unavailable('alignment_not_accepted')
    sid, level, y = case.get('scenario_id'), case.get('level'), case.get('level_y')
    if (type(sid) is not int or sid < 0 or not _finite_number(level, positive=True)
            or not _finite_number(y)):
        raise ValueError('level_band_invalid_case_coordinates')
    if row.get('scenario_id') != sid:
        raise ValueError('level_band_scenario_mismatch')
    for observed, expected in (('symbol', 'market_symbol'), ('category', 'market_category')):
        if not case.get(expected) or row.get(observed) != case[expected]:
            raise ValueError('level_band_market_identity_mismatch')
    daily = case['level_method'].startswith('daily_')
    timeframe, cache_key = ('1D', 'daily') if daily else ('1H', 'hourly')
    if row.get('interval_ms') != (86_400_000 if daily else 3_600_000):
        return _unavailable('alignment_timeframe_not_level_source')
    if (not case.get(f'source_{cache_key}_cache')
            or row.get('cache_file') != case[f'source_{cache_key}_cache']):
        raise ValueError('level_band_market_cache_mismatch')
    fingerprint = row.get('fingerprint')
    if not isinstance(fingerprint, dict):
        raise ValueError('level_band_fingerprint_missing')
    levels = fingerprint.get('levels_y')
    if (not isinstance(levels, list) or any(not _finite_number(v) for v in levels)
            or sum(math.isclose(v, y, rel_tol=0., abs_tol=1e-9) for v in levels) != 1):
        raise ValueError('level_band_selected_line_mismatch')
    if row.get('price_axis_scale') not in ('log', 'linear'):
        return _unavailable('unsupported_price_axis')
    if (not _finite_number(row.get('price_axis_slope'), positive=True)
            or not _finite_number(row.get('price_axis_intercept'))):
        raise ValueError('level_band_invalid_price_geometry')
    reconstructed = price_at_y(row, y)
    if not _finite_number(reconstructed, positive=True) or not math.isclose(
            reconstructed, level, rel_tol=1e-12, abs_tol=0.):
        raise ValueError('level_band_reconstructed_level_mismatch')

    relative = f'images/{timeframe}_{sid}.jpg'
    root = Path(collection).resolve()
    image_path = (root / relative).resolve()
    if not image_path.is_relative_to(root):
        raise ValueError('level_band_image_outside_collection')
    expected_hash = fingerprint.get('source_sha256')
    case_hashes = case.get('source_images_sha256', {})
    if (not isinstance(expected_hash, str) or len(expected_hash) != 64
            or not isinstance(case_hashes, dict) or case_hashes.get(relative) != expected_hash):
        raise ValueError('level_band_image_provenance_mismatch')
    try:
        actual_hash = hashlib.sha256(image_path.read_bytes()).hexdigest()
    except OSError as exc:
        raise ValueError('level_band_image_unreadable') from exc
    if actual_hash != expected_hash:
        raise ValueError('level_band_image_hash_mismatch')
    try:
        with Image.open(image_path) as source_image:
            rgb = np.asarray(source_image.convert('RGB'))
    except OSError as exc:
        raise ValueError('level_band_image_unreadable') from exc
    if (rgb.shape[1] != fingerprint.get('width')
            or rgb.shape[0] != fingerprint.get('height')):
        raise ValueError('level_band_image_geometry_mismatch')

    # Reuse the original fingerprint's blue-row threshold and band grouping.
    blue = np.flatnonzero(chart_color_masks(rgb)['blue'].sum(axis=1)
                          >= max(25, rgb.shape[1] * .5))
    bands = np.split(blue, np.where(np.diff(blue) > 2)[0] + 1) if len(blue) else []
    selected = [band for band in bands
                if math.isclose(float(np.mean(band)), y, rel_tol=0., abs_tol=1e-9)]
    if len(selected) != 1:
        raise ValueError('level_band_selected_image_line_mismatch')
    rows = selected[0]
    # Raster row centers represent pixel cells extending half a pixel each way.
    upper_edge_y, lower_edge_y = float(rows[0]) - .5, float(rows[-1]) + .5
    lower, upper = price_at_y(row, lower_edge_y), price_at_y(row, upper_edge_y)
    if (not _finite_number(lower, positive=True) or not _finite_number(upper, positive=True)
            or not lower <= level <= upper or not lower < upper):
        raise ValueError('level_band_invalid_transformed_bounds')
    return dict(
        lower=lower, upper=upper, status='supplied_line_pixel_support',
        guaranteed_true_level_interval=False, calibration_is_retrospective=True,
        source=dict(
            method='selected_blue_line_pixel_cells_v1', image=relative,
            image_sha256=actual_hash, timeframe=timeframe, level_y=y,
            blue_rows=[int(v) for v in rows],
            pixel_support_y=[upper_edge_y, lower_edge_y],
            price_axis_scale=row['price_axis_scale'],
            price_axis_slope=row['price_axis_slope'],
            price_axis_intercept=row['price_axis_intercept'],
            reconstructed_level=reconstructed, atr_buffer_used=False,
            fit_residual_uncertainty_included=False,
        ),
    )
