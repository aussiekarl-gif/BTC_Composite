"""Shared Plotly interaction styling for Cowen-style chart crosshairs."""


def apply_chart_crosshair(figure):
    """Add linked vertical/horizontal cursor guides and nearest-point hover.

    This is presentation-only: traces, values, axes, calculations and signals are
    not changed. The spike lines follow the pointer and intersect at its position.
    """
    if figure is None or not hasattr(figure, "update_xaxes"):
        return figure
    figure.update_layout(
        hovermode="closest",
        hoverdistance=-1,
        spikedistance=-1,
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
