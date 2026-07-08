"""
===============================================================================
Spatial Metrics Calculator


Description
-----------
Streamlit web application for calculating class-level spatial metrics
from binary GeoTIFF images.

Input
-----
Binary GeoTIFF images

Classes
-------
Built-up
Non-built-up


===============================================================================
"""

from __future__ import annotations

import os
import tempfile
from io import BytesIO

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from raster_utils import (
    RasterValidationError,
    image_summary,
    load_rasters
    )

from metrics import (
    calculate_selected_metric,
    get_available_metrics
    )
 
from interpretation import get_metric_interpretation

###############################################################################
# PAGE CONFIGURATION
###############################################################################

st.set_page_config(

    page_title="Spatial Metrics Calculator",

    page_icon="🌍",

    layout="wide"
    )

###############################################################################
# PAGE TITLE
###############################################################################

st.title("🌍 Spatial Metrics Calculator")

st.markdown(
"""
Calculate **Class-level Spatial Metrics**
from **Binary Built-up / Non-built-up GeoTIFF Images**.
"""
)

###############################################################################
# INSTRUCTIONS
###############################################################################

with st.expander("Instructions", expanded=True):

    st.markdown(
    """
    **Instructions**

    1. Upload one or more binary GeoTIFF images.

    2. Images must contain only two classes:
       - Built-up
       - Non-built-up

    3. The year should be present in the filename.

       Example

       City_2005.tif

       City_2015.tif

       City_2025.tif

    4. Select the required spatial metric.

    5. Click **Analyze**.
    """
    )

###############################################################################
# SIDEBAR
###############################################################################

st.sidebar.header("Analysis Settings")

###############################################################################
# BUILT-UP CLASS VALUE
###############################################################################

builtup_value = st.sidebar.number_input(

    label="Built-up Class Value",

    min_value=0,

    value=1,

    step=1
    )

###############################################################################
# PIXEL SIZE
###############################################################################

pixel_size = st.sidebar.text_input(

    label="Pixel Size (Optional)",

    value=""
    )

if pixel_size.strip() == "":

    pixel_size = None

else:

    try:

        pixel_size = float(pixel_size)

    except ValueError:

        st.sidebar.error(

            "Pixel size must be numeric."

        )

        st.stop()

###############################################################################
# METRIC SELECTION
###############################################################################

metric_name = st.sidebar.selectbox(

    "Select Spatial Metric",

    get_available_metrics()
    )

###############################################################################
# RESET BUTTON
###############################################################################

if st.sidebar.button(

    "Reset Analysis",

    use_container_width=True

):

    st.rerun()

###############################################################################
# FILE UPLOAD
###############################################################################

st.subheader("Upload Binary GeoTIFF Images")

uploaded_files = st.file_uploader(

    label="Choose GeoTIFF Images",

    type=["tif", "tiff"],

    accept_multiple_files=True

)

###############################################################################
# WAIT FOR FILES
###############################################################################

if uploaded_files is None or len(uploaded_files) == 0:

    st.info(

        "Please upload one or more binary GeoTIFF images."

    )

    st.stop()

###############################################################################
# TEMP DIRECTORY
###############################################################################

temp_dir = tempfile.TemporaryDirectory()

file_paths = []

###############################################################################
# SAVE UPLOADED FILES
###############################################################################

try:

    for uploaded_file in uploaded_files:

        temp_path = os.path.join(

            temp_dir.name,

            uploaded_file.name

        )

        with open(temp_path, "wb") as f:

            f.write(

                uploaded_file.getbuffer()

            )

        file_paths.append(temp_path)

except Exception as e:

    st.error(

        f"Unable to save uploaded files.\n\n{e}"

    )

    temp_dir.cleanup()

    st.stop()
 
###############################################################################
# LOAD RASTERS
###############################################################################

try:

    with st.spinner("Loading GeoTIFF images..."):

        rasters = load_rasters(

            filepaths=file_paths,

            builtup_value=builtup_value,

            user_pixel_size=pixel_size

        )

except RasterValidationError as e:

    temp_dir.cleanup()

    st.error(str(e))

    st.stop()

except Exception as e:

    temp_dir.cleanup()

    st.error(f"Unexpected error:\n\n{e}")

    st.stop()

###############################################################################
# IMAGE SUMMARY
###############################################################################

st.subheader("Uploaded Image Summary")

st.caption(
    "Spatial properties of uploaded images used for validation."
)

summary_df = image_summary(rasters)

st.dataframe(

    summary_df,

    use_container_width=True,

    hide_index=True

)

st.success(

    f"{len(summary_df)} image(s) successfully loaded."

)

###############################################################################
# ANALYZE BUTTON
###############################################################################

st.write("")

analyze = st.button(

    "Analyze",

    type="primary",

    use_container_width=True

)

###############################################################################
# STOP UNTIL USER CLICKS ANALYZE
###############################################################################

if not analyze:

    st.stop()

