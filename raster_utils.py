"""
===============================================================================
Spatial Metrics Web Tool

Module    : raster_utils.py


Description
-----------
Utility functions for reading and validating binary GeoTIFF images.


Input raster requirements
-------------------------
1. GeoTIFF (*.tif / *.tiff)

2. Binary classified image only

       Built-up
       Non-built-up

3. User specifies built-up class value.

4. Pixel size priority

       User input
            ↓
       Metadata
            ↓
       Default = 30 m

Output
------
RasterData object

===============================================================================
"""

from __future__ import annotations

import logging
import os
import re

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
import rasterio



###############################################################################
# LOGGER
###############################################################################

logger = logging.getLogger(__name__)

if not logger.handlers:

    logging.basicConfig(

        level=logging.INFO,

        format="%(levelname)s : %(message)s"

    )



###############################################################################
# CONSTANTS
###############################################################################

DEFAULT_PIXEL_SIZE = 30.0

SUPPORTED_EXTENSIONS = (".tif", ".tiff")



###############################################################################
# CUSTOM EXCEPTIONS
###############################################################################

class RasterValidationError(Exception):
    """Raised when raster validation fails."""


class InvalidPixelSizeError(Exception):
    """Raised when pixel size is invalid."""


class YearExtractionError(Exception):
    """Raised when year cannot be extracted."""


###############################################################################
# DATACLASS
###############################################################################

@dataclass
class RasterData:
    """
    Container class holding everything required for metric computation.
    """

    filename: str

    year: int

    raster: np.ndarray

    builtup_mask: np.ndarray

    rows: int

    cols: int

    pixel_size: float

    pixel_area: float

    landscape_area: float

    transform: object

    crs: object

    bounds: object
    
    left: float
    
    bottom: float
    
    right: float
    
    top: float
    
    status: str = ""



###############################################################################
# YEAR EXTRACTION
###############################################################################

def extract_year(filename: str) -> int:
    """
    Extract first valid year from filename.

    Examples
    --------

    LULC_2005.tif

    Builtup2015.tif

    Indore_2025_binary.tif

    Returns
    -------
    int
    """

    stem = Path(filename).stem

    years = re.findall(r"(19\d{2}|20\d{2})", stem)

    if len(years) == 0:

        raise YearExtractionError(

            f"Could not extract year from filename : {filename}"

        )

    return int(years[0])



###############################################################################
# FILE VALIDATION
###############################################################################

def validate_extension(filepath: str) -> None:
    """
    Validate raster extension.
    """

    ext = Path(filepath).suffix.lower()

    if ext not in SUPPORTED_EXTENSIONS:

        raise RasterValidationError(

            "Only GeoTIFF (*.tif, *.tiff) files are supported."

        )



###############################################################################
# PIXEL SIZE
###############################################################################

def determine_pixel_size(
    src: rasterio.io.DatasetReader,
    user_pixel_size: Optional[float]
) -> float:
    """
    Determine pixel size.

    Priority

    1 User supplied

    2 Metadata

    3 Default (30 m)
    """

    ##############################################################
    # USER INPUT
    ##############################################################

    if user_pixel_size is not None:

        if user_pixel_size <= 0:

            raise InvalidPixelSizeError(

                "Pixel size must be greater than zero."

            )

        logger.info(

            f"Using user supplied pixel size : {user_pixel_size} m"

        )

        return float(user_pixel_size)

    ##############################################################
    # METADATA
    ##############################################################

    try:

        x = abs(src.transform.a)

        y = abs(src.transform.e)

        if np.isclose(x, y):

            logger.info(

                f"Using metadata pixel size : {x} m"

            )

            return float(x)

    except Exception:

        pass

    ##############################################################
    # DEFAULT
    ##############################################################

    logger.warning(

        "Pixel size not found. "

        f"Using default ({DEFAULT_PIXEL_SIZE} m)."

    )

    return DEFAULT_PIXEL_SIZE



###############################################################################
# BINARY IMAGE VALIDATION
###############################################################################

