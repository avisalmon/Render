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
