"""
===============================================================================
interpretation.py

Provides interpretation of spatial metrics.

===============================================================================
"""


def get_metric_interpretation(metric_name):
    """
    Returns interpretation of a selected spatial metric.

    Parameters
    ----------
    metric_name : str

    Returns
    -------
    dict
    """

    interpretations = {

        "Class Area": {

            "interpretation":
                "Represents the total area occupied by the built-up class within the landscape.",

            "increase":
                "An increase indicates expansion of built-up area and growing urbanization.",

            "decrease":
                "A decrease indicates reduction in built-up area, which may occur due to redevelopment, land-use change, or classification differences."

        },

        "Proportion of Landscape": {

            "interpretation":
                "Represents the percentage of the landscape occupied by built-up land.",

            "increase":
                "An increase indicates that built-up land occupies a larger proportion of the study area.",

            "decrease":
                "A decrease indicates that built-up land occupies a smaller proportion of the landscape."

        },

        "Number of Patches": {

            "interpretation":
                "Represents the total number of built-up patches.",

            "increase":
                "An increase indicates greater fragmentation and development of new isolated urban patches.",

            "decrease":
                "A decrease indicates merging of patches and more continuous urban development."

        },

        "Patch Density": {

            "interpretation":
                "Represents the number of built-up patches per 100 hectares.",

            "increase":
                "An increase indicates greater fragmentation and dispersed urban sprawl.",

            "decrease":
                "A decrease indicates more compact and consolidated urban growth."

        },

        "Largest Patch Index": {

            "interpretation":
                "Represents the percentage of the landscape occupied by the largest built-up patch.",

            "increase":
                "An increase indicates expansion of the dominant urban core and more centralized urban growth.",

            "decrease":
                "A decrease indicates that urban development is becoming more distributed among several smaller patches."

        },

        "Total Edge": {

            "interpretation":
                "Represents the total length of boundaries between built-up and non-built-up areas.",

            "increase":
                "An increase indicates greater boundary length, reflecting more irregular or fragmented urban development.",

            "decrease":
                "A decrease indicates smoother and more compact urban boundaries."

        },

        "Edge Density": {

            "interpretation":
                "Represents the total edge length per hectare of the landscape.",

            "increase":
                "An increase indicates greater fragmentation and higher edge complexity.",

            "decrease":
                "A decrease indicates more compact and less fragmented urban patterns."

        },

        "Landscape Shape Index": {

            "interpretation":
                "Measures the complexity of built-up patch shapes relative to a standard shape.",

            "increase":
                "An increase indicates more irregular and complex urban patch shapes.",

            "decrease":
                "A decrease indicates simpler, smoother and more compact urban forms."

        }

    }

    return interpretations.get(
        metric_name,
        {
            "interpretation": "Interpretation not available.",
            "increase": "",
            "decrease": ""
        }
    )