def validate_binary_image(
    raster: np.ndarray,
    builtup_value: int,
    nodata=None
) -> None:
    """
    Validate that uploaded raster is binary.

    Rules

    • Built-up class must exist.

    • Exactly one additional class must exist.

    NoData values are ignored.
    """

    unique = np.unique(raster)

    if nodata is not None:

        unique = unique[unique != nodata]

    unique = list(unique)

    if builtup_value not in unique:

        raise RasterValidationError(

            f"Built-up class ({builtup_value}) "

            "does not exist."

        )

    if len(unique) != 2:

        raise RasterValidationError(

            "Input image is not binary.\n"

            f"Classes found : {unique}"

        )



###############################################################################
# LANDSCAPE AREA
###############################################################################

def calculate_landscape_area(
    rows: int,
    cols: int,
    pixel_size: float
) -> float:
    """
    Calculate landscape area.

    Returns

    hectares
    """

    pixel_area = pixel_size * pixel_size

    return (rows * cols * pixel_area) / 10000.0



###############################################################################
# BUILT-UP AREA
###############################################################################

def calculate_builtup_area(
    builtup_mask: np.ndarray,
    pixel_size: float
) -> float:
    """
    Built-up area.

    Returns

    hectares
    """

    pixel_area = pixel_size * pixel_size

    pixels = np.count_nonzero(builtup_mask)

    return (pixels * pixel_area) / 10000.0



###############################################################################
# PIXEL AREA
###############################################################################

def calculate_pixel_area(
    pixel_size: float
) -> float:
    """
    Pixel area.

    Returns

    m²
    """

    return pixel_size * pixel_size



###############################################################################
# BOOLEAN MASK
###############################################################################

def create_builtup_mask(
    raster: np.ndarray,
    builtup_value: int
) -> np.ndarray:
    """
    Convert raster into boolean mask.

    True

        Built-up

    False

        Non-built-up
    """

    return raster == builtup_value
    
###############################################################################
# READ RASTER
###############################################################################

def read_raster(
    filepath: str,
    builtup_value: int = 1,
    user_pixel_size: Optional[float] = None
) -> RasterData:
    """
    Read a binary GeoTIFF and return a RasterData object.

    Parameters
    ----------
    filepath : str
        GeoTIFF file path.

    builtup_value : int
        Pixel value representing built-up class.

    user_pixel_size : float, optional
        Pixel size entered by user.

    Returns
    -------
    RasterData
    """

    validate_extension(filepath)

    filename = os.path.basename(filepath)

    year = extract_year(filename)

    logger.info(f"Reading raster : {filename}")

    try:

        with rasterio.open(filepath) as src:

            raster = src.read(1)

            rows = src.height

            cols = src.width

            transform = src.transform

            crs = src.crs

            bounds = src.bounds

            nodata = src.nodata

            pixel_size = determine_pixel_size(
                src,
                user_pixel_size
            )

    except Exception as e:

        raise RasterValidationError(
            f"Unable to read raster.\n{e}"
        )

    ####################################################################
    # Validate Binary Image
    ####################################################################

    validate_binary_image(
        raster=raster,
        builtup_value=builtup_value,
        nodata=nodata
    )

    ####################################################################
    # Boolean Mask
    ####################################################################

    builtup_mask = create_builtup_mask(
        raster,
        builtup_value
    )

    ####################################################################
    # Pixel / Landscape Area
    ####################################################################

    pixel_area = calculate_pixel_area(pixel_size)

    landscape_area = calculate_landscape_area(
        rows,
        cols,
        pixel_size
    )

    ####################################################################
    # Create RasterData
    ####################################################################

    raster_data = RasterData(

        filename=filename,

        year=year,

        raster=raster,

        builtup_mask=builtup_mask,

        rows=rows,

        cols=cols,

        pixel_size=pixel_size,

        pixel_area=pixel_area,

        landscape_area=landscape_area,

        transform=transform,

        crs=crs,

        bounds=bounds,
        
        left=src.bounds.left,
        
        bottom=src.bounds.bottom,
        
        right=src.bounds.right,
        
        top=src.bounds.top

    )

    logger.info(
        f"Successfully loaded : {filename}"
    )

    return raster_data


###############################################################################
# MULTI IMAGE VALIDATION
###############################################################################

