# industry: Spec

> **Status: kickoff, step 2 (thin intro spec), 2026-12-08.** Chapter 1 is
> from the first conversation with Avi. Next: settle the open questions in
> chapter 2, then the data model in [data_model.md](data_model.md), which
> waits for Avi's approval before the full spec. Process and rules:
> [building_an_app.md](../building_an_app.md).

---

## 1. What industry is

### 1.1 In one paragraph

industry is a data-driven analysis of the demand for a skilled workforce
across the whole Israeli economy, mapped to the universities and colleges
that train those people. Its purpose is long-range planning, 10 to 15 years
ahead: to show which professions and skills the economy will need, how many
people, and when; to set that against what the academic institutions are
producing; and to make the gaps visible early enough to act on them. It is a
tool for making sure Israel has the right professionals when the work
arrives.

### 1.2 Where it started

A mail from a Technion civil engineering professor on 2026-12-08, after a
conversation with Avi (see [reference/README.md](reference/README.md)). The
problem it describes is the seed case: the national infrastructure
programmes need many thousands of engineers and practical engineers
(הנדסאים) over the next 15 years, the demand exists only as totals with no
breakdown by specialty, and without numbers per specialty the academic
institutions cannot turn the need into programmes. Infrastructure is where
it starts; the scope is the whole economy.

### 1.3 Demand and supply, and Academia360

industry is the demand side. [Academia360](../academia360/spec.md) already
maps the academic side (the institutions, their programmes, their people).
The two are meant to work together: demand found in industry is mapped onto
the institutions that can supply it.

They stay two apps. Under Rule 2 neither reads or writes the other's data
directly; how industry knows about institutions (its own copy, an API
between the two apps, or a shared reference) is an open question for
chapter 2 and the data model.

### 1.4 Who it is for, now and later

- **Now: Avi only, as the full admin.** The app is under construction.
- **Approved people.** Anyone else sees one page: what this is, that it is
  in build, and a request to join (sign in, then ask). Avi approves or
  declines each request. Until approved, a person sees nothing else,
  whether signed in or not.
- **Later: two or more roles**, for example public information and
  committee members. Not defined yet; the approval screen is built so a
  level can be chosen there when the levels exist (methodology mistake 89).

### 1.5 Address and language

- Address: `/industry/`.
- Language: open (chapter 2).

---

## 2. Open questions for the next conversation

1. **The unit of demand.** What is one "need": a role, a profession, a
   skill, a specialty? At what level (practical engineer, BSc, MSc, PhD)?
   Per year, per sector, per region?
2. **Where the numbers come from.** Companies entering their own needs,
   government and consultant reports, labour statistics, NTA's workforce
   methodology? Which of these first?
3. **The taxonomy.** Which classification of professions and fields do we
   use, so demand and supply can be matched (an official Israeli or
   international classification, or our own)?
4. **The link to Academia360.** How institutions are known in industry
   (see 1.3).
5. **Sectors.** Infrastructure first, then which?
6. **The analysis.** What the first useful output is: a gap table, a
   forecast, a map, a report for a committee?
7. **AI.** Which parts of the work a model does (reading reports,
   classifying roles, forecasting, chat over the data), and the budget.
8. **Language.** Hebrew, English, or both.