###############################################################################
# CALCULATE SELECTED METRIC
###############################################################################

results = []

with st.spinner(f"Calculating {metric_name}..."):

    try:

        for raster in rasters:

            result = calculate_selected_metric(

                raster,

                metric_name

            )

            results.append(result)

    except Exception as e:

        temp_dir.cleanup()

        st.error(

            f"Metric calculation failed.\n\n{e}"

        )

        st.stop()

###############################################################################
# CONVERT RESULTS TO DATAFRAME
###############################################################################

results_df = pd.DataFrame(results)

results_df = results_df.sort_values(

    by="year"

)

###############################################################################
# EXTRACT METRIC INFORMATION
###############################################################################

metric_title = results_df.iloc[0]["metric"]

metric_short = results_df.iloc[0]["short_name"]

metric_unit = results_df.iloc[0]["unit"]

###############################################################################
# CREATE DISPLAY TABLE
###############################################################################

display_df = results_df[["year", "value"]].copy()

display_df.columns = [

    "Year",

    "Value"

]

###############################################################################
# CREATE OUTPUT TABS
###############################################################################

tab_results, tab_graph, tab_download = st.tabs(

    [

        "📋 Results",

        "📈 Graph",

        "💾 Download"

    ]

)

###############################################################################
# RESULTS TAB
###############################################################################

with tab_results:

    ###########################################################################
    # METRIC TITLE
    ###########################################################################

    st.subheader(f"{metric_title} ({metric_short})")

    if metric_unit != "":

        st.caption(f"Unit : {metric_unit}")

    ###########################################################################
    # RESULTS TABLE
    ###########################################################################

    st.dataframe(

        display_df,

        use_container_width=True,

        hide_index=True

    )

    ###########################################################################
    # BASIC STATISTICS
    ###########################################################################

    st.write("")

    st.subheader("Statistical Summary")

    values = display_df["Value"].values

    years = display_df["Year"].values

    minimum = values.min()

    maximum = values.max()

    mean = values.mean()

    std = values.std()

    statistics_df = pd.DataFrame(

        {

            "Statistic": [

                "Minimum",

                "Maximum",

                "Mean",

                "Standard Deviation"

            ],

            "Value": [

                round(minimum, 4),

                round(maximum, 4),

                round(mean, 4),

                round(std, 4)

            ]

        }

    )

    st.dataframe(

        statistics_df,

        use_container_width=True,

        hide_index=True

    )

    ###########################################################################
    # TREND ANALYSIS
    ###########################################################################

    st.write("")

    st.subheader("Trend Analysis")

    if len(values) == 1:

        trend = "Only one image uploaded. Trend cannot be determined."

    else:

        increasing = all(

            values[i] <= values[i + 1]

            for i in range(len(values) - 1)

        )

        decreasing = all(

            values[i] >= values[i + 1]

            for i in range(len(values) - 1)

        )

        if all(v == values[0] for v in values):

            trend = "No Change"

        elif increasing and not decreasing:

            trend = "Increasing"

        elif decreasing and not increasing:

            trend = "Decreasing"

        else:

            trend = "Fluctuating"

    st.success(trend)
    
    ###############################################################################
    # METRIC INTERPRETATION
    ###############################################################################
    
    st.write("")
    
    st.subheader("Metric Interpretation")
    
    metric_info = get_metric_interpretation(metric_title)
    
    st.markdown(
        f"**{metric_title}**"
    )
    
    st.markdown(
        f"**Interpretation:** {metric_info['interpretation']}"
    )

    st.markdown(
        f"**If the metric increases:** {metric_info['increase']}"
    )

    st.markdown(
        f"**If the metric decreases:** {metric_info['decrease']}"
    )
    
    
    ###############################################################################
    # OBSERVED TREND INTERPRETATION
    ###############################################################################

    st.write("")

    st.subheader("Interpretation of Observed Trend")

    if len(values) == 1:
        st.info(
            "Only one image was uploaded. Temporal trend interpretation "
            "cannot be generated."
        )

    else:

        first_year = int(years[0])
        last_year = int(years[-1])

        first_value = values[0]
        last_value = values[-1]

        if trend == "Increasing":

            interpretation_text = (
                f"Based on the uploaded images, **{metric_title}** increased "
                f"from **{first_value:.4f}** in **{first_year}** to "
                f"**{last_value:.4f}** in **{last_year}**. "
                f"This suggests that {metric_info['increase'].lower()}"
            )

        elif trend == "Decreasing":

            interpretation_text = (
                f"Based on the uploaded images, **{metric_title}** decreased "
                f"from **{first_value:.4f}** in **{first_year}** to "
                f"**{last_value:.4f}** in **{last_year}**. "
                f"This suggests that {metric_info['decrease'].lower()}"
            )

        elif trend == "No Change":

            interpretation_text = (
                f"Based on the uploaded images, **{metric_title}** remained "
                f"almost unchanged between **{first_year}** and "
                f"**{last_year}**, indicating that there was no significant "
                f"change in this spatial characteristic over the study period."
            )

        else:

            interpretation_text = (
                f"Based on the uploaded images, **{metric_title}** showed "
                f"both increasing and decreasing behaviour over time. "
                f"This indicates that the spatial pattern did not change "
                f"uniformly throughout the study period and should be "
                f"interpreted together with the temporal graph."
            )

        st.success(interpretation_text)
    

    ###########################################################################
    # YEAR-WISE VALUES
    ###########################################################################

    st.write("")

    st.subheader("Year-wise Values")

    for year, value in zip(years, values):

        if metric_unit == "":

            st.write(

                f"**{year}** : {value:.4f}"

            )

        else:

            st.write(

                f"**{year}** : {value:.4f} {metric_unit}"

            )


          
