
import os
import sqlite3
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="HDFC Bank - Credit Risk Dashboard",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =========================================================
# CUSTOM CSS
# =========================================================

CSS = """
<style>
[data-testid="stMainBlockContainer"] {
    max-width: 100%;
    padding: .35rem .9rem .6rem .9rem;
}
[data-testid="stHeader"] { background: transparent; }
[data-testid="stVerticalBlock"] { gap: .4rem; }
[data-testid="stMarkdownContainer"] { margin-bottom: 0; }

.stApp {
    background: #F7F6FA;
    color: #2B2140;
}


/* Sidebar dropdown - White theme */
[data-testid="stSidebar"] [data-baseweb="select"] > div {
    background-color: #FFFFFF !important;
    border: 1px solid #E2E5EF !important;
    border-radius: 8px !important;
    color: #333333 !important;
}

/* Selected value */
[data-testid="stSidebar"] [data-baseweb="select"] span {
    color: #333333 !important;
}

/* Dropdown arrow */
[data-testid="stSidebar"] [data-baseweb="select"] svg {
    fill: #333333 !important;
}

/* Dropdown options menu */
[data-baseweb="popover"] ul {
    background-color: #FFFFFF !important;
}

[data-baseweb="popover"] li {
    color: #333333 !important;
    background-color: #FFFFFF !important;
}

/* Hover option */
[data-baseweb="popover"] li:hover {
    background-color: #F1E9FF !important;
}

/* Dashboard heading */
.title {
    font-size: 1.3rem;
    font-weight: 750;
    line-height: 1.2;
    color: #302344;
    margin: 0;
}
.sub {
    color: #82788F;
    font-size: .72rem;
    margin: 0 0 3px 0;
}

/* KPI cards */
.card {
    background: linear-gradient(135deg, #FFFFFF 0%, #FCFAFF 100%);
    border: 1px solid #EEE7F7;
    border-top: 3px solid #9A91A8;
    border-radius: 10px;
    padding: 7px 10px;
    display: flex;
    align-items: center;
    gap: 8px;
    min-height: 68px;
    width: 100%;
    box-sizing: border-box;
    box-shadow: 0 2px 8px rgba(80, 49, 120, .06);
}
.card i {
    font-style: normal;
    font-weight: 700;
    font-size: 17px;
    width: 33px;
    height: 33px;
    min-width: 33px;
    border-radius: 8px;
    display: flex;
    align-items: center;
    justify-content: center;
}
.card small {
    color: #82788F;
    font-size: 10px;
    display: block;
    line-height: 1.2;
}
.card b {
    color: #302344;
    font-size: 18px;
    display: block;
    line-height: 1.25;
}

/* Insight strip */
.finding {
    background: #FFFFFF;
    border: 1px solid #EEE7F7;
    border-left: 4px solid #1BCFB4;
    border-radius: 8px;
    padding: 7px 11px;
    margin: 1px 0;
    color: #302344;
    font-size: .77rem;
}

/* Chart panels */
[data-testid="stPlotlyChart"] {
    background: #FFFFFF;
    border: 1px solid #EEE7F7;
    border-radius: 10px;
    padding: 2px 5px;
    box-shadow: 0 2px 8px rgba(80, 49, 120, .045);
    width: 100%;
}

/* Tabs */
button[data-baseweb="tab"] {
    padding: 5px 12px;
    height: 30px;
}
button[data-baseweb="tab"] p {
    color: #82788F;
    font-weight: 600;
    font-size: .78rem;
}
button[data-baseweb="tab"][aria-selected="true"] p {
    color: #9A91A8;
}
[data-baseweb="tab-highlight"] { background: #9A91A8; }

.section-heading {
    color: #302344;
    font-size: .86rem;
    font-weight: 700;
    margin: 3px 0 0 0;
}

@media (max-width: 768px) {
    [data-testid="stMainBlockContainer"] { padding: .45rem; }
    .title { font-size: 1.1rem; }
}
</style>
"""

st.markdown(CSS, unsafe_allow_html=True)

# =========================================================
# DATABASE CONNECTION
# =========================================================

HERE = os.path.dirname(os.path.abspath(__file__))

DB = os.path.join(
    HERE,
    "..",
    "data",
    "proccesed",
    "hdfc_clean.db"
)


