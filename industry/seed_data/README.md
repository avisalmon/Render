# industry seed data (wave 0, one-time import)

Read once by `manage.py industry_seed_catalogues`; after that the database
is the only truth (methodology: seeding is one-time only).

- `isco08.csv`: the International Standard Classification of Occupations,
  ISCO-08, structure and definitions, from the ILO's published workbook
  (ilo.org, "ISCO-08 EN Structure and definitions.xlsx", downloaded
  2026-12-10). 10 major, 43 sub-major, 130 minor, 436 unit groups.
- `isic_rev4.csv`: the International Standard Industrial Classification,
  ISIC Rev. 4, structure, from the UN Statistics Division
  (unstats.un.org, "ISIC_Rev_4_english_structure.Txt", downloaded
  2026-12-10).
- The small lists (levels, regions, study fields, metric kinds, population
  groups) are in `catalogues.py` beside the command, each with its source.

Hebrew names for ISCO and ISIC, and the ISCED-F code of each study field,
are not here: they are a harvest task (the statistics bureau's Hebrew
classifications), filled by the machine like any other cell.
