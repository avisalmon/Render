"""The small catalogues of wave 0 (data model sections 3, 14; spec 3.4).
Imported once by `industry_seed_catalogues`."""

# Levels: data model section 3.
LEVELS = [
    ("worker", "עובד", "Worker", 1),
    ("technician", "טכנאי", "Technician", 2),
    ("practical_engineer", "הנדסאי", "Practical engineer", 3),
    ("bachelor", "תואר ראשון", "Bachelor's", 4),
    ("master", "תואר שני", "Master's", 5),
    ("doctorate", "דוקטורט", "Doctorate", 6),
]

# The statistics bureau's districts (מחוזות), its standard regional cut.
REGIONS = [
    ("JER", "ירושלים", "Jerusalem"), ("NORTH", "הצפון", "North"), ("HAIFA", "חיפה", "Haifa"),
    ("CENTER", "המרכז", "Center"), ("TA", "תל אביב", "Tel Aviv"), ("SOUTH", "הדרום", "South"),
    ("JS", "יהודה ושומרון", "Judea and Samaria"),
]

# The 15 fields of study the statistics bureau uses, with the same keys as
# Academia360's API, so programs read from it map by key.
STUDY_FIELDS = [
    ("humanities", "מדעי הרוח", "Humanities"), ("education", "חינוך והכשרה להוראה", "Education and teacher training"),
    ("arts", "אמנויות", "Arts"), ("social", "מדעי החברה", "Social sciences"),
    ("business", "עסקים ומדעי הניהול", "Business and management"), ("law", "משפטים", "Law"),
    ("medicine", "רפואה", "Medicine"), ("paramedical", "מקצועות עזר רפואיים", "Paramedical professions"),
    ("math_cs", "מתמטיקה, סטטיסטיקה ומדעי המחשב", "Mathematics, statistics and computer science"),
    ("physical", "מדעים פיזיקליים", "Physical sciences"), ("biological", "מדעים ביולוגיים", "Biological sciences"),
    ("agriculture", "חקלאות", "Agriculture"), ("engineering", "הנדסה ואדריכלות", "Engineering and architecture"),
    ("general", "כללי", "General"), ("other", "אחר", "Other"),
]

# What a finding can measure: data model sections 2 to 7.
METRIC_KINDS = [
    ("employed_count", "מספר מועסקים", "Employed", "people", "profession"),
    ("employed_age_share", "שיעור לפי קבוצת גיל", "Share by age group", "share", "profession"),
    ("demand_count", "ביקוש לעובדים", "Workforce demand", "person-years", "profession"),
    ("labour_key_per_billion", "מפתח עבודה למיליארד", "Labour key per billion", "person-years per billion ILS", "node"),
    ("staffing_per_unit", "תקן איוש ליחידה", "Staffing per unit", "people per unit", "node"),
    ("investment_ils", "השקעה", "Investment", "billion ILS", "node"),
    ("graduates", "בוגרים", "Graduates", "people", "program"),
    ("licences_issued", "רישיונות שהונפקו", "Licences issued", "people", "profession"),
    ("retirement_rate", "שיעור פרישה", "Retirement rate", "share per year", "profession"),
    ("ai_exposure", "חשיפה לבינה מלאכותית", "AI exposure", "index", "profession"),
    ("vacancies", "משרות פנויות", "Job vacancies", "positions", "profession"),
    ("wage", "שכר חודשי", "Monthly wage", "ILS", "profession"),
    ("field_to_occupation_share", "שיעור בוגרי תחום במקצוע", "Graduates of a field in an occupation", "share", "profession"),
    ("heads_per_person_year", "ראשים לשנת אדם", "Heads per person-year", "ratio", "profession"),
    ("eligible_share", "שיעור הזכאים", "Eligible share", "share", "profession"),
    ("ai_effect", "השפעת AI על הביקוש", "AI effect on demand", "percent", "profession"),
    # Not a number: a cell of this kind asks the agent to draft a demand model for a node (IN-1.20).
    ("demand_model", "מודל ביקוש", "Demand model", "model", "node"),
    # The education pilot (2026-12-13): pupils and teachers by stage of the school system.
    ("pupils", "תלמידים", "Pupils", "people", "node"),
    ("teachers_count", "מורים", "Teachers", "people", "node"),
]

