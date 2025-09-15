import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from pathlib import Path

# ----------------------------
# Root dir handling
# ----------------------------
try:
    root = Path(__file__).resolve().parents[1]
except NameError:
    root = Path.cwd()

clean = root / "data" / "cleaned"

# ----------------------------
# Load Data
# ----------------------------
@st.cache_data
def load_data():
    marketing = pd.read_csv(clean / "marketing_all_clean.csv", parse_dates=["date"])
    biz = pd.read_csv(clean / "business_clean.csv", parse_dates=["date"])
    return marketing, biz

marketing, biz = load_data()

st.title("📊 Marketing Intelligence Dashboard")

# ----------------------------
# Sidebar Controls
# ----------------------------
st.sidebar.header("Filters")

min_date = marketing["date"].min()
max_date = marketing["date"].max()

date_range = st.sidebar.date_input(
    "Date range",
    value=[min_date, max_date],
    min_value=min_date,
    max_value=max_date
)

channels = st.sidebar.multiselect(
    "Channels", marketing["channel"].unique(),
    default=list(marketing["channel"].unique())
)

agg_level = st.sidebar.radio("Aggregation", ["Daily", "Weekly", "Monthly"])



states = st.sidebar.multiselect("States", marketing["state"].unique())

# ----------------------------
# Navigation
# ----------------------------
page = st.sidebar.radio("Go to", [
    "Executive Overview",
    "Channel Performance",
    "Campaign Performance",
    "Business Impact",
    "Trends & Comparisons",
    "Deeper Insights",
    "Map Insights"
])

# ----------------------------
# Validate date input
# ----------------------------
if not isinstance(date_range, (list, tuple)) or len(date_range) != 2:
    st.warning("⚠️ Please select both a start date and an end date.")
