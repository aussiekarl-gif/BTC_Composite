from engines.chart_interaction import apply_chart_crosshair


def test_apply_chart_crosshair_adds_linked_axis_spikes():
    import plotly.graph_objects as go

    figure = go.Figure(go.Scatter(x=[1, 2, 3], y=[0.1, 0.2, 0.3]))
    returned = apply_chart_crosshair(figure)

    assert returned is figure
    assert figure.layout.hovermode == "x unified"
    assert figure.layout.hoverlabel.namelength == -1
    assert figure.layout.xaxis.showspikes is True
    assert figure.layout.xaxis.spikemode == "across"
    assert figure.layout.xaxis.spikesnap == "cursor"
    assert figure.layout.yaxis.showspikes is True
    assert figure.layout.yaxis.spikemode == "across"
    assert figure.layout.yaxis.spikesnap == "cursor"


def test_apply_chart_crosshair_is_safe_for_missing_figure():
    assert apply_chart_crosshair(None) is None