@st.cache_data
def q(sql, params=()):

    con = sqlite3.connect(DB)

    try:
        return pd.read_sql_query(
            sql,
            con,
            params=params
        )

    finally:
        con.close()


# =========================================================
# COLOUR SETTINGS
# =========================================================

# Reference palette: Purple + Teal primary, with light blue and coral accents
BLUE = "#A05AFF"          # Primary purple
RED = "#FE9496"           # Coral: highest-risk group
GREEN = "#1BCFB4"         # Primary teal
PURPLE = "#9E58FF"        # Supporting purple
LIGHTBLUE = "#4BC8EB"     # Supporting light blue

GREY = "#9081A9"
GRID = "#F0ECF5"
CHART_PALETTE = [BLUE, GREEN, LIGHTBLUE, PURPLE]

BANDS = [
    "<3L",
    "3-6L",
    "6-10L",
    "10-20L",
    "20L+"
]

MIN_LOANS = 100


# =========================================================
# DATA FUNCTIONS
# =========================================================

def summarise(data, by):

    g = (
        data.groupby(by, dropna=False)["default_flag"]
        .agg(
            loans="count",
            defaults="sum"
        )
        .reset_index()
    )

    g["rate"] = (
        100 * g["defaults"] / g["loans"]
    )

    return g


def worst(g):

    big = g[g["loans"] >= MIN_LOANS]

    if big.empty:
        return None

    return big["rate"].idxmax()


def format_name(value):

    if pd.isna(value):
        return "Unknown"

    return str(value).replace(" Loan", "")


# =========================================================
# COMMON CHART SETTINGS
# =========================================================

def chart_layout(fig, title, x_title, height=245):

    fig.update_layout(

        title=dict(
            text=f"<b>{title}</b>",
            x=0.025,
            xanchor="left",
            y=0.97,
            font=dict(
                size=17,
                color="#9B88B9"
            )
        ),

        height=height,

        autosize=True,

        showlegend=False,

        paper_bgcolor="white",

        plot_bgcolor="white",

        margin=dict(
            l=52,
            r=14,
            t=48,
            b=43
        ),

        font=dict(
            family="Arial",
            size=12,
            color="#735E91"
        ),

        bargap=0.35,

        hoverlabel=dict(
            bgcolor="white",
            font_size=13,
            font_color="#54456F"
        )
    )

    fig.update_xaxes(

        title=dict(
            text=x_title,
            standoff=7,
            font=dict(size=10)
        ),

        type="category",

        tickangle=0,

        tickfont=dict(size=9),

        showgrid=False,

        automargin=True,

        fixedrange=False
    )

    fig.update_yaxes(

        title=dict(
            text="Default rate (%)",
            standoff=12
        ),

        gridcolor=GRID,

        zeroline=False,

        automargin=True,

        ticksuffix="%",

        fixedrange=False
    )

    return fig


def add_reference_line(fig, overall):

    fig.add_hline(

        y=overall,

        line_dash="dot",

        line_color=GREY,

        line_width=2,
    )


# =========================================================
# BAR CHART
# =========================================================

def rate_chart(
    g,
    col,
    title,
    x_title,
    overall,
    order=None
):

    g = g.copy()

    if order:

        g[col] = g[col].astype(str)

        g[col] = pd.Categorical(
            g[col],
            categories=order,
            ordered=True
        )

        g = g.sort_values(col).dropna(
            subset=[col]
        )

    g = g.reset_index(drop=True)

    top = worst(g)

    names = [
        format_name(x)
        for x in g[col]
    ]

    colors = [
        RED if i == top else CHART_PALETTE[i % len(CHART_PALETTE)]
        for i in g.index
    ]

    fig = go.Figure()

    fig.add_trace(

        go.Bar(

            x=names,

            y=g["rate"],

            marker=dict(
                color=colors,
                line=dict(width=0)
            ),

            text=[
                f"{v:.1f}%"
                for v in g["rate"]
            ],

            textposition="outside",

            textfont=dict(
                size=12,
                color="#514660"
            ),

            cliponaxis=False,

            customdata=g[
                ["defaults", "loans"]
            ].values,

            hovertemplate=(
                "<b>%{x}</b><br>"
                "Default rate: %{y:.2f}%<br>"
                "Defaults: %{customdata[0]:,.0f}<br>"
                "Total loans: %{customdata[1]:,.0f}"
                "<extra></extra>"
            )
        )
    )

    add_reference_line(fig, overall)

    maximum = max(
        float(g["rate"].max()),
        float(overall)
    )

    fig.update_yaxes(
        range=[0, maximum * 1.28 + 2]
    )

    chart_layout(
        fig,
        title,
        x_title,
        height=245
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        theme=None,
        config={
            "displayModeBar": False,
            "responsive": True
        }
    )


