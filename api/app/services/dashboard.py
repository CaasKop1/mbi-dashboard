import json
from datetime import date
from typing import Any

import pandas as pd
import plotly.graph_objects as go
from sqlalchemy import text
from sqlalchemy.engine import Connection


ANNUAL_REVENUE_TARGET = 400_000
REQUIRED_TABLES = ("bookings", "google_ads_daily", "meta_ads", "etl_metadata")
CHANNELS = ("Google Ads", "Meta Ads")


def _read_frame(connection: Connection, query: str, params: dict | None = None) -> pd.DataFrame:
    return pd.read_sql(text(query), connection, params=params or {})


def _figure_spec(figure: go.Figure) -> dict[str, Any]:
    return json.loads(figure.to_json())


def _records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    return json.loads(frame.to_json(orient="records"))


def _base_figure() -> go.Figure:
    figure = go.Figure()
    figure.update_layout(
        template="none",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": "#a9b5c5", "family": "Inter, sans-serif", "size": 12},
        margin={"l": 68, "r": 18, "t": 18, "b": 44},
        hoverlabel={"bgcolor": "#121c2a", "font": {"color": "#f4f7fb"}},
        xaxis={"showgrid": False, "linecolor": "#263244", "tickfont": {"color": "#96a4b7"}},
        yaxis={
            "gridcolor": "#1e2938",
            "zerolinecolor": "#263244",
            "linecolor": "#263244",
            "tickfont": {"color": "#96a4b7"},
        },
        autosize=True,
    )
    return figure


def _empty_chart(figure: go.Figure, message: str) -> dict[str, Any]:
    figure.add_annotation(
        text=message,
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False,
        font={"color": "#9eacbd", "size": 13},
    )
    figure.update_xaxes(visible=False)
    figure.update_yaxes(visible=False)
    return _figure_spec(figure)


def _activity_chart(monthly: pd.DataFrame) -> dict[str, Any]:
    figure = _base_figure()
    if monthly.empty:
        return _empty_chart(figure, "No booking activity in the selected year")
    figure.add_trace(
        go.Bar(
            x=monthly["month"],
            y=monthly["booked_value"],
            name="Booked value",
            marker_color="#b7e27a",
            customdata=monthly[["bookings", "guests"]],
            hovertemplate=(
                "%{x}<br>Booked value: €%{y:,.2f}"
                "<br>Bookings: %{customdata[0]}"
                "<br>Guest places: %{customdata[1]}<extra></extra>"
            ),
        )
    )
    figure.update_layout(
        barmode="overlay",
        yaxis={"title": "Booked value (€)", "tickprefix": "€", "tickformat": ",.0f", "gridcolor": "#1e2938"},
        xaxis={"title": "", "showgrid": False, "linecolor": "#263244"},
    )
    return _figure_spec(figure)


def _category_chart(categories: pd.DataFrame) -> dict[str, Any]:
    figure = _base_figure()
    if categories.empty:
        return _empty_chart(figure, "No activity-area data in the selected year")
    figure.add_trace(
        go.Bar(
            x=categories["booked_value"],
            y=categories["business_area"],
            orientation="h",
            marker_color="#83a6ff",
            customdata=categories[["bookings", "guests"]],
            hovertemplate=(
                "%{y}<br>Booked value: €%{x:,.2f}"
                "<br>Bookings: %{customdata[0]}"
                "<br>Guest places: %{customdata[1]}<extra></extra>"
            ),
        )
    )
    figure.update_layout(
        margin={"l": 124, "r": 18, "t": 18, "b": 48},
        yaxis={"autorange": "reversed", "showgrid": False, "linecolor": "#263244"},
        xaxis={"title": "Booked value (€)", "tickprefix": "€", "tickformat": ",.0f", "gridcolor": "#1e2938"},
    )
    return _figure_spec(figure)


def _marketing_chart(monthly_spend: pd.DataFrame) -> dict[str, Any]:
    figure = _base_figure()
    months = sorted(monthly_spend["month"].unique().tolist()) if not monthly_spend.empty else []
    if not months:
        return _empty_chart(figure, "No advertising reports in the selected year")
    colors = {"Google Ads": "#83a6ff", "Meta Ads": "#ffae6b"}
    for channel in CHANNELS:
        values_by_month = monthly_spend.loc[
            monthly_spend["channel"] == channel, ["month", "spend"]
        ].set_index("month")["spend"].to_dict()
        figure.add_trace(
            go.Bar(
                x=months,
                y=[values_by_month.get(month) for month in months],
                name=channel,
                marker_color=colors[channel],
                hovertemplate="%{x}<br>%{fullData.name}: €%{y:,.2f}<extra></extra>",
            )
        )
    figure.update_layout(
        barmode="group",
        yaxis={"title": "Reported spend (€)", "tickprefix": "€", "tickformat": ",.0f", "gridcolor": "#1e2938"},
        xaxis={"title": "", "showgrid": False, "linecolor": "#263244"},
        legend={"orientation": "h", "y": 1.12, "x": 0},
    )
    return _figure_spec(figure)


