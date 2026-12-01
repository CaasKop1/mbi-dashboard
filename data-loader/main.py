import os
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


BOOKING_COLUMNS = {
    "Reservering",
    "Soort",
    "Accommodatie",
    "Aangemaakt op",
    "Activiteitsdatum",
    "Totaalbedrag",
    "Status",
    "Activiteit",
    "Volwassenen",
    "Kinderen",
    "Aantal / onbekend",
    "Totaal",
}


def _source_file(data_dir: Path, pattern: str) -> Path:
    matches = sorted(data_dir.glob(pattern))
    if len(matches) != 1:
        raise FileNotFoundError(
            f"Expected exactly one file matching {pattern!r} in {data_dir}; "
            f"found {len(matches)}."
        )
    return matches[0]


def _excel_datetime(values: pd.Series) -> pd.Series:
    is_numeric = values.map(pd.api.types.is_number) & values.notna()
    numeric = pd.to_numeric(values.where(is_numeric), errors="coerce")
    parsed = pd.Series(pd.NaT, index=values.index, dtype="datetime64[ns]")
    parsed.loc[is_numeric] = pd.to_datetime(
        numeric.loc[is_numeric],
        unit="D",
        origin="1899-12-30",
        errors="coerce",
    )
    parsed.loc[~is_numeric] = pd.to_datetime(values.loc[~is_numeric], errors="coerce")
    return parsed


def _text(values: pd.Series) -> pd.Series:
    return values.astype("string").str.strip().replace("", pd.NA)


def _number(values: pd.Series) -> pd.Series:
    normalized = values.astype("string").str.strip().str.replace(",", ".", regex=False)
    return pd.to_numeric(normalized, errors="coerce")


def _business_area(activity: str) -> str:
    name = activity.casefold()
    if any(term in name for term in ("sim", "f1", "racing")):
        return "Sim Racing"
    if any(term in name for term in ("vr", "revolvr", "rollercoaster")):
        return "VR"
    if any(term in name for term in ("bedrijf", "feest", "event", "chillnight")):
        return "Events & groups"
    return "Other"


