"""Shared Plotly interaction styling for Cowen-style chart crosshairs."""


def apply_chart_crosshair(figure):
    """Add linked cursor guides and a unified numeric readout for every trace at the hovered date.

    This is presentation-only: traces, values, axes, calculations and signals are
    not changed. The spike lines follow the pointer and intersect at its position. The unified
    hover panel lists each trace's actual y value at the nearest shared x value.
    """
    if figure is None or not hasattr(figure, "update_xaxes"):
        return figure
    figure.update_layout(
        hovermode="x unified",
        hoverlabel=dict(namelength=-1),
        hoverdistance=60,
        spikedistance=20,
    )
    figure.update_xaxes(
        showspikes=True,
        spikemode="across",
        spikesnap="cursor",
        spikethickness=1,
        spikedash="solid",
    )
    figure.update_yaxes(
        showspikes=True,
        spikemode="across",
        spikesnap="cursor",
        spikethickness=1,
        spikedash="solid",
    )
    return figure