# =========================================================
# TREND CHART
# =========================================================

def trend_chart(
    g,
    col,
    title,
    x_title,
    overall
):

    g = g.copy()

    g = g.sort_values(
        col
    ).reset_index(drop=True)

    names = [
        str(x)
        for x in g[col]
    ]

    fig = go.Figure()

    fig.add_trace(

        go.Scatter(

            x=names,

            y=g["rate"],

            mode="lines+markers+text",

            line=dict(
                color=GREEN,
                width=3
            ),

            marker=dict(
                size=9,
                color=GREEN,
                line=dict(
                    color="white",
                    width=2
                )
            ),

            fill="tozeroy",

            fillcolor="rgba(27,207,180,0.13)",

            text=[
                f"{v:.1f}%"
                for v in g["rate"]
            ],

            textposition="top center",

            textfont=dict(
                size=11,
                color="#514660"
            ),

            customdata=g[
                ["defaults", "loans"]
            ].values,

            hovertemplate=(
                "<b>Late payments: %{x}</b><br>"
                "Default rate: %{y:.2f}%<br>"
                "Defaults: %{customdata[0]:,.0f}<br>"
                "Total loans: %{customdata[1]:,.0f}"
                "<extra></extra>"
            )
        )
    )

    add_reference_line(fig, overall)

    maximum = max(
        float(g["rate"].max()),
        float(overall)
    )

    fig.update_yaxes(
        range=[0, maximum * 1.30 + 2]
    )

    chart_layout(
        fig,
        title,
        x_title,
        height=245
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        theme=None,
        config={
            "displayModeBar": False,
            "responsive": True
        }
    )


# =========================================================
# KPI CARD
# =========================================================


def card(
    box,
    icon,
    color,
    background,
    label,
    value,
    note
):

    html = (
        f'<div class="card">'
        f'<i style="color:{color};background:{background};">'
        f'{icon}</i>'
        f'<div>'
        f'<small>{label}</small>'
        f'<b>{value}</b>'
        f'<small>{note}</small>'
        f'</div>'
        f'</div>'
    )

    box.markdown(
        html,
        unsafe_allow_html=True
    )


# =========================================================
# LOAD DATABASE DATA
# =========================================================

try:

    df = q("""

        SELECT

            l.loan_type,
            l.default_flag,
            l.delinquency_count,
            l.interest_rate,

            c.segment,
            c.income_band

        FROM v_loans l

        JOIN v_customers c

        ON c.customer_id = l.customer_id

    """)

except Exception as e:

    st.error(
        f"Database loading error: {e}"
    )

    st.stop()


if df.empty:

    st.warning(
        "No loan records found in the database."
    )

    st.stop()


# =========================================================
# DATA CLEANING
# =========================================================

df["default_flag"] = pd.to_numeric(
    df["default_flag"],
    errors="coerce"
)

df["interest_rate"] = pd.to_numeric(
    df["interest_rate"],
    errors="coerce"
)

df["delinquency_count"] = pd.to_numeric(
    df["delinquency_count"],
    errors="coerce"
)

df = df.dropna(
    subset=[
        "default_flag",
        "loan_type",
        "segment",
        "income_band"
    ]
)

df["default_flag"] = df["default_flag"].astype(int)

overall = (
    100 * df["default_flag"].mean()
)


# =========================================================
# SIDEBAR FILTERS
# =========================================================

st.sidebar.title("HDFC Bank")

st.sidebar.caption("CREDIT RISK FILTERS")

st.sidebar.markdown("---")

segment_options = [
    "All",
    *sorted(
        df["segment"].dropna().unique().tolist()
    )
]

loan_options = [
    "All",
    *sorted(
        df["loan_type"].dropna().unique().tolist()
    )
]

segment = st.sidebar.selectbox(
    "Customer Segment",
    segment_options
)

loan_type = st.sidebar.selectbox(
    "Loan Type",
    loan_options
)

st.sidebar.markdown("---")

st.sidebar.caption(
    "RED BAR = Highest default rate among groups with 100+ loans."
)

