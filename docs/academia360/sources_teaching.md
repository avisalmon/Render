# Teaching data per institution: where each number comes from (L.0)

Checked on the live sites on 2026-12-09. This is the plan for Epic L: what the
site shows about teaching at each institution, and which official source each
fact is taken from. We fetch the files and read the pages. Where a site offers
a proper interface we use it, and we scrape pages only when it does not
(mistake 96).

## The short answer

| Fact on the institution page | Source | Years | How we get it |
|---|---|---|---|
| Students by degree (first, second, third, diploma) | CHE statistical tables, table 8 (CBS figures) | 2025/26 | xlsx download |
| Students over time (universities) | CHE table 2 | 1969/70 to 2025/26 | xlsx download |
| Open University students | CHE table 7 | 2025/26 | xlsx download |
| Degrees awarded (universities) | CHE table 20, by degree and sex | to 2024/25 | xlsx download |
| Degrees awarded (colleges) | **gap**: per institution type only (CHE table 19, CBS API 21,20) | to 2024/25 | shown as "not published per college" |
| Fields taught (accredited programs) | CHE institution page (`/place/`), its list of approved programs | current, no date | HTML page per institution |
| Students per field | **gap**: per institution type only (CHE tables 10, 12, 14) | 2025/26 | context line only |
| Wage and employment of graduates, per field | avodata (Ministry of Labor), field x institution page | CBS data from 2023 (wages) and 2024 (bagrut, psychometric) | JSON inside each page |

## 1. The CHE statistical tables

- Page: https://che.org.il/קבצי-נתונים-סטטיסטיים-אודות-ההשכלה-הג/
- 23 xlsx files, `https://che.org.il/wp-content/uploads/2026/12/לוח-N-תשפו.xlsx`
  (N = 1 to 23), last modified 2026-12-08. The folder and the year suffix change
  every year, so the harvest reads the links off the page instead of building the URL.
- Every table states "מקור: למ"ס". We cite it as: "נתוני הלמ"ס, מתוך לוחות
  המל"ג, תשפ"ו".
- Hidden small numbers show as "..". We store them as unknown, never zero.
- Table 8 notes, each to be written beside the number on the page:
  - the Open University is not in it (table 7 has it);
  - Ariel's 538 doctoral students are not in it;
  - institutions that merged are counted in their host;
  - Ruppin counts only its budgeted tracks.
- Terms: the CHE owns the content and grants no right of use. **Before we show
  these numbers in public, the lead is asked** (she is at the CHE, so this is a
  question for her, spec 7.4). Until then they show only to the committee.

## 2. The CHE institution pages

- Directory: https://che.org.il/institutions/ (about 61 institutions). One page
  per institution, for example https://che.org.il/place/אוניברסיטת-תל-אביב-2/
- Each page lists the approved programs: Hebrew and English name, degree level,
  degree type, accreditation status. This is the only official per-institution
  list of what is taught.
- There is no API (`/wp-json/wp/v2/place` returns 404). The page is rendered on
  the server, so reading the HTML is enough. robots.txt blocks only /wp-admin.
- Matching: each of our institutions gets the URL of its CHE page once, by hand,
  and is checked by us. Names are not matched automatically.

## 3. CBS

- The site drops most automated connections, and its publication pages are
  built in the browser. We do not depend on it.
- The series API works without a key:
  `https://apis.cbs.gov.il/series/catalog/path?id=21,12&format=json&lang=en`
  (students, 945 series) and `id=21,20` (degrees awarded). It is broken down by
  institution **type**, field, degree and sex, never by institution. We use it
  only for the national context line ("of all students in colleges, N% study ...").

## 4. avodata (Ministry of Labor)

- One page per field and per field x institution, for example
  https://avodata.labor.gov.il/Academic/1300/102
- https://avodata.labor.gov.il/sitemap.xml lists 687 field x institution pages
  over 58 institution codes. The harvest reads the sitemap, not a guessed range.
- The numbers sit as JSON in the page (`graphPropertiesByInstitutionDataList`):
  wage 5 to 6 years after the degree, employment 3 to 4 years after, average
  bagrut and psychometric score, share finishing on time.
  - 0 means missing, stored as unknown.
  - `Remark:"red"` means under 30 cases; shown with that warning.
- First degree only, several cohorts pooled. Their own note says the
  institution changes the wage "only slightly, if at all". The page says so
  beside the number, so nobody reads it as a ranking.
- Terms: https://avodata.labor.gov.il/terms/ allows fair use with the source
  named. Cited as "עיבודי משרד העבודה לנתוני הלמ"ס, 2023".
- Their institution codes are their own (Ariel 102, Reichman 104) and the names
  are shortened. Each of our institutions gets its avodata code once, by hand.

## 5. data.gov.il

No higher-education datasets (searched the CBS, labor and education
organisations). Not used.

## Not opened yet

- State Comptroller, October 2025, "Higher Education":
  https://library.mevaker.gov.il/sites/DigitalLibrary/Documents/2025/2025-10/2025.10-301-Higher-Education.pdf
- CHE press release for the opening of 2026/27:
  https://che.org.il/wp-content/uploads/2026/10/הודעה-לעיתונות-פתיחת-תשפז.pdf
- The CBS publication on students 2007/8 to 2024/25: it may have per-institution
  tables, but the page could not be opened.

## What L.1 builds (proposal)

1. Data: `TeachingFigure` rows (institution, year, measure, degree, value or
   unknown, source, source URL, fetched at, note) and `ProgramOffered` rows
   (institution, name, degree, status, source URL). A data model addition, so
   §13 of data_model.md gets it first and Avi approves it.
2. Two harvest commands: one reads the CHE tables page and its xlsx, one reads
   each institution's CHE page. Each writes a ChangeLog row, and a run that
   finds nothing new changes nothing.
3. The teaching section of the institution page shows students by degree and
   the program list, each with its source and year. Committee only until the
   lead answers the question about the CHE terms.
4. avodata comes in L.2, after L.1 is seen by the lead.