def _metadata(connection: Connection) -> dict[str, str]:
    rows = connection.execute(text("SELECT key, value FROM etl_metadata")).mappings()
    return {row["key"]: row["value"] for row in rows}


def build_dashboard(connection: Connection, year: int) -> dict[str, Any]:
    missing_tables = [
        table
        for table in REQUIRED_TABLES
        if connection.execute(
            text("SELECT to_regclass(:table_name)"), {"table_name": f"public.{table}"}
        ).scalar()
        is None
    ]
    if missing_tables:
        raise ValueError(
            "Dashboard data is not loaded. Run `docker compose --profile ingestion run --rm "
            f"data-loader` first. Missing tables: {', '.join(missing_tables)}."
        )

    start = date(year, 1, 1)
    end = date(year + 1, 1, 1)
    params = {"start": start, "end": end}
    bookings = _read_frame(
        connection,
        """
        SELECT reservation_id, activity_at, business_area, booked_value, guest_count
        FROM bookings
        WHERE activity_at >= :start AND activity_at < :end
        """,
        params,
    )
    monthly = _read_frame(
        connection,
        """
        SELECT TO_CHAR(DATE_TRUNC('month', activity_at), 'YYYY-MM') AS month,
               COUNT(*) AS bookings,
               COALESCE(SUM(guest_count), 0) AS guests,
               COALESCE(SUM(booked_value), 0) AS booked_value
        FROM bookings
        WHERE activity_at >= :start AND activity_at < :end
        GROUP BY DATE_TRUNC('month', activity_at)
        ORDER BY DATE_TRUNC('month', activity_at)
        """,
        params,
    )
    categories = _read_frame(
        connection,
        """
        SELECT business_area,
               COUNT(*) AS bookings,
               COALESCE(SUM(guest_count), 0) AS guests,
               COALESCE(SUM(booked_value), 0) AS booked_value
        FROM bookings
        WHERE activity_at >= :start AND activity_at < :end
        GROUP BY business_area
        ORDER BY booked_value DESC
        """,
        params,
    )
    google = _read_frame(
        connection,
        """
        SELECT COALESCE(SUM(spend_eur), 0) AS spend,
               COALESCE(SUM(clicks), 0) AS clicks,
               COALESCE(SUM(impressions), 0) AS impressions,
               COALESCE(SUM(conversions), 0) AS conversions,
               COUNT(*) AS report_rows
        FROM google_ads_daily
        WHERE activity_date >= :start AND activity_date < :end
        """,
        params,
    ).iloc[0]
    meta = _read_frame(
        connection,
        """
        SELECT COALESCE(SUM(spend_eur), 0) AS spend,
               COALESCE(SUM(link_clicks), 0) AS link_clicks,
               COALESCE(SUM(impressions), 0) AS impressions,
               COALESCE(SUM(purchases), 0) AS purchases_reported,
               COALESCE(SUM(purchase_value_eur), 0) AS purchase_value_reported,
               COUNT(*) AS report_rows,
               COUNT(purchases) AS rows_with_purchases,
               COUNT(purchase_value_eur) AS rows_with_purchase_value
        FROM meta_ads
        WHERE report_start >= :start AND report_start < :end
        """,
        params,
    ).iloc[0]
    google_monthly = _read_frame(
        connection,
        """
        SELECT TO_CHAR(DATE_TRUNC('month', activity_date), 'YYYY-MM') AS month,
               SUM(spend_eur) AS spend
        FROM google_ads_daily
        WHERE activity_date >= :start AND activity_date < :end
        GROUP BY DATE_TRUNC('month', activity_date)
        """,
        params,
    )
    meta_monthly = _read_frame(
        connection,
        """
        SELECT TO_CHAR(DATE_TRUNC('month', report_start), 'YYYY-MM') AS month,
               SUM(spend_eur) AS spend
        FROM meta_ads
        WHERE report_start >= :start AND report_start < :end
        GROUP BY DATE_TRUNC('month', report_start)
        """,
        params,
    )

    spend_frames = []
    if not google_monthly.empty:
        google_monthly["channel"] = "Google Ads"
        spend_frames.append(google_monthly)
    if not meta_monthly.empty:
        meta_monthly["channel"] = "Meta Ads"
        spend_frames.append(meta_monthly)
    monthly_spend = (
        pd.concat(spend_frames, ignore_index=True)
        if spend_frames
        else pd.DataFrame(columns=["month", "spend", "channel"])
    )

    booked_value = float(bookings["booked_value"].fillna(0).sum()) if not bookings.empty else 0
    booking_count = int(len(bookings))
    guest_count = float(bookings["guest_count"].fillna(0).sum()) if not bookings.empty else 0
    google_spend = float(google["spend"])
    meta_spend = float(meta["spend"])
    meta_report_rows = int(meta["report_rows"])
    meta_value_rows = int(meta["rows_with_purchase_value"])
    total_marketing_spend = google_spend + meta_spend

    campaign_summary = [
        {
            "channel": "Google Ads",
            "spend": round(google_spend, 2),
            "impressions": int(google["impressions"]),
            "clicks": int(google["clicks"]),
            "conversionsReported": round(float(google["conversions"]), 2),
            "purchaseValueReported": None,
            "purchaseValueRows": 0,
            "reportRows": int(google["report_rows"]),
            "roas": None,
            "roasNote": "Conversion value is not supplied in the Google Ads export.",
        },
        {
            "channel": "Meta Ads",
            "spend": round(meta_spend, 2),
            "impressions": int(meta["impressions"]),
            "clicks": int(meta["link_clicks"]),
            "conversionsReported": round(float(meta["purchases_reported"]), 2),
            "purchaseValueReported": round(float(meta["purchase_value_reported"]), 2),
            "purchaseValueRows": meta_value_rows,
            "reportRows": meta_report_rows,
            "roas": None,
            "roasNote": "Purchase value is missing for most report rows and is not reconciled to bookings.",
        },
    ]

    metadata = _metadata(connection)
    available_years = [
        int(row[0])
        for row in connection.execute(
            text(
                """
                SELECT DISTINCT EXTRACT(YEAR FROM activity_at)::integer
                FROM bookings
                WHERE activity_at IS NOT NULL
                ORDER BY 1
                """
            )
        ).all()
    ]
    return {
        "year": year,
        "hasBookingData": booking_count > 0,
        "hasAdvertisingData": int(google["report_rows"]) + meta_report_rows > 0,
        "availableYears": available_years,
        "target": {
            "annualValue": ANNUAL_REVENUE_TARGET,
            "monthlyPace": round(ANNUAL_REVENUE_TARGET / 12, 2),
            "bookedValue": round(booked_value, 2) if year == 2027 and booking_count else None,
            "progressPercent": round(booked_value / ANNUAL_REVENUE_TARGET * 100, 1)
            if year == 2027 and booking_count
            else None,
        },
        "kpis": {
            "bookedValue": round(booked_value, 2),
            "bookings": booking_count,
            "guestPlaces": round(guest_count, 1),
            "marketingSpend": round(total_marketing_spend, 2),
        },
        "monthly": _records(monthly),
        "categories": _records(categories),
        "campaigns": campaign_summary,
        "monthlySpend": _records(monthly_spend),
        "limitations": {
            "operatingCosts": "Unavailable: no payroll, rent, energy, or other operating-cost data supplied.",
            "occupancy": "Unavailable: no available-hours or station-capacity schedule is present in the exports.",
            "cancellations": "Unavailable: source status values do not identify cancellations or no-shows.",
            "roas": "Unavailable: advertising conversion value is incomplete and is not linked to booking IDs.",
            "acquisitionSource": "Unavailable: booking records do not include a customer acquisition source.",
            "breakEvenVolume": "Unavailable: operating costs and contribution margin per guest are not supplied.",
            "weather": "Unavailable: no daily weather observations are included.",
        },
        "dataQuality": {
            "refreshedAtUtc": metadata.get("refreshed_at_utc"),
            "bookingSource": metadata.get("booking_source"),
            "googleAdsSource": metadata.get("google_ads_source"),
            "metaAdsSource": metadata.get("meta_ads_source"),
            "bookingSourceRows": int(metadata.get("booking_source_rows", "0")),
            "reservationDetailRowsCollapsed": int(
                metadata.get("booking_reservation_detail_rows_collapsed", "0")
            ),
            "reservationsLoaded": int(metadata.get("booking_unique_reservations", "0")),
            "googleAdsRowsLoaded": int(metadata.get("google_ads_rows_loaded", "0")),
            "metaAdsRowsLoaded": int(metadata.get("meta_ads_rows_loaded", "0")),
            "metaPurchaseCountRows": int(meta["rows_with_purchases"]),
            "metaPurchaseValueRows": meta_value_rows,
            "metaAdsRowsForYear": meta_report_rows,
        },
        "charts": {
            "monthlyActivity": _activity_chart(monthly),
            "businessAreas": _category_chart(categories),
            "marketingSpend": _marketing_chart(monthly_spend),
        },
    }
