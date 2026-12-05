import pandas as pd
from pathlib import Path

column_structures: list[list[str]] = [
       ['Reservering', 'Soort', 'Accommodatie', 'Aangemaakt op',
       'Activiteitsdatum', 'Starttijd', 'Eindtijd', 'Aangemaakt door',
       'Totaalbedrag', 'Status', 'Naam gast', 'Activiteit', 'Units',
       'Optiegroepen', 'Opties', 'Volwassenen', 'Kinderen',
       'Aantal / onbekend', 'Totaal', 'Opmerking van gast',
       'Reden voor reservering', 'Interne opmerking', 'Notitieblok',
       'Optievraag', 'Optie tijdslot', 'Optie antwoord'],

       ['Campagne', 'Advertentiegroep', 'Campagnetype', 'Dag', 'Apparaat',
       'Aantal klikken', 'Vertoningen', 'Valutacode', 'Kosten', 'Conversies',
       'View-through-conversie'],

       ['Maand', 'Platform', 'Plaatsing', 'Besteed bedrag (EUR)', 'Weergaven',
       'Klikken (alle)', 'Klikken op links', 'Leads', 'Aankopen',
       'Conversiewaarde aankopen', 'Start rapportage', 'Einde rapportage'],
]

def import_all_data() -> dict[str, pd.DataFrame]:
       data_dir = Path('../data')
       dfs: dict[str, pd.DataFrame] = {}

       for path in sorted(data_dir.rglob('*')):
              if not path.is_file():
                     continue

              if path.suffix.lower() == '.xlsx':
                     sheets = pd.read_excel(path, sheet_name=None)
                     for sheet in sheets.values():
                            sheet_columns = set(sheet.columns)
                            if any(set(structure).issubset(sheet_columns)
                                   for structure in column_structures):
                                   dfs[str(path)] = sheet
                                   break
              elif path.suffix.lower() == '.csv':
                     try:
                            dataframe = pd.read_csv(
                                   path,
                                   encoding='utf-16',
                                   sep='\t',
                                   skiprows=2,
                            )
                     except (UnicodeDecodeError, pd.errors.ParserError):
                            dataframe = None

                     if dataframe is not None and set(column_structures[1]).issubset(
                            set(dataframe.columns)
                     ):
                            dfs[str(path)] = dataframe
                            continue

                     try:
                            dataframe = pd.read_csv(path)
                     except (UnicodeDecodeError, pd.errors.ParserError):
                            continue

                     dataframe_columns = set(dataframe.columns)
                     if any(set(structure).issubset(dataframe_columns)
                            for structure in column_structures):
                            dfs[str(path)] = dataframe

       return dfs

def print_data_previews() -> None:
       for path, dataframe in import_all_data().items():
              print(f'\n{path}')
              print(dataframe.head(5))

def main() -> None:
       print_data_previews()

if __name__ == "__main__":
    main()