###############################################################################
# GRAPH TAB
###############################################################################

with tab_graph:

    st.subheader(f"Temporal Variation of {metric_title}")

    ###########################################################################
    # CREATE FIGURE
    ###########################################################################

    fig, ax = plt.subplots(

        figsize=(9, 5)

    )

    ###########################################################################
    # LINE GRAPH
    ###########################################################################

    ax.plot(

        display_df["Year"],

        display_df["Value"],

        marker="o",

        linewidth=2,

        markersize=7

    )

    ###########################################################################
    # DATA LABELS
    ###########################################################################

    for x, y in zip(

        display_df["Year"],

        display_df["Value"]

    ):

        ax.text(

            x,

            y,

            f"{y:.2f}",

            ha="center",

            va="bottom",

            fontsize=9

        )

    ###########################################################################
    # X-AXIS
    ###########################################################################

    ax.set_xlabel(

        "Year",

        fontsize=11

    )

    ###########################################################################
    # Y-AXIS
    ###########################################################################

    if metric_unit == "":

        ax.set_ylabel(

            metric_title,

            fontsize=11

        )

    else:

        ax.set_ylabel(

            f"{metric_title} ({metric_unit})",

            fontsize=11

        )

    ###########################################################################
    # TITLE
    ###########################################################################

    ax.set_title(

        f"Temporal Variation of {metric_title}",

        fontsize=13,

        fontweight="bold"

    )

    ###########################################################################
    # GRID
    ###########################################################################

    ax.grid(

        True,

        linestyle="--",

        alpha=0.5

    )

    ###########################################################################
    # X-TICKS
    ###########################################################################

    ax.set_xticks(

        display_df["Year"]

    )

    ###########################################################################
    # DISPLAY GRAPH
    ###########################################################################

    st.pyplot(

        fig,

        use_container_width=True

    )

    ###########################################################################
    # OPTIONAL GRAPH SUMMARY
    ###########################################################################

    st.write("")

    st.subheader("Graph Summary")

    if len(display_df) == 1:

        st.info(

            "Only one image is available. Temporal variation cannot be visualized."

        )

    else:

        st.write(

            f"The graph shows the temporal variation of **{metric_title}** "
            f"from **{int(display_df['Year'].min())}** "
            f"to **{int(display_df['Year'].max())}**."

        )
        



###############################################################################
# DOWNLOAD TAB
###############################################################################

with tab_download:

    st.subheader("Download Results")

    ###########################################################################
    # CREATE SAFE FILE NAME
    ###########################################################################

    safe_metric_name = metric_title.replace(" ", "_")

    ###########################################################################
    # CSV DOWNLOAD
    ###########################################################################

    csv_data = display_df.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(

        label="Download CSV",

        data=csv_data,

        file_name=f"{safe_metric_name}.csv",

        mime="text/csv",

        use_container_width=True

    )

    st.write("")

    ###########################################################################
    # EXCEL DOWNLOAD
    ###########################################################################

    excel_buffer = BytesIO()

    with pd.ExcelWriter(

        excel_buffer,

        engine="openpyxl"

    ) as writer:

        display_df.to_excel(

            writer,

            sheet_name="Results",

            index=False

        )

    excel_buffer.seek(0)

    st.download_button(

        label="Download Excel",

        data=excel_buffer,

        file_name=f"{safe_metric_name}.xlsx",

        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",

        use_container_width=True

    )

    st.write("")

    ###########################################################################
    # PNG DOWNLOAD
    ###########################################################################

    graph_buffer = BytesIO()

    fig.savefig(

        graph_buffer,

        format="png",

        dpi=300,

        bbox_inches="tight"

    )

    graph_buffer.seek(0)

    st.download_button(

        label="Download Graph (PNG)",

        data=graph_buffer,

        file_name=f"{safe_metric_name}.png",

        mime="image/png",

        use_container_width=True

    )

###############################################################################
# CLEANUP
###############################################################################

try:

    temp_dir.cleanup()

except Exception:

    pass

###############################################################################
# FINISHED
###############################################################################

st.success("Analysis completed successfully.")