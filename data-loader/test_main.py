import unittest

import pandas as pd

from main import transform_bookings, transform_google_ads, transform_meta_ads


class TransformationTests(unittest.TestCase):
    def test_booking_details_are_collapsed_without_summing_repeated_totals(self):
        source = pd.DataFrame(
            [
                {
                    "Reservering": "#100",
                    "Soort": "Activiteit",
                    "Accommodatie": "Speelruimte",
                    "Aangemaakt op": 45900.5,
                    "Activiteitsdatum": 45905.5,
                    "Totaalbedrag": 120,
                    "Status": "Naar kassa",
                    "Activiteit": "Sim Racing Full Motion",
                    "Volwassenen": 0,
                    "Kinderen": 0,
                    "Aantal / onbekend": 4,
                    "Totaal": 4,
                },
                {
                    "Reservering": "#100",
                    "Soort": "Activiteit",
                    "Accommodatie": "Speelruimte",
                    "Aangemaakt op": 45900.5,
                    "Activiteitsdatum": 45905.5,
                    "Totaalbedrag": 120,
                    "Status": "Naar kassa",
                    "Activiteit": "VR Free Roaming",
                    "Volwassenen": 0,
                    "Kinderen": 0,
                    "Aantal / onbekend": 4,
                    "Totaal": 4,
                },
                {
                    "Reservering": None,
                    "Soort": "Activiteit",
                    "Accommodatie": "Speelruimte",
                    "Aangemaakt op": 45900.5,
                    "Activiteitsdatum": 45905.5,
                    "Totaalbedrag": 25,
                    "Status": "Naar kassa",
                    "Activiteit": "VR Free Roaming",
                    "Volwassenen": 1,
                    "Kinderen": 0,
                    "Aantal / onbekend": 1,
                    "Totaal": 1,
                },
            ]
        )

        bookings, stats = transform_bookings(source)

        self.assertEqual(len(bookings), 1)
        self.assertEqual(bookings.iloc[0]["booked_value"], 120)
        self.assertEqual(bookings.iloc[0]["guest_count"], 4)
        self.assertEqual(bookings.iloc[0]["business_area"], "Mixed / bundle")
        self.assertEqual(bookings.iloc[0]["activity_at"], pd.Timestamp("2025-09-05 12:00:00"))
        self.assertEqual(stats["reservation_detail_rows_collapsed"], 1)
        self.assertEqual(stats["rows_missing_reservation_id"], 1)

    def test_google_ads_normalizes_daily_spend_and_conversions(self):
        source = pd.DataFrame(
            [
                {
                    "Campagne": "Search",
                    "Advertentiegroep": "Groups",
                    "Campagnetype": "Zoeken",
                    "Dag": "20-11-2026",
                    "Apparaat": "Computers",
                    "Aantal klikken": 3,
                    "Vertoningen": 15,
                    "Valutacode": "EUR",
                    "Kosten": 4.25,
                    "Conversies": 1,
                    "View-through-conversie": 0,
                }
            ]
        )

        ads, invalid_rows = transform_google_ads(source)

        self.assertEqual(invalid_rows, 0)
        self.assertEqual(ads.iloc[0]["activity_date"], pd.Timestamp("2026-11-20"))
        self.assertEqual(ads.iloc[0]["spend_eur"], 4.25)
        self.assertEqual(ads.iloc[0]["conversions"], 1)

    def test_meta_missing_purchase_value_stays_missing(self):
        source = pd.DataFrame(
            [
                {
                    "Start rapportage": "2026-11-01",
                    "Einde rapportage": "2026-11-25",
                    "Platform": "facebook",
                    "Plaatsing": "Overzicht",
                    "Besteed bedrag (EUR)": "12.50",
                    "Weergaven": "100",
                    "Klikken (alle)": "8",
                    "Klikken op links": "",
                    "Leads": "",
                    "Aankopen": "",
                    "Conversiewaarde aankopen": "",
                }
            ]
        )

        ads, invalid_rows = transform_meta_ads(source)

        self.assertEqual(invalid_rows, 0)
        self.assertTrue(pd.isna(ads.iloc[0]["purchase_value_eur"]))
        self.assertTrue(pd.isna(ads.iloc[0]["purchases"]))
        self.assertEqual(ads.iloc[0]["spend_eur"], 12.5)


if __name__ == "__main__":
    unittest.main()
