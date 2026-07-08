"""
===============================================================================
Spatial Metrics Web Tool

Module      : metrics.py

Description
-----------
Class-level spatial metrics for binary (Built-up / Non-built-up) raster images.

Implemented Metrics
-------------------
1. Class Area (CA)
2. Proportion of Landscape (PLAND)
3. Number of Patches (NP)
4. Patch Density (PD)
5. Largest Patch Index (LPI)
6. Total Edge (TE)
7. Edge Density (ED)
8. Landscape Shape Index (LSI)

Notes
-----
• Binary images only.
• Built-up class is supplied by the user.
• 8-neighbour connectivity is used.
• Only the selected metric is computed.

===============================================================================
"""

from __future__ import annotations

import numpy as np

from scipy.ndimage import label

from raster_utils import (
    RasterData,
    calculate_builtup_area
)


###############################################################################
# CONSTANTS
###############################################################################

# Fixed 8-neighbour connectivity
CONNECTIVITY_8 = np.array(
    [
        [1, 1, 1],
        [1, 1, 1],
        [1, 1, 1]
    ],
    dtype=np.uint8
)


###############################################################################
# CUSTOM EXCEPTION
###############################################################################

class MetricCalculationError(Exception):
    """
    Raised when a metric cannot be calculated.
    """
    pass


###############################################################################
# PRIVATE HELPER FUNCTIONS
###############################################################################

def _label_patches(mask: np.ndarray):
    """
    Label connected built-up patches.

    Parameters
    ----------
    mask : numpy.ndarray
        Boolean built-up mask.

    Returns
    -------
    labels : ndarray
        Label image.

    number_of_patches : int
        Total number of built-up patches.

    Notes
    -----
    Uses fixed 8-neighbour connectivity.
    """

    labels, number_of_patches = label(
        mask,
        structure=CONNECTIVITY_8
    )

    return labels, number_of_patches


###############################################################################

def _calculate_total_edge(
    mask: np.ndarray,
    pixel_size: float
) -> float:
    """
    Calculate Total Edge (TE).

    Parameters
    ----------
    mask : ndarray
        Boolean built-up mask.

    pixel_size : float
        Pixel size (m).

    Returns
    -------
    float
        Total edge length (m).

    Notes
    -----
    Rules used in this project

    ✓ Only built-up/non-built-up shared edges are counted.

    ✓ Only horizontal and vertical neighbours are considered.

    ✓ Diagonal contacts are ignored.

    ✓ Landscape boundary is ignored.

    This implementation is intentionally simple and suitable for
    raster-based urban sprawl analysis.
    """

    rows, cols = mask.shape

    edge_count = 0

    ###############################################################
    # Horizontal edges
    ###############################################################

    for r in range(rows):

        for c in range(cols - 1):

            if mask[r, c] != mask[r, c + 1]:

                edge_count += 1

    ###############################################################
    # Vertical edges
    ###############################################################

    for r in range(rows - 1):

        for c in range(cols):

            if mask[r, c] != mask[r + 1, c]:

                edge_count += 1

    total_edge = edge_count * pixel_size

    return float(total_edge)


###############################################################################
# RESULT FORMATTER
###############################################################################

def _metric_result(
    raster: RasterData,
    metric_name: str,
    short_name: str,
    value,
    unit: str
) -> dict:
    """
    Standard result dictionary returned by every metric.

    Parameters
    ----------
    raster : RasterData

    metric_name : str

    short_name : str

    value : float | int

    unit : str

    Returns
    -------
    dict
    """

    return {

        "metric": metric_name,

        "short_name": short_name,

        "year": raster.year,

        "value": value,

        "unit": unit

    }


###############################################################################
# CLASS AREA (CA)
###############################################################################

def calculate_ca(
    raster: RasterData
) -> dict:
    """
    Class Area (CA)

    FRAGSTATS Definition
    --------------------
    Total area occupied by the built-up class.

    Unit
    ----
    hectares (ha)
    """

    value = calculate_builtup_area(
        raster.builtup_mask,
        raster.pixel_size
    )

    return _metric_result(

        raster=raster,

        metric_name="Class Area",

        short_name="CA",

        value=round(value, 4),

        unit="ha"

    )


###############################################################################
# PROPORTION OF LANDSCAPE (PLAND)
###############################################################################

def calculate_pland(
    raster: RasterData
) -> dict:
    """
    Proportion of Landscape (PLAND)

    FRAGSTATS Definition
    --------------------

              CA
    ---------------------- ×100

      Landscape Area

    Unit
    ----
    %
    """

    builtup_area = calculate_builtup_area(
        raster.builtup_mask,
        raster.pixel_size
    )

    value = (

        builtup_area /

        raster.landscape_area

    ) * 100.0

    return _metric_result(

        raster=raster,

        metric_name="Proportion of Landscape",

        short_name="PLAND",

        value=round(value, 4),

        unit="%"

    )


###############################################################################
# NUMBER OF PATCHES (NP)
###############################################################################

def calculate_np(
    raster: RasterData
) -> dict:
    """
    Number of Patches (NP)

    Unit
    ----
    Count
    """

    _, number_of_patches = _label_patches(
        raster.builtup_mask
    )

    return _metric_result(

        raster=raster,

        metric_name="Number of Patches",

        short_name="NP",

        value=int(number_of_patches),

        unit="Count"

    )