else:
    start_date = pd.to_datetime(date_range[0])
    end_date = pd.to_datetime(date_range[1])

    # ----------------------------
    # Apply Filters
    # ----------------------------
    df = marketing.copy()
    if channels:
        df = df[df["channel"].isin(channels)]
    if states:
        df = df[df["state"].isin(states)]

    df = df[(df["date"] >= start_date) & (df["date"] <= end_date)]
    biz_filtered = biz[(biz["date"] >= start_date) & (biz["date"] <= end_date)]

    # Derive new columns
    biz_filtered["returning_customers"] = biz_filtered["num__of_orders"] - biz_filtered["new_customers"]
    attr_rev = df.groupby("date")["attributed_revenue"].sum().reindex(biz_filtered["date"]).fillna(0)
    biz_filtered["attributed_revenue"] = attr_rev.values
    biz_filtered["organic_revenue"] = biz_filtered["total_revenue"] - biz_filtered["attributed_revenue"]


    def aggregate_data(df_in, biz_in, agg):
        if agg == "Daily":
            df_agg = df_in.groupby("date").sum(numeric_only=True).reset_index()
            biz_agg = biz_in.groupby("date").sum(numeric_only=True).reset_index()
        elif agg == "Weekly":
            df_agg = df_in.groupby(pd.Grouper(key="date", freq="W-MON")).sum(numeric_only=True).reset_index()
            biz_agg = biz_in.groupby(pd.Grouper(key="date", freq="W-MON")).sum(numeric_only=True).reset_index()
        elif agg == "Monthly":
            df_agg = df_in.groupby(pd.Grouper(key="date", freq="ME")).sum(numeric_only=True).reset_index()
            biz_agg = biz_in.groupby(pd.Grouper(key="date", freq="ME")).sum(numeric_only=True).reset_index()
        return df_agg, biz_agg


    df_time, biz_time = aggregate_data(df, biz_filtered, agg_level)

    # For channel-level insights
    df_channel = df.groupby(
        ["channel", pd.Grouper(key="date", freq={"Daily":"D","Weekly":"W-MON","Monthly":"M"}[agg_level])]
    ).sum(numeric_only=True).reset_index()

    # For campaign-level insights
    df_campaign = df.groupby(
        ["campaign", pd.Grouper(key="date", freq={"Daily":"D","Weekly":"W-MON","Monthly":"M"}[agg_level])]
    ).sum(numeric_only=True).reset_index()
    # ----------------------------
    # Global Metrics
    # ----------------------------
    total_spend = df["spend"].sum()
    total_attr_rev = biz_filtered["attributed_revenue"].sum()
    total_revenue = biz_filtered["total_revenue"].sum()
    gross_profit = biz_filtered["gross_profit"].sum()

    ROAS = np.where(total_spend > 0, total_attr_rev / total_spend, np.nan)
    MER = np.where(total_spend > 0, total_revenue / total_spend, np.nan)
    CAC = np.where(biz_filtered["new_customers"].sum() > 0,
                   total_spend / biz_filtered["new_customers"].sum(), np.nan)

    # ----------------------------
    # Executive Overview
    # ----------------------------
    def format_number(n):
        if n >= 1_000_000:
            return f"${n/1_000_000:.2f}M"
        elif n >= 1_000:
            return f"${n/1_000:.2f}K"
        else:
            return f"${n:.2f}"

    # def executive_overview():
    #     st.header("Executive Overview")
    #     cols = st.columns(6)
    #     cols[0].metric("Total Spend", f"${total_spend:,.0f}")
    #     cols[1].metric("Total Revenue", f"${total_revenue:,.0f}")
    #     cols[2].metric("ROAS", f"{ROAS:.2f}x")
    #     cols[3].metric("CAC", f"${CAC:,.2f}")
    #     cols[4].metric("Gross Profit", f"${gross_profit:,.0f}")
    #     cols[5].metric("MER", f"{MER:.2f}x")











    # def executive_overview():
    #     st.header("Executive Overview")
    #     # cols = st.columns(6)
    #     cols = st.columns([2, 2, 2, 2, 2, 1])  # wider for money values

    #     cols[0].metric("Total Spend", format_number(total_spend))
    #     cols[1].metric("Total Revenue", format_number(total_revenue))
    #     cols[2].metric("ROAS", f"{ROAS:.2f}x")
    #     cols[3].metric("CAC", format_number(CAC))
    #     cols[4].metric("Gross Profit", format_number(gross_profit))
    #     cols[5].metric("MER", f"{MER:.2f}x")
















    def executive_overview():
        st.header("Executive Overview")

        # Row 1
        row1 = st.columns(3)
        row1[0].metric("Total Spend", format_number(total_spend))
        row1[1].metric("Total Revenue", format_number(total_revenue))
        row1[2].metric("ROAS", f"{ROAS:.2f}x")

        # Row 2
        row2 = st.columns(3)
        row2[0].metric("CAC", format_number(CAC))
        row2[1].metric("Gross Profit", format_number(gross_profit))
        row2[2].metric("MER", f"{MER:.2f}x")



    # ----------------------------
    # Channel Performance
    # ----------------------------
    def channel_performance():
        st.header(f"Channel Performance ({agg_level})")
        
        # Already aggregated with Grouper
        chan = df_channel.groupby("channel", as_index=False).agg(
            spend=("spend", "sum"),
            impressions=("impressions", "sum"),
            clicks=("clicks", "sum"),
            attributed_revenue=("attributed_revenue", "sum")
        )

        chan["CTR"] = np.where(chan["impressions"] > 0,
                            chan["clicks"] / chan["impressions"], np.nan)
        chan["CPC"] = np.where(chan["clicks"] > 0,
                            chan["spend"] / chan["clicks"], np.nan)
        chan["CPM"] = np.where(chan["impressions"] > 0,
                            chan["spend"] / (chan["impressions"] / 1000), np.nan)
        chan["ROAS"] = np.where(chan["spend"] > 0,
                                chan["attributed_revenue"] / chan["spend"], np.nan)

        st.dataframe(chan)

        fig = px.bar(chan, x="channel", y=["spend", "attributed_revenue"],
                    barmode="group", title="Spend vs Revenue per Channel")
        st.plotly_chart(fig, use_container_width=True)

        fig_line = px.line(df_channel, x="date", y="spend", color="channel",
                        title=f"Spend Trend by Channel ({agg_level})")
        st.plotly_chart(fig_line, use_container_width=True)

        fig_line2 = px.line(df_channel, x="date", y="attributed_revenue", color="channel",
                            title=f"Revenue Trend by Channel ({agg_level})")
        st.plotly_chart(fig_line2, use_container_width=True)


    # ----------------------------
    # Campaign Performance
    # ----------------------------
    def campaign_performance():
        st.header(f"Campaign Performance ({agg_level})")

        # Directly use df_campaign, already aggregated by date+campaign
        camp = df_campaign.copy()

        # Compute ratios at the same granularity
        camp["ROAS"] = np.where(camp["spend"] > 0,
                                camp["attributed_revenue"] / camp["spend"], np.nan)
        camp["CPC"] = np.where(camp["clicks"] > 0,
                            camp["spend"] / camp["clicks"], np.nan)

        # Table: Top campaigns (sorted by attributed revenue)
        st.dataframe(
            camp.groupby("campaign", as_index=False).sum(numeric_only=True)
                .sort_values("attributed_revenue", ascending=False).head(20)
        )

        # Chart: time-series spend vs revenue by campaign
        fig_line = px.line(
            camp, x="date", y="spend", color="campaign",
            title=f"Spend Trend by Campaign ({agg_level})"
        )
        st.plotly_chart(fig_line, use_container_width=True)

        fig_line2 = px.line(
            camp, x="date", y="attributed_revenue", color="campaign",
            title=f"Revenue Trend by Campaign ({agg_level})"
        )
        st.plotly_chart(fig_line2, use_container_width=True)

        # Chart: bubble scatter (averages across selected range)
        camp_summary = camp.groupby("campaign", as_index=False).sum(numeric_only=True)
        camp_summary["ROAS"] = np.where(camp_summary["spend"] > 0,
                                        camp_summary["attributed_revenue"] / camp_summary["spend"], np.nan)
        camp_summary["CPC"] = np.where(camp_summary["clicks"] > 0,
                                    camp_summary["spend"] / camp_summary["clicks"], np.nan)

        fig_scatter = px.scatter(
            camp_summary, x="CPC", y="ROAS", size="spend", hover_name="campaign",
            title=f"CPC vs ROAS ({agg_level}) (bubble size = spend)"
        )
        st.plotly_chart(fig_scatter, use_container_width=True)



    # ----------------------------
    # Business Impact
    # ----------------------------

    def business_impact():
        st.header("Business Impact")
        fig_orders = px.line(
            biz_time, x="date", y=["num__of_orders", "num__of_new_orders"],
            title=f"Orders Over Time ({agg_level})"
        )
        st.plotly_chart(fig_orders, use_container_width=True)

        donut_data = pd.DataFrame({
            "type": ["New Customers", "Returning Customers"],
            "count": [biz_time["new_customers"].sum(), biz_time["returning_customers"].sum()]
        })
        fig_donut = px.pie(donut_data, names="type", values="count",
                        hole=0.4, title="Customer Split")
        st.plotly_chart(fig_donut, use_container_width=True)

        fig_stack = px.area(biz_time, x="date", y=["organic_revenue", "gross_profit"],
                            title=f"Revenue vs Gross Profit ({agg_level})")
        st.plotly_chart(fig_stack, use_container_width=True)


    # ----------------------------
    # Trends & Comparisons
    # ----------------------------
    def trends_and_comparisons():
        st.header("Trends & Comparisons")
        fig_multi = px.line(df_time, x="date", y=["spend", "attributed_revenue"],
                            title=f"Spend & Revenue Over Time ({agg_level})")
        st.plotly_chart(fig_multi, use_container_width=True)

        fig_cac = px.line(
            biz_time, x="date",
            y=total_spend / biz_time["new_customers"].replace(0, np.nan),
            title=f"CAC Trend ({agg_level})",
            labels={
                "x": "Date",
                "y": "CAC (Cost per Acquired Customer)"
            }
        )
        st.plotly_chart(fig_cac, use_container_width=True)


    # ----------------------------
    # Deeper Insights
    # ----------------------------
    def deeper_insights():
        st.header("Deeper Insights")
        funnel_data = pd.DataFrame({
            "Stage": ["Impressions", "Clicks", "Orders", "Revenue"],
            "Value": [
                df["impressions"].sum(),
                df["clicks"].sum(),
                biz_filtered["num__of_orders"].sum(),
                df["attributed_revenue"].sum()
            ]
        })
        fig_funnel = px.funnel(funnel_data, x="Value", y="Stage",
                               title="Conversion Funnel")
        st.plotly_chart(fig_funnel, use_container_width=True)

        fig_pie = px.pie(
            df.groupby("channel")["attributed_revenue"].sum().reset_index(),
            names="channel", values="attributed_revenue",
            title="Revenue Contribution by Channel"
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    # ----------------------------
    # Map Insights
    # ----------------------------
    def map_insights():
        st.header("🗺️ Map Insights: State-wise Performance")
        state_perf = df.groupby("state", as_index=False).agg(
            spend=("spend", "sum"),
            attributed_revenue=("attributed_revenue", "sum"),
            clicks=("clicks", "sum"),
            impressions=("impressions", "sum")
        )
        state_perf["ROAS"] = np.where(state_perf["spend"] > 0,
                                      state_perf["attributed_revenue"] / state_perf["spend"], np.nan)
        state_perf["CTR"] = np.where(state_perf["impressions"] > 0,
                                     state_perf["clicks"] / state_perf["impressions"], np.nan)
        st.subheader("State Performance Table")
        st.dataframe(state_perf.sort_values("ROAS", ascending=False))

        fig_roas = px.choropleth(
            state_perf,
            locations="state",
            locationmode="USA-states",
            color="ROAS",
            hover_name="state",
            hover_data=["spend", "attributed_revenue", "CTR"],
            scope="usa",
            title="ROAS by State"
        )
        st.plotly_chart(fig_roas, use_container_width=True)

        fig_spend = px.choropleth(
            state_perf,
            locations="state",
            locationmode="USA-states",
            color="spend",
            hover_name="state",
            hover_data=["attributed_revenue", "ROAS", "CTR"],
            scope="usa",
            title="Spend by State"
        )
        st.plotly_chart(fig_spend, use_container_width=True)

    # ----------------------------
    # Render Pages
    # ----------------------------
    if page == "Executive Overview":
        executive_overview()
    elif page == "Channel Performance":
        channel_performance()
    elif page == "Campaign Performance":
        campaign_performance()
    elif page == "Business Impact":
        business_impact()
    elif page == "Trends & Comparisons":
        trends_and_comparisons()
    elif page == "Deeper Insights":
        deeper_insights()
    elif page == "Map Insights":
        map_insights()