st.sidebar.caption(
    "Hover over charts to view complete loan counts and default details."
)


# =========================================================
# APPLY FILTERS
# =========================================================

data = df.copy()

if segment != "All":

    data = data[
        data["segment"] == segment
    ]

if loan_type != "All":

    data = data[
        data["loan_type"] == loan_type
    ]


# =========================================================
# DASHBOARD HEADER
# =========================================================

st.markdown(

    """
    <div class="title">
        HDFC Bank Credit Risk Dashboard
    </div>

    <div class="sub">
        Credit Risk Analysis | Loan Default Monitoring |
        Customer Segmentation
    </div>
    """,

    unsafe_allow_html=True
)


if data.empty:

    st.warning(
        "No loans match these filters. Please change the filters."
    )

    st.stop()


# =========================================================
# OVERALL DATA
# =========================================================

by_type = summarise(
    data,
    "loan_type"
)

by_band = summarise(
    data,
    "income_band"
)

by_late = summarise(
    data,
    "delinquency_count"
)


# =========================================================
# TABS
# =========================================================

overview, detail = st.tabs(
    [
        "Overview",
        "Where to tighten checks"
    ]
)


# =========================================================
# OVERVIEW TAB
# =========================================================

with overview:

    # -------------------------------------
    # MAIN FINDING
    # -------------------------------------

    type_top = worst(by_type)

    band_top = worst(by_band)

    parts = []

    if type_top is not None:

        parts.append(
            f"Loan type: <b>{by_type.loc[type_top, 'loan_type']}</b>"
        )

    if band_top is not None:

        parts.append(
            f"Income band: <b>{str(by_band.loc[band_top, 'income_band']).replace('<', '&lt;')}</b>"
        )

    if parts:

        finding = (
            "Highest default rate by "
            + "; ".join(parts)
            + "."
        )

    else:

        finding = (
            f"Every group has fewer than {MIN_LOANS} loans. "
            "Review the loan counts carefully."
        )

    st.markdown(

        f"""
        <div class="finding">
            <b>Risk Insight:</b> {finding}
        </div>
        """,

        unsafe_allow_html=True
    )

    # -------------------------------------
    # KPI CARDS
    # -------------------------------------

    n = len(data)

    bad = int(
        data["default_flag"].sum()
    )

    default_rate = (
        100 * bad / n
        if n > 0 else 0
    )

    average_interest = (
        data["interest_rate"].mean()
    )

    c1, c2, c3, c4 = st.columns(
        4,
        gap="medium"
    )

    card(
        c1,
        "%",
        BLUE,
        "#EEF0FF",
        "Default Rate",
        f"{default_rate:.1f}%",
        f"{bad:,} of {n:,} loans"
    )

    card(
        c2,
        "!",
        RED,
        "#FEECEC",
        "Defaulted Loans",
        f"{bad:,}",
        "Total default cases"
    )

    card(
        c3,
        "#",
        PURPLE,
        "#F3EDFF",
        "Total Loans",
        f"{n:,}",
        "Loan records"
    )

    card(
        c4,
        "₹",
        GREEN,
        "#E7F8F1",
        "Average Interest Rate",
        f"{average_interest:.2f}%",
        "Average per loan"
    )

    # -------------------------------------
    # FIRST CHART ROW
    # -------------------------------------

    st.markdown(
        '<div class="section-heading">Loan Default Analysis</div>',
        unsafe_allow_html=True
    )

    left, right = st.columns(
        2,
        gap="large"
    )

    with left:

        rate_chart(
            by_type,
            "loan_type",
            "Default Rate by Loan Type",
            "Loan Type",
            overall
        )

    with right:

        rate_chart(
            by_band,
            "income_band",
            "Default Rate by Income Band",
            "Annual Income Band (₹ lakh)",
            overall,
            BANDS
        )

    # -------------------------------------
    # SECOND CHART ROW
    # -------------------------------------

    st.markdown(
        '<div class="section-heading">Payment Behaviour & Loan Distribution</div>',
        unsafe_allow_html=True
    )

    left, right = st.columns(
        2,
        gap="large"
    )

    with left:

        late = by_late.set_index(
            "delinquency_count"
        )["rate"]

        title = "Default Rate by Late Payments"

        if 4 in late.index and 5 in late.index:

            if late[5] < late[4]:

                title = (
                    "Default Rate: Five Late Payments "
                    "vs Four"
                )

            elif late[5] > late[4]:

                title = (
                    "Default Rate: Five Late Payments "
                    "vs Four"
                )

            else:

                title = (
                    "Equal Default Rate at Four and Five Late Payments"
                )

        trend_chart(
            by_late,
            "delinquency_count",
            title,
            "Number of Late Payments",
            overall
        )

    with right:

        counts = (
            data["loan_type"]
            .value_counts()
            .reset_index()
        )

        counts.columns = [
            "loan_type",
            "loans"
        ]

        fig = go.Figure()

        fig.add_trace(

            go.Bar(

                x=counts["loan_type"],

                y=counts["loans"],

                marker_color=[CHART_PALETTE[i % len(CHART_PALETTE)] for i in range(len(counts))],

                text=[
                    f"{v:,}"
                    for v in counts["loans"]
                ],

                textposition="outside",

                cliponaxis=False,

                hovertemplate=(
                    "<b>%{x}</b><br>"
                    "Total loans: %{y:,.0f}"
                    "<extra></extra>"
                )
            )
        )

        fig.update_layout(

            title=dict(
                text="<b>Loan Distribution by Loan Type</b>",
                x=0.025,
                font_size=13
            ),

            height=245,

            paper_bgcolor="white",

            plot_bgcolor="white",

            showlegend=False,

            margin=dict(
                l=75,
                r=30,
                t=85,
                b=100
            ),

            font=dict(
                color="#514660",
                size=12
            )
        )

        fig.update_xaxes(
            title="Loan Type",
            automargin=True
        )

        fig.update_yaxes(
            title="Total Loans",
            gridcolor=GRID,
            range=[
                0,
                float(counts["loans"].max()) * 1.25
            ],
            automargin=True
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
            theme=None,
            config={
                "displayModeBar": False,
                "responsive": True
            }
        )