def transform_bookings(source: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    missing_columns = BOOKING_COLUMNS.difference(source.columns)
    if missing_columns:
        raise ValueError(f"Booking export is missing required columns: {sorted(missing_columns)}")

    frame = source.copy()
    frame["reservation_id"] = _text(frame["Reservering"])
    frame["activity"] = _text(frame["Activiteit"])
    frame["status"] = _text(frame["Status"])
    frame["accommodation"] = _text(frame["Accommodatie"])
    frame["activity_at"] = _excel_datetime(frame["Activiteitsdatum"])
    frame["created_at"] = _excel_datetime(frame["Aangemaakt op"])

    for column in ("Totaalbedrag", "Volwassenen", "Kinderen", "Aantal / onbekend", "Totaal"):
        frame[column] = pd.to_numeric(frame[column], errors="coerce")

    missing_id_rows = int(frame["reservation_id"].isna().sum())
    frame = frame.loc[frame["reservation_id"].notna()].copy()
    frame["business_area"] = frame["activity"].fillna("").map(_business_area)
    frame["guest_count"] = frame["Totaal"]
    fallback_count = frame["guest_count"].isna() | frame["guest_count"].le(0)
    frame.loc[fallback_count, "guest_count"] = frame.loc[fallback_count, "Aantal / onbekend"]
    fallback_count = frame["guest_count"].isna() | frame["guest_count"].le(0)
    frame.loc[fallback_count, "guest_count"] = (
        frame.loc[fallback_count, "Volwassenen"] + frame.loc[fallback_count, "Kinderen"]
    )
    frame.loc[frame["guest_count"].le(0), "guest_count"] = pd.NA

    bookings = []
    for reservation_id, rows in frame.groupby("reservation_id", sort=False):
        activities = list(dict.fromkeys(rows["activity"].dropna().tolist()))
        areas = list(dict.fromkeys(rows["business_area"].dropna().tolist()))
        amounts = rows["Totaalbedrag"].dropna()
        statuses = list(dict.fromkeys(rows["status"].dropna().tolist()))
        guests = rows["guest_count"].dropna()
        bookings.append(
            {
                "reservation_id": reservation_id,
                "activity_at": rows["activity_at"].dropna().min()
                if rows["activity_at"].notna().any()
                else pd.NaT,
                "created_at": rows["created_at"].dropna().min()
                if rows["created_at"].notna().any()
                else pd.NaT,
                "accommodation": rows["accommodation"].dropna().iloc[0]
                if rows["accommodation"].notna().any()
                else None,
                "booking_status": " / ".join(statuses) if statuses else None,
                "activity_names": " / ".join(activities) if activities else None,
                "business_area": areas[0] if len(areas) == 1 else "Mixed / bundle",
                "booked_value": float(amounts.max()) if not amounts.empty else None,
                "guest_count": float(guests.max()) if not guests.empty else None,
                "detail_rows": len(rows),
            }
        )

    result = pd.DataFrame(bookings)
    if not result.empty:
        result["booked_value"] = result["booked_value"].round(2)
    stats = {
        "source_rows": len(source),
        "rows_missing_reservation_id": missing_id_rows,
        "reservation_detail_rows_collapsed": len(frame) - len(result),
        "unique_reservations": len(result),
        "rows_missing_activity_date": int(frame["activity_at"].isna().sum()),
        "rows_missing_booking_value": int(frame["Totaalbedrag"].isna().sum()),
    }
    return result, stats


def transform_google_ads(source: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    required = {
        "Campagne",
        "Advertentiegroep",
        "Campagnetype",
        "Dag",
        "Apparaat",
        "Aantal klikken",
        "Vertoningen",
        "Valutacode",
        "Kosten",
        "Conversies",
        "View-through-conversie",
    }
    missing = required.difference(source.columns)
    if missing:
        raise ValueError(f"Google Ads export is missing required columns: {sorted(missing)}")

    result = pd.DataFrame(
        {
            "campaign": _text(source["Campagne"]),
            "ad_group": _text(source["Advertentiegroep"]),
            "campaign_type": _text(source["Campagnetype"]),
            "activity_date": pd.to_datetime(source["Dag"], format="%d-%m-%Y", errors="coerce"),
            "device": _text(source["Apparaat"]),
            "clicks": _number(source["Aantal klikken"]),
            "impressions": _number(source["Vertoningen"]),
            "currency": _text(source["Valutacode"]),
            "spend_eur": _number(source["Kosten"]),
            "conversions": _number(source["Conversies"]),
            "view_through_conversions": _number(source["View-through-conversie"]),
        }
    )
    invalid_rows = int(result["activity_date"].isna().sum())
    result = result.dropna(subset=["activity_date"]).drop_duplicates().reset_index(drop=True)
    return result, invalid_rows


def transform_meta_ads(source: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    required = {
        "Start rapportage",
        "Einde rapportage",
        "Platform",
        "Plaatsing",
        "Besteed bedrag (EUR)",
        "Weergaven",
        "Klikken (alle)",
        "Klikken op links",
        "Leads",
        "Aankopen",
        "Conversiewaarde aankopen",
    }
    missing = required.difference(source.columns)
    if missing:
        raise ValueError(f"Meta Ads export is missing required columns: {sorted(missing)}")

    result = pd.DataFrame(
        {
            "report_start": pd.to_datetime(source["Start rapportage"], errors="coerce"),
            "report_end": pd.to_datetime(source["Einde rapportage"], errors="coerce"),
            "platform": _text(source["Platform"]),
            "placement": _text(source["Plaatsing"]),
            "spend_eur": _number(source["Besteed bedrag (EUR)"]),
            "impressions": _number(source["Weergaven"]),
            "clicks_all": _number(source["Klikken (alle)"]),
            "link_clicks": _number(source["Klikken op links"]),
            "leads": _number(source["Leads"]),
            "purchases": _number(source["Aankopen"]),
            "purchase_value_eur": _number(source["Conversiewaarde aankopen"]),
        }
    )
    invalid_rows = int(result["report_start"].isna().sum() + result["report_end"].isna().sum())
    result = result.dropna(subset=["report_start", "report_end"]).drop_duplicates().reset_index(
        drop=True
    )
    return result, invalid_rows


def load_sources(data_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    booking_path = _source_file(data_dir, "activity_series_per_date*.xlsx")
    google_path = _source_file(data_dir, "Campaign_Performance*.csv")
    meta_path = _source_file(data_dir, "Naamloos-rapport*.csv")

    raw_bookings = pd.read_excel(booking_path, sheet_name="Alle reserveringen")
    bookings, booking_stats = transform_bookings(raw_bookings)

    raw_google = pd.read_csv(google_path, encoding="utf-16", sep="\t", skiprows=2)
    google_ads, invalid_google_rows = transform_google_ads(raw_google)

    raw_meta = pd.read_csv(meta_path, encoding="utf-8-sig")
    meta_ads, invalid_meta_rows = transform_meta_ads(raw_meta)

    run_at = datetime.now(timezone.utc).isoformat()
    metadata = {
        "refreshed_at_utc": run_at,
        "booking_source": booking_path.name,
        "google_ads_source": google_path.name,
        "meta_ads_source": meta_path.name,
        **{f"booking_{key}": str(value) for key, value in booking_stats.items()},
        "google_ads_rows_loaded": str(len(google_ads)),
        "google_ads_rows_with_invalid_date": str(invalid_google_rows),
        "meta_ads_rows_loaded": str(len(meta_ads)),
        "meta_ads_invalid_date_values": str(invalid_meta_rows),
        "booking_value_rule": "Maximum reported reservation total per reservation ID; never sum repeated detail rows.",
        "personal_names_loaded": "false",
    }
    return bookings, google_ads, meta_ads, metadata


def write_tables(
    database_url: str | URL,
    bookings: pd.DataFrame,
    google_ads: pd.DataFrame,
    meta_ads: pd.DataFrame,
    metadata: dict[str, str],
) -> None:
    engine = create_engine(database_url, pool_pre_ping=True)
    try:
        with engine.begin() as connection:
            for table, frame in (
                ("bookings", bookings),
                ("google_ads_daily", google_ads),
                ("meta_ads", meta_ads),
            ):
                frame.to_sql(
                    table,
                    con=connection,
                    if_exists="replace",
                    index=False,
                    method="multi",
                    chunksize=500,
                )
            pd.DataFrame(
                [{"key": key, "value": value} for key, value in metadata.items()]
            ).to_sql("etl_metadata", con=connection, if_exists="replace", index=False)
            connection.execute(
                text("CREATE INDEX IF NOT EXISTS idx_bookings_activity_at ON bookings (activity_at)")
            )
            connection.execute(
                text("CREATE INDEX IF NOT EXISTS idx_google_ads_activity_date ON google_ads_daily (activity_date)")
            )
            connection.execute(
                text("CREATE INDEX IF NOT EXISTS idx_meta_ads_report_start ON meta_ads (report_start)")
            )
    finally:
        engine.dispose()


def main() -> None:
    data_dir = Path(os.environ.get("DATA_DIR", "/data"))
    if os.environ.get("DATABASE_URL"):
        database_url: str | URL = os.environ["DATABASE_URL"]
    else:
        missing = [
            name
            for name in ("POSTGRES_DB", "POSTGRES_USER", "POSTGRES_PASSWORD")
            if not os.environ.get(name)
        ]
        if missing:
            raise RuntimeError(
                f"Set DATABASE_URL or provide these PostgreSQL settings: {', '.join(missing)}."
            )
        database_url = URL.create(
            "postgresql+psycopg",
            username=os.environ["POSTGRES_USER"],
            password=os.environ["POSTGRES_PASSWORD"],
            host=os.environ.get("POSTGRES_HOST", "database"),
            port=int(os.environ.get("POSTGRES_PORT", "5432")),
            database=os.environ["POSTGRES_DB"],
        )
    if not data_dir.is_dir():
        raise FileNotFoundError(f"Data directory does not exist: {data_dir}")

    bookings, google_ads, meta_ads, metadata = load_sources(data_dir)
    write_tables(database_url, bookings, google_ads, meta_ads, metadata)
    print(
        "ETL complete: "
        f"{len(bookings)} reservations, {len(google_ads)} Google Ads rows, "
        f"{len(meta_ads)} Meta Ads rows loaded; refreshed at "
        f"{metadata['refreshed_at_utc']}."
    )


if __name__ == "__main__":
    main()