def validate_multiple_rasters(
    rasters: list[RasterData]
) -> None:
    """
    Validate all uploaded rasters.

    Checks

    ✓ Rows
    ✓ Columns
    ✓ CRS
    ✓ Spatial Extent

    Instead of stopping at the first mismatch,
    all rasters are checked and a validation
    status is stored for each raster.
    """

    if len(rasters) <= 1:

        rasters[0].status = "Reference"

        return

    reference = rasters[0]

    reference.status = "✅ Reference"

    has_error = False

    error_messages = []

    for raster in rasters[1:]:

        status = []

        if raster.rows != reference.rows:

            status.append("Different Rows")

        if raster.cols != reference.cols:

            status.append("Different Columns")

        if raster.crs != reference.crs:

            status.append("Different CRS")

        if (
            raster.left != reference.left or

            raster.bottom != reference.bottom or

            raster.right != reference.right or

            raster.top != reference.top

        ):

            status.append("❌ Different Extent")

        if len(status) == 0:

            raster.status = "✅ Same"

        else:

            raster.status = ", ".join(status)

            has_error = True

            error_messages.append(

                f"{raster.filename} : {raster.status}"

            )

    if has_error:

        raise RasterValidationError(

            "Uploaded images are not compatible.\n\n"

            + "\n".join(error_messages)

        )


###############################################################################
# DUPLICATE YEAR
###############################################################################

def check_duplicate_years(
    rasters: list[RasterData]
) -> None:
    """
    Ensure duplicate years are not uploaded.
    """

    years = [r.year for r in rasters]

    duplicates = sorted(
        {
            year
            for year in years
            if years.count(year) > 1
        }
    )

    if duplicates:

        raise RasterValidationError(

            f"Duplicate year(s) detected : {duplicates}"

        )


###############################################################################
# SORT BY YEAR
###############################################################################

def sort_rasters_by_year(
    rasters: list[RasterData]
) -> list[RasterData]:
    """
    Sort rasters chronologically.
    """

    return sorted(
        rasters,
        key=lambda r: r.year
    )


###############################################################################
# LOAD MULTIPLE RASTERS
###############################################################################

def load_rasters(
    filepaths: list[str],
    builtup_value: int,
    user_pixel_size: Optional[float] = None
) -> list[RasterData]:
    """
    Read all uploaded rasters.

    Parameters
    ----------
    filepaths : list

    builtup_value : int

    user_pixel_size : float

    Returns
    -------
    list[RasterData]
    """

    rasters = []

    for filepath in filepaths:

        raster = read_raster(

            filepath=filepath,

            builtup_value=builtup_value,

            user_pixel_size=user_pixel_size

        )

        rasters.append(raster)

    check_duplicate_years(rasters)

    rasters = sort_rasters_by_year(rasters)

    validate_multiple_rasters(rasters)

    logger.info(
        f"{len(rasters)} image(s) loaded successfully."
    )

    return rasters


###############################################################################
# SUMMARY TABLE
###############################################################################

def image_summary(
    rasters: list[RasterData]
) -> pd.DataFrame:
    """
    Create summary table of uploaded rasters.
    """

    data = []
    
    for raster in rasters:
    
        data.append({
        
            "Image": raster.filename,
        
            "Left": round(raster.left, 6),

            "Bottom": round(raster.bottom, 6),

            "Right": round(raster.right, 6),

            "Top": round(raster.top, 6),

            "Width": raster.cols,

            "Height": raster.rows,

            "Status": raster.status
        })
    
    return pd.DataFrame(data)


###############################################################################
# RASTER REPORT
###############################################################################

def raster_report(
    raster: RasterData
) -> dict:
    """
    Return raster information.

    Useful for Streamlit display.
    """

    return {

        "Filename": raster.filename,

        "Year": raster.year,

        "Rows": raster.rows,

        "Columns": raster.cols,

        "Pixel Size (m)": raster.pixel_size,

        "Pixel Area (m²)": raster.pixel_area,

        "Landscape Area (ha)": raster.landscape_area,

        "CRS": str(raster.crs)

    }


###############################################################################
# PUBLIC API
###############################################################################

__all__ = [

    "RasterData",

    "read_raster",

    "load_rasters",

    "extract_year",

    "determine_pixel_size",

    "validate_binary_image",

    "validate_multiple_rasters",

    "calculate_pixel_area",

    "calculate_landscape_area",

    "calculate_builtup_area",

    "create_builtup_mask",

    "image_summary",

    "raster_report",

    "sort_rasters_by_year",

    "check_duplicate_years"

]