# =========================================================
# WHERE TO TIGHTEN CHECKS TAB
# =========================================================

with detail:

    st.markdown(
        '<div class="section-heading">High-Risk Loan Combinations</div>',
        unsafe_allow_html=True
    )

    # -------------------------------------
    # LOAN TYPE + INCOME BAND
    # -------------------------------------

    combo = summarise(
        data,
        ["loan_type", "income_band"]
    )

    combo = (
        combo[
            combo["loans"] >= MIN_LOANS
        ]
        .nlargest(8, "rate")
        .reset_index(drop=True)
    )

    if combo.empty:

        st.info(
            f"No loan type and income band combination has "
            f"{MIN_LOANS} or more loans."
        )

    else:

        combo["group"] = (
            combo["loan_type"]
            .str.replace(" Loan", "", regex=False)
            + " | "
            + combo["income_band"].astype(str)
        )

        rate_chart(
            combo,
            "group",
            "Highest Risk Loan Type and Income Combinations",
            "Loan Type and Income Band",
            overall
        )

    # -------------------------------------
    # CUSTOMER SEGMENT
    # -------------------------------------

    st.markdown(
        '<div class="section-heading">Customer Segment Risk</div>',
        unsafe_allow_html=True
    )

    by_segment = summarise(
        data,
        "segment"
    ).sort_values(
        "rate",
        ascending=False
    ).reset_index(drop=True)

    rate_chart(
        by_segment,
        "segment",
        "Default Rate by Customer Segment",
        "Customer Segment",
        overall
    )

    # -------------------------------------
    # RISK SUMMARY TABLE
    # -------------------------------------

    st.markdown(
        '<div class="section-heading">Risk Summary Table</div>',
        unsafe_allow_html=True
    )

    risk_table = combo.copy()

    if not risk_table.empty:

        risk_table = risk_table[
            [
                "loan_type",
                "income_band",
                "loans",
                "defaults",
                "rate"
            ]
        ].copy()

        risk_table.columns = [
            "Loan Type",
            "Income Band",
            "Total Loans",
            "Defaulted Loans",
            "Default Rate (%)"
        ]

        risk_table["Default Rate (%)"] = (
            risk_table["Default Rate (%)"].round(2)
        )

        st.dataframe(
            risk_table,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.caption(
            "No qualifying loan combinations are available for the risk table."
        )


# =========================================================
# FOOTER
# =========================================================

st.markdown("---")

st.caption(
    "HDFC Bank | Credit Risk Analytics Dashboard | "
    "Data-driven loan default monitoring"
)