###############################################################################
# PATCH DENSITY (PD)
###############################################################################

def calculate_pd(
    raster: RasterData
) -> dict:
    """
    Patch Density (PD)

    FRAGSTATS Definition
    --------------------

              NP
    ----------------------- ×100

      Landscape Area (ha)

    Unit
    ----
    patches/100 ha
    """

    _, number_of_patches = _label_patches(
        raster.builtup_mask
    )

    value = (

        number_of_patches /

        raster.landscape_area

    ) * 100.0

    return _metric_result(

        raster=raster,

        metric_name="Patch Density",

        short_name="PD",

        value=round(value, 4),

        unit="patches/100 ha"

    )
    
###############################################################################
# LARGEST PATCH INDEX (LPI)
###############################################################################

def calculate_lpi(
    raster: RasterData
) -> dict:
    """
    Largest Patch Index (LPI)

    FRAGSTATS Definition
    --------------------

           Largest Patch Area
    ---------------------------- ×100

         Landscape Area

    Unit
    ----
    %
    """

    labels, number_of_patches = _label_patches(
        raster.builtup_mask
    )

    if number_of_patches == 0:

        largest_patch_pixels = 0

    else:

        counts = np.bincount(labels.ravel())

        # Remove background (label = 0)
        counts = counts[1:]

        largest_patch_pixels = counts.max()

    largest_patch_area = (

        largest_patch_pixels *

        raster.pixel_area

    ) / 10000.0

    value = (

        largest_patch_area /

        raster.landscape_area

    ) * 100.0

    return _metric_result(

        raster=raster,

        metric_name="Largest Patch Index",

        short_name="LPI",

        value=round(value, 4),

        unit="%"

    )


###############################################################################
# TOTAL EDGE (TE)
###############################################################################

def calculate_te(
    raster: RasterData
) -> dict:
    """
    Total Edge (TE)

    FRAGSTATS Definition
    --------------------
    Total length of all built-up/non-built-up shared edges.

    Unit
    ----
    metres (m)
    """

    total_edge = _calculate_total_edge(

        raster.builtup_mask,

        raster.pixel_size

    )

    return _metric_result(

        raster=raster,

        metric_name="Total Edge",

        short_name="TE",

        value=round(total_edge, 4),

        unit="m"

    )


###############################################################################
# EDGE DENSITY (ED)
###############################################################################

def calculate_ed(
    raster: RasterData
) -> dict:
    """
    Edge Density (ED)

    FRAGSTATS Definition
    --------------------

            Total Edge
    --------------------------
      Landscape Area (ha)

    Unit
    ----
    m/ha
    """

    total_edge = _calculate_total_edge(

        raster.builtup_mask,

        raster.pixel_size

    )

    value = (

        total_edge /

        raster.landscape_area

    )

    return _metric_result(

        raster=raster,

        metric_name="Edge Density",

        short_name="ED",

        value=round(value, 4),

        unit="m/ha"

    )


###############################################################################
# LANDSCAPE SHAPE INDEX (LSI)
###############################################################################

def calculate_lsi(
    raster: RasterData
) -> dict:
    """
    Landscape Shape Index (LSI)

    FRAGSTATS Definition
    --------------------

             0.25 × Total Edge
    --------------------------------
      sqrt(Landscape Area in m²)

    Unit
    ----
    Dimensionless
    """

    total_edge = _calculate_total_edge(

        raster.builtup_mask,

        raster.pixel_size

    )

    landscape_area_m2 = (

        raster.landscape_area *

        10000.0

    )

    if landscape_area_m2 == 0:

        value = 0.0

    else:

        value = (

            0.25 *

            total_edge

        ) / np.sqrt(

            landscape_area_m2

        )

    return _metric_result(

        raster=raster,

        metric_name="Landscape Shape Index",

        short_name="LSI",

        value=round(value, 4),

        unit="Dimensionless"

    )


###############################################################################
# AVAILABLE METRICS
###############################################################################

AVAILABLE_METRICS = {

    "Class Area": calculate_ca,

    "Proportion of Landscape": calculate_pland,

    "Number of Patches": calculate_np,

    "Patch Density": calculate_pd,

    "Largest Patch Index": calculate_lpi,

    "Total Edge": calculate_te,

    "Edge Density": calculate_ed,

    "Landscape Shape Index": calculate_lsi

}


###############################################################################
# METRIC DISPATCHER
###############################################################################

def calculate_selected_metric(
    raster: RasterData,
    metric_name: str
) -> dict:
    """
    Calculate only the user-selected metric.

    Parameters
    ----------
    raster : RasterData

    metric_name : str

    Returns
    -------
    dict
    """

    if metric_name not in AVAILABLE_METRICS:

        raise MetricCalculationError(

            f"Unsupported metric : {metric_name}"

        )

    return AVAILABLE_METRICS[metric_name](raster)


###############################################################################
# AVAILABLE METRIC LIST
###############################################################################

def get_available_metrics():
    """
    Return list of available metrics.
    """

    return list(

        AVAILABLE_METRICS.keys()

    )


###############################################################################
# PUBLIC API
###############################################################################

__all__ = [

    "calculate_ca",

    "calculate_pland",

    "calculate_np",

    "calculate_pd",

    "calculate_lpi",

    "calculate_te",

    "calculate_ed",

    "calculate_lsi",

    "calculate_selected_metric",

    "get_available_metrics"

]