# Population groups: data model section 14, as the statistics bureau names them.
POPULATION_GROUPS = [
    ("haredi_men", "גברים חרדים", "Haredi men"), ("haredi_women", "נשים חרדיות", "Haredi women"),
    ("arab_men", "גברים ערבים", "Arab men"), ("arab_women", "נשים ערביות", "Arab women"),
    ("periphery", "תושבי הפריפריה", "Residents of the periphery"),
    ("new_immigrants", "עולים חדשים", "New immigrants"),
    ("career_changers", "מסבי קריירה", "Career changers"),
    ("tech_veterans", "משוחררי יחידות טכנולוגיות", "Veterans of technological units"),
]

# The harvest plan (spec 3.4): wide first, then deep. Created once by name;
# the first wave starts running, each later one starts when the one before it
# meets its exit share (harvest.refresh). Wave 1 asks at ISCO minor groups
# (three digits, 130 groups) and goes deeper where the sources allow.
WAVES = [
    dict(order=1, name="גל 1: כל המשק, רדוד", subject_kind="profession", subject_depth=2, subject_root="",
         metrics=["employed_count", "employed_age_share", "vacancies", "wage", "ai_exposure"],
         year_from=2022, year_to=2025, exit_share=0.8,
         goal="for every profession: how many work in it, their age, vacancies and wages, and AI exposure; "
              "a first supply and AI map of the whole economy that shows where to dig"),
    dict(order=2, name="גל 2: תשתיות תחבורה, לעומק", subject_kind="node", subject_depth=2, subject_root="42",
         metrics=["employed_count", "investment_ils", "labour_key_per_billion"],
         year_from=2024, year_to=2040, exit_share=0.8,
         goal="civil engineering in depth: investment plans and labour keys for the first demand models, "
              "and the first sector gap checked against the one the KPMG report published"),
    dict(order=3, name="גל 3: אקדמיה", subject_kind="study_field", subject_depth=None, subject_root="",
         metrics=["graduates"], year_from=2020, year_to=2025, exit_share=0.8,
         goal="graduates by field from Academia360 and the colleges outside it, so the national gap can be "
              "computed; licences and the field-to-occupation matrix follow per profession"),
    # Standing (IN-1.14): runs beside the plan from the start. Its cells appear as wave 1 finds a profession
    # highly exposed to AI; the agent on the PC drafts the effect (the site calls no model, spec 3.3).
    dict(order=90, name="השפעת AI על מקצועות חשופים", subject_kind="profession", subject_depth=None,
         subject_root="", subject_filter="high_ai_exposure", standing=True,
         metrics=["ai_effect"], year_from=2030, year_to=2035, exit_share=0.9,
         goal="for every profession highly exposed to AI: by how many percent AI changes the demand for it "
              "by 2030 and 2035, and whether it augments or automates, from published research or as a "
              "judgement that says its assumption"),
    # Standing (IN-1.20, Avi 2026-12-11): demand, so the first gaps appear. One cell per ISIC section; the
    # agent drafts a top-down model (the section's employment by year times its occupation mix), each number
    # from a finding in the same batch; the machine activates a draft whose checks pass.
    dict(order=91, name="מודלי ביקוש לכל ענף", subject_kind="node", subject_depth=0, subject_root="",
         standing=True, metrics=["demand_model"], year_from=2025, year_to=2040, exit_share=0.9,
         goal="a demand model for every section of the economy: its employment by year to 2040 from a published "
              "forecast or the trend, and the mix of occupations in it from the bureau's occupation-by-industry "
              "table, so every profession has a national demand and the first gaps can be computed"),
    # The education pilot, step 1 (Avi 2026-12-13, docs/industry/pilot_education.md). Created planned; started
    # from the board when the step is approved. No pilot wave is listed after it, so finishing it starts
    # nothing: every step stops for a review before the next one is written here.
    # One cell per metric on education as a whole (division 85): the bureau publishes no ISIC class below it
    # (task 157), so the agent brings the stages as nodes and the parts as findings under the whole.
    dict(order=100, name="פיילוט חינוך, שלב 1: הביקוש היום", subject_kind="node", subject_depth=None,
         subject_root="85", subject_filter="whole_and_parts", metrics=["pupils", "teachers_count"],
         year_from=2023, year_to=2025,
         exit_share=0.8,
         goal="education today, by the 80% rule: pupils and teachers by stage of the school system, in secondary "
              "school teachers by subject group, and who the other workers in education are; parts add up to "
              "the whole"),
]
