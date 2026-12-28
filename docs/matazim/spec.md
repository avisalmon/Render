# מט״צים — Spec

> **Status: charter agreed 2026-09-09. Build starts clean.**
> A first version exists in the repo and in production as a *section of babook*
> (`main_spec.md` Chapter 10, commit `fbd6ffc`). That version is superseded and
> will be retired, not evolved. See `inventory.md` for the retirement plan.

---

## 0. Hard client requirements, 2026-10-15 (these outrank everything below)

> **Authority.** On 2026-10-15 Avi forwarded the kickoff mail for תשפ״ז that
> ליטל אביב sent the team on 2026-06-25, together with the mail נעמי אושרי sent
> the same day with "the logo and the schedule" attached. Avi's instruction:
> these are **hard requirements from the client, with priority above his own
> definitions; realign the spec to them and implement them as soon as
> possible.** Where this chapter and any other chapter, REQ row, backlog row or
> earlier decision disagree, **this chapter wins**, and the disagreement is
> recorded below instead of being left for the next reader to find. (Same
> rule as `brief-litala.md`: when the client and the build disagree, build the
> client's and write it down.) The source mails are summarised in
> `brief-litala.md` under "Kickoff mail תשפ״ז".

| # | The client's requirement (her words, short) | What it becomes | Built by |
|---|---|---|---|
| C1 | **"הענקת תעודה מהאתר רק לאחר הגשת התוצר למוביל"** | A course certificate is issued by מט״צים only after the member has handed that course's product to their leader. REQ-M.179. | SPR-M.62 |
| C2 | **"שהאתר יהיה נגיש יותר מבחינת הסדר והתכנים שלו"** | The site is ordered the way the year is ordered, and says what comes next. REQ-M.180, REQ-M.181. | SPR-M.61, SPR-M.63 |
| C3 | **"במבחן מיון ... שקד תדע מי הגיש את התוצר, ושיהיה מבט על לכל בית ספר ועל כל תלמיד"** | The entrance product is a hand-in the programme team approves, the team sees who handed in, and there is one overview over every school and every student. REQ-M.182, REQ-M.183. | SPR-M.64 |
| C4 | **"עדכון שינויים באתר"** | The team can tell everybody what changed on the site, and everybody can read it. REQ-M.184. | SPR-M.65 |
| C5 | **"הוספת תכנים"** | The programme's courses are laid out by the year's stages (Scratch, 3D, electives) and the team can add content. REQ-M.185. | SPR-M.65 |
| C6 | **The year's schedule (the milestones table)** | The ten milestones of תשפ״ז are data, shown as המסלול השנתי, editable by the team. REQ-M.186. | SPR-M.63 |
| C7 | **"בחירת סיירת של כ-10 תלמידים בכל בית ספר" by mid-November** | A patrol of about ten per school, counted against ten with the deadline in view. REQ-M.187. | SPR-M.63 |
| C8 | **"מבחן דיגיטלי בטינקרקאד והצגת תוצר לצורך קבלה לתכנית"; the product goes to שקד and אבי "לאישור"** | The entrance test is a TinkerCAD product shown for acceptance, approved by the programme team and not by the measuring script alone. REQ-M.182. | SPR-M.64 |
| C9 | **A new logo, and "the design styling and coloring follow atidedu.org.il"** | The look is Atid's, not the teal and purple of the prototype. REQ-M.188. | SPR-M.61 |

**Requirements arrive any way they arrive (and, since 2026-10-15, requests from the team only by mail: see SPR-M.68)** (Avi, 2026-10-15: "from the site,
and also from mail, any way it arrives"). The programme's own request queue on
the site (`/matazim/staff/requests/`, readable by the build through
`/matazim/internal/requests/`) is as much a source as the mail above. Three
requests were filed there by ליטל on 2026-10-15 and approved by Avi the same
morning, over the site's own automatic assessments ("already exists", "not now"),
which are advice only. They are C10 to C12:

| # | Request (queue id, her words) | What it becomes | Built by |
|---|---|---|---|
| C10 | **#12: "הרשמה לתכנית: להכניס את מבחן המיון. רק מי שעבר מבחן מיון יכול להיכנס לאתר הראשי"** | The main site opens to a programme participant only after the entrance product is approved. REQ-M.189. | SPR-M.66 |
| C11 | **#11: "צבעי אתר בצבעים של רשת החינוך עתיד"** (atidedu.org.il) | The same instruction as C9. REQ-M.188. | SPR-M.61 |
| C12 | **#10: the home page has the הדרכות with all the topics, the community, and the annual plan "לפי חודשים, מה קורה בכל חודש"; a monthly mail from them; the community shares publications, knowledge, videos** | The annual plan reads month by month, the community page says what it is for in her words, and the programme team's monthly mail is theirs to send. REQ-M.190. | SPR-M.65 |

**The entrance, as ליטל described it (2026-10-15, through Avi).** A fourth source,
in chat, the same day. She asked for five things, and Avi added a rule over all of
them: *no "how it works", only what there is to do, simple and minimal for the
stage the person is at.*

| # | What she asked | What it becomes | Built by |
|---|---|---|---|
| C13 | **A student who signs in sees no "I want to learn". Nothing is open to him and he must begin with the test; the site is very abstract and pointed at the test first** | At stage `test` the home page is one heading and one button, and the nav is one item. REQ-M.191. | SPR-M.67 |
| C14 | **Only after he passes is he invited to join a leader: by a code, or from an open list of leaders he can sort by school** | At stage `join` there is one page: the list, a school filter, "I have a code". The list of REQ-M.165 (Q22) is back. REQ-M.192. | SPR-M.67 |
| C15 | **Once attached to a leader, or once he has joined himself after the test, the site opens in the state before being a מטצ** | At stage `member` everything opens, and the home names the state: טרום מטצ, and מטצ once certified. Joining is the student's own act, with nobody's yes to wait for. REQ-M.192. | SPR-M.67 |
| C16 | **מטצ, not מט״צ** | The word in everything a person reads. REQ-M.193. | SPR-M.67 |
| C17 | **After joining a leader the home is big tiles: הדרכות, קהילה, and so on** | Eight tiles and the state, nothing else. REQ-M.191. | SPR-M.67 |

**Lital's second round, by mail (2026-10-15, 18:11 and 18:13).** Mail to Avi's Gmail
with מטצים in the subject, replying to the bot's invitation to try the site. Her
words, and what each became (REQ-M.194 to REQ-M.198):

| # | What she asked | What it became |
|---|---|---|
| C18 | The programme is "מטצים", and a new opening text; the registration area gets one prominent box ("ברוכים הבאים לאתר מטצים!", button "מתחילים כאן – להרשמה") in place of the three squares | The logged-out home carries her text and her box (REQ-M.194) |
| C19 | The sign-up form asks a full name and a school, chosen from seven named schools | `School` rows, seeded once; the form requires one; anyone who joined with Google is asked once on their first screen (REQ-M.195) |
| C20 | The menu: "about" on the right, registration the only other item | The logged-out menu is those two (REQ-M.196) |
| C21 | "המסלול שלי" must show the training path, and the certificate only at the end; after a course say "סיום ההדרכה", not "מטצ מוסמך"; "תהליך ההכשרה" instead of "טרום מטצ"; the entrance test says "ברוכים הבאים לתכנית מטצים, מצורף מבחן המיון" | A training-path panel with the year's stages and the certificate last; the wording changed everywhere it appeared (REQ-M.197) |
| C23 | (mail, 15.10 at 23:30) "המסלול שלי בתכנית": take out all of the old training and put in, by months: a Scratch הדרכה, arriving at a peak day, a Python הדרכה, 2 elective הדרכות from the ones that are left, the good-instruction day, 2 practicums, arriving at the closing peak day | `track.path_steps`: her seven steps in month order, each with where the member stands (Scratch and Python from course progress, electives and practicums counted against 2, peak days from the schedule rows); the certificate after all of it. The schedule's winter row now says Python instead of 3D, unless the team had edited it (REQ-M.199) |
| C22 | "We ask for access, through the permission you gave the leaders, to enter the student's site after the screening test; at this stage we cannot see how it looks to the student" | A manager, leader or root can look at the site as a student at any of the three stages, with a bar to switch or stop; nothing is created for them while looking (REQ-M.198) |

**Lital, by mail, 2026-10-25 13:08** (replying to the bot's nudge, ahead of the leaders' training the next day):

| # | What she asked | What it became |
|---|---|---|
| C24 | "אבקש לקבל לינק לשלוח למובילים להירשם ולקבל הרשאה, חשוב שבהרשמה שלהם הם יוכלו לראות את הכניסה של התלמידים את המבחן מיון את המסלול" | The link is the open invite a program manager makes on `/matazim/staff/team/` (REQ-M.92); the permission stays a person's approval (REQ-M.93). New: the waiting page, the leaders' entrance and the leader's own page carry "מה התלמידים רואים", three links into the student preview: the entrance, the screening test, the path. A candidate may preview the test and join stages only; the member stage, with the community, waits for approval (REQ-M.200, SPR-M.71) |

**Lital, by mail, 2026-10-25 18:17 to 18:24** (three short mails in the same thread):

| # | What she asked | What it became |
|---|---|---|
| C25 | "איך המובילים מקבלים הרשאה להוביל? ... איך המערכת מזהה אותם?" with her list of seven leaders and their schools | Answered, nothing built: a leader is the account they sign up with, by their own email, through the open invite (REQ-M.92), and is a leader once the program manager approves them on `/matazim/staff/team/` (REQ-M.93); someone who already has an account can be appointed by email on `/matazim/staff/leaders/` (REQ-M.25). The bot does not load her list or appoint anyone: a role is a person's act. |
| C26 | "הגדרתי את כל המובילים" | Read as: she has set them up on her side. Asked back what exactly she did. |
| C27 | "אני רוצה לראות מבט על של כל בתי הספר כל ההתקדמות של התלמידים, זה אפשרי?" | `/matazim/staff/schools/`: every school, its leaders, the count at each stage, who passed the screening test, the average through the track, and each student's line (REQ-M.201, SPR-M.72) |

**Lital, by mail, 2026-10-26 11:06** (same thread):

| # | What she asked | What it became |
|---|---|---|
| C28 | "האתר לא עובד.. ו2 מובילים שלי לירון ורונית לא קיבלו מיילים גישה לכניסה לאתר כמובילים" | The site answered 200 when checked (her mail came minutes after a run of deploys, which restart it). The mails: appointing on `/matazim/staff/leaders/` now sends the leader mail and approves a waiting candidate; each leader's page has "שליחת מייל הכניסה שוב" and the link to the leaders' area to copy; a mail that did not go is no longer reported as sent; the mail names the email to sign in with (REQ-M.202, SPR-M.73) |

**Lital, by mail, 2026-10-26 11:33, and Naomi, 2026-10-26 12:16 to 12:19** (two threads):

| # | What she asked | What it became |
|---|---|---|
| C29 | Lital: "מבקשת לוודא שכל מוביל יכול וגם ליטל ונעמי שיש להן הרשאה יכולות להוציא תלמידים שנרשמו ולהסיר אותן" | "הוצאה מהתוכנית" on the student's page, for the student's leader and for the programme team; nothing is deleted, and the team can bring them back (REQ-M.203, SPR-M.74) |
| C30 | Naomi: leaders get "הובלת קבוצה, מבט על על כל התלמידים, היכולת לאשר או למחוק תלמיד, יכולת לראות את ההתקדמות של התלמידים והאם בצעו את המשימות ואת מבחן הכניסה" | Read as: over their own students. The roster row and the student's page show the test and the tasks (REQ-M.204); "delete" is C29's taking out (REQ-M.203); a group, approving who asks to join and approving hand-ins were there. A leader seeing students who are not theirs, and a leader approving the screening test, were asked back: both widen who sees minors' data, or who decides the test (C8) |
| C31 | Naomi: "לירון, רונית ודב לא מוגדרים כמובילים ... להגדיר אותם כמובילים" | Nothing built, and nobody appointed by the bot: a role is the programme manager's act. Answered with the steps on `/matazim/staff/leaders/` and `/matazim/staff/team/` (REQ-M.202) |
| C32 | Naomi: "אפשר להעלות כל קובץ כהגשה, גם אם ירצו לעלות תמונה"; and "מבחן הכניסה לתלמידים לא תואם את הסירטונים שמופיעים ... צריך לבסוף להיות מחזיק מפתחות" | Any file for the test (REQ-M.205). The videos are babook's TinkerCAD course, read-only here, and the objects come from the generated bank; a keychain object needs its drawing and measurements, so which videos and what keychain were asked back |
| C33 | Lital: "תלמידים מעלים תוצרים לאתר ומובילי התכנית לא קוראים את הקובץ שמעלים" | The screening test file is on the student's page for their leader, a picture is shown on the page, and "פתיחת הקובץ" opens a picture or a PDF in the browser; the new leader of a student who moved may open work handed to the old one (REQ-M.206, SPR-M.75) |
| C34 | Naomi: "אני רוצה בבקשה שבאתר יהיה אפשרות של 'לראות את האתר כמוביל' כמו שיש את האפשרות 'לראות את האתר כתלמיד' ... אני רוצה שתהיה לי ולליטל לראות את האתר מכל הזוויות" | A leader's screens are about that leader's students, so she picks one of her own leaders and sees their area, students and classes as they see them, read only (REQ-M.207, SPR-M.76) |
| C35 | Naomi, 2026-10-29 10:49: "אני רוצה שלמובילים יהיה כפתור בולט בעמוד הראשי ובו הם יוכלו לראות את כל מי שביצע את מבחן הכניסה כולל את הקובץ הסופי שהתלמיד העלאה. לייד כל תלמיד כזה תהיה האפשרות האם לאשר את התלמיד להצטרפות לאתר או האם לא לאשר אותו ... התלמידים כמובן יקבלו הודעה" | Her answer to the C30 question: leaders do decide the screening test. The test comes before joining a leader (C14), so a leader sees their own students and the test-takers who are nobody's yet and chose the leader's school at sign-up; each with the file, `אישור הצטרפות לאתר` and `לא לאשר` (with what to fix). The student gets the bell and now a mail. The programme team's screen stays (C8 widened, not replaced) (REQ-M.208, SPR-M.77) |
| C36 | Lital, 2026-10-31 07:49: "מרגע שיש מבחן כניסה והתלמיד העלה את הקובץ אנחנו רוצות שלמוביל יהיה אופציה לאשר ולהכניס אותו לסיירת ... שיישלח לתלמיד הודעה שעבר את מבחני המיון לתכנית מטצים ונכנס לסיירת ... חשוב שלמוביל תהיה אופציה לשליחת הודעה ... להכניס את התלמיד לקבוצה של המוביל" | On the leader's list of entrance tests, approving is `אישור והכנסה לסיירת`, with two options ticked by default: put the student in my group, and send the message. Each stands alone after approving. A minor without a parent's consent is approved and joins the group after it; a student taken out stays out (REQ-M.209, SPR-M.78). Her mail carried a picture: a Render "502 Bad Gateway" page, the site down for a moment |
| C37 | Lital, 2026-10-31 08:21: "מבקשת אם אפשר להוריד את הלוגו של רשת החינוך עתיד ולהשאיר בשלב זה רק לוגו של אינטל ??" | The Atid network logo comes off the partners section (home and about). There was never an Intel logo on the site, left out on purpose (a company mark claims sponsorship, not volunteering), so adding one waits for Avi. The חמ״ד logo stays until she says otherwise; the site's own logo at the top (עתיד שבילים משותפים) is the programme's name and stays (REQ-M.210, SPR-M.79) |
| C38 | Lital, 2026-10-31 08:58: "מבקשת גם אופציה לשלוח הודעב לתלמיד שלא עבר את מבחן המיון ונאחל לו המון בהצלחה" | On the leader's list of entrance tests, beside `לא לאשר`, an unticked box sends the student "הפעם לא עברת את מבחן המיון לתכנית מטצים. אנחנו מאחלים לך המון הצלחה." (bell and mail) instead of "back for fixing", and then no note is needed. A row already not approved has the message as its own button. The student may still try again (REQ-M.211, SPR-M.80) |
| C39 | Lital, 2026-10-31 08:59: "חשוב שבאישור הורים יבינו שזה אתר למידה עצמית של חברת אינטל שבמהלכו התלמידים יכולים ללמוד עצמאית וכל מה שהם צריכים להכניס זה שם מלא ומייל" | The parents' part of the sign-up page opens with a note to parents: a self-learning site built by Intel volunteers with רשת החינוך עתיד, where students learn by themselves, and all a parent gives is a full name and an email; the name field says שם מלא. "Built by Intel volunteers", not "Intel's site": the site says it is not an official Intel site, so that wording waits for Avi (REQ-M.212, SPR-M.80) |
| C40 | Lital, 2026-10-31 09:41, answering the bot's two questions on C37: "בשלב זה תוריד את הלוגו מה שתכניס זה רק את הלוגו של תכנית מטצים תעשה איתה בצבע בורגונדי" | The חמ״ד logo comes off, and the partners card with it since nothing is left in it. The logo at the top, עתיד שבילים משותפים, gives way to a מטצים wordmark in burgundy, in the header and as the favicon. Asked back: whether the partners card should come back later with words only, and whether she has a designed מטצים logo to use instead of the bot's (REQ-M.213, SPR-M.81) |
| C41 | Lital, 2026-10-31 11:29, after a "502" and "לא תיקנת כלום" at 11:06: "ביקשתי ממך שלמוביל תהיה אופציה לאשר/לא לאשר את הקובץ של התלמיד. ליד כל שם של תלמיד יכול המוביל לאשר לנבחרת או להחליט שלא אישר (מי שלא אישר תשלח הודעה לתלמיד שלא עבר לסיירת התלמידים של מטצים) שמי שכן עבר יישלח הודעה שכן עבר" | Approving and the two messages were there (C36, C38), but "did not pass" was an unticked box under a note field. Now each name has two buttons side by side, `עבר/ה: אישור והכנסה לסיירת` (the message ticked) and `לא עבר/ה: לא לאשר`, which in one press sends "הפעם לא עברת את מבחן המיון לסיירת התלמידים של מטצים. אנחנו מאחלים לך המון הצלחה." Sending back for fixing with a note folds under them. The row says `לא עבר/ה, נשלחה הודעה`. A program manager looking as a leader (C34) now sees the same buttons, greyed, instead of no buttons. Her picture was a Render "502 Bad Gateway" page: she opened the site at 11:06 while the 10:56 deploy was restarting it (REQ-M.214, SPR-M.82) |
| C42 | Lital, 2026-11-10 21:33: "נכנסתי למובילה עפיפה וראיתי שכאשר היא נכנסת להתקדמות של תלמיד היא לא רואה את כל המסלול השנתי.. חשוב שיהיה את כל המסלול ... 2 קורסים של סקראץ, הגעה ליום שיא באינטל, 2 קורסים טינקד קאד, 2 קורסים בחירה, השתתפות בדנה הדרכה טוב, 2 פרקטיקטומים והגעה ליום שיא מסכם זה התהליך של התלמיד חשוב לומר התלמיד יכול להוסיף מעבר ל6 קורסים עוד קורסים שירצה זה לבחירתו" | The leader's page about one student opens with `המסלול השנתי`, the same seven steps the student sees on המסלול שלי, each with where it stands. The path itself is her new list: Tinkercad (two הדרכות) takes the place Python had since her mail of 2026-10-15, electives come before the good-instruction day, and a line says more הדרכות may be learned beyond the six; electives beyond two are counted as "ועוד N לבחירה". The schedule row that still said Python says Tinkercad, unless the team edited it (REQ-M.215, SPR-M.83) |

**Lital, by mail, 2026-11-17 18:28** (replying to the bot's nudge, with "קיט הדרכה - מעודכן.pdf" attached):

| # | What she asked | What it became |
|---|---|---|
| C43 | "יש להוסיף באתר כפתור בשם ״בוגרי מט״צים״, המיועד לתלמידי כיתה י׳ שסיימו את התכנית וכעת מתחילים להדריך בבתי הספר": joining by a link with personal details, school and leader from a list, and a parent's approval with a signature, approved by the leader; her welcome text; five parts: all my courses again, לומדים AI, איך מעבירים שיעור? with the kit behind "להדרכה טובה – לחצו כאן", הפרקטיקום שלי (120 hours; date, place, topic, hours, insight; approved by the leader; approved and left), ימי השיא שלנו (17.12.2026, 24.5.2027); the leader sees and approves their graduates and hours and follows progress; the programme manager sees all by school and leader with parents' approval, progress and hours; Hebrew, right to left, good on a phone | The graduates' space `/matazim/graduates/` (REQ-M.216 to REQ-M.221, SPR-M.84). Personal details were kept to a full name; what else she wants asked was asked back. |
| C44 | Lital, 2026-11-17 18:45: "אני רוצה בנוסף לבקש ממך שתלמידי כיתה י יקבלו לינק לאתר מטצים באתר עצמו יהיה כנסי לבוגרי מטצים וכניסה למי שמתחיל את התהליך כמו שהיה עד עכשיו התלמידים יזינו את הפרטים ויבחרו מוביל והמוביךל יצטרך לאשר אותם במערכת ורק כך הם יוכלו להיכנס למערכרת" | The logged-out home opens with two doors side by side: `כניסה למתחילים את התכנית` (registration and the entrance test, as before) and `כניסה לבוגרי מטצים`. A graduate whose leader has not approved them sees only the waiting note; every other page of the site sends them back to it (REQ-M.222, SPR-M.85). |
| C45 | Lital, 2026-11-17 19:42, after the two doors went live: "תשלח לי לינק איך התלמיד רואה את האתר ברגע שנכנס" | Read as: she wants to see the site as the student sees it. The first-year student's entrance already had a preview (REQ-M.198, REQ-M.200); the graduates' space did not, since it opens only to an approved graduate. New: `/matazim/graduates/preview/` for the team and approved leaders, linked as "מה הבוגרים רואים" (REQ-M.223, SPR-M.86) |
| C46 | Lital, 2026-11-17 21:05, about the graduates' space: "בוא נתמקד במה שהבוגרים רואים כי אני לא אוהבת איך שזה נראה ככה בוא נעשה לה גם ריבועים עם הדרכות ושם נשים להם את כל הקורסים ואני רוצה לבקש מאבי להתאים עבורם גם קורסים עם מסלול שנתי של מעורבות אישית 120 שעות. עם איך בונים הדרכה ולשים להם את הקיט. ואשמח שאולי גם תעזור לבנות להם משהו... שאילת שאלות עם AI" | The approved graduate's space becomes six squares under the welcome: כל ההדרכות שלי, הפרקטיקום שלי (the yearly 120 hour track of personal involvement), איך בונים הדרכה? with the kit, לומדים AI, שואלים את ה AI, ימי השיא. Each square opens its own page; the הדרכות page shows the programme's cards with cover and ring (REQ-M.224). New: a builder for a good question to an AI tool, in the browser only (REQ-M.225). Not done by the bot: new הדרכות made for the graduates; that is content for Avi, passed on to him (SPR-M.87) |
| C47 | Lital, 2026-11-18 11:44: "היי אנא צרף לנו את הלינק להיכנס לאתר של המטצים ונעביר לתלמידים הבוגרים של כיתה י" | A question, nothing to build: the link is `https://babook.co.il/matazim/graduates/` (the graduates' door, REQ-M.222: registration, then the form of REQ-M.216, then the leader's approval). |
| C48 | Lital, 2026-11-18 11:45: "אני צריכים שתוסיף במסלול השנתי מפגש 1 – היכרות עם התכנית – חשוב שהמוביל יאשר שכלל התלמידים לקחו חלק המוביל תמדי צריך לאשר לאורך כל הדרך וגם בהדרכות" | Read in the graduates' thread as the graduates' yearly track: meetings, the first seeded as מפגש 1, היכרות עם התכנית, and the team adds the next ones; the leader confirms who took part, everybody ticked at once (REQ-M.226). "וגם בהדרכות": a הדרכה a graduate finished waits for the leader's approval (REQ-M.227). Whether the meetings count towards the 120 hours, and whether the first-year students' year path needs the same meeting, was asked back. |
| C49 | Lital, 2026-11-18 12:29, answering the bot's question: "אני נכנסת ללינק של התלמידים של כיתה ט ולא רואה שבמסלול השנתי מופיע מפגש 1" | The grade 9 (first-year) students' year path gets the same meeting first: מפגש 1, היכרות עם התכנית, seeded once, and the leader confirms who took part, everybody ticked at once, on `/matazim/leader/students/` (REQ-M.228, SPR-M.89) |
| C50 | Lital, 2026-11-18 12:32, a letter from Atid to the leaders of grade 10 (120 hours of personal involvement, a yearly plan of הדרכות for grades 7 to 9, 4 to 5 meetings per class, the leader approves the plan, the school's coordinator approves the hours, the peak day at Intel), and: "זה מכתב למובילי כיתה י חשוב שיהיה לבוגרי המטצים הסבר על התהליך השנתי שלהם ומה אנחנו מצפים מהם לאורך השנה תדיירק בבקשה ותוסיף להם לינק לכניסה להסבר אודות התהליך" | A page open to anybody, `/matazim/graduates/process/`, explaining the graduates' year and what is expected of them, in the words of her letter, linked from the graduates' door, their space and the leader's graduates page (REQ-M.229). The refined letter itself, with the link, went back to her in the reply (SPR-M.89) |
| C51 | Lital, 2026-11-18 13:27, about the students' path: "תוריד את מחכה לאישור מוביל בפגישה ה 1 חשוב שלאחר שלקח חלק הוא ירשום שהוא היה נוכח" | No more waiting for the leader on מפגש 1: the student presses `הייתי במפגש` on the year path and the step reads `הנוכחות נרשמה`; the leader still sees who recorded and may record for someone who forgot (REQ-M.230, SPR-M.90) |
| C52 | Naomi, 2026-11-19 09:35: "אני רוצה שלכל מוביל כיתה תהיה האפשרות לצרף תלמידים לכיתה שלו גם ללא מבחן הכניסה. תוסיף בכל עמוד של מוביל את האפשרות לשלוח לתלמיד להצטרף פעם ראשונה כתלמיד כיתה ט' ופעם שנייה כתלמיד כיתה י'. המוביל יוכל לשלוח קישור לתלמיד שדרכו התלמיד יוכל להתחבר ישירות לכיתה שלו (ולסטטוס שלו במידה והוא כיתה ט' או י')" | Every leader has two more links, each its own secret, on their page and on the team's page of that leader: `/matazim/class-link/<code>/` (grade 9: joins the leader at once, the entrance test waived and recorded as a waiver, never a pass) and `/matazim/graduates/link/<code>/` (grade 10: the graduates' form with the leader fixed, approved on sending). A parent's consent (grade 9, when the consent gate is on) and the parent's signature (grade 10) are still asked. Replacing the join link replaces both (REQ-M.231, SPR-M.91). This widens C10/C14 for students a leader brings in by hand; the ordinary link and the open door still go through the test |
| C53 | Naomi, 2026-11-30 10:43: "צור אפשרות מחיקה - כמו מחיקת כיתה. כל דבר שהמורים המובילים יוצרים שתהיה להם גם האפשרות למחוק אותו - עם אישור כפול \"האם את\ה בטוח\ה שברצונך למחוק את...\"" | A leader's own class (`StudyClass`) gets `מחיקה` on `/matazim/classes/`; the students stay with the leader, only the class goes. The open class's end button reads `מחיקת הכיתה`. Every delete on the site (classes, open classes, taking a הדרכה off the shelf, one's own post, a practicum report, and the team's updates, milestones, meetings, dates and resources) asks "האם את/ה בטוח/ה שברצונך למחוק את ...?" before it acts. Students are never deleted: taking one out stays REQ-M.203 (REQ-M.232, SPR-M.92) |
| C54 | Naomi, 2026-11-30 09:08: "צור בבקשה לתלמידי כיתה י' את היכולת לראות את התקדמות התלמידים וכך לעזור למובילים במעקב. זאת אומרת כל מי שיקבל את הקישור של כיתה י' מהמוביל יקבל גם את ההרשאות הללו". The bot did not build it alone (minors seeing other minors' progress) and asked Avi three questions. Avi, 2026-12-02: "הבוגר יראה רק את תלמידי כתה ט שיצטרפו לקבוצה שלו. בנה מנגנון שמאפשר גם הזמנה וגם בקשת הצטרפות לקבוצה של בוגר שבאופן ברור מוסבר למצטרף שרק הבוגר (מטצ) רואה את הנתונים שלו"; "הבוגר יראה את מה שהצעת ויוכל לשלוח הודעות לחניך" (the year path and the הדרכות, no files, no test, no contact details); "תן לו סמכות בקבוצה שלו כמו של מורה. לכתוב הודעות, נוכחות וכו"; and Naomi may make such decisions herself | Every approved graduate has a group (`/matazim/graduates/group/`, the seventh square הקבוצה שלי): an invitation link, and requests from `/matazim/my-graduate/` the graduate accepts. Every door says who sees what. The graduate sees each member's year path and הדרכות, writes messages to one or all, records the group's meetings with who was there, and may take someone out; the student may leave. The leader's page about a student names the graduate (REQ-M.233, SPR-M.93). Not every holder of the grade 10 link: only the students who joined that graduate's group |
| C55 | Naomi, 2026-12-03 13:24: "אני צריכה אפשרות לכל מוביל להכניס את התלמידים באופן ידני" | `/matazim/leader/add-students/`, from "הוספת תלמידים ידנית" on the leader's page: a line per student, full name and email. Each joins the leader's class at once with the entrance test waived (as C52). No account yet: one is made with no password, and a first-entry link to choose one is mailed to the student and shown to the leader to pass on. An existing account that is nobody's student joins as it is; another leader's student, a student taken out, and staff or graduates are reported and left alone. With the consent gate on, the student waits on the leader's list. Grade 9 only; grade 10 by hand was asked back (REQ-M.234, SPR-M.94) |
| C56 | Lital, 2026-12-13 13:12: "יש בעיה בית ספר יהוד מונסון ניסה להכניס את התלמידים וזה הראב להם שגיאה. אנא תטפל בזה, מובילה היא רונית" (a photo of Render's 502 page) | The manual add must never run past the server's limit. The welcome mails were sent one by one inside the request, each allowed 30 seconds at the provider; now each gets 8 seconds and all of them 40 seconds together. Past that the student is still added, and the leader gets the first-entry link to pass on and the resend button. Render's logs were not open to the bot, so the deploy at 12:36 to 12:41 that day is the other possible cause (REQ-M.235, SPR-M.95) |
| C57 | Lital, 2026-12-14 16:15: "היי תאשר לי בבקשה במערכת את וויאסם אך שים לב הוא מוביל את כיתה י אני רוצה שתשלח לי לינק לבנות של כיתה י שהן כבר מטציות שאשלח וחשוב שוויאסם יאשר אותן במערכת" | Nothing to build. Approving a leader is a person's act (REQ-M.93), so the bot does not do it: Lital presses `אישור כמוביל/ה` on `/matazim/staff/team/` (or, if he has not signed up yet, approves him by his email there). The grade 10 girls who are already מטצים are graduates: the link is `https://babook.co.il/matazim/graduates/` (REQ-M.222), where they sign up, fill the form and choose their school and Wiaam as leader; he approves them on `/matazim/leader/graduates/` (REQ-M.216, REQ-M.221). The leader's own grade 10 link (REQ-M.231) approves on sending, so it was not offered, since she asked that he approve them. |
| C58 | Lital, 2026-12-14 21:07: "תלמיד כיתה ט כתב שאין סרטון פעיל תוכל לבדוק מה קרה" (a photo of סקראץ' 1, lesson "איך לשתף פרויקט", showing "השיעור הזה עדיין בלי וידאו.") | Nothing was broken: that lesson is a reading lesson on purpose (app migration 0048). But the page drew an empty video box that said "still without video", which reads as a fault. A lesson with no video and a written text now shows one line instead: "בשיעור הזה אין וידאו, וזה בכוונה: זה שיעור קריאה", with a link down to the text. A lesson with neither keeps the old line (REQ-M.236, SPR-M.96) |
| C59 | Lital, 2026-12-16 09:24: "חשוב מאוד שכל מוביל יאשר לתלמיד את המסלול. הכוונה אם סיים מפגש 1 המורה מאשר ואז התלמיד מתקדם. לאחר שסיים 2 הדרכות סקראץ המוביל מאשר. בכל המסלול שהתווינו לתלמידים המוביל מחוייב לאשר חשוב שהתלמיד יראה שסיים את המסלול" | Every step of the students' year path (each meeting, 2 Scratch הדרכות, the peak day, 2 Tinkercad הדרכות, 2 electives, the good-instruction day, 2 practicums, the closing day) is done only when the student's leader approved it. What the student did still shows, and a finished part reads "ממתין לאישור המוביל/ה" until the leader presses `אישור השלב` on the leader's page about that student; `ביטול האישור` takes it back. When every step is approved, the student's path says they finished it. The student still records `הייתי במפגש` (C51); now the leader approves it as well, which reverses C51's "no waiting" by her newer words. A meeting the leader confirmed on the roster counts as approved. A student with no leader has nobody to approve, so their path is unchanged (REQ-M.237, SPR-M.97) |
| C60 | Lital, 2026-12-16 09:25: "כרגע יש לנו 8 הדרכות לתלמידים באתר... אשמח אם תוכל לדבר עם אבי להוסיף עוד הדרכות" | Nothing built by the bot: הדרכות are made in babook only (Q8), so this is content for Avi, passed to him |
| C61 | Lital, 2026-12-16 09:26 (a photo of the leader's page about a student: מפגש 1 with a tick and "הנוכחות נרשמה"): "חשוב לתת אופציה למוביל לאשר כל חלק במסלול.. לדוגמא פה יש סימון וי אבל לא נתנו אופציה למוביל לאשר" | The same as C59: the tick came from the student's own record, and the leader had no button. Now each step on that page has `אישור השלב` (REQ-M.237, SPR-M.97) |
| C62 | Lital, 2026-12-16 09:28: "תוסיף בבקשה למסלול השנתי לכל אחד 2 הדרכות לבחירה לחודש מרץ" | A new step on every student's year path, "2 הדרכות לבחירה נוספות, לחודש מרץ", after the good-instruction day and before the practicums, approved by the leader like every step (REQ-M.238, SPR-M.98). Asked her whether she meant two more (four electives in all) or moving the existing two to March |
| C63 | Avi, 2026-12-20: "אני רוצה יכולת אנליטיקה מצוינת, לראות כמה עשו איזה קורס, מתי, לפי לוחות זמנים. אני רוצה לראות ממש טרנדים ומגמות בוויו שאתה תבנה בשבילי, לראות תמונה כללית" | `/matazim/staff/trends/` (מגמות), from ניהול: a period (7, 30, 90 days, a year) and its division (day, week, month), a הדרכה and a school; seven numbers against the period before; four column charts over time (lessons completed, active learners, projects saved, first entries); lessons completed stacked by הדרכה; a table per הדרכה; the seven-step funnel; a table per school; a weekday-by-hour heatmap in Israel time. Every chart has its table. Counts only, never a name. The same report by API for a sheet or a script. The opening of a lesson is recorded from now on (`ActivityEvent`), because nothing kept it (REQ-M.239, SPR-M.99) |
| C64 | Lital, 2026-12-20 22:40: "אני רוצה שתתן לי תמונת מצב על כלל התלמידים. כמה תלמידים רשומים לנו, כמה סיימו כבר 2 קורסים, כמה סיימו קורס 1, חלוקה לפי בתי ספר" | `/matazim/staff/snapshot/` (תמונת מצב), first in ניהול's דוחות וכלים: the students registered, how many finished two הדרכות or more, one, none, each with its share; and a table per school with the same columns and a total row, narrow enough for a 320px phone. All time, as of the moment it is opened. A finished הדרכה is a finish certificate, any הדרכה; asked her whether she meant the two of the path (Scratch and Tinkercad) in particular (REQ-M.240, SPR-M.100) |
| C65 | Lital, 2026-12-21 08:50 and 08:51, on the snapshot: "הנתונים לא נכונים, לא מבחינת מספר תלמידים בבתי ספר ולא מבחינת ביצוע" and "אני רוצה לקבל תמונת מצב לגבי ההתקדמות שלהם עד עכשיו" | The snapshot counts the students כל בתי הספר counts (not every signed-up profile, not the rejected or taken out), and a הדרכה of the path is finished when every lesson is done, with or without the certificate that waits for the hand-in. The bands are the path's two Scratch הדרכות (the step of November to December): finished both, one, started, not started. A second table, the progress in each הדרכה of the path so far: started, finished, certificate, average share of lessons done. Those who signed up from a school and have not joined are one number apart (REQ-M.241, SPR-M.101) |
| C66 | Naomi, 2026-12-27 08:46: "לתלמידים המשתתפים ישנה בעיה, כשהם מסיימים שיעור\\פעילות\\מבחן לא רואים את סיום הפעילות שלהם כהושלמה בהצלחה. צור כפתור סיום בכל שיעור או פעילות, שהתלמידים יוכלו לסמן אותו כאשר השלימו את המשימה במלואה" | The lesson's `סיימתי את השיעור` was a script that moved on to the next lesson without a word, and coming back showed nothing; the lessons of the entrance test had no button at all; the lesson list ticked any visit while the path read the stricter rule. Now the button is a plain form on every lesson, of the הדרכות and of the entrance test, and the lesson then says "✓ השיעור הושלם בהצלחה" with the way on; a lesson whose question is still open says what is left; the lists tick by the path's rule (REQ-M.242, SPR-M.102). The meetings already have `הייתי במפגש` (C51); asked her which other activity she meant, if any |
| C67 | Naomi, 2026-12-27 08:46: "צור אפשרות לשינוי שם התלמיד ע\"י המורים המובילים (יש תלמידים שכותבים את השם שלהם בשפה זרה וזה מקשה על המורה)" | `שינוי השם` on the leader's page about a student: the student's own leader, or the programme team, writes the name as it should read; it is the name every screen and the certificate print, and the change is a line in the student's history. Read only while looking as a leader (REQ-M.243, SPR-M.102) |
| C68 | Naomi, 2026-12-27 10:58: "כרגע קיימת במערכת אפשרות לשנות את שם המט״צ מתוך עמוד פרטי המט״צ, אך השינוי לא מתעדכן בעמוד הראשי (\"המט״צים שלי\"), ושם ממשיך להופיע המייל שלו במקום השם החדש" | The server already saved the name and both lists read it. Two real gaps: a sign-up leaves the display name empty, so a student who came with Google (first and last name filled) read as an email on every list; and the leader pages carried no cache rule, so Back could show the list as it was. Now one name everywhere (display name, else first and last, else the email), the leader pages are never stored, and a page brought back from memory is read again (REQ-M.244, SPR-M.103) |
| C69 | Lital, 2026-12-27 14:41: "אני מבקשת לקבל תמונת מצב לפי כל בית ספר ולפי כל התקדמות לפי חודשים" | On `/matazim/staff/snapshot/`, a new part `ההתקדמות לפי חודשים`: for all the students (open) and for each school (folded under its name, with its students and how many finished at least one הדרכה), one row per month, Israel time, from the first month anything was done up to this month: students active that month, lessons of the path completed that month, and how many had finished at least one and both Scratch הדרכות by the month's end. The last month is today's snapshot. Counts only. Asked her whether she wants other measures per month or a choice of one school (REQ-M.245, SPR-M.104) |
| C70 | Lital, 2026-12-27 16:41: "אני יכולה שתמונת מצב תפולטר לפי בתי ספר ?" | On `/matazim/staff/snapshot/`, a box `בית ספר` with `כל בתי הספר` and every school of the reader's world (most students first), and `הצגה`. A chosen school shows the whole page for its students only: the numbers at the top, its row in the schools table (no total row), the path הדרכות, its months, and how many signed up from it and have not joined. `ניקוי הסינון` goes back to all the schools (REQ-M.246, SPR-M.105) |
| C71 | Lital, 2026-12-27 22:46, on the school box of תמונת מצב: "יש כפילות לבתי ספר תוכל לסדר את זה?" | One school, one name on every report. A class's school, typed by its leader, is written with the name on the school list when exactly one school on the list matches it (the same words, or all of one name's words in the other, ignoring עתיד, תיכון, בית ספר, geresh, punctuation and spaces); the classes already there are fixed once; the class form offers the list while typing. A name that matches nothing, or two schools, stays as typed (REQ-M.247, SPR-M.106) |
| C72 | Lital, 2026-12-28 10:12: "שמיר רמלה ויצחק שמיר זה אותו בית ספר מבקשות שתכניס אותם לקטגוריה אחת של עתיד שמיר רמלה. תכניס את כולם אנחנו רוצות לאחד. בנוסף את תמונת מצב אנחנו מבקשות שתשים תת נושא ליד המובילים שלי שכתוב תמונת מצב" | Every name of that school becomes one school, "עתיד שמיר רמלה", on the list and on every class and report; its old names are kept as other names of it (`SchoolAlias`), so a class typed with one later is written with the new name. And תמונת מצב is a menu item for the programme team, right after המובילים שלי (REQ-M.248, SPR-M.107) |
| C73 | Lital, 2026-12-28 10:21: "אנחנו רוצים להכניס במסלול האישי משימה, תכניס את זה אחרי 2 הדרכות של טינקרקאד תלת מימד, נשמח להתייעץ עם אבי איזו משימה אפשר לתת לתלמידים, התלמידים יצטרכו לעלות קובץ והמוביל צריך לאשר. תוודא שזה מעודכן במסלול האישי" | A step `משימת טינקרקאד` on the year path right after `2 הדרכות טינקרקאד`. The student opens it from the path, reads the task on העבודות שלי and hands in a file (a file is required; a link alone is refused); the leader reads it and approves it or returns it with words, as with every hand-in, and that approval is the step's approval (no separate step button). The task's wording is a proposal until Avi decides (REQ-M.249, SPR-M.108) |
| C74 | Lital, 2026-12-28 10:22: "תגדיר הדרכות טינקרקאד מחודש ינואר פברואר לא מדצמבר - פברואר" | The path step `2 הדרכות טינקרקאד` reads `ינואר–פברואר 2027`, and the schedule row seeded as `דצמבר-פברואר` from 18.12.2026 reads `ינואר-פברואר 2027` from 1.1.2027 (only if nobody edited it) (REQ-M.249, SPR-M.108) |
| C75 | Lital, 2026-12-28 11:01, with two PDFs: "תוכל לעלות בבקשה לכיתה י את המערך הדרכה הנחיות למטץ" | Both documents, `הנחיות למטצ: ממטצ למדריך מוביל` and `תבנית מערך הדרכה`, on the graduates' (grade 10) shelf `איך מעבירים שיעור`, opening as PDFs; the team edits or removes them like any other item there (REQ-M.250, SPR-M.108) |
| C76 | Lital, 2026-12-28 14:53: "תשים לב למשהו חשוב תלמידי כיתה י לא נספרים בכמות התלמידים אלא הם בנפרד לכן בתמונת מצב תתן תמונה של תלמידי כיתה ט ואת תלמידי כיתה י ויש עוד נתון בתמונת מצב של "לא צוין בית ספר" - מה שם התלמיד פה?" | תמונת מצב counts grade 9 only (a graduate is never a student there, even with a `Student` row, and כל בתי הספר agrees) and has its own `כיתה י` part: how many, approved or waiting, approved practicum hours, who reached 120, by school, narrowed by the school box. The `לא צוין בית ספר` row links to the names on כל בתי הספר, which says why they are there and how to place them (REQ-M.251, SPR-M.109) |

**What this overrides, explicitly.**

- **§3.2 "Teal is identity, purple is action"** is replaced by REQ-M.188. The
  prototype's palette was Litala's own earlier drawing; the later instruction
  is Atid's brand. `prototype/README.md` still governs *layout and structure*
  (what is on each screen), no longer its colours.
- **REQ-M.76** gains a fourth thing without losing the other three: for a
  member who has a leader, each of the two Scratch certificates now needs a
  hand-in first (REQ-M.179).
- **REQ-M.165 and Q22 (the list of leaders is retired), and REQ-M.177 ("no test before
  joining")**, wholly: she asked for the list back and for the test to come first.
  Joining is now test, then a leader, in that order, by a code or from the list.
- **The "how it works" parts of the home page, the entrance test page and the annual
  path's explanations**: removed from the home and the test page. REQ-M.5's public
  sections stay as pages, and are no longer on the front door.
- **REQ-M.177 and REQ-M.178 (2026-10-12)**, in part: the joining door stays
  open (a code attaches a person at once), but a participant who has not been
  through the test no longer enters the main site (REQ-M.189), whatever their
  leader's "test required" switch says. The switch stays on the leader's page
  and is moot for anyone the gate covers.
- **REQ-M.17 and the machine-checked entrance test**: the script's measurement
  stays, as advice, and a person decides (REQ-M.182). The earlier line "there is
  no machine rejection, only not yet" still holds; what is new is that there is
  also no machine *acceptance*.

**What is not claimed.** The mail also asks for an Intel mentor per school,
online inspiration sessions led by Intel people, and a second Zoom to align the
stages. Those are things for people to do, not screens; they are listed here so
that nobody thinks they were missed, and they are Avi's and Litala's to arrange.
The mail dates the patrol deadline once as 15.11.2026 and once as 15.11.2027;
the table and the rest of the mail say 2026, so 2026 is built (Q24).

---

## 1. The charter

מט״צים is **its own site**, reached at `babook.co.il/matazim`, run for רשת
החינוך עתיד. A visitor who lands there should have no way of telling, and no
reason to care, that babook is underneath.

**The one-line rule:** babook is the engine room, מט״צים is the building, and
the engine room has no door onto the street.

Three consequences, and everything else follows from them.

1. **Autonomous presentation.** Its own base template, header, footer,
   navigation, typography, colour, logo, tone of voice, error pages, and login
   surface. It does not extend babook's `base.html` and it does not inherit
   babook's drawer, top nav, search, or footer.
2. **No route back.** No link, breadcrumb, logo, "powered by", nav entry, or
   footer credit pointing at babook or any of its sections. The exit from
   מט״צים is the browser back button or the address bar, nothing we render.
   Symmetric: babook does not advertise מט״צים either.
3. **Shared infrastructure, invisible from the front.** The Django project, the
   database, the user accounts, the deploy pipeline, the media storage, the
   admin, and above all **the course engine** are the same ones babook uses. We
   build no second course player, no second progress tracker, and no second
   certificate system. We reuse the machinery and re-dress it.

## 2. The separation contract

The line between shared and separate is the most load-bearing thing here, so it
is written out rather than left to taste.

### 2.1 Shared (reused, never duplicated)

| Thing | Why it stays shared |
|---|---|
| Django project, settings, deploy (`render.yaml`) | One app, one deploy, one prod database. A second service is cost and drift for no gain. |
| `User` accounts and auth backend | A מט״צ is a real person with one account. Two account systems means two password resets and two support paths. |
| Course engine: `Course`, `Lesson`, `Enrollment`, `UserVideoProgress`, `CourseCertificate` | This is the whole reason מט״צים lives on babook. Learning is tracked once, by code that already works. |
| Classrooms: `TeacherClass`, `ClassMembership` | A מט״צ who teaches opens a real class with the real tool. |
| Media storage, mail, moderation, backups, the admin dashboard | Plumbing. Invisible either way. |

### 2.2 Separate (built new, owned by this spec)

A **new Django app named `matazim`**, added to `INSTALLED_APPS`, with its own
models, its own migration chain starting at `0001`, its own URLs, templates,
static files, and tests. Nothing about מט״צים lives in `app/` any more.

```
matazim/                     templates/matazim/        static/matazim/
  models.py                    base.html                 matazim.css
  views/                       ...                       ...
  urls.py
  entrance/                  tests/test_matazim.py
  management/commands/
  migrations/0001_initial.py
```

Separate: base template and full page chrome, design tokens and stylesheet, the
URL space under `/matazim/`, navigation and information architecture, the auth
surface, the course reading experience, and every model this space writes.

### 2.3 The rules that keep it separate over time

- **RULE-1: no outbound links.** A test asserts that no template under
  `templates/matazim/` renders an `href` to a non-`/matazim/` app URL (static,
  media, and external links excepted).

  **One narrow exception, added 2026-09-11: the legal pages may name the
  operator and give a working contact address.** A privacy policy has to say
  who actually holds the data and how to reach them, and `avi.salmon@gmail.com`
  is the inbox that is actually read. Inventing a מט״צים-branded address that nobody
  reads would be a dead contact on the one page where the contact is the point,
  and concealing the operator to preserve a branding illusion is not a thing a
  privacy policy is allowed to do. So RULE-1 keeps its grip on *navigation*, a
  member still cannot click their way out of `/matazim/`, and gives way on
  *disclosure*, only on `privacy.html` and `terms.html`. The guard enforces
  exactly that distinction rather than searching for a word.
- **RULE-2: no shared chrome.** No template under `templates/matazim/` extends
  `templates/base.html` or includes a babook partial.
- **RULE-3: one version of the truth about learning.** מט״צים keeps **no
  parallel record** of what anyone has learned: no progress table of its own, no
  mirrored enrolment, no cached completion. It never writes `UserVideoProgress`
  or issues a `CourseCertificate` by hand, because both sit behind real logic
  (watch thresholds, review gates) and a second way to set them is a second
  truth. Enrolling someone in a course they are actually taking is allowed and
  goes through the same one-liner babook's own lesson view uses.

  *Amended 2026-09-10.* The rule first read "never writes them", which the guard
  test correctly threw at the first lesson we rendered: you cannot watch a
  lesson without an enrolment, so the original wording made REQ-M.13 impossible
  and contradicted REQ-M.14. The danger was never enrolment, it was divergence.
- **RULE-4: babook does not depend on מט״צים.** Removing the `matazim` app from
  `INSTALLED_APPS` leaves babook fully working. The dependency arrow points one
  way, and a test asserts no import from `app/` into `matazim/` in reverse.

## 3. What the program actually is

Carried forward from Chapter 10, because the product understanding was right
even though the packaging was wrong.

**מט״צים = מובילי טכנולוגיה צעירים.** Roughly 20 to 40 teenagers per cohort,
each of whom learns technology and then teaches a group of 10 to 20 younger
kids. Five stages:

**מתמיינים → לומדים → יוצרים → מדריכים → משפיעים**

- The space manages the מט״צים **as people**: recruitment, entrance test,
  acceptance, training, certification, community, recognition, reporting.
- The **kids are outside the system entirely**. They get a YouTube link. They
  do not sign up, are not members, are not modelled, and nothing about them or
  their learning is stored or inferred. We track מט״צים and nothing else.
- **Certification is status, not permission.** It unlocks nothing technical. It
  is granted by hand, by program staff, and it is meant to be scarce.
- **Retroactive credit.** On the day someone is certified, everything they have
  already done counts, with no backfill step.

### 3.1 What changed with autonomy

| Chapter 10 said | This spec says |
|---|---|
| The shell extends the site base, so `/matazim` inherits babook layout, drawer, search and mobile for free | The shell stands alone. All of it is built for מט״צים. |
| A member gets a "מט״צים" entry in the main site nav | No entry. The babook nav does not mention it. |
| The מט״צ learns "on babook, through the existing course engine" | The מט״צ learns **inside מט״צים**, through the same engine, rendered by our own screens. |
| Apply through the babook `/join/` wall | Own register, login and join screens over the shared `User` table. |
| One generic `Program` abstraction, מט״צים as its first instance | **Dropped 2026-09-10.** There is one program and no second network in sight, so `Program` was a table doing nothing. It becomes a table on the day a second one exists. |

### 3.2 The design system

> **Superseded for colour and type on 2026-10-15 by REQ-M.188 (chapter 0).**
> The bullets below about teal and purple describe the prototype's palette and
> are kept as the record. Atid's look now binds; the layout rules (cards,
> status as a word plus a colour, phone first) still stand.

Settled by Litala's three prototype screens (`prototype/README.md`), which are a
finished design rather than sketches. Full reading is in that file; the rules
that bind the build:

- **Teal is identity, purple is action.** Teal carries the wordmark, the hero,
  completed states. Purple carries primary buttons and the current step. Dark
  blue is the secondary action, dark navy is text. This is also what fixes the
  old contrast problem: teal never has to carry small text or a button label.
- White cards on near-white, generous radius, soft shadow, wide spacing.
- One teal-to-purple gradient band, used once, for the public stats.
- Illustrated 3D objects (cube, robot, laptop, trophy, flag) as section marks.
- **Status is always a word plus a colour**, never a colour alone.
- Progress appears as a ring on a card, a bar for the overall figure, and a
  donut in a sidebar. All three exist; use each where the screens use it.
- Avatars default to initials. A photo is opt-in, never the default for a minor.
- **A phone is the default screen, not an afterthought.** Every page works at
  390px with nothing wider than the viewport, and every tappable thing is at
  least 36px tall. `tests/test_matazim_mobile.py` drives a real browser and
  fails when that stops being true, because a one-off look does not hold.

## 4. Data model

Settled with Avi on 2026-09-10, after two rounds of cutting. An earlier draft
had `Program` and `School` as tables. Both were doing work a field can do, for a
single program with no second network in sight, so both are gone.

**מט״צים owns people and program state. babook owns learning. `User` is the
pivot between them, and nothing is copied across.**

### 4.1 What babook owns, and מט״צים only reads

`Course`, `Video`, `Enrollment`, `UserVideoProgress`, `CourseCertificate`,
`TeacherClass`, `ClassMembership`.

מט״צים adds no progress model, no completion model and no certificate model.
That is RULE-3: one version of the truth about learning. Enrolling someone goes
through the same one-liner babook's own lesson view uses.

### 4.2 What מט״צים owns

```
MemberProfile     OneToOne → User                      built
  entered_via_matazim, first_seen_at,
  welcome_accepted_at, entrance_test_passed_at
  is_admin                                  ADMIN. Assigns leaders.

Leader            OneToOne → User
  contact, join_code                        the link they hand out
  is_active, assigned_by, assigned_at

StudyClass        FK → Leader
  name, school_name, year, is_active
  (`class` is a reserved word, hence the name)
  Gains attributes as the program needs them.

Student           FK → User, FK → Leader  (NULL until someone takes them)
  status            מתמיינים → לומדים → יוצרים → מדריכים → משפיעים
  cohort_year
  classes           M2M → StudyClass
  unique(user, cohort_year)

EntranceTarget, EntranceAttempt                        built

later: Application, Submission, Practicum, StudyStage, Milestone,
       Notification, Event, Post, StatusLog
```

**School sits on the class, not the leader** (Avi, 2026-09-10). A leader running
classes at two schools works without a second leader record, and the label lands
where the students actually sit. בתי הספר המשתתפים is then the distinct set of
`StudyClass.school_name`, and a student's school is their class's.

**A student can exist before any leader has them.** `Student.leader` is nullable
on purpose: someone registers, passes the entrance test, and is nobody's yet.
From there it goes either way, and both happen: they ask to join a leader
(REQ-M.10), or a leader invites them through their link (REQ-M.9).

**Role precedence is admin, then leader, then student.** One person can hold
more than one, and the access function's ordering decides it rather than leaving
it to accident.

`MemberProfile` and `Student` are deliberately separate. The profile is about a
person meeting this site once: they came through this door, they were told it is
a prototype, they proved they can model in Tinkercad. The `Student` row is about
being in a cohort, and a person can be in more than one. Passing the entrance
test belongs to the person, not to the year.

### 4.3 Five roles, and what each of them is allowed to be confused with

Settled with Avi on 2026-09-11, after "admin" turned out to point at two
different people depending on who was speaking. The words below are the only
ones we use, in conversation and in code.

| We say | Hebrew on screen | How it is known | Sees |
|---|---|---|---|
| **root** | מנהל/ת מערכת | `User.is_superuser` | Everything, every app, every program. Cuts across tenancy. |
| **program manager** | מנהל/ת התוכנית | `MemberProfile.is_program_manager` | Their own leaders, and those leaders' students. One program, one world. |
| **leader** | מוביל/ה | Having an approved `Leader` row | Their own students, and nothing else. |
| **candidate** | מועמד/ת למוביל | A `Leader` row not yet approved | Nothing yet. They are waiting on a person. |
| **student** | מט״צ | Having a `Student` row | Themselves. |
| **visitor** | — | None of the above | The public pages. |

**Two words are retired**, because both caused real confusion and one of them
nearly caused a wrong grant of superuser:

- **"admin"** on its own. Avi runs several applications, so an unqualified
  "admin" reads as root. It is always **program manager** now.
- **"site admin"**. Avi used it for נעמי; the screen used it for Avi. It pointed
  at two different people depending on who was speaking.

**No role column, and `is_program_manager` is not one.** A role must have
exactly one source. A `role` field on `Student` would compete with the `leader`
FK and the two could disagree, which is how one leader ends up seeing another's
students. `is_program_manager` competes with nothing.

**Two more roles exist and are not in the table, because they are derived and
never stored (section 4.6):** a *learner* is any signed-in account, and a
*class owner* is anyone who owns an open class. Neither is a leader and
neither can certify anybody. They are written up in section 4.13.

### 4.4 Tenancy: the worlds do not touch

Avi, 2026-09-11: several institutions will adopt this platform. A chain of
schools here, a different organisation there. **Each has its own program
manager, its own leaders, its own students, and they are separate worlds that
happen to share a database, a course engine and a login screen.**

This is the leader rule moved up one floor. A leader cannot reach another
leader's students; a program manager cannot reach another program manager's
leaders. Same mechanism, because it is the only one that holds: scope is a
property of the data, not a check somebody remembers to write.

```
root ──────────── sees across every world
 └── program manager ── owns leaders        (Leader.program_manager)
      └── leader ────── owns students       (Student.leader)
           └── student ─ owns themselves
```

**Ownership is by person, not by an organisation record.** `Leader.program_manager`
is a foreign key to a `User` and there is no `Organisation` table, consistent
with dropping `Program` and `School` in §4.8. The known cost, recorded here so
nobody rediscovers it in a panic: an institution therefore has exactly **one**
program manager, and if she leaves, her leaders need reassigning by root. The
day two people must share one world, that is when the organisation record earns
its place, and not before.

### 4.4a The whole permission model

```python
def visible_leaders(user):
    if user.is_superuser:
        return Leader.objects.all()                      # root crosses worlds
    if is_program_manager(user):
        return Leader.objects.filter(program_manager=user)
    if leader := leader_of(user):
        return Leader.objects.filter(pk=leader.pk)
    return Leader.objects.none()


def visible_students(user):
    if user.is_superuser:
        return Student.objects.all()
    if is_program_manager(user):
        # Their world, reached through the leaders they own, plus the students
        # nobody has claimed yet. That second clause is the Q15 seam: an
        # unclaimed student has no leader and therefore no world, and dropping
        # them would make a teenager who passed the entrance test invisible to
        # the only person who could help. With one program manager that is the
        # worse failure; with two, it costs one manager seeing a name bound for
        # the other's institution.
        return Student.objects.filter(
            Q(leader__program_manager=user) | Q(leader__isnull=True)
        )
    if leader := leader_of(user):
        return Student.objects.filter(leader=leader)
    return Student.objects.filter(user=user)
```

Every screen asks one of these two questions and then works with what comes
back. Nobody is refused by a check; they are refused by a queryset that never
contained the row.

**The open door needs scoping too.** `joinable_leaders()` currently lists every
active leader on the platform, which under tenancy would show one institution's
staff to another institution's applicants. A student reaching the open door
without an invite has not yet declared which world they are in, and that is an
unsolved question rather than an oversight (Q15).

### 4.4b How someone becomes a leader

Three doors, described by Avi on 2026-09-11. All three end at the same place: a
**person presses approve**. Nothing here makes a leader automatically, because a
leader can see named minors' progress and that is not a role to hand out on the
strength of holding a URL.

```
LeaderInvite   FK → program_manager    kind (personal | open)
                                       token, label, email
                                       used_at, used_by, revoked_at
                                       expires_at
```

**1. They already have an account.** The program manager searches by name, email
or a fragment of either, clicks the person, and approves. They receive an email
saying they have been made a leader, by whom, and what to do next.

**2. They do not.** She generates a **personal invite**: one token yielding a
link, a QR and an optional email if she has an address. Two properties Avi was
specific about:

- **The label is a label.** She names who it is for, and she may get it wrong.
  The real name arrives when they register and set it themselves. Nothing
  validates the label and nothing depends on it.
- **Single use.** It may be forwarded, and that is tolerated, but the moment
  anyone registers through it the token is spent and the link is dead.

**3. A whole team at once.** An **open invite** is the same three artefacts with
no person attached, handed to a staff room. It is reusable by design, and this
is exactly why it cannot confer leadership: anyone holding it would be a leader.
Whoever uses it becomes a **candidate**, appearing in her list as "invited,
signed up, waiting on you", and she presses approve exactly as she would for
someone she found by search.

So `Leader` gains two fields: `program_manager` (who owns them) and an approval
marker distinguishing a candidate from a leader. An unapproved `Leader` row
grants nothing at all: `leader_of()` must not return it, or a candidate would
have a roster before anyone said yes.

### 4.5 Progress crosses the boundary in one join

```python
Enrollment.objects.filter(user__matazim_student__leader=me)
```

`Student` points at `User`, `User` has `Enrollment`. The same join serves one
student, one leader's roster, or the whole program, with a different filter.
This query is the reason learning stays in babook's tables: had we built our own
progress model, it would not exist and we would be reconciling two sets of
numbers forever.

### 4.6 Derived, never stored

הדרכות taken and completed, classes opened, kids taught, and every figure on
every dashboard. All live queries over the shared tables.

### 4.7 The track is milestones, not a status field

Litala's screen 3 draws a path of roughly fourteen typed, dated,
individually-statused nodes, with the current one badged המשימה הנוכחית, and it
is the centre of the whole product.

`Student.status` survives as the coarse stage, because reporting thinks in
מתמיינים through משפיעים. But it becomes **derived from the milestones**, not the
source of truth. Milestone statuses are their own set, drawn with a word and a
colour and never a colour alone: הושלם, בתהליך, דורש תיקון, ממתין לבדיקה, טרם
התחיל.

A milestone never duplicates learning state. A course milestone reads its
percentage live from `Enrollment` and `UserVideoProgress`; it stores only its
place in the path and its target date.

### 4.8 What is deliberately not modelled

**No `Program` table.** There is one program. A second network becomes a table
and a migration on the day one exists, and not before. This retires REQ-M.4.

**No `School` table. Closed, 2026-09-14.** Avi: "Drop school. It's an attribute
of a leader. We see the world thru leaders." This had been left open as
something a later sprint might promote, and it is now decided and not coming
back.

`school_name` carries the label, so per-school reporting is a grouping rather
than a join. The cost stays honest and recorded: a typo makes a second school,
and two leaders at one school can drift apart. That is the price of the
decision, not an argument against it.

The field sits on `StudyClass` rather than on `Leader`, decided separately by
Avi on 2026-09-10, because a leader running classes at two schools should not
need a second leader record and the label belongs where the students actually
sit. `Leader.school_names` is the accessor, and it is how everything in this
product asks the question. The two decisions agree: a school is not an entity
here, it is something you read off a leader.

What this retires: there is no schools sprint, no directory to administer, and
no sign-up flow for an institution. בתי הספר המשתתפים is the distinct set of
`school_name` across approved leaders and nothing more.

**No group inside a group.** `StudyClass` belongs to a leader and that is the
only nesting. Whether classes are needed at all is Q14's decision: forty
students across the network means a leader has one or two and school *is* the
group; twelve hundred means a leader has forty-five and needs to split them.

### 4.9 Two kinds of leader, and what to call them in English

Hebrew keeps these apart without effort and English does not, which has already
cost us clarity in this document.

| In the product | In English, here and in code | Who |
|---|---|---|
| מוביל / מובילה | **leader** | The adult. Has classes, has students, approves and certifies. |
| מט״צ (plural מט״צים) | **mataz** (plural **matazim**) | The teenager. A certified mataz is what the whole program produces. |

Avi, 2026-09-11: "קשה לומר מט״צ באנגלית, so I will now refer to young leader as
mataz." Note that *young leader* and *mataz* are the same thing, so a sentence
with both "leader" and "young leader" in it is a sentence about two different
people and is worth rewriting. The Hebrew interface is unaffected: it says
מוביל and מט״צ and always did.

### 4.10 Privacy, consent, and the law

Written 2026-09-11 at Avi's request, after auditing what this product actually
holds and who can actually reach it. Two of the findings below are live defects,
not policy gaps.

**None of this is legal advice.** It is the common practice and the plain reading
of the obligations, written so a lawyer can be handed something concrete rather
than a blank page. The parts that turn on judgement are marked.

#### Who the data subjects are

Ninth-graders. Thirteen to fifteen years old. That single fact governs
everything else: the appetite for risk is not the same as for an adult
professional learning Django on babook, and the consent of a fourteen-year-old
is not, on its own, the consent the law is looking for.

#### What we hold about them

| Data | Where | Why we have it |
|---|---|---|
| Email, display name | `User`, `app.UserProfile` | The account. Email is the login. |
| Entrance test pass, timestamp | `MemberProfile` | The first gate. |
| Uploaded 3D model, measurements, issues | `EntranceAttempt` | Scoring the entrance test. **Their own work product.** |
| Which leader, which classes, school name | `Student`, `StudyClass` | The program's structure. |
| Stage, certification, who granted it | `Student` | The funnel. |
| Every lesson watched, quiz answer, certificate | babook's tables | The learning itself (RULE-3). |

#### The legal frame

Israeli law, since these are Israeli minors in Israeli schools.

- **חוק הגנת הפרטיות, התשמ״א-1981**, as amended by **תיקון 13**, in force since
  August 2025. The amendment sharpened data-subject rights, added breach
  notification, and attached real administrative fines. It also narrowed database
  *registration*, and on the current reading this database does not require it:
  registration now bites mainly on public bodies, data brokers, and sensitive
  data at large scale.
- **§11, חובת יידוע.** The duty to tell a person, *at the point of collection*,
  whether they are obliged to give the data, what it will be used for, and to
  whom it will be handed. This is the clearest single obligation we are failing
  today, and it is failing at the exact screen where a fourteen-year-old types
  their email.
- **תקנות הגנת הפרטיות (אבטחת מידע), התשע״ז-2017.** Security duties scaled to
  the database. Our headcount is small, so the basic level is the plain reading,
  but the regulations care about the *nature* of the data too, and data about
  minors is handled cautiously by the Privacy Protection Authority. Treating this
  as the medium level costs us very little and is the defensible choice.
- **A DPO (ממונה על הגנת הפרטיות) is not required** at this scale on the current
  reading. Worth revisiting if the program ever reaches the numbers Litala's
  prototype claimed.
- Schools bring their own layer (חוזר מנכ״ל on pupils' data), which is a reason
  to record consent rather than assume the school has handled it.

#### The separation paradox

RULE-1 forbids any outbound link from `templates/matazim/` to babook. Babook has
a privacy policy, terms, and a cookie banner. **A מט״צים member cannot reach any
of them**, and would not be covered by them if they could: babook's policy
describes a person learning on their own, and says nothing about a teacher being
shown a named minor's progress.

So the separation contract, which exists for good reasons, manufactured a
compliance gap. מט״צים needs its own legal surface, inside the walls, written
for this product. That is not a workaround for RULE-1, it is RULE-1 working
correctly: an autonomous product carries its own terms.

#### Cookies: a notice, not a banner

מט״צים sets exactly two cookies, `sessionid` and `csrftoken`, both strictly
necessary to log in and to submit a form safely. There is **no analytics, no
tag manager, and no third-party script anywhere under `/matazim/`** (checked,
2026-09-11), which is a genuinely better starting position than most sites.

Strictly necessary cookies require **disclosure, not opt-in**. So the right
answer here is a clear cookie section in the policy and no consent banner.
Building a banner that asks permission for cookies we would set regardless is
both dishonest and worse for a teenager on a phone. The day anything analytic or
third-party is added to this product, that judgement flips and a real consent
gate is owed.

#### Need to know, by role

Scope is already a property of the data (§4.4), which is most of the work. What
follows is the *narrowing* question: not "can they reach it" but "should they".

| Role | Sees | Judgement |
|---|---|---|
| student | Themselves | Correct. |
| leader | Their own students: name, email, track progress, entrance status, stage | Justified. A teacher who cannot identify their own pupil cannot teach them. Email is the identifier we have. |
| leader | Any student who is not theirs | Impossible by construction. Correct. |
| admin | Every student, every leader | Justified for running the program and for support, and it is three named people. |
| root | Everything on the platform, via Django admin | Unavoidable, and the reason the role is granted as `MemberProfile.is_program_manager` and never as `is_superuser`. |
| anyone | A leader's name and school, from an invite link | Acceptable. It is what makes the invite legible, and it is adult staff data. |

The one thing a leader does **not** get, and must never get, is anything about
the children their mataz teaches (REQ-M.29). That population does not exist in
this system.

#### Reuse babook's infrastructure

Avi, 2026-09-11, mid-sprint. The charter already says babook is the engine room,
and that applies to privacy machinery as much as to the course engine. What it
does **not** extend to is babook's privacy *pages*: RULE-1 means a member cannot
reach them, and they describe someone learning alone rather than a teacher being
shown a named minor's progress. Shared plumbing, separate promises.

| Need | Reused from babook | Rather than |
|---|---|---|
| Account deletion | `app.views.delete_account` (REQ-7.2.10). `User.delete()` cascades into `MemberProfile`, `Student` and `EntranceAttempt`. | A second deletion path that would drift from the first |
| Retention jobs | The `purge_*` management-command pattern already established by `purge_security_events` and `purge_unconfirmed_newsletter` | Inventing a scheduler |
| Contact for requests | `avi.salmon@gmail.com` (Avi, 2026-09-11), the inbox that is actually read | A role address nobody monitors |
| Accounts, sessions, CSRF | Django's, through babook's settings | Anything of our own |

Reuse found a defect on its first reading, which is the argument for it. Django
has not deleted files on row deletion since 1.3, so `delete_account` removed
every row belonging to a member and left their uploaded model on the disk: the
one artefact that is unmistakably theirs. A `post_delete` receiver on
`EntranceAttempt` now closes it.

#### Findings from the audit

| # | Finding | Severity |
|---|---|---|
| P1 | `/matazim/leader/<id>/qr.png` has no authentication and no authorization. The id is a sequential integer, so the endpoint can be walked to harvest **every leader's join code**, and a join code is a bearer credential: REQ-M.9 attaches the holder to that leader with no confirmation. | **High** |
| P2 | Minors' entrance-test uploads are written to `MEDIA_ROOT` and served from `/media/` with no authentication, under the uploaded file's own name. School work is routinely named after the pupil, so this publishes a minor's name and their work to anyone who guesses the path. | **High** |
| P3 | No privacy policy, no terms, and no cookie notice anywhere under `/matazim/`, and RULE-1 forbids linking to babook's. §11 יידוע is not met at the point of collection. | **High** |
| P4 | No parental consent anywhere, for a programme of fourteen-year-olds. Open as Q11 since day one. | Medium |
| P5 | No retention limit and no deletion or export path. Nothing in the product can answer "show me what you hold about me" or "delete it". | Medium |
| P6 | No record of a certification being revoked or a roster being read. Granting is recorded (REQ-M.78); nothing else is. | Low |

### 4.11 The improvement loop

> **Retired 2026-10-15 (Avi).** The request system described in this section (the lamp that opened a conversation, the assessment, the queue, the approval, the token endpoint and the summary mail) is gone, models and all. Requests now arrive **by mail only**: Naomi or Lital write to Avi's Gmail with מטצים or matatzim in the subject; the build finds those mails, does the work and writes back. The lamp stays on the site and opens a message saying so, with one button that starts that mail. Kept below as the record of what existed. See SPR-M.68.


Avi, 2026-09-12. Every review in this project has ended on the same sentence:
it checks the product against itself, and cannot say what a real person tried
to do and could not. This is the answer to that, built into the product rather
than run as an exercise.

**The shape.** נעמי, who runs the programme, can say anything about the app from
wherever she is standing in it. What she says lands in a log. Avi reads it and
approves with one press. When Avi says so, a sprint is built from what is
approved, and when it ships, a summary goes to Avi and to whoever asked. A
customer voice with one human gate in the middle.

**Four properties, and they are the design rather than decoration.**

**The log is the customer voice. The backlog is the plan of record.** Her words
are stored verbatim and are never edited, re-worded or tidied by me. When a
sprint takes a request, the row gets the sprint and feature id. What it must
never become is a second plan: `docs/matazim/backlog.md` says what is being
built, and this codebase has already paid twice for two copies of one truth
(RULE-3, and the two `is_member` calculations in SPR-M.24).

**The queue cannot start work.** Approving marks a row ready. It does not
summon anybody. Nothing in this app triggers a sprint, sends me a task, or
schedules anything: the trigger is Avi, in conversation, every time. This is
written here as a property rather than left as a habit, because a queue that
executes itself is a different product with a different risk profile from the
one being described, and the difference is invisible from the screens.

**An assessment travels with each request, and never decides.** Every row
carries a written view on whether the idea is good, whether it duplicates
something already asked or already specified, and whether it is in scope. It is
generated by a model through `app.ai_chat.call_openai`, the same path the rest
of the site uses, with the requirement titles and the open requests as context.
It is labelled as machine-written, it is advisory, it is sometimes wrong, and it
can neither approve nor decline. Avi's press is the decision. When the model is
unreachable the request still saves and says the assessment is pending, the
same fail-open rule the content-safety code follows.

**The loop closes where it started.** She sees what happened to what she asked
for: received, approved, done in sprint N, and what was actually built. A
request log the requester cannot see the end of is a suggestion box, and people
stop filling in suggestion boxes.

**Who sees it.** The program-manager role and root, and nobody else: not
leaders, not members, not visitors (REQ-M.102). Each program manager sees their
own requests and root sees all, which is the same scoping every other staff
screen uses (§4.4) and is what lets a second institution have this without a
rewrite. Today that is נעמי and Avi, because she is the only program manager.

**One privacy edge.** This creates a new place where an adult writes free text,
and free text about a programme is one sentence away from free text about a
child. The form says not to name a student, and the retention rule for these
rows is the same as everything else here: stated, and enforced by a command
rather than by a promise (REQ-M.86).

### 4.12 קהילת מט״צים, and why it is small

Specified 2026-09-14. The section has been a placeholder since SPR-M.1 for a
reason worth stating: a feed is the easiest thing in this product to build and
the hardest to be responsible for. Every choice below is a restriction, and the
restrictions are the design.

**Three kinds of row, one stream.** An announcement from the program manager, a
member's own post, and a piece of work a leader approved that its maker chose to
share. Three because those are the three things people in this programme
actually have to say to each other. One stream because a member should not have
to learn which of three tabs a thing lives in.

**Scoped to the institution, like everything else.** §4.4 with no exception. A
post is a fourteen-year-old's words with their name on them, and an adult at
another institution has no relationship with them. A network-wide feed is a real
thing to want, and it becomes possible on the day somebody decides who moderates
it. That person does not exist today.

**Moderated on the way in, taken down by a person.** Every post passes through
babook's `app.safety.text_relevance_ok` on the way in, which is §2.1's shared
engine rather than a second copy of it (RULE-3). It fails open by design, so it
is a filter and not a guarantee. The guard that actually matters is that a
program manager can take any row down, and that taking down is a state rather
than a deletion: a post that vanishes teaches its writer nothing, and a writer
who cannot tell whether they were moderated or glitched learns to distrust the
room.

**Nothing here is public.** The public קהילת מט״צים page describes what the
community is and shows no rows at all. §4.10 and REQ-M.30a: an internal feed and
a consented, staff-approved public gallery are different products, and building
the first must not quietly open the second.

**Who may write.** Members, leaders and the program manager. Not candidates: a
candidate is waiting on a decision and has no standing in the room yet
(REQ-M.102). Not visitors, who cannot see it at all.

**No comments, deliberately, and the cost is real.** A feed nobody can reply to
is a noticeboard, and noticeboards are where programmes go to be quiet. Comments
double the moderation surface and multiply the places a child's name can be
typed by someone other than its owner. The first version finds out whether
anybody posts at all. The reply comes back as its own decision, with its own
answer about moderation, once there is something to reply to.

**The empty room is a design problem, not a state to ignore.** A programme with
four members opening an empty feed reads as abandoned. Nothing is auto-written:
the screen says what will live here, and to the program manager it says plainly
that she is the one who starts it.

**This module carries a REST API** (`docs/building_an_app.md`, Rule 6). The rest
of מט״צים predates that rule and has none, which is a recorded gap rather than
an oversight. The community is the first module built under it, so the pattern
starts here: DRF, full CRUD on the module's own models, and the screens built on
top of the API rather than beside it.

### 4.13 The open door, and the open class

Brainstormed with Avi on 2026-10-12, in Hebrew, and written here at his request
so it is ready to build. It adds a layer **above** the programme and changes
nothing inside it.

> "אני רוצה שהמטאצים יהיה פתוח לכל מי שנכנס, גם בלי שיש לו מוביל וגם בלי שיש לו
> מנהל... הוא לא יכול להיות מטץ כי צריך שמישהו יסמיך אותו, אבל הוא בהחלט יכול
> לעשות את הקורסים."

> "כל משתמש יכול לפתוח כיתה ולהזמין אליה משתמשים אחרים... הוא אינו מוביל, כדי
> שלא יהיה בלבול שכל אחד יכול להתחיל לתת פה תעודות מטאצים."

#### Two layers

```
OFFICIAL (unchanged)               OPEN (new)
program manager                    any account
 +- leader  -- certifies --+        +- learns the open basics
    +- mataz               |        +- earns a course certificate
                           v        +- may own open classes
               certified mataz          +- members who joined by code
               (MatazCertificate)
```

The programme is exactly what sections 4.3 to 4.12 describe. The open layer
shares its login, its course engine and its progress tables, and shares **no
authority**: nothing done in the open layer can make anyone a מט״צ, a leader or
a certified anything.

#### Who is who, with the derived roles

| We say | Hebrew on screen | How it is known | Can |
|---|---|---|---|
| **learner** | לומד/ת | Any signed-in account | Take the open basics, earn course certificates, join open classes with a code, join a leader with that leader's code |
| **class owner** | מורה | Owning at least one `OpenClass` | Everything a learner can, plus see the lens (below) of the people who joined their class |
| leader, mataz, program manager, root | unchanged | unchanged | unchanged |

**Why the English is not "teacher".** This document and the code already use
"teacher" for a leader in several places (section 4.10, REQ-M.36), so a third
meaning would cost exactly the confusion section 4.9 was written to prevent. In
this document and in code the new person is a **class owner**. The Hebrew on
screen is מורה, Avi's word. מדריך/ה is avoided on purpose: מדריכים is already
the name of the stage a certified מט״צ reaches (`STATUS_CHOICES`).

#### Two certificates, and only one of them is a מט״צ

| | Course-completion certificate | מט״צ מוסמך |
|---|---|---|
| Where it lives | babook's `CourseCertificate` | `MatazCertificate` |
| Who can earn it | Any account, by finishing a course | Only a person on a leader's roster, for whom their leader presses certify (REQ-M.76 to REQ-M.78) |
| Wording | תעודת סיום הדרכה | מט״צ מוסמך |
| Changed by this section | No, it already exists | No |

A completion certificate must never use the words מט״צ מוסמך, and the class
owner's screens must never offer a way to grant either one.

#### The open basics

Avi's list, 2026-10-12: Scratch 1 and 2, Tinkercad, Fusion 360, MicroPython,
Arduino and Python. Against babook's catalogue that is eight slugs: `scratch`,
`scratch-advanced`, `tinkercad`, `fusion360`, `micropython-thonny`,
`arduino-tinkercad`, `arduino`, `python`. ("Arduino" is two courses in babook,
numbered 1 and 2; both are included, Q17.)

They are marked on the pool that already exists (`OfferedCourse`, section 7 of
`data_model.md`) rather than listed in code, so root changes the set on a screen
that already exists and Rule 1 of the methodology (data in the database, never
in a file) holds. One migration seeds the eight, once.

#### Codes: three kinds, three different powers

| Code | Made by | What holding it does |
|---|---|---|
| Leader's join code or link (`Leader.join_code`, REQ-M.9) | A leader, automatically | Attaches the holder to that leader as a `Student` row. The only way to become a מט״צ, besides a program manager's personal invite (section 4.4b) |
| Open class code or link (`OpenClass.code`) | The class owner | Adds the holder to that class as an `OpenClassMember`. No `Student` row, no stage, no leader |
| Leader invite (`LeaderInvite`, section 4.4b) | A program manager | Makes a leader candidate. Unchanged |

One "יש לי קוד" box accepts the first two and routes by what the code is
(REQ-M.171). Codes come from one generator and are checked unique across both
tables when created, so a string never means two things.

#### What an owner sees: the lens

Display name; which open courses the person has started; percent done in each;
which completion certificates they hold; when they were last active. That is
all. Never: email, birth year or consent state, entrance-test uploads, hand-ins
and feedback, their leader, their other classes, anything about a course outside
the open set. The person joining is shown this list **before** they join
(REQ-M.170), which is what makes it consent rather than disclosure.

A class owner can be fourteen years old, because Avi's example is exactly a
pupil who finished a course and wants to open a class. That is allowed, and the
protection is the narrowness of the lens and the fact that nobody can be put in
a class by somebody else, not an age floor.

#### The entrance test is a parallel track, not a gate

Avi, 2026-10-12: the test is something a **leader may choose**, and it must not
face a visitor, because "it is very, very blocking". A person arriving sees two
doors and nothing about a test. A person who arrives with a leader's code is
attached to that leader at once, can start learning and see the courses, and can
take the test whenever they like, beside everything else. The test is what a
leader who wants it asks for in order to accept someone officially, and a leader
who does not want it is not asking. It never locks a course, a page or a class
(REQ-M.177, REQ-M.178).

#### Why this is a separate table and not `StudyClass` with a flag

The first instinct, voiced in the brainstorm, was one class table with an
"official" flag. It does not survive the permission model. `StudyClass` hangs
off `Leader`, `Student` means "a person in a cohort with a stage", and section
4.4a's whole promise is that scope is a queryset that cannot reach what it must
not reach. A class with no leader and members with no `Student` row would have
to loosen both, and every screen that assumes them. A separate pair of tables
(`data_model.md` section 8) leaves every existing query exactly as it was and
gives the open layer its own two scope functions (REQ-M.173). The screens still
call both "כיתה"; the difference is carried by who owns it and by the absence
of any certification in the open one.

#### What this answers that was open

- **Q15** (which world an uninvited person lands in) was open because the cold
  door listed every leader on the platform. That door is closed to new people
  (REQ-M.165): a person without a code can only learn, and learning belongs to
  no institution. The question stops being a leak.
- **REQ-M.65** said having no leader is a normal state. It is now also a
  complete one.

## 5. Requirements

### 5.1 The space itself

| REQ-ID | Title | Expectation | Status |
|---|---|---|---|
| REQ-M.1 | Autonomous shell | `templates/matazim/base.html` stands alone: own header, nav, footer, fonts, colour, favicon and page title. It never extends or includes a babook template. Hebrew RTL, works from 360px up. | DONE |
| REQ-M.2 | Own error pages | 403, 404 and 500 raised under `/matazim/` render in the מט״צים shell, not the babook one, and babook's own errors are untouched. Django's handlers are project-wide, so this dispatches on the path. Found live: a 403 was serving babook's page with its title and drawer, because the guard tests read templates and successful pages and an error page is neither. | DONE |
| REQ-M.3 | Sealed both ways | No template under `templates/matazim/` links outside the prefix; no babook template, nav, drawer, search result, sitemap entry or context processor mentions מט״צים. Enforced by tests, not by care. | DONE |
| REQ-M.4 | ~~Driven by data~~ | **Retired 2026-09-10** with the `Program` table. It existed so a second network would be data rather than code; there is no second network, and inventing one cost a table, a foreign key on everything, and a concept on every screen. See spec §4.8. | DROPPED |
| REQ-M.5 | The nine sections | The information architecture is Litala's, from the brief: דף הבית, המסלול השנתי, מבחן הכניסה, הקורסים שלי, הגשת תוצרים, ימי שיא, בתי הספר המשתתפים, קהילת מט״צים, אזור אישי. The first two and בתי הספר המשתתפים are open logged out and double as recruitment material; the rest are member surfaces. | DONE |
| REQ-M.5a | Where am I, always | Her central emphasis, quoted: every member sees immediately where they are, what they have completed, and what their next task is. This is the acceptance test for the home screen and the personal area, not a nice-to-have. | DONE |
| REQ-M.5b | Nav changes with state | Logged out: אודות התכנית, המסלול השנתי, הקורסים, מבחן הכניסה, בתי הספר, קהילת מט״צים, ימי שיא. Logged in: המסלול **שלי**, הקורסים, הגשות ותוצרים, ימי שיא, בתי הספר, קהילת מט״צים, plus notifications and the member menu. Same site, two navs. **Partly met.** SPR-M.16 made the nav differ with state: המסלול שלי appears for a signed-in member and not for a visitor, and the leader and program-manager entries appear for those roles. Still WIP because the requirement also names הגשות ותוצרים, which has no model behind it (REQ-M.19). **Closed 2026-09-14 by REQ-M.101, and stated rather than left implicit.** This named הגשות ותוצרים as a menu item; REQ-M.101 then cut the menu from nine items to six on the grounds that the menu is the role's menu, and re-inflating it would undo that. What matters is reachability, and המסלול שלי argued the rule that decides it: a button leading to “this opens when you join somebody” is a button that teaches people not to press. So יוצרים and פרקטיקום are offered once a member has a leader and not before. Writing the test found that the פרקטיקום panel added in SPR-M.35 was breaking that rule in the other direction; the panel changed, not the rule. | DONE |
| REQ-M.5c | Two front doors | The public home offers כניסת תלמידים and כניסת מובילים as separate calls to action, and each lands the person where their role belongs. One auth underneath, two doors on the street. **Met since SPR-M.7:** the student door leads to the entrance test and the application, the leader door to `leader_entrance`, which sends an actual leader to their own area and tells everyone else that the role is granted by the programme team (REQ-M.66). Marked WIP long after it was finished. | DONE |
| REQ-M.5d | The entrance test is public | מבחן הכניסה is a hero CTA and a nav item, reachable with no account. Signing up happens around the test, not before it. **Met since SPR-M.3**, and checked again 2026-09-11: `/matazim/test/` answers 200 logged out and the nav carries it, marked done once passed (REQ-M.63). **Amended 2026-10-12 (REQ-M.177):** the page stays public at its own address, but it is no longer a hero button or a step on the road a visitor is shown. | DONE |
| REQ-M.5e | Public showcase | תוצרים נבחרים on the home page: selected member projects with a photo, a title and a school, and no student named. Publishing any project requires the member's opt-in **and** a staff decision, and either can be withdrawn. **Held: the section is off the page until real projects and real consent exist, and a test asserts its absence.** **Unheld and done 2026-09-14.** The hold said “until real projects and real consent exist” and both now do. Two yeses, `Submission.public_consent_at` and `published_at`, and either can be withdrawn, which removes the work on the next request with nothing to remember to run. Deliberately **not** the community share: §4.12 says an internal feed and a public gallery are different products, and a fourteen-year-old putting work in front of the people in their programme has not agreed to put it in front of the internet. Withdrawing consent clears the staff yes too, because otherwise re-offering silently republishes on a decision made about a different moment. No photograph: the card is a title, a description and a school, because a minor's file lives behind a view that asks who is looking (REQ-M.122) and publishing a picture of a child's project is a further decision nobody has taken. | DONE |
| REQ-M.5g | Partners carry weight | שותפים מרכזיים לעשייה is a section of the page, directly under the hero and above איך זה עובד, showing the partners' own marks rather than a line of small print in the footer. Each mark is drawn at its own optical size, and no caption repeats a name the logo already carries. Room is kept for the partners not yet named. **Moved on 2026-10-09 (SPR-M.56):** the section now follows the stats band rather than sitting between the hero and איך זה עובד, because Litala's screen 1 reads hero, the four stages, the band, and Avi's standing rule is that her order is preferred. Still a section of its own with its own marks, still in the top half of the page. Flagged to Avi as the one place her order and his earlier instruction disagreed, and settled by him the same day: "מה שהיא אומר עדיף." Her order stands. | DONE |
| REQ-M.5f | Public counters | The stats band (students, schools, projects, leaders, ימי שיא) is aggregate only and computed, never typed in by hand. **Held: the band is off the page until something computes it, and a test asserts its absence.** **Unheld and done 2026-09-14.** The hold said “until something computes it”, and something does: members, schools, approved leaders, public ימי שיא and, since SPR-M.35, hours of פרקטיקום, which is the only figure here that measures the thing the charter says the programme produces. `matazim/public.py` counts, drops every zero, and returns nothing at all when there is nothing, so the band cannot claim the programme is bigger than it is and cannot announce that it is empty either. A private יום שיא and an unapproved leader are not figures, held by tests. **Two corrections 2026-09-14.** The band said שעות הדרכה one screen away from a nav item ההדרכות meaning courses; it says שעות פרקטיקום now. And `school_name` fed the counter unnormalised, so a trailing space was a second school on the front page; it is normalised in `StudyClass.save()`, the one door every write goes through, rather than in the view that stripped it and the API that did not. | DONE |

### 5.1a The rest of the front

Litala's nine sections, finished. SPR-M.1 built דף הבית and left the other eight
pointing back at it, which is worse than a missing link: a menu item that
silently reloads the page you are on reads as broken.

| REQ-ID | Title | Expectation | Status |
|---|---|---|---|
| REQ-M.56 | No dead nav | Every item in the menu goes somewhere that says something true. Nothing points at the page it is already on, and nothing pretends a section exists when it does not. | DONE |
| REQ-M.57 | אודות התכנית | What מט״צים is, who it is for, who runs it, and what a member actually does. Open logged out. This is the page a parent reads. | DONE |
| REQ-M.58 | המסלול השנתי | The **five** stages as a path, with what happens at each and roughly when. מתמיינים is included here even though the home page shows four: the teaser sells the journey, this page is the journey. | DONE |
| REQ-M.59 | הקורסים | The training path. Honest about what is open: מבחן הכניסה is real and reachable today, the rest of the track opens as the cohort moves, and the page says so rather than listing courses nobody can start. | DONE |
| REQ-M.60 | The sections that need data say so | בתי הספר, קהילת מט״צים and ימי שיא have no `Leader`, `Post` or `Event` behind them yet. Each gets a real page in our voice explaining what will live there, rather than a dead link or invented content. **Retired 2026-09-14.** ימי שיא became real in SPR-M.31 and קהילת מט״צים in SPR-M.32. בתי הספר stays as written and is not waiting on anything: Avi closed the question on 2026-09-14 (§4.8), a school is an attribute of a leader and never a table, so that page has no model coming. | DONE |

### 5.2 Identity and access

| REQ-ID | Title | Expectation | Status |
|---|---|---|---|
| REQ-M.6 | Own threshold | Register, log in, and log out at `/matazim/` URLs, in the מט״צים shell, writing to the shared `User` table. The word babook appears nowhere on these screens. | DONE |
| REQ-M.7 | Existing account, same door | Someone who already has a babook account signs in with it here and it just works. No second password, no linking step, no visible mention that the account is shared. | DONE |
| REQ-M.8 | Return to intent | Hitting a member page while logged out lands on the מט״צים threshold and returns to the intended page afterwards, newly registered or freshly logged in. One link works for new and existing users alike; no branching is written anywhere. **Done 2026-09-12 in SPR-M.23.** The login view had honoured `request.POST.get("next")` for sprints while no template ever sent it, so the line could never fire and the code read as though the feature worked. Both forms carry it now, and `safe_next` treats it as untrusted: a single leading slash, no backslashes, and inside `/matazim/` or nothing. Two things are refused by that, not one — an open redirect bouncing somebody to an attacker's page with our domain in the referrer, and a way out of the walls into babook, which RULE-1 forbids. | DONE |
| REQ-M.9 | The leader's invite link | Each **leader** carries a rotatable `join_code` powering a link and a QR they hand out. A logged-out visitor gets a landing page naming the leader and their school, not a bare login form: the link gets pasted into WhatsApp groups. Arriving this way attaches the student to that leader with no confirmation step, because the leader gave them the link and the assignment is already their decision. | DONE |
| REQ-M.10 | The open door | Applying without a link means choosing a leader from the list of participating schools; that leader then confirms them onto the roster. Both doors end at `applied`. | DONE |
| REQ-M.72 | An invite is never lost on the way | A link arrives by WhatsApp and gets tapped by someone with no account, or with an account but no entrance test. Neither is an error and neither may drop the invite: the leader's name is carried through registering and through the whole test, shown at each step, and the moment they are eligible the joining is one tap. Losing an invite silently is how a kid ends up in the program attached to nobody. | DONE |
| REQ-M.73 | A leader has somewhere to stand | כניסת מובילים lands a leader on their own page: their invite link and QR to hand out, and the students waiting for them to confirm. The roster proper is a later sprint; without this the open door is a dead end, because nobody can accept anyone. | DONE |
| REQ-M.11 | Member pages gated | **Amended 2026-09-11.** As written this said anything past the public front requires a `Student` row, which the product has since contradicted three times over: REQ-M.65 makes having no leader a normal state, REQ-M.36 puts the entrance test *before* anyone is a student, and REQ-M.85 gives every account its own data screen. The rule that actually holds is narrower and truer: **a screen showing somebody else's data requires a role**, and a screen showing only your own requires only an account. **Done 2026-09-14.** The amended rule is what the product does and now has a test on both halves: every screen about you needs only an account (המסלול שלי, הפרופיל, המידע שלי, העבודות שלי, הפרקטיקום שלי, ההדרכות), and every screen about somebody else needs a role. Closing it also removed a redirect: העבודות שלי used to bounce a member with no leader to המסלול שלי with no word about why, which reads as a broken link rather than a stage that has not opened (REQ-M.77). The copy that explains it was already on the page and almost nobody ever saw it. | DONE |
| REQ-M.65 | Nobody's yet | A student with no leader is a normal state, not an error. They see their own progress, their entrance test, and one clear way forward: ask to join a leader, or wait for the invite link they were promised. The page never reads as though something has gone wrong, because nothing has. | DONE |
| REQ-M.66 | The leader door for someone who is not a leader | כניסת מובילים does not offer a registration form. Leader access is granted by the program team, so the page says that and offers a way to ask. A door labelled for one role must not quietly behave like the other. | DONE |
| REQ-M.46 | Signing in lands you on the main view | Every door ends in the same place: דף הבית, not the personal area. Someone who just signed in wants to see the program, not a form about themselves, and the personal area is one click away in the header whenever they want it. Today password login lands correctly while register and Google do not, which is the sort of inconsistency nobody notices until they use all three. | DONE |
| REQ-M.45 | Google is a door here too | המשך עם Google sits on the login and register screens, as it does on the wider platform, because for a 14-year-old it is the difference between joining and giving up on a password field. The link the page renders stays inside `/matazim/`: it goes to our own URL, which hands off to the provider and brings them back into the prefix. RULE-1 is not bent for it, and the visitor never lands on a babook page. | DONE |
| REQ-M.35 | Entry through this door is recorded | A visitor who arrives at a `/matazim` URL is marked as having come in through מט״צים, and signing in through this app's own button stamps it on their מט״צים profile. It answers "did this person find us here, or are they a babook member who wandered over", which is the only way to read the funnel later. | DONE |
| REQ-M.36 | The joining doors wait for the test | כניסת תלמידים is inactive until the visitor has passed the entrance test, and says why rather than simply refusing. **כניסת מובילים is not gated**: the test measures a teenager's commitment, and a teacher confirming students onto a roster has no reason to model a 3D object (Avi, 2026-09-10). **Amended 2026-10-12 (REQ-M.177, REQ-M.178):** the joining door no longer waits for the test. Joining by a leader's code attaches the person at once, and the test runs beside the road, as the leader chooses. | DONE |
| REQ-M.37 | The returning-user door is never gated | התחברות in the header always works. Without it the gate locks out everyone who already passed and came back, because we only learn that they passed after they sign in. The hero doors are for joining; the header is for returning. | DONE |
| REQ-M.38 | The entrance test has a home | מבחן הכניסה is a real page at its own URL, reachable with no account, and it is what the gated door points at. | DONE |
| REQ-M.69 | One door to the staff area | Program-manager tools live behind a single ניהול entry rather than accumulating one nav item each. Inside it, the target bank and the program-manager list, and whatever comes next. Only program managers see the door, and every page behind it refuses everyone else on its own. | DONE |
| REQ-M.71 | Finding a person, not typing their address | The people picker searches as you type, on **name or email**, so typing נעמ finds נעמי and a fragment of an address finds its owner. Nobody should have to remember an exact email to grant a role. It never matches on fewer than two characters and never returns everyone, so it cannot be used to walk the user table, and it says who is already an admin instead of offering them as if they were not. | DONE |
| REQ-M.70 | Adding a program manager is a screen, not a deploy | An existing program manager can grant and revoke the role from inside מט״צים, by email. Every row says **which kind**: מנהל/ת התוכנית is מט״צים only and is what this screen grants, מנהל/ת מערכת is the whole platform and is neither granted nor removed here. A page about who holds power has to answer what kind of power, or it cannot be read without reading the code. It never creates an account: a typo must not conjure one holding the highest role. Nobody can revoke themselves, because the likeliest way to lose every admin is by accident. This does not weaken REQ-M.68: the rule is that the role is never **self**-served, and a screen you must already be an admin to open is not self-service. | DONE |
| REQ-M.62 | Staff reach the bank from the site | The target bank has a door. *(Narrowed by REQ-M.69: the header carries one ניהול entry and the bank sits one click inside it.)* An entry only program managers see. A screen you have to know the URL for is a screen nobody uses, and it is the same class of mistake as a page that says it is closed. Members and visitors never see the entry, and the page itself still refuses them. | DONE |
| REQ-M.63 | A passed test says so, everywhere | Once someone has passed, every invitation to take the test carries a done mark instead of pretending they have not started: the nav, the hero, and every call to action on the public pages. The profile shows עבר. Nobody should be invited twice to something they finished. | DONE |
| REQ-M.64 | The replay control is for staff only | איפוס הודעת הפתיחה exists so the first-time experience can be tested. It is a tool, not a feature, and a member has no reason to reset a notice they already acknowledged. Staff only, hidden **and** refused, because hiding a button is not access control. | DONE |
| REQ-M.61 | And the door says it is open | The page sets expectations and then gets out of the way: what you will do, **what you need** (a computer, a free Tinkercad account, about an hour), what happens when it does not come out right, and what passing opens. It never says the test is closed while the test is open. Saying "you need a computer" belongs on this first screen, because confirming the applicant has one is part of what this gate is for. | DONE |

### 5.2a First contact

Everything a person meets before they are anyone here.

| REQ-ID | Title | Expectation | Status |
|---|---|---|---|
| REQ-M.39 | Welcome, once | On a first visit the space greets the visitor and states plainly that this is a **prototype**: not an official Intel site, experimental, and carrying no obligation on anyone who uses it. Dismissing it is an explicit acknowledgement, not a stray click on the background. | DONE |
| REQ-M.40 | The acknowledgement is kept | For a signed-in person the acceptance is stored with a timestamp on their מט״צים profile, so we can show who was told and when. A visitor who is not signed in still sees it, and their dismissal survives the visit; it simply cannot be attributed to anyone. | DONE |
| REQ-M.41 | Replay the first time | The profile carries a control that clears the flag so the first-time experience can be walked through again from scratch. Built for testing, and it stays while the site is a prototype. | DONE |

### 5.2b The profile inside the walls

| REQ-ID | Title | Expectation | Status |
|---|---|---|---|
| REQ-M.42 | One identity, a מט״צים view of it | A profile page at a `/matazim/` URL showing only what matters here. Name and the rest of the personal details are the **shared** babook profile, edited here and changed everywhere, because a person has one identity and one name. | DONE |
| REQ-M.43 | Where I stand in the program | The profile shows the student's leader and that leader's school, and whether they are already a certified מט״צ. Where there is no leader yet these read as "not yet assigned" rather than being hidden, so the page is honest about it (REQ-M.65). **Corrected 2026-09-12:** this used to say "until `Membership` exists", and `Membership` was dropped on purpose in §4.8, so it was a condition that could never be met. | DONE |
| REQ-M.44 | Everything I have learned, anywhere | The profile lists every הדרכה the person has done or is doing **anywhere on babook**, completed and in progress, read live from `Enrollment`, `UserVideoProgress` and `CourseCertificate` and never copied (RULE-3). Learning done before מט״צים existed counts, with no backfill step. | DONE |

### 5.2c מבחן הכניסה

The gate, and the first thing anyone actually does here. It selects and it
onboards at once: passing it means you finished a course, produced a real file,
and therefore have a computer to do it on. **The practical requirement is part
of the point, not a side effect** (Avi, 2026-09-10), so the page says so up
front rather than letting a kid discover it at lesson four on a phone.

| REQ-ID | Title | Expectation | Status |
|---|---|---|---|
| REQ-M.47 | The course, inside the walls | The nine lessons of babook's `tinkercad` course render in the מט״צים shell. **Read-only**: we never add a lesson to that course or change its project type, because it is live and its own learners would see it, and because מט״צים does not write babook's content. Same lessons, our chrome, their course untouched. | DONE |
| REQ-M.48 | Video and assignment, nothing else | A lesson shows the player and what to do. The transcript and the written summary are not rendered here. Avi, 2026-09-10: this is a doing course, and a wall of text between a teenager and the task is a reason to stop. | DONE |
| REQ-M.49 | Progress written once | Watching writes to `Enrollment` and `UserVideoProgress` through the shared code path, so it counts everywhere and needs no backfill. No parallel progress table (RULE-3). | DONE |
| REQ-M.50 | The final task is ours | A tenth step with no video: a formal dimensioned drawing, a rotatable 3D view of the same object, and the brief in words for anyone who cannot read a drawing. Owned by מט״צים, so the program can change what it asks for without touching a babook course. | DONE |
| REQ-M.51 | One target, assigned and kept | A member is assigned a target the first time they reach the task, and that is the one they are measured against. Shopping for an easier object is not possible. A retry draws a fresh target, which is what makes a downloaded model useless: nothing on the internet matches an object we invented. | DONE |
| REQ-M.52 | Upload and measure | STL upload with a size cap, measured against the assigned target on the five tessellation-proof measures. Tolerances live in config and are deliberately generous: the bar is "you clearly built the thing we showed you", never "you were precise". | DONE |
| REQ-M.53 | No machine rejection | The automatic verdict is **עבר** or **עוד לא**, never נדחה. A miss names the actual number ("הגובה שלך 43 במקום 40") and offers the way back into Tinkercad. Retries are unlimited and are read as commitment, not as a blemish. Every rejection in this program is made by a person. | DONE |
| REQ-M.54 | Passing opens the door | A pass stamps `entrance_test_passed_at` and כניסת תלמידים unlocks. The course certificate is theirs either way, so someone who never passes has still learned Tinkercad and has something to show for it. | DONE |
| REQ-M.55 | Staff curate the bank | Program managers see all targets, each with its drawing and its 3D view, and can retire any that are too hard. A retired target is never assigned again, and retiring one never breaks an attempt already measured against it. Litala and Avi decide what a 14-year-old should be asked to build; the generator only proposes. | DONE |

### 5.3 Learning inside the walls

| REQ-ID | Title | Expectation | Status |
|---|---|---|---|
| REQ-M.12 | המסלול שלי | The member's path drawn as an ordered run of typed milestones, each with a status word and a date, the current one badged המשימה הנוכחית, and above it live cards saying where they are and what is next. **This screen is the product**, and it is the only role in this system that still has no screen of its own: REQ-M.5a is its acceptance test. **Narrowed 2026-09-11** to what can truthfully be shown today. Submissions (REQ-M.19), ימי שיא (REQ-M.27) and feedback have no models, so the cards promising "the next submission due", "the next יום שיא" and "any new feedback" are deferred rather than faked; an empty card that will never fill is worse than no card. What ships is the path, the required track with its lessons, the three certification conditions seen from the member's own side, and their leader. | DONE |
| REQ-M.12a | Stage-grouped, gated courses | **Superseded in part, 2026-09-11.** This came from Litala's prototype and assumes a five-stage catalogue with padlocks. REQ-M.76 replaced that with something much smaller that Avi actually specified: the required track is `scratch` and `scratch-advanced`, and everything else is encouraged rather than gated. So there is no stage to be locked out of and no advance rule to state. What survives is the principle underneath: *a lock is never a dead end without a reason next to it*, which REQ-M.77 now carries on the certification screen. Revisit only if the catalogue grows stages. | HELD |
| REQ-M.12b | Course cards carry state | Every card shows a progress ring, a status word, and an action that matches the state: התחל, המשך, צפה שוב. **Done 2026-09-14, and it closed a live contradiction rather than adding a feature.** ההדרכות still said “the rest of the track opens later” long after REQ-M.76 settled that the required track is `scratch` and `scratch-advanced` and made both playable inside our own walls: a member clicking it was told nothing was open while המסלול שלי showed them two courses they were meant to be doing. Each screen was internally consistent and each had passing tests, so only reading them side by side as one person found it. Now two readers get two pages: a visitor gets what the programme teaches, a member gets their own track with a percentage, a status word and an action that matches the state. Read live from the shared progress tables (RULE-3). `test_the_two_screens_agree_about_the_track` asserts agreement rather than either screen's content, because the failure was never in one of them. | DONE |
| REQ-M.13 | Lessons render in the shell | Opening a lesson keeps the member inside `/matazim/`, in the מט״צים chrome. Video, text, quizzes and practice cells work as they do on babook, because they are the same components, not copies. | DONE |
| REQ-M.14 | Progress written once | Watching and completing writes to `UserVideoProgress`, `Enrollment` and `CourseCertificate` exactly as babook does, through the same code path. No parallel progress table, no divergence. | DONE |
| REQ-M.74 | Progress read once, too | REQ-M.14 keeps writing honest; this keeps reading honest. A roster shows many students at once, which is the inverse shape of babook's own screens and the exact place a second, subtly different definition of "done" gets invented. The cohort reader answers with the same rule babook's `_catalog_progress` uses, and a test asserts the two agree for the same person on the same course. If they ever disagree, one of them is lying to a leader about a teenager. | DONE |
| REQ-M.75 | Everything works on a phone | Avi, 2026-09-10: "make sure everything we develop is adaptive to phone." This is a standing rule over every screen in this product, not a task in one sprint. No horizontal overflow at 390px and no tap target under 24px, enforced by a real browser on every page rather than by looking once. **Measured against `documentElement.clientWidth`, never `window.innerWidth` (2026-09-12).** The check compared against `innerWidth` inside a mobile-emulated context, and Chromium grows the layout viewport to fit content that does not fit: on the program manager's team screen `innerWidth` became 501 in a 390px window, so the comparison was 501 against 501 and the guard passed by construction. The page really was 500px wide, which is real sideways scrolling for a real person. A guard that cannot fail is worse than no guard, because it is also a claim. A phone is the default screen for a ninth-grader, so a break here is not a degraded experience, it is the experience. | DONE |
| REQ-M.76 | What makes a מט״צ | Three things, and all three are required. One: the entrance test is passed (`MemberProfile.entrance_test_passed_at`). Two: babook has issued a `CourseCertificate` for **both** `scratch` and `scratch-advanced`. Three: their leader has approved them by hand. The first two are facts babook already owns and מט״צים only reads, so nothing here re-implements what a certificate means (RULE-3). A student may complete any number of further courses and that is encouraged, but nothing substitutes for the two. **Amended 2026-10-12 (REQ-M.178):** condition one applies only when the student's leader requires the test. For a leader who does not, it is waived, and a pass is still recorded and shown. | DONE |
| REQ-M.77 | The gate is a gate, not advice | A leader **cannot** certify a student who has not met the two automatic prerequisites. The action is absent, not merely discouraged, and the server refuses it independently of what the page offered, because a button that is only hidden is a button that gets posted anyway. The screen states which of the three is outstanding and links to it, so an ineligible student is an explained state rather than a missing button. | DONE |
| REQ-M.78 | The judgment is human | Meeting the prerequisites earns a student the right to be considered, never the status itself. The leader who has taught them decides, and the system never promotes anyone automatically on the strength of a certificate count. This is the opposite of the entrance test, where the machine's check is advice and there is no machine rejection; here the machine's check is binding and only the machine's *refusal* is final. Certification records who granted it and when, and is revocable by the same hand. | DONE |
| REQ-M.15 | Reads, never writes program state onto learning | Training figures shown anywhere in מט״צים are live queries. Nothing is copied, mirrored, or cached into program tables. **Met since SPR-M.8 and M.9:** `matazim/progress.py` only reads, and `certification.eligibility` is recomputed on every call rather than stored, so revoking a certificate makes somebody ineligible again with nothing to run. Certification itself writes `Student.status`, which is a record of a human decision and not a mirrored training figure. | DONE |

### 5.4 The funnel

| REQ-ID | Title | Expectation | Status |
|---|---|---|---|
| REQ-M.16 | Apply | Three questions only (grade, why, what have you built). The application is not what assesses them, the entrance test is, so every extra field is only a teenager who does not finish the form. Creates a `Student` row at `applied` plus an `Application`. **Was marked DONE and was not, fixed 2026-09-12 in SPR-M.23:** there had never been such a table, so the form required the grade and the motivation, validated them, and discarded all three answers, and the leader deciding whether to accept that person saw a name and an email. Found by signing a fake person up through the real forms and then searching every text column in the database for the sentence they had typed. Now a row per asking rather than per person, because somebody turned down can ask again and whether they have asked before is what a leader most wants to know; shown on the screen where the leader says yes; and included in that child's own data export, because their words about themselves are among the most personal things here. | DONE |
| REQ-M.17 | Entrance test | A Tinkercad replication task measuring commitment, not skill: the candidate reproduces a given model and uploads it, and the geometry is checked automatically. Retryable, and there is no machine rejection, only "not yet". **Amended 2026-09-11, because the original named a reviewer who cannot exist.** It said a school leader reviews the attempt and decides, but REQ-M.36 requires the test to be passed *before* anyone can join a leader: at the moment of review the candidate has no leader, so there is nobody to do it. The gate is therefore the automatic check, which never rejects and only ever says "not yet". The human judgement is real but downstream: once a student joins, their leader can open the attempt and its measurements (REQ-M.80) and is under no obligation to accept them or, later, to certify them (REQ-M.78). This was carried as a known deviation since SPR-M.3; it was a contradiction rather than a deviation. | DONE |
| REQ-M.18 | Acceptance by hand | **Corrected 2026-09-12.** This said the program manager moves `applied` to `in_training`, and contradicted REQ-M.10, which says the leader confirms, and the code, which has done it the leader's way since SPR-M.6. The actor is the **leader**: they see who asked for them, and `leader_confirm` scopes the write so the queryset cannot reach somebody who asked a different leader. The program manager's part is owning the leader (REQ-M.88), not approving each child. Selectivity is still the product; it just belongs to the person who will teach them. | DONE |
| REQ-M.19 | Submissions and feedback | The יוצרים stage: the member uploads a deliverable, their מוביל sees it, approves or returns it, and **writes feedback the member can read**. The feedback is the interaction that matters here, not the approve flag. **Specified 2026-09-13.** Until this exists a leader can accept a student, look at a roster and certify them, which is administration rather than mentoring, and the product is a completion tracker with a 3D test on the front. A submission is a file, a link, or both, with a sentence about it. It moves the student to יוצרים (REQ-M.74 logs it). It does **not** gate certification: that is the entrance test plus two הדרכות plus a leader's approval, and Avi settled it. **Done 2026-09-13.** A submission is a title, some words, and a file or a link or both; it moves the student to יוצרים and logs it, and it does not touch the certification rule. | DONE |
| REQ-M.122 | A submission is somebody's work, kept like one | Same rule as the entrance test and for the same reason (REQ-M.80, §4.10 P2): the file lives outside `MEDIA_ROOT`, under a random name, and reaches a browser only through a view that asks who is looking. School work is named after the pupil roughly always, so a path built from the original filename is a minor's full name in a guessable URL. Four people may open one: the member, their leader, that leader's program manager, and root. Everyone else gets a 404 rather than a 403, because confirming a submission exists is itself something a stranger has no business learning. **Done 2026-09-13**, reusing the entrance-test machinery rather than writing a second one. Four people may open a file and everybody else gets a 404. | DONE |
| REQ-M.123 | Feedback is written to be read, and is | A leader returning work writes a sentence to the member, and the member sees it on their own screen, in full, attributed and dated. A return with no words is refused: "returned" on its own tells a fourteen-year-old they failed and not what to change, which is the opposite of what this stage is for. Approving may carry words too and does not have to. **Done 2026-09-13.** The refusal lives in the view rather than in a placeholder, because a template cannot refuse anything. Verified by allowing a wordless return on purpose and watching the test fail. | DONE |
| REQ-M.124 | Work waiting on a leader is visible without looking for it | The leader's own screen carries a standing count of submissions waiting for their feedback, the same shape as the candidates waiting for approval and REQ-M.87's overdue count. A queue nobody is told about is a queue that grows: the member is waiting on a person, and nothing else in the product will tell that person. **Done 2026-09-13.** Above the joining requests on the leader's own screen, because somebody is waiting on a sentence from them. | DONE |
| REQ-M.125 | Sending work back is not the end of it | A returned submission can be answered with a new version, and the thread keeps both, so the member reads what was said and the leader sees what changed. Each version is its own row: a resubmission that overwrote the first would destroy the evidence the feedback was about. **Done 2026-09-13.** A new version names the one it answers, and the returned original keeps its status and its feedback. | DONE |
| REQ-M.126 | The trainings are babook's; the experience is מט״צים's | Avi, 2026-09-13: "I want the trainings based on babook infrastructure but the views are matazim dedicated. It's a matazim experience." Structurally this already holds — RULE-3 keeps one version of the truth about learning, RULE-1 keeps a member inside the walls, and `learn_views` renders babook's courses in our own chrome while writing progress through babook's own endpoint. **The condition attached to it, found 2026-09-13:** the completion rule reads babook's content flags, and מט״צים's lesson page renders only the video. A lesson needs `quiz_passed` if it carries a quiz marked `requires_correct`, or a reflection prompt on a certificate-issuing course, and מט״צים shows neither. The three courses in the track have neither today, so a member who watches is credited. The day a babook author adds a quiz to `scratch` — an ordinary thing to do — every מט״צים member silently stops completing that course with nothing on screen to do about it, because the progress bar just stops moving. A smoke test now fails the moment the track gains anything the player cannot show. The fix when it fires is to render it in our own chrome, never to relax the rule: the rule is babook's and there is one of it. | DONE |
| REQ-M.20 | Certification and certificate | Only program staff grant מדריך status, and doing so produces a printable certificate. It unlocks nothing technical and credits everything already done, retroactively. | DONE |
| REQ-M.21 | Every transition logged | `StatusLog` records who, when, from, to, and note. Append-only. Revocation is a transition like any other. **Built SPR-M.18 with one door:** `history.set_status` writes the field and the log in the same call, which is the only arrangement where the two cannot disagree, and a guard fails if any module outside it assigns to `.status` again. Shown on the student's page, because a log nobody can see answers nobody's question. | DONE |
| REQ-M.31 | The student chooses their מוביל | From the brief: a student picks the leader who will review their work. With `School` gone this is one relation rather than two, `Student.leader`, which is both who sees them and who reads their submissions. Simpler, and it still answers Litala's ask exactly. **Split 2026-09-12:** choosing shipped with the open door (REQ-M.10) and this is done; swapping never did, and one status cannot be true for both, so it is REQ-M.98 now. | DONE |
| REQ-M.98 | A leader can be swapped | A student moves from one leader to another and the move is logged like every other transition (REQ-M.74). It is not rare: a teacher leaves, a child changes school, a pairing does not work. **Done 2026-09-12.** `record_leader_change` writes the field and the log together, the same arrangement as `set_status` and for the same reason: by hand in Django's admin writes the field with no log, which §4.7 forbids. `StatusLog` carries `from_leader` and `to_leader` so a move is a first-class line in the timeline rather than a note, and the status is deliberately untouched, because moving somebody is neither progress nor regress. Both ends are read through the program manager's own scope, so a student cannot cross institutions in either direction. | DONE |
| REQ-M.32 | פרקטיקום | The מדריכים stage, the actual teaching, is visible to the member, to their מוביל, and to program staff: what they are running, when, and how far through. It is both a course stage (there are courses that prepare for it) and a tracked activity. Recorded as the מט״צ's own declared activity, never as data about the children (REQ-M.29). **Done 2026-09-14.** `TeachingSession`: what they taught, when, for how long, how many were there, and the two questions worth asking a teenager who has just taught, which are what a leader actually reads. **Counts, never names** (REQ-M.29): `learners` is an integer and there is no field beside it a name could go into, which is that requirement expressed as a schema rather than as a rule somebody remembers. The residual risk is prose, so the form says so where somebody is about to type, the same way the request box does. Declared rather than verified, because verifying attendance would mean a record about the children. Cancelled rather than deleted, because a session that was planned and fell through is worth more to a leader than a gap. The count is on המסלול שלי and the sessions are on the leader's page for the person who signs the certificate. **Not added to the certification gate**: REQ-M.78's two automatic conditions are unchanged, because adding a third would refuse every certification in flight, and that is Avi's call rather than a side effect of building the model. | DONE |
| REQ-M.33 | Notifications | A bell in the header, and the events that feed it: feedback received, a submission approved or returned, a leader accepting you, certification, and later a deadline or a יום שיא. A new piece of feedback surfaces without the member going looking for it. **Specified 2026-09-13.** Built now that there is something worth ringing about: before SPR-M.28 the only events were joining and certification, and a bell for two lifetime events is furniture. A notification is a **pointer, not a record**: the truth is the submission and the feedback, and this only says where to look, so losing one loses nothing. **Done 2026-09-13.** Feedback, a submission returned or approved, work arriving for a leader, a leader accepting somebody, and certification. The deadline and יום שיא events wait on REQ-M.34 and M.27, which have nothing to announce yet. | DONE |
| REQ-M.127 | מט״צים's bell is מט״צים's | The shared engine has a `Notification` table and מט״צים does not write to it. Not a RULE-3 question — notifications are not learning — but a separation one: that table feeds the other product's own bell and its own chrome, so a מט״צים event landing there would put this product inside theirs, which is the mirror image of what RULE-1 forbids. **The cost is named rather than hidden:** somebody who uses both products has two bells. For a ninth-grader in this programme that is close to theoretical, and the alternative is our screens appearing in a product we do not control. **Done 2026-09-13**, and held by a test that counts the other product's rows before and after. | DONE |
| REQ-M.128 | A notification is never the only telling | Every event that raises one also shows on the screen it belongs to: feedback on העבודות שלי, waiting work on the leader's own page, a new leader on המסלול שלי. A product where something is only discoverable through a bell is a product that breaks for anybody who dismissed one, and bells are dismissed by accident constantly. **Done 2026-09-13.** Held by a test that reads each screen with the bell untouched, because this is the rule that decays the first time somebody adds an event in a hurry. | DONE |
| REQ-M.34 | Deadlines and the calendar | Milestones and events carry dates, the personal area shows what is close, and לוח הזמנים shows the whole year. **Split 2026-09-13:** the calendar half is REQ-M.129 and M.130 and is built. The *deadline* half is not, and is honestly harder than it looks — "a deadline is approaching" is a thing nobody does, so it needs something that runs on a timer, and this product has exactly one rule about unattended jobs (REQ-M.87: the machine proposes, a person decides). Announcing an event rings the bell today; reminding somebody it is tomorrow needs a scheduler and a decision from Avi about what may run unattended. **Closed 2026-09-14, and the decision it was waiting on is recorded here.** The rule it looked like it broke is REQ-M.87, and reading that closely is the whole answer: “the machine proposes, a person decides” was written about *deletion*, because deletion is the one action in this product where a bug is irreversible. A reminder creates nothing a person did not already decide, destroys nothing, and its worst failure is a duplicate bell. So reminders may run unattended and purges still may not, and the two are different shapes rather than the same rule applied inconsistently. `matazim/reminders.py`, a daily GitHub Action posting to `/matazim/internal/remind/` with the existing trigger token, and `Event.reminded_at` as the guard: a member told twice about one day stops reading the bell, and the bell is how they hear about everything else. | DONE |

### 5.5 Program managers and leaders

| REQ-ID | Title | Expectation | Status |
|---|---|---|---|
| REQ-M.22 | Scope is the data | A leader sees exactly their own students, and this is a property of the `Student.leader` FK rather than a rule anyone remembers: the query cannot reach anyone else's. **Amended 2026-09-11 by REQ-M.88:** a program manager does *not* see everyone, only their own leaders and those leaders' students. Root crosses every world. Two functions answer this for every screen (§4.4a). | DONE |
| REQ-M.23 | Roster | Leaders confirm students onto their roster, sort them into classes, and see each one's stage and training progress. Nothing about any child they teach, ever (REQ-M.29). | DONE |
| REQ-M.24 | Cohort view and reporting | A program manager sees the funnel by stage and by leader **within their own world** (REQ-M.88), grouped by `school_name` for the school-level report Litala's brief asks for, and can export it. Root sees it across worlds. | DONE |
| REQ-M.25 | Leader management | Assign a leader, rotate their join code, deactivate them. Program managers only, and it is the thing the role exists to do. **Widened by REQ-M.90 to M.93:** assigning is now three doors (search, personal invite, open invite) and every one of them ends at a person pressing approve. | DONE |
| REQ-M.67 | Deactivating a leader destroys nothing | A deactivated leader stops appearing in the join list, stops taking new students, and loses the leader view. Their existing students keep pointing at them, so no roster is lost and no history disappears; an admin moves them deliberately. Same principle as retiring a target. | DONE |
| REQ-M.88 | A leader belongs to a program manager | `Leader.program_manager` is who owns them, and it is what makes two institutions two worlds rather than one shared list. A program manager sees their own leaders and those leaders' students; another program manager's are not merely hidden but unreachable, because the queryset never contained them. Root crosses every world. Supersedes the old "admins see everyone". | DONE |
| REQ-M.89 | The program manager has a standing door | Leader management is a named entry she sees on every page, not a tool buried one click inside ניהול. It is the thing her role exists to do, and REQ-M.62 already taught us that a screen you must know the URL for is a screen nobody uses. | DONE |
| REQ-M.90 | Assigning someone who already has an account | Free-text search over name, email, or a fragment of either. She clicks a person and approves them, and that approval is the whole act: no form, no second step. They are emailed that they are now a leader, under whom, and where to go next. A role granted in silence is a role nobody knows they have. | DONE |
| REQ-M.91 | A personal invite for someone with no account | One token, three artefacts: a link, a QR, and an optional email if she has an address. She labels it with who it is for, and **the label is a label**: she may be wrong, and the real name arrives when they register. **Single use** — it may be forwarded, which is tolerated, but the first registration spends it and the link dies. | DONE |
| REQ-M.92 | An open invite for a whole staff room | The same three artefacts with nobody named, reusable by design. Precisely because anyone holding it could use it, it confers nothing: whoever registers through it becomes a **candidate**. | DONE |
| REQ-M.93 | Approval is always a person | A candidate has no students, no roster and no leader view. They wait in the program manager's list marked as waiting, and she presses approve, the same act as approving someone found by search. Same shape as REQ-M.78 and REQ-M.87: the machine proposes and refuses, a person grants. An unapproved `Leader` row must grant nothing, or a candidate has a roster before anyone said yes. | DONE |
| REQ-M.94 | The leader list reads in one line | Her leaders, one line each, light enough to scan: name, school, how many students, how many certified, and whether anything is waiting on her. Enough to answer "who needs me today" without opening anything. Candidates sit in the same list, marked, because a separate screen for them is a screen she forgets to visit. | DONE |
| REQ-M.95 | One leader, in full | That leader's details and statistics, and their students listed underneath. Not a second roster: the leader's own roster screen from SPR-M.8, read through the program manager's scope, because a duplicate is a thing that drifts. A student detail page hangs off it, defined later. | DONE |
| REQ-M.96 | The screens are readable | Text meets WCAG 2.1 AA contrast against the ground it is painted on: 4.5:1 for body text, 3:1 once it is large. Measured on every screen by the contract, not judged by eye, because nothing here looked broken while fifteen pieces of text sat under the line — including the grey carrying most of the explanatory copy in the product, the ✓ that means "you passed", and the front page's own headline. Brand colour stays brand colour where it is an object; where it is a word somebody has to read, it uses the text-weight token. | DONE |
| REQ-M.97 | A count is a disclosure | Every number a staff screen shows is read through the scope functions in `access.py`, never off a bare manager. ניהול reported `Student.objects.count()` — the whole installation — so a program manager's own dashboard was telling her how many children another institution had. Nothing linked to them and nothing named them, which is why it survived: a count does not look like a leak. §4.4 governs aggregates exactly as it governs lists. | DONE |
| REQ-M.99 | A candidate knows they are waiting | Somebody who registered through an open invite (REQ-M.92) is a candidate, and REQ-M.93 makes that a real state with a real row. They must be told: who they are waiting on, that the invitation was received, and that nothing is required of them. Today כניסת מובילים tells them "already invited? sign in" while they are signed in, and האזור האישי shows them a parental-consent panel and an entrance-test status. From their side, registering through the invitation appears to have done nothing at all. `access.candidate_of()` already exists; the screens do not use it. **Done 2026-09-12.** כניסת מובילים names who they are waiting on and says nothing is required of them; האזור האישי carries the same, and their menu is two items because that is all they need. The nav entry is ההרשאה שלי. | DONE |
| REQ-M.100 | האזור האישי belongs to whoever is reading it | One screen, four different people. A leader with four students is told her own leader is unassigned, that she has not joined the programme, that she has not sat the entrance test, and is shown a consent panel written for a fourteen-year-old's parent. A candidate sees the same. Each role sees their own standing and their own way onward: a member their programme and their track, a leader their area and their students, a candidate what they are waiting for, a program manager their team. Nothing built for another role. **Done 2026-09-12.** The learner panels are gated on `_is_member`, a leader gets their own standing and a way into their area, a candidate gets what they are waiting for, and the subtitle promises only what that reader is shown. `_is_member` is deliberately one function: this view briefly had a second copy of the same question that forgot about staff, and because a view's context wins over `shell()`'s, נעמי carried a pupil's menu on this page and the right one everywhere else. | DONE |
| REQ-M.101 | The menu is the role's menu | Completes REQ-M.5b, which has promised two navs since SPR-M.1. A signed-in member carries nine items of which two are theirs; the rest is recruitment copy aimed at somebody who has not joined. A leader and a program manager both carry המסלול שלי, which is a pupil's screen, and §4.9 is explicit that a leader is not a mataz. The public sections stay reachable, because leaving the programme's own pages unreadable to the people in it would be its own mistake, but they stop being the first thing every member reads on every page. **Done 2026-09-12.** Nine items became six for every signed-in role, and every one of the six is theirs. A leader no longer carries המסלול שלי, a program manager gets המחזור promoted out of a grey one-line link, and a candidate carries two items. The sections that left the menu moved to the footer, which is on every page: trimming without that orphaned בתי הספר and המסלול השנתי for every signed-in role, caught by the reachability test on the first run after the change. | DONE |
| REQ-M.102 | Need to know, as a property of every screen | Avi, 2026-09-12: "hide everything this role does not need to see. Make everything on a need-to-know basis." §4.4a governs what a role may *reach*; this governs what a role is *shown*. The two are different failures: reaching another institution's data is a breach, and being shown a panel written for somebody else is a product that does not know who is reading it. Both are answered the same way, by the screen asking the role rather than assuming the most common one. A field a role has no use for is not neutral clutter; on a page about a child it is an invitation to enter something nobody needed. **Done 2026-09-12** for the screens that existed, and standing from here on. Held by `tests/test_role_journeys.py`, which checks both directions: that each role can click its way to everything it needs, and that its menu carries nothing it has no use for. | DONE |
| REQ-M.103 | The teachers' door has a door | כניסת מובילים is linked from no page in the product: not the home page, not אודות, not בתי הספר, not the login or register screens. A teacher told "go to the site and come in as a leader" has to be sent a URL. The comment in `base.html` still describes the home-page door as though it exists, so this link was there once and was lost. **Done 2026-09-12.** In the visitor menu and in the footer of every page. | DONE |
| REQ-M.104 | The entrance task does not depend on the teaching | The "למשימה" button sits inside `{% if lessons %}` in the lessons screen, and the lessons are babook's `tinkercad` course. If that course is unpublished or missing, a candidate reads "השיעורים ייפתחו כאן בקרוב" and the entrance test becomes unreachable, although the task itself works. Nothing in the deploy guarantees `tinkercad`: it is not in `load_course_from_manifest`'s slug list, and `seed_matazim` only reads it. The test is the gate to the whole programme (REQ-M.36), so it cannot hang off content this product does not own and must not write (REQ-M.47). **Done 2026-09-12.** The task panel moved outside `{% if lessons %}`, and the missing-lessons state says the teaching did not load rather than that it is coming soon. | DONE |
| REQ-M.114 | Only root hands out the program-manager role | The screen that grants and revokes it is `is_superuser` and nothing else. It was gated on `is_program_manager`, which meant the screen handing out the highest role in the product was open to everyone who already held it: the role could replicate itself, across institutions, and §4.4 would not have caught it because tenancy scopes leaders and students rather than roles. Avi asked for "a view just for me to assign program managers", which is the same conclusion from the product side, so both agree. The search picker stays (REQ-M.71), because nobody should have to remember an exact address to grant a role, and `staff_user_search` keeps its program-manager gate since two other screens use it to find leaders. The `MATAZIM_PROGRAM_MANAGERS` bootstrap stays too: a screen cannot make the first one. | DONE |
| REQ-M.68 | Who is a program manager | Program-manager rights are granted here and seeded in production, never self-served: there is no screen that makes someone a program manager, because the first one could never use it. Two ways in, and both need someone who already has the keys: `manage.py matazim_admins` reads `MATAZIM_ADMINS` on every deploy, and Django's admin, which only a site superuser can reach, allows flipping it by hand. Django's admin is babook's plumbing and is not a מט״צים surface, so nothing is bent by it being the escape hatch. | DONE |

### 5.6 Community and recognition

| REQ-ID | Title | Expectation | Status |
|---|---|---|---|
| REQ-M.26 | Cohort feed | Announcements and posts, inside the walls. **Specified 2026-09-14, §4.12.** One stream carrying three kinds of row: an announcement from the program manager, a member's own post, and a piece of approved work its maker chose to share. Scoped to the institution like everything else (§4.4), written by members, leaders and the program manager but not by candidates, and never shown to a visitor. **Done 2026-09-14.** One URL serves two screens: whoever belongs to an institution gets the feed, everybody else gets the page about the community. | DONE |
| REQ-M.131 | A post is moderated on the way in and taken down by a person | Text passes `app.safety.text_relevance_ok` before it is stored, which is §2.1's shared engine and not a second copy. That call fails open by design, so it is a filter and not a guarantee, and the real guard is the program manager's take-down. Taking down is a state with a reason attached, never a deletion: a post that vanishes teaches its writer nothing, and a writer who cannot tell whether they were moderated or glitched learns to distrust the room. **Done 2026-09-14.** The moderation call is wrapped whole rather than just its import, because "it handles its own errors" is a property of somebody else's file and the cost of being wrong about it is a member losing what they wrote. A take-down carries a reason, the reason is shown to the writer, and it can be undone: a judgement can be a mistake, and `docs/building_an_app.md` asks whether a mistake is fixable without /admin/. | DONE |
| REQ-M.132 | Sharing approved work is a separate act from making it | A member may put a submission their leader approved into the feed, and may take it back out. Only approved work, because the feed is not a place to be seen failing, and only by its maker, because §4.10 says whose decision that is. Nothing is shared automatically by being approved. **Done 2026-09-14.** The picker offers only approved work of the reader's own that is not already in the feed, and the share is withdrawable. Withdrawing deletes the post and never the submission: taking a share back is not unmaking the thing. | DONE |
| REQ-M.133 | The public page shows no rows | קהילת מט״צים replaces its SPR-M.1 placeholder with a real page about what the community is, and shows no posts at all. An internal feed and a consented public gallery are different products (REQ-M.30a), and building the first must not quietly open the second. **Done 2026-09-14.** Replaces the SPR-M.1 placeholder. A test reads the public page for a member's post and a member's name. | DONE |
| REQ-M.134 | The community has a REST API | `docs/building_an_app.md` Rule 6: full DRF CRUD over this module's models, documented, with the screens built on it rather than beside it. The rest of מט״צים predates the rule and has no API, which is a recorded gap; this module is where the pattern starts. The API answers to the same `visible_posts` queryset the screens use, so there is one scope and not two. **Done 2026-09-14.** `matazim/api.py` and `matazim/serializers.py`, one `ModelViewSet` on `readable_posts`, with `hide` and `show` as actions because a take-down is not a delete. Author and institution are read-only and set server-side, and tests try to set both from a client. | DONE |
| REQ-M.27 | ימי שיא | Program events with dates, locations, and which leaders or classes they are for. **Specified 2026-09-13.** נעמי writes them; they belong to her world like everything else (§4.4), so a member sees her institution's events and never another's. An event is for everybody in the programme, or for named leaders, or for named classes — a day for one school's ninth-graders should not appear on every member's screen as though they were invited. Announcing one rings the bell (REQ-M.33). **Done 2026-09-13.** Written by a program manager, aimed at everybody or at named leaders, announced through the bell, and cancelled rather than deleted because somebody arranged their week around it. | DONE |
| REQ-M.129 | The public page shows the year, and names nobody | ימי שיא is one of the eight public sections and has been a placeholder since SPR-M.1. It shows what is coming: the date, the title, the place, and nothing about who is attending. §4.10 and REQ-M.30a govern it — a public page about a programme for fourteen-year-olds names a school at most, and only events marked for showing publicly appear at all, because "when and where our children gather" is not a thing to publish by default. **Done 2026-09-13.** Replaces the SPR-M.1 placeholder. Only ticked events, never cancelled ones, and a test reads the page for a member's and a leader's name. | DONE |
| REQ-M.130 | What is close is on the screen a member already opens | REQ-M.34's first half. המסלול שלי carries the next thing coming, because a calendar somebody has to remember to visit is a calendar that tells nobody anything. The whole year lives on its own page for when they want it. **Done 2026-09-13.** The next two on המסלול שלי, the year on /matazim/calendar/ with what has already happened underneath. | DONE |
| REQ-M.28 | The status is visible | Certification shows inside מט״צים and on anything printed or presented. Whether it also shows on public babook surfaces is Q4 below, still open. | DONE |

### 5.6a What Avi found by using it

Four corrections from 2026-09-14, all of them from signing in and out of the
live site rather than from a review. Kept as their own section because they are
not a feature: they are the product disagreeing with the person who runs it.

| REQ-ID | Title | Expectation | Status |
|---|---|---|---|
| REQ-M.135 | The guardian-consent gate is switched off, and nothing behind it is removed | Avi: "when sign up, don't force the parents agreement for now. We will enable this later. Just have all infrastructure for this but for the development of the site ignore it. Maybe flag it as off." So `MATAZIM_REQUIRE_GUARDIAN_CONSENT` defaults to false, on this machine and on Render alike, because Avi reviews in production and a flag that differs between them means the thing he is looking at is not the thing that was built. What is off is the gate and only the gate: the birth year is still asked, the guardian fields are still collected and stored, `record_guardian_consent` still records who said so, and the policy still describes the processing. REQ-M.84's tests all survive and turn the flag on explicitly, because the day this is switched back on it is a safeguard for fourteen-year-olds being switched back on, and something has to say whether it still works. **Done 2026-09-14.** One environment variable, and a test that fails if the machinery behind it is deleted while nobody is watching. | DONE |
| REQ-M.136 | Whoever is signed in is named at the top | Avi: "when a user is connected marked at the top [name]." The header said האזור האישי, which is true of everybody and therefore says nothing about which account the reader is in. That matters most for the people who hold more than one, which is exactly the people building and testing this. **Done 2026-09-14.** The display name, capped and clipped so a long one cannot push the bell and the exit off a 390px screen, with האזור האישי kept as the fallback so a person with no name does not get a door with nothing written on it. | DONE |
| REQ-M.137 | Granting the program-manager role is itself the approval | Avi: "If I assign a leader as a program manager, no need to wait for me to approve it. It's approved." The symptom was worse than untidy. `leader_of()` refuses an unapproved row (REQ-M.93), so a teacher who was made a program manager while her leader row was still pending held the highest role in the product and simultaneously could not reach her own students, while being shown ההרשאה שלי, the screen that tells a candidate they are waiting on a decision the granter had already made. **Done 2026-09-14.** `matazim/roles.py`, used by both the screen (REQ-M.114) and the `matazim_admins` bootstrap, so the two ways of granting one role cannot drift. It never creates a `Leader`, because a program manager is not a leader (§4.9); it never re-stamps an existing approval, because that date is the record of when a person was actually let in; and revoking the role deliberately does not un-approve anybody, because cutting a teacher off from students mid-year over a different decision is a surprise nobody asked for. | DONE |
| REQ-M.138 | The prototype notice belongs to people who are inside | Avi: "the initial message pops out when I sign out. Don't want this. Only after login for the first time." It hung off a session flag for anonymous visitors, so signing out started a fresh session and the notice returned to somebody who had read and dismissed it minutes earlier. It also put a prototype warning in front of every stranger reading the recruitment pages, which is the wrong first thing to say to somebody deciding whether to join. **Done 2026-09-14.** Signed-in only, stored on the profile, shown once. The session flag and the acceptance-carried-across-registration path went with it rather than being left as code with no reader: nobody can accept the notice while signed out any more, so the carry-over could never fire. | DONE |

### 5.6b The methodology retrofit

Avi, 2026-09-14: "I need us to pause and stick to the principles there. I.e.
have a model document and have DRF and CRUD for all app models."

מט״צים was built over thirty-three sprints before `docs/building_an_app.md`
existed, so two of its standing rules had never been applied here. Feature work
stopped until they were.

| REQ-ID | Title | Expectation | Status |
|---|---|---|---|
| REQ-M.139 | A REST API over every model | Rule 6: full documented DRF CRUD per model, and the screens built on the API rather than beside it. Eighteen models, eighteen viewsets, registered from `api.ROUTES` so that adding a model and forgetting its endpoint is something a test can notice. **Every queryset comes from `access.py`**, which is the property the whole thing turns on: an API that derived its own scope would be a second answer to "who may see this", free to drift from the one the screens use, and invisible until somebody reads another institution's child's words. Some verbs are refused, and each refusal is a requirement this product already had rather than a gap: append-only tables, a certificate issued rather than POSTed, a retry that is a new row, and her words being hers. `docs/matazim/data_model.md` §5 lists every refusal in one table. **Done 2026-09-14.** Held by a sweep that builds two complete institutions and asks all eighteen endpoints for everything from inside one of them. | DONE |
| REQ-M.140 | A data-model document, separate from this spec | Rule 4: the spec explains what the app does and why; a separate document describes the shape of the data on its own, so the database can be reasoned about without reading a hundred requirements. §4 of this spec stays where it is and remains where decisions are argued. `docs/matazim/data_model.md` is the structure: eighteen models, the three facts that are the whole design (the tenancy root, a nullable `Student.leader`, and no table about the children a מט״צ teaches), and the rules that live in the data rather than in a screen. **Done 2026-09-14.** | DONE |
| REQ-M.141 | A dashboard for this app | Rule 4's third item, and the one still missing. מט״צים has a spec, a backlog, a test plan and now a data model, but no live progress view of its own like `docs/dashboard.html`. Recorded rather than quietly skipped. **Done 2026-09-14, and generated rather than hand-written.** `manage.py matazim_dashboard` reads `spec.md` and `backlog.md` and writes `docs/matazim/dashboard.html`. A dashboard somebody maintains by hand is a third copy of a truth that already lives in two places, and the copy nobody is looking at is the one that goes wrong. `test_the_dashboard_is_current` regenerates and compares, so a spec change nobody re-ran it after fails the suite rather than quietly leaving a stale page in the repo. | DONE |

### 5.6c What the review of 2026-09-14 put first

Avi asked for a review of everything built so far, then said “start what you
think first.” The largest item, an `Institution` row, is a data-model change
and waits for him (`data_model.md` §6). These are the ones that needed no
approval.

| REQ-ID | Title | Expectation | Status |
|---|---|---|---|
| REQ-M.142 | The bell reaches the inbox | Nothing reached a member outside the site: work returned, a certificate issued, an event tomorrow, all bell-only, and a fourteen-year-old who does not open the site never learned their work came back. The review named it the largest UX gap left. `notify()` now mails for the kinds worth leaving the site for, and the mail is a pointer: the same short line the bell carries and a link, no feedback text, no work, no names beyond the reader's own, because a minor's feedback is read inside the walls and not in an inbox that may be shared with a family. Through the guarded backend, so the per-recipient daily cap applies without `notify` knowing about it. Never raises: the bell is the record and the mail is a courtesy. **Done 2026-09-14.** Six tests, and every one of them was green before the mail had ever reached the guard, because Django's test runner swaps the backend for locmem; the fixture now puts the guard back outermost, which is what makes them say anything about production. | DONE |
| REQ-M.143 | An institution can be handed to a successor | The tenancy root was a person (§4.4, §4.8), and the day she left her successor would sign in to an empty programme. First shipped 2026-09-14 as a bandage: a command that moved every leader, event, invite and post she owned to the next person. **Superseded the same day by REQ-M.144.** Once ownership sat on an `Institution` row instead of a person, "handing over" stopped meaning "move rows" and became "add a manager, remove a manager": `manage.py matazim_handover old new --apply` now does exactly that, in one transaction, and nothing belonging to the institution moves because nothing needs to. History is untouched either way: a leader approved by her stays approved by her, and her requests stay hers because §4.11's log is her voice. The successor is added as a manager of the *same* institutions the predecessor manages, not a new or default one — the bug that shipped first (`grant_program_manager` joining `Institution.default()` rather than the institutions actually being handed over) was caught by this requirement's own test, in a database that happens to carry a second, migration-seeded institution. | DONE |
| REQ-M.144 | The tenancy root is an institution, not a person | Avi, 2026-09-14, on the review's recommendation: "Go." `Institution.managers` (m:n) is now what `access.is_program_manager` reads and what `Leader`, `Event`, `LeaderInvite` and `Post` belong to; `MemberProfile.is_program_manager` and the four `program_manager` user FKs are gone. §4.8 already argued a second network becomes a table on the day one exists; this closes the matching gap it never considered, a manager leaving. More than one manager is allowed and is the point — Litala's brief describes צוות התכנית (Avi and Litala) as two people, which a single-owner FK could never represent. Migrated in four steps against production data: the table and four nullable FKs, a backfill that makes the one institution production already implies and files every existing row into it, the four old fields dropped, then the FKs made required now that nothing is null. `docs/matazim/data_model.md` §6 has the full design and the cost. **Done 2026-09-14.** The sweep in `test_spr_m_34.py` (REQ-M.139) is what makes this safe on every future change: it asks all eighteen endpoints for everything from inside one institution and fails if a second one's rows answer. | DONE |
| REQ-M.145 | A leader sees their own students, never the school's | **Refused, 2026-09-16.** Litala's brief asks for צפייה בכל תלמידי בית הספר, and SPR-M.37 found it had been neither accepted nor refused since the brief arrived: it appeared nowhere in this spec, so the product enforced one answer without anyone having chosen it. Avi chose: "מוביל רואה את כל התלמידים הקשורים אליו. לא לפי בית ספר." A leader sees the students attached to them and nobody else's, and two teachers in one building do not read each other's teenagers. This is a privacy decision before it is a feature one: the people on these rows are named minors, and a colleague is not an auditor. `access.visible_students` already read this way, so nothing changed in code; what changed is that the rule is now chosen and tested rather than merely true. The existing tenancy tests put the two leaders in different institutions, which is a different seam, so `test_spr_m_22.py` adds the one this is actually about: one school, two leaders, one student each. | DONE |
| REQ-M.146 | A leader may open extra הדרכות to their own members | Avi, 2026-09-19: "any student [should] see the availability of trainings that are available in babook, but not all of them... I want to be able as a leader to decide what training I want to expose for my students... **it's not about certification.**" Two layers. Root sets a pool of what מט״צים may offer at all (his 2026-09-16 ask for an admin control screen), and each מוביל/ה chooses from that pool for their own members. One layer would mean either every leader picking from the whole published catalogue, including courses written for adults paying for them, or Avi choosing once for every institution. **This changes nothing about REQ-M.76.** A מט״צ מוסמך is still the entrance test, both Scratch certificates, and the leader's approval, uniform across the programme. `LeaderCourse` has no `required` field and no screen offers one, because a control there would promise a leader something certification does not honour; `test_no_screen_offers_a_leader_a_way_to_make_one_required` pins the absence and `test_the_shelf_changes_nothing_about_certification` pins the consequence. Three rules protect a member against curation: the programme's own two הדרכות are never withdrawable by anybody, a course somebody already started stays theirs whatever any shelf says afterwards, and withdrawal is a flag rather than a delete, so nobody's progress or certificate is touched. Possible at all only because SPR-M.51 closed the pipe the day before: a course opened here has to really work, with hand-ins, gates and a certificate, or a shelf is seventeen dead ends. **Done 2026-09-19 (SPR-M.52).** | DONE |
| REQ-M.147 | A certified מט״צ's work is frozen | Avi, 2026-09-20, deciding F-M.50.8: "if mataz was certified, he can't delete his work. The conditions that granted him the mataz title must be frozen." Until certification the work is entirely the teenager's: they made it, and being able to take down something they are embarrassed by matters more than a tidy archive. From the moment a certificate exists the same rows stop being only theirs, because a מוביל/ה approved them by hand **on this evidence**, and a title granted on evidence its holder can delete afterwards is a title nobody can defend. Deleting also took the leader's feedback with it on the cascade. Frozen means no delete and no edit, by the member, on their submissions and on their practicum, which is the record of the teaching REQ-M.76's third condition rests on. Not on posts: talk is not evidence. The freeze reads "a certificate ever existed", not "is valid now", because a revocation is exactly when the record matters most and a member who could clear the trail as the question arrives could erase the case; `MatazCertificate` is never deleted for the same reason (REQ-M.78). It says nothing about the right to erasure, which removes the account and everything in it and is a different right (`rights_views.py`). One definition in `certification.work_is_frozen`, asked by the API rather than restated, and five perturbations confirm each half is actually guarded. **Done 2026-09-20.** | DONE |
| REQ-M.148 | כל ההדרכות, לצוות התכנית | Avi, 2026-10-08, asking for נעמי and ליטל to see the programme the way he does: את כל הקורסים. A program manager had no way to see the catalogue at all. The only screen that showed it was root's pool control (SPR-M.52), which is a panel for *changing* what is open rather than a report, and a manager asked “what can our מט״צים learn” had to ask Avi. `/matazim/staff/courses/` lists every published הדרכה on babook with what each one is to this programme — part of the required track (REQ-M.76), open to members, or withdrawn — and how many of the people this reader may see started and finished it. Deliberately the whole catalogue rather than the offered pool: “which of these are open to us” is a fact about each course, not a filter applied before anybody gets to look. Read-only; the pool is still root's to set. **Done 2026-10-08 (SPR-M.53).** | DONE |
| REQ-M.149 | כל המובילים, ההתקדמות שלהם והמבחן | Avi, same message: את כל המובילים והסטטוס התקדמות שלהם ואם עשו את המבחן. The leaders list printed a name, a school and an active dot; both other facts were in the database and neither had a screen. `/matazim/staff/people/` gives each מוביל their progress through the required track, read live from babook's tables (RULE-3, so it cannot disagree with their own המסלול שלי), whether they sat the entrance test, how many מט״צים they carry and how many are certified. **Three states for the test, not two**: passed, sat and not passed, and *never asked* — most leaders are adults nobody asked, and a boolean would print that as a failure. Candidates waiting for approval are listed separately and first, because that is the one state in this product that stays stuck until a person presses something. Read-only: appointing, approving, deactivating and moving stay on the screens that already guard them. **Done 2026-10-08 (SPR-M.53).** | DONE |
| REQ-M.150 | Programme staff are not pupils | Same message: הם לא במעמד תלמיד ולא צריכות לעשות את המבחן. Already true in `views._is_member` since REQ-M.100, and now pinned: a program manager or root is never shown המסלול שלי, never invited to the entrance test, and opening the member screens to look at them creates no `Student` row and no test record. The counterpart is that somebody judging the product has to be able to *see* what a מט״צ sees without pretending to be one, so the staff door carries read-only links into the member's own screens, which cope with a reader who has joined nobody. Signing in as staff also lands on that door rather than on דף הבית, which is recruitment copy written for somebody deciding whether to join: בכניסה למערכת, taken literally. A default rather than a cage — `?next=` still wins and every other role is untouched. The reports are deliberately **not** in the menu: that was the first attempt and REQ-M.101's seven-item cap refused it, correctly. **Done 2026-10-08 (SPR-M.53).** | DONE |
| REQ-M.151 | Appointing somebody is one screen, start to finish | Avi, 2026-10-08, on who ליטל should be: "בעצם ליטל לא סופר יוזר. היא רואה מה שנעמי רואה." Both women hold the program-manager role and nothing above it. REQ-M.68 keeps the role from ever creating an account, which makes appointing a two-step: they register, then root appoints them. `/matazim/staff/admins/` now carries the sign-up link to send, so the first step stops being something said over the phone and forgotten. Two grant paths exist and both call `roles.grant_program_manager`: the screen, and `MATAZIM_PROGRAM_MANAGERS` applied by `matazim_admins --from-env` on every deploy. That command only grants and never revokes, so the screen's work survives deploys and the env var is durability rather than a competing source of truth. **Done 2026-10-08 (SPR-M.54).** | DONE |
| REQ-M.152 | Two program managers are one desk | Avi, 2026-10-08: "I want them to see the same data as program managers. It's as if they are the same person." Scope has always been the institution rather than the person, so leaders, members, courses, counts and the funnel were already identical for two managers of one programme; this makes the rule uniform, because a rule that is *nearly* uniform is worse than one that is not — nobody goes looking for the single screen that differs. The improvement log was that screen: `visible_requests` filtered on the author, so one manager could file feedback the other could not read or act on. It joins through the institution now, and another programme's requests stay invisible. Appointing also lands the new manager in the institution the team is on rather than the oldest row, which is a different question and had put one in an empty programme. Parity is about **reading**: neither manager can decide a request (REQ-M.108), appoint anybody or change the course pool (REQ-M.114). **Done 2026-10-08 (SPR-M.55).** | DONE |
| REQ-M.153 | המסלול שלי is her screen 3 | Avi, 2026-10-08: "עד כמה שניתן לדבוק בעיצוב שלה." Her third prototype screen answers REQ-M.5a in three bands and the page now has the same three: a row of status cards (overall progress with a figure and a bar, the next task with its button, then a submission, an upcoming יום שיא and new feedback **only when each exists**), a horizontal path of named milestones each carrying a status word and a date, and three panels — the הדרכה they are in now with a lesson checklist windowed around the current lesson, their submissions, what is coming up. The old panels (certification conditions, practicum, the leader) stay below. The rule over all of it: **nothing is drawn to fill a slot.** Her picture has fourteen dated milestones because it is a picture; a member on day one has six undated ones, and the number of nodes is the number of true steps. A date appears only when something happened, read from the row that recorded it (`entrance_test_passed_at`, `joined_at`, `CourseCertificate.issued_at`, `Submission.decided_at`, `certified_at`, `TeachingSession.happened_on`). Four states, matching her legend minus the one we have no data for, and every state is a word plus a colour. Vertical on a phone, the same markup. `matazim/track.py` is the only module that knows her arrangement; `certification.eligibility` still decides readiness and the path reads its answer. **Done 2026-10-08 (SPR-M.56).** | DONE |
| REQ-M.154 | ההדרכות is her screen 2 | Her second screen: a strip with an illustration, chips to narrow the list, a sidebar with one ring for everything and the stage they are at, and cards with a cover, a line of text, a progress ring and a button whose word is the state. All of it is here. The chips are over the groups this product actually has (the required track, what they started, what their leader opened), each shown only when its group has something in it, because a chip for an empty category is a filter over nothing. The sidebar ring is counted off the cards on the page, so the two cannot disagree. The ring **reverses SPR-M.19's bar**, which argued a ring at card size is a decoration you have to decode; hers has the number inside it, which was the half of that argument that was right and is kept. **Her padlocked future cards are here too, since 2026-10-09.** They were held back a day over SPR-M.52 (a member sees what their leader opened and nothing else), and Avi answered the question: "מה שהיא ביקשה תמיד עדיף." So the active pool a leader has not yet opened for this member shows as grey cards with a padlock, counted in her sidebar as not started. A card and never a door: there is no link on it, and `access.visible_course_slugs` still gates every page behind it exactly as before. A withdrawn course is not shown locked, because a padlock promises it opens. **Done 2026-10-08/09 (SPR-M.56).** | DONE |
| REQ-M.155 | דף הבית reads in her order, with her band | Screen 1 reads hero, איך זה עובד, the stats band, the showcase. The partners section had been placed between the hero and the four stages, which put two logos where she put the programme; it follows the band now. The band is her teal-to-purple gradient with white figures and a pictogram per figure, over `public.counters()` exactly as before: real numbers, zeros dropped, nothing when there is nothing. Her 1,250 and 4,300 never appear and a test says so. The first figure is now לומדים בתוכנית rather than מט״צים בתוכנית (§4.9: the word is the outcome, and her own band says תלמידים). Deliberately **not** restored: her three hero doors — SPR-M.42 replaced them on Avi's own reading, and that decision stands. **Done 2026-10-08 (SPR-M.56).** | DONE |
| REQ-M.156 | A leader owes the programme no test and no course | Avi, 2026-10-09: "מי שמוגדר כמוביל לא חייב לעבור מבחנים או קורסים בעצמו. הוא יכול אבל זה לא יעצור אותו מלנהל, לצפות בדוחות התקדמות ולנהל." Already true in code (REQ-M.36 gates only כניסת תלמידים, and `leader_of` asks for approval and nothing else), and now pinned: a leader with no member profile, no attempt and no lesson opens every leader screen, is not invited to the test from the menu, and the מובילים והתקדמות report says in words that both are optional, because a progress bar at zero reads as a debt unless the page says it is not one. The report keeps showing their progress and test state (REQ-M.149): Avi wants to see it, and a leader who does the courses is worth knowing about. **Done 2026-10-09.** | DONE |
| REQ-M.157 | A training page for each role | Avi: "build a training page for pm and another training page for leader? like a tutorial on how to do their role and what is their role in general." מדריך למוביל/ה (`/matazim/leader/guide/`) and מדריך למנהל/ת התכנית (`/matazim/staff/guide/`), each a role overview followed by a numbered walk through the screens that role actually uses, in the order the job is done. Read-only: neither page adds an ability, both reuse the real routes and their real guards (`guide_views.py`), and a bad link is not silently wrong — `{% url %}` raises `NoReverseMatch` and the page 500s. Each closes with **מה לא בתפקיד שלכם**: a leader is told that moving a student and recording consent are the program manager's, not linked, because a tutorial that promises a button nobody can click teaches the wrong lesson; a program manager is told the same about granting the role and setting the course pool, which stay root's (REQ-M.114). The leader guide also states REQ-M.156 in words: the test and the הדרכות are not theirs to complete. Linked from האזור שלי and ניהול rather than added to the nav (REQ-M.101's seven-item cap). **Done 2026-10-09 (SPR-M.57).** | DONE |
| REQ-M.158 | A first-time student sees the whole road, not one button | Avi, 2026-10-11: a student who gets the link and enters "doesn't know what he's expected to do"; "even if he can only do the test, it needs to be informative enough to tell him that he needs to do the test now and what he will do in the future." דף הבית now carries an orientation strip directly under the hero: the four steps into the programme in the programme's order (open an account, the entrance test, join a leader, learn and be certified; a fifth, teaching, once certified), each with a state word for *this* reader — עכשיו for the one thing to do, הושלם, פתוח כבר for the הדרכות a signed-in person may start before the test (REQ-M.65, said rather than discovered), בהמשך for the rest. Exactly one עכשיו, always. The hero's one action knows who is reading: the test for a visitor, the test plus "start learning now" for somebody registered, join for somebody who passed, המסלול שלי for a member — it used to offer להצטרף לתוכנית to anybody who had passed, including members who joined weeks ago. `landing.student_orientation` and `landing.hero_state`. **Done 2026-10-11 (SPR-M.58).** **Amended 2026-10-12 (REQ-M.166, REQ-M.177):** the test is no longer one of the four steps. A visitor sees two doors, and a member sees the test as one item beside the rest, never as the step they are stuck on. | DONE |
| REQ-M.159 | A program manager's front door is their leaders | Avi: "understand in the first glance that the system recognized him as the program manager, show him who are the leaders that he owns, the main status of each one, like how many students, like pass rate, and a clear way to invite a new leader." ניהול rebuilt: a greeting that names the person, the role and the institution; one primary action, הזמנת מוביל/ה, straight to the invite section of the team page; candidates waiting for a yes above the list; one line per leader with students, certified and a certification rate (blank, not 0%, for a leader with nobody yet — 0% is a claim about a person's work); the reports and tools that were the whole page as a quiet row at the bottom. `landing.pm_dashboard`, reading `overview.leader_rows` so the dashboard and the full report cannot disagree (RULE-3). **Done 2026-10-11 (SPR-M.58).** | DONE |
| REQ-M.160 | A leader's front door is their group | Avi: a leader "needs to own students, invite students, track them, report up to the program manager" and the first screen should be built around that. האזור שלי rebuilt in the order a leader needs it: a greeting with the three numbers their manager sees; whatever needs a decision today (work waiting for feedback, people waiting to join, anyone ready to certify — the last is new on this page, and is REQ-M.76 from the leader's side: nothing used to say the two automatic conditions were met until they opened the student's page); the group, one line each with a bar and a state word; the invite link and the optional tools. "Report up" is answered honestly: there is no form because nothing is filed; the manager reads the same rows, and the page says so. SPR-M.44's day-one rule kept: with nobody yet, the link is the page. `landing.leader_dashboard`, one pass (query count pinned). **Done 2026-10-11 (SPR-M.58).** | DONE |
| REQ-M.161 | Signing in lands each role on its own door | Completes SPR-M.53's half-step, which sent staff to ניהול and everyone else to the recruitment page. Program manager → ניהול, leader → האזור שלי, member (a `Student` row or a passed test) → המסלול שלי, anybody with no role yet → דף הבית with the orientation strip. Registering lands on the same door as signing in. `?next=` still wins. **Done 2026-10-11 (SPR-M.58).** | DONE |

### 5.7 Privacy (non-negotiable)

| REQ-ID | Title | Expectation | Status |
|---|---|---|---|
| REQ-M.29 | One tracked population | Nothing in this product creates, stores, or infers a record about a child. The kids a מט״צ teaches are not users, not members, not rows. Teaching is recorded as the מט״צ's own declared activity.  **Enforced, not merely intended:** `test_nothing_here_records_a_child` walks every field on every model in this app and fails on a name that looks like a record about a child, so the property is checked against the schema rather than against one screen. | DONE |
| REQ-M.30 | Minors' data stays minimal | The people in this system are teenagers in כיתה ט'. We hold what the program needs to run and nothing more, and it is not exposed outside their own leader and their own program manager.  **Met as of SPR-M.13:** exposure is bounded by `visible_students`, which reaches a student only through their own leader, and by tenancy, which stops a program manager reaching another institution's teenagers at all. Both are held by tests that build two complete worlds and try every door from the wrong side. | DONE |
| REQ-M.30a | Nothing about a minor is public by default | The public gallery names a school, never a student. A photo avatar is opt-in; initials are the default. Publishing a project takes the member's consent and a staff decision, and either can be withdrawn later. **Done 2026-09-14**, by REQ-M.5e. The public gallery names a school and never a student, and a test reads the page for a member's name, their leader's name, their email and a link to their file. Two schools name neither, because one is context and a list of two starts to identify a person. Publishing takes the member's opt-in and a staff decision and either can be withdrawn, which is what this requirement asked for from the start. | DONE |
| REQ-M.79 | An invite link is not public | The QR endpoint authenticates and authorises like every other leader screen: the leader themselves, or an admin. A sequential integer id must not be walkable into a harvest of join codes, because a join code attaches its holder to that leader with no confirmation (REQ-M.9). Finding P1. | DONE |
| REQ-M.80 | A minor's work is not served from a public directory | Entrance-test uploads leave `MEDIA_ROOT` and are served only through a view that checks who is asking: the member themselves, their leader, or an admin. Stored under an unguessable name, never the name of the file a teenager chose, because school work is routinely named after the pupil. Finding P2. | DONE |
| REQ-M.81 | מט״צים carries its own terms | A privacy policy and terms of use, inside the walls, in our own shell, written for this product and these people. Not a link to babook's, which RULE-1 forbids and which does not describe this processing anyway. Reachable from the footer of every page and from the registration screen. Finding P3. | DONE |
| REQ-M.82 | Told before they type | §11 חובת יידוע, met where it is owed: at the point of collection. The registration screen says plainly what we collect, what it is for, and **that their leader will see their name, their progress and their status**. That last clause is the one a teenager would actually want to know and the one a generic policy always buries. Finding P3. | DONE |
| REQ-M.83 | Cookies disclosed, not negotiated | The policy names the two cookies this product sets and says both are strictly necessary. No consent banner, because there is nothing here to consent to: no analytics, no third-party script, nothing that would be set for our benefit rather than the member's. If that ever changes, this requirement inverts and a real gate is owed before the script ships. Finding P3. | DONE |
| REQ-M.84 | A parent says yes | Registration asks for year of birth, and anyone under 18 gives a parent's or guardian's name, email and affirmative consent, recorded with a timestamp. A school that has collected consent on paper is recorded the same way by an admin, rather than assumed. Nobody joins a leader without it. Finding P4, closes Q11. | DONE |
| REQ-M.85 | See it, take it, or have it deleted | Inside the profile: everything we hold about this person on one screen, an export of it, and a deletion request that reaches an admin. Deletion removes the מט״צים record and the uploaded work; the babook account is the member's own and is not silently destroyed from here. Finding P5. | DONE |
| REQ-M.86 | Nothing is kept forever | A stated retention period for each kind of data, and a command that enforces it rather than a sentence that promises it. Entrance attempts that never passed, and the files attached to them, are the shortest-lived thing here: they are a failed audition, not a record worth keeping for years. Finding P5. | DONE |
| REQ-M.87 | A person deletes, the machine only ever asks | Retention runs behind a review, not on a timer. A staff screen lists exactly what is due and who it belongs to, an admin approves, and the run is recorded with who approved it, when, and how many rows went. Nothing in this product deletes a member's data unattended. This is the same shape as REQ-M.78 and REQ-M.55: the machine refuses or proposes, a person decides, and the decision has a name on it. The counterweight is that a job needing a human is a job that does not run when the human is busy, so the staff area carries a standing count of what is overdue rather than waiting to be asked. | DONE |

### 5.8 The improvement loop

| REQ-ID | Title | Expectation | Status |
|---|---|---|---|
| REQ-M.105 | She can say something from where she is standing | A request is filed without leaving what she was looking at, and it records the screen she was on when she pressed. That field costs nothing and is the most useful thing in the row later: "the roster is confusing" and "the roster is confusing, sent from the roster with two classes in one school" are different reports. Body text, an optional kind, and nothing else required: every extra field is a person who does not file the request. **Done 2026-09-12.** Kind, body, and the screen she was on, sent by the lamp itself rather than read from the Referer header, which is missing often enough to fail exactly when the field matters. | DONE |
| REQ-M.106 | A lamp, on every screen she uses | A small floating control at the bottom of the screen, visible only to the roles that own this (REQ-M.102), leading to the form and the log. Not a nav item: the point is that it is there at the moment she notices something, and a menu she has to go and find is a menu she uses once. At least 44px, clear of the content, and it must not push the page sideways on a phone (REQ-M.75). **Done 2026-09-12.** A pill in the near corner on a desktop, a 52px circle on a phone, carrying a count of what is waiting for root only. The footer gets bottom padding wherever the lamp is present, so nothing can hide underneath it. | DONE |
| REQ-M.107 | The log, scoped like everything else | Her requests and their standing, read through the same scope functions as every other staff screen: a program manager sees their own, root sees all (§4.4, REQ-M.88). **Done 2026-09-12** through `visible_requests`, the same shape as `visible_students` and `visible_leaders`. | DONE |
| REQ-M.108 | Approval is one press, and it is Avi's | Root reads a request and approves or declines it with a single action, and the decision is recorded with a name and a time (§4.7). A request Avi files himself arrives approved, because asking him to approve his own request is a ceremony with no reader. Nobody else can approve, including a program manager, including for their own request. **Done 2026-09-12.** `may_decide` is superuser only, checked in the view and not merely hidden in the template. | DONE |
| REQ-M.109 | Every request carries an assessment | A written view on the request: is it a good idea, does it duplicate something already asked or already in the spec, is it in scope, and what it would touch. Generated through `app.ai_chat.call_openai` with the requirement titles and open requests as context, stored on the row, and shown on the approval screen beside the request rather than instead of it. Labelled as machine-written. It never approves, never declines, and never edits what she wrote. Fail-open: no model, no assessment, request still saved. **Done 2026-09-12**, and it took three versions of the prompt. The first said "good idea" to all three test requests, including one REQ-M.24 already covers and one plainly out of scope. Telling it most requests are out of scope flipped it to saying that about everything: a small model handed a strong steer repeats the steer. What worked is making it name the closest requirement ids before it gives a verdict, which grounds the judgement and makes it checkable in a second. It also needed the requirement bodies, not just the titles: "export" is in REQ-M.24's body while its title is "Cohort view and reporting". Runs on `gpt-4o` rather than the site default, because matching a Hebrew sentence against a hundred and twenty English summaries is past what the mini model does reliably, and a wrong "out of scope" costs Avi a feature that already works. | DONE |
| REQ-M.110 | The queue cannot start work | Approving marks a row ready and summons nobody. No view, signal, mail or scheduled job in this product causes a sprint to begin; the trigger is Avi in conversation. A queue that executes itself is a different product from this one and the difference is invisible from the screens, so it is a requirement rather than a convention. **Done 2026-09-12**, and held by two tests: one that approving sends no mail and records no outcome, and one that parses `request_views`, `request_mail` and `assess` with `ast` and fails if they ever import or call anything that could start work. The first version of that guard grepped for the word "schedule" and failed on the docstring explaining the rule, which is the kind of false positive that gets a check switched off. | DONE |
| REQ-M.111 | The loop closes where it started | When a sprint ships work from a request, the row says which sprint and what was done, the requester sees that on their own log, and a summary goes by mail to root and to the requester: what was asked, what was built, and what was deliberately not. Subject to the standing per-recipient cap. A requester who cannot see the end of their request is filling in a suggestion box. **Done 2026-09-12.** `matazim_requests done <id> --sprint X --outcome "..." --mail` records what was built and sends the summary to root and the requester, her words included verbatim. A declined request cannot be closed as done, or the gate would be decorative. | DONE |
| REQ-M.112 | Her words are hers | The request text is stored verbatim and is never edited, re-worded or summarised in place by me. An assessment, a status and a sprint reference are added around it. The reason is not politeness: the exact words are the evidence, and a paraphrase of a complaint is a complaint that has already been answered. **Done 2026-09-12**, and tested on whitespace: the body is stripped at the edges and untouched inside, so a blank line she left between two sentences survives. | DONE |
| REQ-M.113 | No child's name in a feedback box | The form says plainly not to name a student, because free text about the programme is one sentence away from free text about a child, and this would otherwise quietly become a new category of personal data outside everything §4.10 describes. These rows fall under REQ-M.86 like everything else: a stated retention period, enforced by a command. **Half done 2026-09-12, and the half that is missing is named here rather than left as a false DONE.** The form says to write "a mataz in ט2" rather than a name, which is the part that stops the data arriving. The retention half is not built: `matazim/retention.py` covers failed entrance attempts only, so nothing states or enforces a period for `Request` rows. That needs a number from Avi and a change to the retention screen and command, so it is SPR-M.26 work rather than something to slip in. Marking this DONE would have been exactly the fault the SPR-M.23 coherence pass was written to find. **Closed 2026-09-14.** `retention.REQUEST_DAYS` is 730: two years after a request is *closed*, never from when it was filed, because an unanswered question is not stale data and a request nobody decided on, left for three years, is a reproach rather than something to tidy away. Two years because the log is also the record of why this product is shaped the way it is. Approved on the same screen and by the same person as every other deletion here, and the conversation goes with the request, because a chat about a request that no longer exists is a record of nothing, about a person, kept for no reason. | DONE |
| REQ-M.115 | A request is a conversation, not a form | Avi, 2026-09-13: "I want the experience of proposing an improvement to be like a chat, so she will write what she wants, you will comment and suggest and discuss." She writes, the assistant answers with what already exists, what is unclear and what it would touch, and she answers back. The purpose is not to talk her out of anything: roughly half of what anybody asks for either already exists or is three sentences away from being buildable, and a conversation surfaces that before it costs a sprint. **Done 2026-09-13.** Writing opens a draft conversation; each turn is stored with whose it is. | DONE |
| REQ-M.116 | The conversation never gates the request | סיים שיחה ושלח בקשה is available from the first moment, before any reply has been written and after any number of turns. A tool that makes somebody argue with a machine before it will accept a complaint is a tool they use once. The assistant may disagree with her on the way out; it may never stand between her and the button. **Done 2026-09-13**, and held by a test that fails if anything is ever put between her and the button. Verified by adding such a gate on purpose and watching it fail. | DONE |
| REQ-M.117 | The transcript is kept, and her words are still the request | REQ-M.112 holds: what she typed is stored exactly and is never rewritten into a tidy summary. The conversation is attached to the request so Avi can read what was discussed, and the assistant's side is labelled as the assistant's. A draft conversation is not a request: it never appears in Avi's queue until she sends it, and an abandoned one is not a backlog item. **Done 2026-09-13.** Drafts are excluded from the queue, are private even from root, and can be discarded; the transcript is collapsed onto Avi's card. | DONE |
| REQ-M.118 | Avi sees a recommendation, not only a verdict | Avi, 2026-09-13: "For me, when approving, I want to see your recommendation." Beside her request: what I would do and why, in a sentence, informed by the whole conversation rather than by her opening line, naming the requirement ids it touches. Still advisory, still machine-written, still unable to approve or decline anything (REQ-M.109). The difference from a verdict is that a verdict classifies and a recommendation commits. **Done 2026-09-13.** Requirement ids, the call, and one sentence of reasoning, above the assessment because a recommendation commits where a verdict classifies. | DONE |
| REQ-M.119 | The assistant may propose a wording; she decides | Avi, 2026-09-13: "Her words stays. The chat can propose new wording." Those two hold together only if a proposal is an **offer she accepts** rather than an edit applied to her. The assistant may end a turn with a suggested phrasing; it appears as a control rather than as prose, and nothing changes until she presses it. Adopting stores the text as a turn of **hers**, because she chose it, and what she wrote first stays as the opening line of the conversation where anybody can read both and see which is which. **Done 2026-09-13.** | DONE |
| REQ-M.120 | The assistant is told what the product is, not just what was promised | Avi, 2026-09-13: "How do you plan to build the prompt for this chat so it will know the spec and the design of the site?" The requirement list alone describes what was promised and nothing about the shape of the thing, so a model holding only that will discuss a sidebar this product does not have or a link to babook that RULE-1 forbids. The prompt therefore also carries §2.3 (the four rules), §3.2 (the design system), §4.3 (the roles) and §4.4 (tenancy) verbatim, plus every screen that exists, read from the URL resolver. **Everything is derived, never hand-copied**: a paragraph pasted into a prompt string is a second copy of the truth that drifts the first time somebody edits the spec, and a screen added next month has to appear without anybody remembering a prompt exists. Verified live: asked for a link to the main site, the model now refuses and names RULE-1. | DONE |
| REQ-M.121 | A scripted model, for testing the loop without a key | Avi, 2026-09-13: "you can actually imitate it as if you are your AI. You can get the prompt and say what you would have responded." `matazim/model_script.py` holds replies written by hand **after reading the real assembled prompt**, each one naming the fact in that prompt it depends on. A fixture written against an imagined prompt tests a parser; one written against the real prompt tests whether the model was given enough to answer, which is the part that is hard. It is opt-in through `MATAZIM_SCRIPTED_AI=1`, never reached in production, and logs that a scripted reply was used, because a screen presenting hand-written text as a model's opinion would be lying about where the words came from. | DONE |

### 5.9 The open door and the open class

All TODO. Specified on 2026-10-12 from Avi's brainstorm (section 4.13). Built in
SPR-M.59 (REQ-M.162 to REQ-M.166 and REQ-M.177 to REQ-M.178, learning) and SPR-M.60 (REQ-M.167 to
REQ-M.176, classes). Open questions Q16 to Q22 carry defaults, so nothing here
waits on an answer.

| REQ-ID | Title | Expectation | Status |
|---|---|---|---|
| REQ-M.162 | Anyone with an account may learn, with no leader, no school and no test | Avi, 2026-10-12: "אני רוצה שהמטאצים יהיה פתוח לכל מי שנכנס גם בלי שיש לו מוביל וגם בלי שיש לו מנהל". Registering is the only door. Once through it a person takes the open basics (REQ-M.163) with no leader, no school, no entrance test and no approval. For the two Scratch courses this has been true since REQ-M.65; this extends it to the rest and says it on the screens, which is the half nobody was told. Nothing a learner does is gated on a role. | DONE |
| REQ-M.163 | The open basics are a flag on the pool, not a list in code | Eight courses: scratch, scratch-advanced, tinkercad, fusion360, micropython-thonny, arduino-tinkercad, arduino, python. `OfferedCourse.open_to_all`, seeded once by migration and changed afterwards by root only, on the pool screen that already exists. `visible_course_slugs` becomes: the required two, plus every active open_to_all, plus the leader's shelf, plus anything already started. Withdrawing a course sets it inactive and deletes nothing, and anyone part-way keeps it. The course page, lesson page and hand-in all ask that one function, as they do today. | DONE |
| REQ-M.164 | What a learner does is theirs, with credit | Avi: "כל מה שהוא מבצע נרשם לזכותו עם קרדיטים ותעודות והכל כרגיל". Progress, enrolment and `CourseCertificate` are babook's tables keyed by the account, so nothing is copied and nothing has to move when the person later joins a leader or a class. A finished course shows its certificate on its card. The wording is תעודת סיום הדרכה and never מט״צ מוסמך (section 4.13). | DONE |
| REQ-M.165 | Becoming a מט״צ needs a leader's code | Avi: "הוא לא יכול להיות מטץ כי צריך שמישהו יסמיך אותו"; "אם אין לו את הקוד הזה, אז הוא יכול רק ללמוד". The ways onto a leader's roster are that leader's link, QR or code, and a program manager's personal invite (REQ-M.9, REQ-M.72, section 4.4b), all unchanged. The list of leaders to apply to (REQ-M.10, REQ-M.16) stops being offered to new people; applications already filed stay and are still answered. Certification (REQ-M.76 to REQ-M.78) is untouched. The entrance test does not stand before joining: see REQ-M.177 and REQ-M.178. | DONE |
| REQ-M.166 | The front door offers two paths and names them | דף הבית and the orientation strip (REQ-M.158) stop reading as one road with learning at the far end. Two doors: אני רוצה ללמוד, the primary one for anybody who holds no leader code, which goes to ההדרכות; and אני רוצה להיות מט״צ, which asks for a leader's code and says that without one the person can still learn. Exactly one step is עכשיו, as before. | DONE |
| REQ-M.167 | Anyone can open a class | Avi: "כל משתמש יכול לפתוח כיתה ולהכניס משתמשים אחרים"; "אני פותח כיתה... אני לא מטאץ בעצם". Any signed-in account creates an `OpenClass` by naming it. No approval, no role row, no test. The owner is a class owner (מורה on screen), a role derived from owning a class and never stored (section 4.6). A minor may own one. Creating states in plain words what an owner is and is not (REQ-M.169, REQ-M.170, REQ-M.172) and records that they read it. **Done 2026-10-12 (SPR-M.60).** | DONE |
| REQ-M.168 | Joining is the joiner's act, always | Avi: "הפעולה האקטיבית של ההצטרפות לכיתה תהיה על ידי משתמש"; "הוא לא יכול פשוט למצוא משתמש במערכת ולהגדיר אותו שהוא בכיתה שלו". Three ways in, each started by the person joining: typing the class code, opening the class link, scanning the QR. There is no add-by-name, add-by-email, search or bulk import for an owner, in the screens or in the API. A link opened signed out is carried through registering and signing in, as REQ-M.72 does for a leader's. **Done 2026-10-12 (SPR-M.60).** | DONE |
| REQ-M.169 | What an owner sees, and nothing more | Avi: "הוא בעצם יכול לראות את ההתקדמות של מי שבכיתה". The lens: display name, which open courses they have started, percent done in each, which completion certificates they hold, last active. Never email, birth year, consent state, entrance-test attempts, hand-ins, feedback, other classes, a leader, or any course outside the open set. Read through the same progress readers as everything else (RULE-3) and scoped by `visible_open_members`. **Done 2026-10-12 (SPR-M.60).** | DONE |
| REQ-M.170 | The person joining sees the lens first, and can leave | The join page names the owner and the class, lists exactly what REQ-M.169 shows, and offers one button. Somebody under 18, or with no birth year, meets the guardian-consent gate of REQ-M.84 at this moment, behind the same flag (switched off on 2026-09-14, so today it stops nobody, and turning it on covers open classes with no further work). A member leaves at any time and the owner stops seeing them at once. An owner can remove a member and close the class to new joiners. Neither deletes anything the learner did. **Done 2026-10-12 (SPR-M.60).** | DONE |
| REQ-M.171 | One box for every code | One "יש לי קוד" box, reachable from דף הבית, ההדרכות and הכיתות שלי, takes either kind of code and sends the person to the right join page (a leader's, REQ-M.9, or a class's, REQ-M.168). One generator, checked unique across both tables when a code is made. A wrong code gets one plain sentence that does not hint which kind it nearly was. Attempts are throttled per account and per address and compared in constant time, the rules of "a key, not the house" in `docs/building_an_app.md`. **Done 2026-10-12 (SPR-M.60).** | DONE |
| REQ-M.172 | An owner certifies nobody | Avi: "הוא אינו מוביל, אינו מוסמך לתת את הסמכה"; the whole point of the split is that nobody mistakes an open class for the programme. No screen of an open class has a certify, approve, stage or roster-of-מט״צים control. Membership creates no `Student` row, changes no stage and is counted in no program manager's or leader's numbers. The class page says so in one sentence. A person can be on a leader's roster and in open classes at once, and the two never mix in a count. **Done 2026-10-12 (SPR-M.60).** | DONE |
| REQ-M.173 | Scope is a queryset | `visible_open_classes(user)`: classes I own, classes I belong to, everything for root, nothing else (a program manager and a leader get no view into other people's open classes). `visible_open_members(user)`: the active members of classes I own, my own membership rows, and root. Members do not see each other (Q18). Every screen and the API ask these two. A class id that is not yours is a 404, not a 403. Catalogue entries in `tests/test_screen_contract.py` and permission tests alongside REQ-M.88's. **Done 2026-10-12 (SPR-M.60).** | DONE |
| REQ-M.174 | Limits that fail shut | Defaults, set in one place: 10 live classes per owner, 100 members per class (Q20). A code can be replaced and the old one dies at once; a class can be closed to joiners or archived. The QR image is served to the owner only, because finding P1 of section 4.10 was this exact bug on the leader side. A class code and link are bearer credentials and are shown to the owner alone. Anyone can report a class with the request lamp (REQ-M.105); it reaches root. **Done 2026-10-12 (SPR-M.60).** | DONE |
| REQ-M.175 | The class screens | הכיתות שלי is the one hub, for every role: for a leader it keeps the official classes and adds the open ones beneath. It lists classes I own (member count, who needs a look) and classes I am in. פתיחת כיתה is one field, the name, and one button. A class page shows code, link and QR for sharing (copy, WhatsApp), the members with the lens, and the controls of REQ-M.170. One new nav entry, for learners only, inside REQ-M.101's cap of seven; a leader's nav is unchanged. Nobody has to open a class to be a learner. The owner gets a bell notice when someone joins and no email. **Done 2026-10-12 (SPR-M.60).** | DONE |
| REQ-M.176 | A guide for the class owner | In the manner of REQ-M.157: one short page, מדריך לפתיחת כיתה, saying what an owner is and is not, how to invite, what they see, how to remove someone, and that certifying is a leader's job. Linked from הכיתות שלי, not from the nav. **Done 2026-10-12 (SPR-M.60).** | DONE |
| REQ-M.177 | The entrance test runs beside the road, never across it | Avi, 2026-10-12: "המבחן הוא אלמנט במקביל ולא אלמנט בטור"; it "must not be broadcast as something in your face". One: a visitor or a fresh learner is shown no test, not in the hero, not as a step, not as a banner; the two doors of REQ-M.166 are all they see. Two: joining by a leader's code attaches the person at once, with no test before it. Three: a member can learn, open every course they may see and take the test at any time, in any order. Four: on המסלול שלי the test is one item among the others, in the same quiet tone, with a plain line saying what it is for; it is never the single עכשיו that hides the rest. Five: nothing is locked behind it, no course, no class, no page. The page keeps its own address (REQ-M.38) and a place in the member's menu. | DONE |
| REQ-M.178 | The leader chooses whether the test is required for their group | Avi: "מבחן כניסה אופציונלי שמוביל יכול לבחור". `Leader.requires_entrance_test`. When on: that leader's members show as not yet officially accepted until they pass, the leader sees who has and has not, and passing is condition one of certification (REQ-M.76). When off: the test is only offered, condition one is waived for that leader's students, and a pass is still recorded and shown. One switch with one sentence, on the leader's own page; the program manager sees the setting on the leader's row. Changing it removes nobody and un-certifies nobody, and a certificate already issued stands. Existing leaders migrate to on, so nothing changes for anyone today; new leaders start off (Q23). | DONE |

### 5.9 The client's requirements of 2026-10-15 (chapter 0)

| REQ-ID | Title | Expectation | Status |
|---|---|---|---|
| REQ-M.179 | A certificate follows the leader's approval of the product | C1, **Q27 answered by Avi 2026-10-15: "must be approved by the leader"**. For a member who has a leader, `finish_course` on a programme course is refused until a `Submission` for that course has been **approved by that leader**. Waiting is not enough and neither is returned; the furthest the product has got counts, so a returned version followed by an approved one opens it. The refusal says which state the product is in and what to do, and the course page shows the same. A member with no leader has nobody to approve, so is not blocked (Q25). `Submission` gains `course_slug`, a plain slug rather than a foreign key into babook's tables (RULE-4). The gate lives in matazim; babook's own finish button is outside this product and is unchanged. | DONE |
| REQ-M.180 | The site is ordered like the year | C2. The nav and the home page follow the stages of the year in order: מבחן כניסה, למידה, ימי שיא, יצירה והגשה, פרקטיקום. A member's home says which stage the programme is in today (from REQ-M.186), which stage they personally are in, and the next date. | PARTLY: the banner (now and next) is on the home page, the annual path, המסלול שלי and both staff homes; the nav order is unchanged for now |
| REQ-M.181 | Accessible content | C2. Every course on the programme track is labelled with its stage (Scratch, 3D, בחירה) and shown grouped in that order on הקורסים and on המסלול שלי, not as one flat list. | DONE |
| REQ-M.182 | The entrance product is approved by a person | C3, C8. A passing measurement makes the attempt "waiting for the team", not "passed". `MemberProfile.entrance_test_passed_at` is set only when a program manager approves the attempt; a returned attempt carries a written note and the member tries again (retries stay unlimited, REQ-M.53). Everything downstream that reads `entrance_test_passed_at` (the joining door, certification condition one, the overview) is unchanged, because the approval is what sets it. The measurement stays on screen as advice for the reviewer. | DONE |
| REQ-M.183 | Who handed in, and the view over every school and student | C3. A program-manager screen lists every entrance hand-in: who, which school, when, the measurement, the file, with approve and return. It filters by school and by waiting/approved/returned. The people overview shows, per school and per student, the entrance state and the hand-in state of each course, with totals. Scoped by institution like every other program-manager query (§4.4). | DONE |
| REQ-M.184 | What changed on the site | C4. `SiteUpdate` rows (title, body, posted by, date, optional pinned). The program manager posts, edits and deletes them; every signed-in member sees the latest on the home screen and the full list at one address; a new one rings the bell once per member. Full REST. | DONE |
| REQ-M.185 | Adding content | C5. The team can add a course to the programme track and say which stage it belongs to, from the shelf they already use (`OfferedCourse` gains `stage`, set by root on the shelf screen where the pool is decided, REQ-M.114's shape). The track the client described is the default: two Scratch, two 3D, two electives in the first half and two in the practicum. | DONE |
| REQ-M.186 | The year's schedule is data | C6. `ProgramMilestone` rows, one per row of the client's table: date as she wrote it, a sortable start date, an end date where there is one, the stage, the activities, a peak-day mark. Seeded once with the ten milestones of תשפ״ז; after that the database is the only source (Rule 1). Shown as המסלול השנתי to everyone, with "now" and "next" marked, and editable by the program manager with the REST API behind it. | DONE |
| REQ-M.187 | A patrol of about ten | C7. Each school's confirmed students are counted against ten, and the recruitment deadline (15.11.2026, from the milestone table) is shown beside the count. The number is a target and never a cap: an eleventh is not refused. The leader sees their school's count; the program manager sees every school's. | DONE |
| REQ-M.189 | The main site waits for the test | C10. **Answered by Avi 2026-10-15 (Q28): "Litala's definition is priority", so there is no exemption.** Anyone signed in as a learner (not a leader, candidate, program manager or root) whose entrance product is not yet approved (REQ-M.182) is sent to the entrance test, with a sentence saying why, from the learning (`learn_*`), the hand-ins (`my_work`), the practicum (`my_teaching`), the community feed, and the classes (`classes`, `open_*`). Not gated: the front pages, the test itself, the annual path, המסלול שלי, the bell, rights and data (they are how a person gets through). **This closes the open door of SPR-M.59 and the open classes of SPR-M.60 to anyone not yet approved**: they were Avi's own idea of 2026-10-12 and her request is later and the client's. `gate.applies` is the one function. | DONE |
| REQ-M.191 | Three stages, one thing each | C13, C17. `gate.learner_stage` returns `test`, `join` or `member` for a learner and `None` for a leader, candidate, program manager or root. The home page and the nav are the stage's own: a visitor, one button; `test`, one heading and one button and a nav of one; `member`, eight big tiles and the state. No "how it works" anywhere on them. | DONE |
| REQ-M.192 | Choose a leader after the test | C14, C15. `/matazim/join-leader/` is the whole of stage `join`: the open list of active leaders, a school filter, "יש לי קוד". Choosing is the student's own act and attaches at once (`_attach`, shared with the code door), with the first line of their history written. A code does not get anyone round the test: joining by code before passing goes to the test, and the code is remembered and waiting afterwards. The consent gate for minors applies on both doors. | DONE |
| REQ-M.193 | The word is מטצ | C16. Every string a person reads says מטצ and מטצים, never with gershayim; `tests/test_spr_m_67` scans every template, module and stylesheet for it. Code identifiers, URLs and the CSS prefix are not words a person reads and are unchanged. | DONE |
| REQ-M.190 | The year month by month, and the community in her words | C12. The annual path groups the schedule by month ("מה קורה בכל חודש"); the community page says it is where the team shares publications, knowledge and videos. The monthly mail is the team's, and this product does not send it. | DONE |
| REQ-M.200 | A registering leader sees what the students see | C24. `templates/matazim/_student_view.html`, "מה התלמידים רואים", on the invite waiting page, `/matazim/leaders/` for a candidate and `/matazim/leader/`: three links into the preview of REQ-M.198 (the entrance, the screening test, the path), each opening that page through `?next=` (inside `/matazim/` only). `gate.preview_stages`: root, managers and approved leaders may look at all three stages; a candidate at `test` and `join` only, so nothing of the community or of any student reaches somebody who only held an open link. Stopping returns a candidate to their waiting page. Nothing is made for the person looking. | DONE |
| REQ-M.201 | A view from above of every school | C27. `/matazim/staff/schools/` (program managers and root, `matazim/schools.py`): one panel per school, for every school on the sign-up list, every school a leader teaches in, and every school a student is in. Each shows its leaders, the count at each of the five stages, how many passed the screening test, the average through the track (lessons summed, as on the roster), how many signed up and have not started (a number, never names), and a list of its students with stage, leader, test state and track percent, each linking to the student's existing page. A student's school is their class, then the school they chose, then their leader's. Students through `visible_students` (REQ-M.88); a fixed number of queries. Linked from the cohort page and the staff home. | DONE |
| REQ-M.202 | A leader who was appointed is told, and can be told again | C28. Appointing by email on `/matazim/staff/leaders/` (REQ-M.25) is the same act as approving on `/matazim/staff/team/`: `approve_leader`, which also approves a candidate who already signed up through an open invite, then `tell_them` (REQ-M.90); another programme's leader is refused. Each approved leader's page (`/matazim/staff/leaders/<id>/`) shows the email they sign in with, the leaders' area link to copy, and a button that sends the mail again; a candidate gets no such mail. `invite_views._mail` reports a mail as sent only when the backend says it went, so the screens and an invite's `sent_at` no longer claim a mail the provider refused. The mail says which email to sign in with. | DONE |
| REQ-M.203 | Taking a student out, nothing deleted | C29, C31. On a student's page (`/matazim/leader/students/<id>/`), "הוצאה מהתוכנית" with an optional reason: `matazim/removal.py` sets the status to הוסר, takes them off their leader, any waiting request and the leader's classes, and writes one history line that keeps the leader they had. A leader may take out their own students (the page is reached through `visible_students`); a program manager may take out and bring back ("החזרה לתוכנית", to the same stage and leader) anyone in their world. No account, progress, hand-in or certificate is deleted, and the API still refuses delete. | DONE |
| REQ-M.204 | The leader's list shows the test and the tasks | C30. Each row of `/matazim/leader/students/` says where the screening test stands (אושר, מחכה לצוות, הוחזר לתיקון, בתיקון, לא הוגש) and the hand-ins by state (approved, waiting for the leader, returned); the student's page has a panel for the test. Leading a group, approving who asks to join and approving hand-ins were already the leader's. The scope stays the leader's own students. | DONE |
| REQ-M.205 | Any file for the screening test | C32. The test page takes any file. An STL is measured as before (advice); any other file, a photo included, is not measured and goes straight to the programme team as waiting, who open it and decide. | DONE |
| REQ-M.206 | A leader opens the file a student handed in | C33. The student's page (`/matazim/leader/students/<id>/`) shows the last file handed in for the screening test: a picture on the page, "פתיחת הקובץ" and "הורדת הקובץ", through `attempt_file`, which still asks who is looking. The review page shows a handed-in picture and opens the file. `storage.file_response`: `?view=1` shows PNG, JPEG, GIF, WEBP and PDF in the browser; every other kind, SVG and HTML included, is a download, because shown inline they would run on our address. `may_read` also lets in the student's current leader, for work handed to an earlier one. Nobody else gains access. | DONE |
| REQ-M.207 | A program manager sees the site as one of her leaders | C34. "לראות את האתר כמוביל" on the staff home, the home page beside the student view, and each leader's page (`/matazim/staff/leaders/<id>/`). `/matazim/as-leader/?leader=<id>` keeps the chosen leader in the session (`matazim/as_leader.py`); `?leader=off` stops and returns to that leader's page. Only `visible_leaders`, approved and active, so another programme's leader is refused. While looking: האזור שלי, המטצים שלי, a student's page, הכיתות, the leader's guide and shelf are that leader's, the menu is the leader's, a bar names the leader, and every write on those pages is refused. One way of looking at a time: the student view and the leader view clear each other. Nobody sees a student they did not already see. | DONE |
| REQ-M.208 | A leader decides the entrance test of their school's test-takers | C35. `/matazim/leader/tests/`: a leader's own students' entrance hand-ins, and those of test-takers with no leader whose sign-up school (REQ-M.195) is one of the leader's schools (their classes' `school_name` and their own sign-up school; `access.leader_entrance_attempts`). Latest hand-in per person, waiting first, the picture on the page, פתיחת הקובץ and הורדת הקובץ. `אישור הצטרפות לאתר` is `entrance_review.approve` (the gate opens, REQ-M.189); `לא לאשר` is `return_attempt` and needs words; the student may try again. Both now mail the student (`notify.MAILED_KINDS`). A prominent button on the home page and on האזור שלי, with the count waiting. A test-taker from another school, or with no school, is not shown to the leader and stays on `/matazim/staff/entrance/`. While a program manager looks as a leader (REQ-M.207) the list is read only. C8 widened: the programme team still decides on its own screen. | DONE |
| REQ-M.209 | A leader takes an approved student into the patrol and their own group | C36. On `/matazim/leader/tests/` a waiting hand-in has `אישור והכנסה לסיירת` and two ticked boxes, `להכניס לקבוצה שלי` and the message. The message (`entrance_review.tell_patrol`) is a bell and a mail: "עברת את מבחני המיון לתכנית מטצים ונכנסת לסיירת. ברוכים הבאים.", no names in it. The group (`entrance_review.take_into_group`) makes the student this leader's (`Student.leader`, status in training, a line in their history), which counts them in the school's patrol (REQ-M.187). An approved row has `הכנסה לקבוצה שלי` and `שליחת הודעה על מעבר לסיירת` on their own. Refused, with words: before the test is approved; a minor without a parent's consent (REQ-M.84), who joins after it; a student taken out (REQ-M.203), whom the team brings back; another leader's student. Approving without the box tells nobody, which is the leader's choice. The programme team's screen is unchanged. C14 stands: the student can still join a leader by themselves. | DONE |
| REQ-M.210 | The Atid network logo comes off the partners | C37. `שותפים מרכזיים לעשייה` on `/matazim/` and `/matazim/about/` no longer shows `partners/atid.svg`; the file stays in static for the day it comes back. The חמ״ד logo and `וגופים נוספים נפלאים` stay. No Intel mark is added (static/matazim/img/partners/README.md): that is Avi's call. The text naming רשת עתיד as a partner is unchanged. REQ-M.5g otherwise stands. | DONE |
| REQ-M.211 | A good-luck message for a student who did not pass | C38. On `/matazim/leader/tests/` a row not yet approved has an unticked box `לשלוח לתלמיד/ה הודעה שלא עבר/ה את מבחן המיון, עם איחולי הצלחה`. With it, `לא לאשר` is `entrance_review.return_attempt(..., good_luck=True)`: the hand-in is returned, the note may be empty (it is then the message), and the student gets `tell_good_luck` (a bell and a mail, `ENTRANCE_RETURNED`, no names, linking to the test page) and not the "back for fixing" message. A returned row has `שליחת הודעה: לא עבר/ה, עם איחולי הצלחה` on its own; it does nothing on a waiting or approved hand-in. Without the box, `לא לאשר` is as before (REQ-M.208). Read only while a program manager looks as the leader. | DONE |
| REQ-M.212 | The parents read what the site is and what is asked of them | C39. In `mzGuardianBlock` on `/matazim/register/`: "להורים: זהו אתר למידה עצמית שבנו מתנדבי אינטל, בשיתוף רשת החינוך עתיד. באתר התלמידים לומדים בעצמם, בקצב שלהם. כל מה שצריך מההורה הוא שם מלא ואימייל." The field reads `שם מלא של ההורה או האפוטרופוס`; the fields are still the name, the email and the yes (REQ-M.84). | DONE |
| REQ-M.213 | The only logo is the programme's own, in burgundy | C40. The header and the favicon on every matazim page show `static/matazim/matazim_logo.png`: the word מטצים in Rubik ExtraBold, burgundy `#880234` (the עתיד of the old logo), alt `מטצים`; the tag under it reads `מנהיגות טכנולוגית צעירה`. The חמ״ד logo comes off too, and with no logo left the `שותפים מרכזיים לעשייה` card is off `/matazim/` and `/matazim/about/` for now (this sets REQ-M.5g aside at Lital's word). `logo.png`, `partners/` and the `.mz-partners` styles stay in static. The words naming רשת עתיד and מתנדבי אינטל are unchanged. | DONE |
| REQ-M.214 | Beside each name: passed, or did not pass, and the student is told | C41. On `/matazim/leader/tests/` a row not approved has `<p class="mz-entrance-choice">` with `approve` (`עבר/ה: אישור והכנסה לסיירת`) and `not_passed` (`לא עבר/ה: לא לאשר`). `entrance_review.not_passed` returns the hand-in with `EntranceAttempt.not_passed = True` and sends `GOOD_LUCK_TEXT` (bell and mail), no note needed; on a hand-in already sent back for fixing it keeps the note and only marks and tells. Approving clears the mark. The row tag reads `לא עבר/ה, נשלחה הודעה` and the button does not offer itself twice. `החזרה לתיקון` with a required note is in `<details class="mz-entrance-fix">`. Looking as a leader (REQ-M.207) shows the two buttons disabled, with no form. SPR-M.80's `luck` box is gone; the `luck` action still works. The student may still try again. | DONE |
| REQ-M.215 | The leader sees the student's whole year | C42. `/matazim/leader/students/<id>/` has `<section id="mzStudentPath">` `המסלול השנתי` first, rendering `track.path_steps` for that student through `templates/matazim/_year_path.html`, the partial `my_path.html` also uses. Seven steps in her order: `2 הדרכות סקראץ'` (scratch, scratch-advanced), `הגעה ליום שיא באינטל`, `2 הדרכות טינקרקאד` (tinkercad, arduino-tinkercad), `2 הדרכות לבחירה` (any other certificate; beyond two the word adds `ועוד N לבחירה`), `השתתפות ביום הדרכה טובה`, `2 פרקטיקומים`, `הגעה ליום שיא מסכם`. Course steps read `N מתוך 2`. On the leader's page the badge is `השלב הנוכחי` and there are no links to the student's learning pages. Under the path: `מעבר לשש ההדרכות במסלול, אפשר ללמוד עוד הדרכות לבחירה, כמה שרוצים.` Migration 0048 moves the seeded winter row from Python to `שתי הדרכות טינקרקאד והכנת תוצר.` only if unedited. | DONE |
| REQ-M.216 | בוגרי מטצים: a button, and joining with a parent's signature | C43. `בוגרי מטצים` on the logged-out home (her logged-out menu of 2026-10-15 stays about and registration) (`#mzHomeGraduates`), under the test button at stage `test`, and in the footer, all to `/matazim/graduates/`. A visitor gets registration and sign-in, both with `?next=/matazim/graduates/join/`. The form asks a full name, the school (from `School`), the leader (approved and active leaders only, those at the chosen school first), the parent's full name and email, a consent tick, and a signature drawn on a canvas, kept as a PNG data URL (`Graduate.guardian_signature`, checked to be a real PNG). The leader gets a bell and a mail without the name. A graduate is never at a learner stage, so is not sent to the entrance test; home and sign-in land on the space. Her welcome text is at the top of the space, with `:` for her dash, הדרכות for her word, and no emoji. Waiting for the leader: only a waiting note naming the leader (REQ-M.222, 2026-11-17). | DONE |
| REQ-M.217 | כל ההדרכות שלי | C43. An approved graduate may take every live `OfferedCourse` and the required two (`access.visible_course_slugs`), listed with their progress and a link into `/matazim/learn/`. | DONE |
| REQ-M.218 | לומדים AI, and איך מעבירים שיעור with the kit | C43. Two shelves of `GraduateResource` rows (title, a few words, a link), added and removed by the programme team on `/matazim/staff/graduates/`. The teaching section has `להדרכה טובה, לחצו כאן`, which opens her attached kit (`matazim/files/good_teaching_kit.pdf`) inline, for graduates, leaders and the team only. | DONE |
| REQ-M.219 | הפרקטיקום שלי, 120 hours approved by the leader | C43. `/matazim/graduates/practicum/`: a report has the date (not in the future), the place, the topic, the hours (0.5 to 12, in halves) and an insight. It waits for the leader, who approves it or returns it with a note (bell). Only approved hours count: `N שעות אושרו מתוך 120`, what is left, and what waits. A report not yet approved can be deleted by its author. | DONE |
| REQ-M.220 | ימי השיא שלנו | C43. `GraduateDate` rows, seeded once by migration 0050 with 17.12.2026 and 24.5.2027, edited by the team on `/matazim/staff/graduates/`. | DONE |
| REQ-M.221 | The leader and the team follow the graduates | C43. `/matazim/leader/graduates/` (a tile on the leader's home): waiting graduates with `אישור ההצטרפות`, approved ones, each with the parent's approval and signature, progress in the הדרכות, practicum hours, and waiting reports to approve or return. `/matazim/staff/graduates/` (a tile on the team's home): every graduate grouped by school and leader, with the same lines, plus the dates and the content. The team may approve a joining too. API: `graduates` (read, `approve`; the signature is never returned), `practicum-reports` (CRUD for the author until approved, `approve` and `return` for the leader), `graduate-dates`, `graduate-resources`. | DONE |
| REQ-M.222 | Two doors, and a graduate enters only once approved | C44. The logged-out home's hero has `#mzDoors`: `#mzDoorStart` (register, then the entrance test) and `#mzHomeGraduates` (`/matazim/graduates/`); the separate graduates' button lower on the page is gone. `gate.graduate_waiting(user)`: a `Graduate` with no `approved_at`. `entrance_gated` and `graduate_gated` (on ההדרכות, המסלול שלי and the community) send such a person to `/matazim/graduates/`, which shows them only `#mzGradWaiting`: no welcome, no parts, no dates, and no הפרקטיקום שלי in the menu. Supersedes the last sentence of REQ-M.216. | DONE |
| REQ-M.223 | The team sees the graduates' space as a graduate | C45. `/matazim/graduates/preview/` (`graduate_views.graduates_preview`), for whoever may preview the member stage (root, a program manager, an approved leader); a student or a waiting leader gets 403. It renders `graduates.html` as an approved graduate sees it: the welcome, all the programme's הדרכות at 0%, the two shelves and the peak days the viewer's institution has, 0 of 120 hours, and the practicum button shown but disabled. A bar says it is a view only, with a way back. Nothing is made. Linked as "מה הבוגרים רואים" on `/matazim/graduates/` for the team and leaders, `/matazim/staff/graduates/` and `/matazim/leader/graduates/`. | DONE |
| REQ-M.224 | The graduates' space as squares | C46. `graduates.html` for an approved graduate: the welcome, then `#mzGradTiles`, six squares in this order: `#mzGradCourses` (to `/matazim/graduates/courses/`, the cards of `_course_card.html`), `#mzGradPracticum` (the 120 hour track, to the practicum page), `#mzGradTeaching` (the kit button and `/matazim/graduates/teaching/` with the six steps and the teaching shelf), `#mzGradAi` (`/matazim/graduates/ai/`, the AI shelf), `#mzGradAsk` (REQ-M.225) and `#mzGradDates`. The whole square is the link. The pages open to an approved graduate; to the team and approved leaders as the preview of REQ-M.223 (bar, nothing saved); anybody else goes back to `/matazim/graduates/`. | DONE |
| REQ-M.225 | שואלים את ה AI | C46. `/matazim/graduates/ask/` (`graduate_views.graduates_ask`): topic, audience, length, what help is needed and a free line; the page puts together a Hebrew question to copy into an AI tool, with three rules (privacy, check the answer, ask again). Built in the browser: no form is posted, nothing is sent or kept. Same readers as REQ-M.224. | DONE |
| REQ-M.226 | The graduates' yearly track: meetings the leader confirms | C48. Model `GraduateMeeting` (number, title, optional date, institution), seeded once with מפגש 1, היכרות עם התכנית (migration 0052); `GraduateAttendance` is the leader's confirmation (one per meeting and graduate). The graduate sees `#mzGradTrack` on `/matazim/graduates/practicum/`, each meeting `ההשתתפות אושרה` or `מחכה לאישור המוביל/ה`. The leader's `/matazim/leader/graduates/` has `#mzGradMeetings`: per meeting, the approved graduates not yet confirmed are ticked, one button confirms them, and a confirmation can be taken back (`/matazim/graduates/meeting/<id>/confirm/`). Only the graduate's own leader or the team; never a waiting graduate. The team adds and deletes meetings in `#mzGradMeetingsEdit` on `/matazim/staff/graduates/`. API: `graduate-meetings`, `graduate-attendance`. | DONE |
| REQ-M.227 | The leader approves the הדרכות a graduate finished | C48. `GraduateCourseApproval` (graduate, course slug). A finished הדרכה shows on the graduate's card for the leader with `אישור ההדרכה` (`/matazim/graduates/<id>/course-approve/`, refused unless finished); the graduate's card reads `הושלמה, מחכה לאישור המוביל/ה` until then and `הושלמה ואושרה` after. API: `graduate-course-approvals`. | DONE |
| REQ-M.228 | The first-year students' year path starts with מפגש 1, confirmed by the leader | C49. Model `StudentMeeting` (number, title, optional date, institution), seeded once with מפגש 1, היכרות עם התכנית (migration 0054); `StudentAttendance` is the leader's confirmation (one per meeting and student). `track.path_steps` puts the meetings first, each `ההשתתפות אושרה` or `מחכה לאישור המוביל/ה` (or `בהמשך` before its date), on `/matazim/my-path/` and on the leader's page about one student. The leader's `/matazim/leader/students/` has `#mzStudentMeetings`: per meeting, their students not yet confirmed are ticked, one button confirms them, and a confirmation can be taken back (`/matazim/leader/meeting/<id>/confirm/`). Only students in `visible_students`; never the student. API: `student-meetings` (a program manager writes), `student-attendance`. | DONE |
| REQ-M.229 | The graduates' yearly process, explained | C50. `/matazim/graduates/process/` (`graduate_views.graduates_process`), open to anybody: the steps of the year, the 120 hours and who approves them, what is expected, who accompanies them, and how to get in (register, the form, the leader's approval). Linked as `#mzGradProcessLink` from `/matazim/graduates/` (visitor and graduate) and `/matazim/leader/graduates/`. | DONE |
| REQ-M.230 | The student records their own presence at a meeting of the year path | C51. Changes REQ-M.228: `track.meeting_rows` reads `הנוכחות נרשמה` or `עוד לא נרשמה נוכחות` (never `מחכה לאישור המוביל/ה`); `_year_path.html` shows `הייתי במפגש` (and `ביטול הרישום`) on the member's own path, not on the leader's view, never for a meeting dated in the future; POST `/matazim/my-path/meeting/<id>/present/` (`path_views.my_meeting_present`) writes a `StudentAttendance` for the person's own `Student` row only. The API lets a student write their own row; a leader or the team still writes for students they see. The leader's `#mzStudentMeetings` reads `נוכחות במפגשים`. The graduates' track (REQ-M.226) is unchanged and was asked about. SPR-M.90 |
| REQ-M.231 | A leader brings a student in without the test | Naomi, 2026-11-19 (C52). Each leader has a grade 9 link (joins the class at once; the entrance test is waived and recorded as `MemberProfile.entrance_waived_at`/`_by`, never as passed) and a grade 10 link (the graduates' form with the leader fixed, approved on sending). Both are separate secrets from the join code (`Leader.direct_code`, `Leader.graduate_code`), shown on the leader's page and the team's page of the leader, never by the API, and replaced with the join link. A parent's consent and signature are still asked. | DONE |
| REQ-M.232 | What a leader made, the leader may delete, after a question | C53. POST `/matazim/classes/` with `action=delete_class` and `class_id` deletes the leader's own `StudyClass` (scoped to the acting leader, refused while a program manager looks as a leader, REQ-M.207); the students stay and the page says `הכיתה נמחקה`. Every form whose button deletes carries `data-mz-confirm`, and one handler in `base.html` sends it only after `window.confirm` says yes. A guard test fails any template with a `מחיקה` button and no question (`delete_me` keeps its stronger email check). |
| REQ-M.233 | A graduate follows a group of grade 9 students | C54. Models `MentorGroup` (one per approved graduate, made on first visit, `code` the invitation secret), `MentorMembership` (one per student: `requested` or `active`, by `invite` or `request`), `MentorMessage` (to one student, or to the whole group when empty) and `MentorSession` (date, topic, who was there); migration 0056. Scope: `access.mentor_students` (active members only), never `visible_students`; `visible_mentor_*` for the API, where a student sees only their own row and their own messages, never the other members. Pages: `/matazim/graduates/group/` (invitation link and a new one, requests, members with progress, messages, meetings and attendance, take out), `/matazim/graduates/group/<student id>/` (the year path with `for_leader`, the הדרכות started, personal messages; 404 for anybody not an active member), `/matazim/graduates/group-link/<code>/` (who, what they will see, one button; only a student at stage member), `/matazim/my-graduate/` (privacy lines, request from the graduates of the student's school, waiting and cancel, messages, meetings, leave). `#mzPathMentor` on המסלול שלי and `#mzStudentMentor` on the leader's student page. Notifications `mentor_request`, `mentor_joined`, `mentor_message`, mailed as a pointer without the words. Every remove, leave and delete asks first. API: `mentor-groups` (read), `mentor-memberships` (create a request, `accept`, delete), `mentor-messages`, `mentor-sessions`. | DONE |
| REQ-M.234 | A leader types students in by hand | C55. `/matazim/leader/add-students/` (acting leader; refused while a program manager looks as a leader): a textarea, one line per student, a full name and an email in any order, up to 60. Per line, reported back: no account, so one is made (`create_user` with no usable password, `display_name`, `MemberProfile.entered_via_matazim`, the leader's school), joined and mailed; an account that is nobody's student, joined unchanged; `already`, `other` (another leader's), `removed` (REQ-M.203), `not_student` (staff, leader, candidate, graduate) and `bad` change nothing. Joining waives the test as REQ-M.231 does and writes one history line; with the consent gate on (REQ-M.84) the student is `pending_leader` instead. `/matazim/first-entry/<uid>/<token>/` (Django's token generator) lets an account with no usable password choose one and signs it in; it never opens an account that has a password. The page lists "נוספו ועוד לא נכנסו" with each link and a resend. No new model, so no new API. | DONE |
| REQ-M.235 | The manual add finishes in time | C56. In `add_students`, each welcome mail goes through `get_connection(requests_timeout=MAIL_TIMEOUT)` (8 s) and is tried only while less than `MAIL_BUDGET` (40 s) has passed since the add began; a mail not tried or not sent shows the line's link with "המייל לא נשלח", and the resend on the not-entered list still works. A provider error is never fatal. Worst case stays well under gunicorn's 120 s. | DONE |
| REQ-M.236 | A reading lesson says it is one | C58. On `/matazim/learn/<slug>/<n>/`, a lesson with no `bunny_video_id` (or no player configured) but with notes shows no empty player: one line, `data-lesson-kind="text"`, "בשיעור הזה אין וידאו, וזה בכוונה: זה שיעור קריאה", linking to `#mzLessonText`, the written lesson's panel. A lesson with neither video nor notes keeps "השיעור הזה עדיין בלי וידאו." | DONE |
| REQ-M.237 | The leader approves every step of the year path | C59, C61. Model `PathStepApproval` (student, `step_key`, approved_by, approved_at; one per student and key; migration 0057). For a student with a leader, `track.path_steps` marks a step done only when approved; a step whose own part is done reads "<its word>, ממתין לאישור המוביל/ה" (status doing, so it is the current step) and an approved one "אושר על ידי המוביל/ה". A meeting attendance recorded by someone other than the student (the roster, REQ-M.228) counts as approved. On `/matazim/leader/students/<id>/` each step has `אישור השלב` / `ביטול האישור` (only keys the path has; read only while looking as a leader). When all steps are approved, the student's path and the leader's page say the path is finished (`#mzPathComplete`). No leader, no change. API `path-approvals`: the student reads their own, the leader or team writes for students they see. | DONE |
| REQ-M.238 | Two more electives, for March | C62. `track.path_steps` adds `electives_march` ("2 הדרכות לבחירה נוספות, לחודש מרץ", month "מרץ 2027") after `good` and before `practicum`. Finished הדרכות outside Scratch and Tinkercad count first for `electives` (two), then for `electives_march` (two); beyond four the March step says "ועוד N לבחירה". The leader approves it (REQ-M.237); the API accepts the key. | DONE |
| REQ-M.239 | מגמות: the programme over time | C63. `analytics.report(user, days, bucket, course, school)` reads the population (`visible_members` minus leaders, program managers and root; REQ-M.88, REQ-M.97) and every dated row about them since twice the period back, in a fixed number of queries: `UserVideoProgress.completed_at`, `LessonModelSubmission.created_at`, `Enrollment.enrolled_at`, `CourseCertificate.issued_at`, `ActivityEvent.at`, `MemberProfile.first_seen_at`, `EntranceAttempt.submitted_at`, `Student.joined_at` and `certified_at`. Buckets are Israel's day, a week from Sunday, a month. Series on the stacked chart keep a fixed order (the required track first, then by activity, at most three named and the rest אחר), so a הדרכה keeps its colour whatever the period. Charts are HTML and CSS from server numbers, each with its table; colours validated for colour-blind separation on both themes. `ActivityEvent` is written by `analytics.record` from the lesson views, the project save, the test POST and the course finish; never raises; one row per sitting (ten minutes). `/matazim/staff/trends/` is `is_program_manager`; `activity-events/summary/` the same for the API. Held by `tests/test_spr_m_96.py` and the screen contract. | DONE |
| REQ-M.240 | תמונת מצב: students and finished הדרכות, by school | C64. `snapshot.snapshot(user)` reads the population and each student's school as מגמות does (`analytics.population`: `visible_members` minus the adults; REQ-M.88, REQ-M.97) and counts each student's `CourseCertificate` rows (RULE-3), in a fixed number of queries. Bands: 2 or more, 1, none, with their share of the registered; per school the same, most students first and "לא צוין בית ספר" last. Counts only, never a name. `/matazim/staff/snapshot/` is `is_program_manager` (403 for others); `activity-events/snapshot/` the same for the API. Held by `tests/test_spr_m_100.py` and the screen contract. | DONE |
| REQ-M.241 | תמונת מצב, the right students and the progress so far | C65. Supersedes REQ-M.240's population and its meaning of finished. `snapshot.snapshot(user)` reads `access.visible_students` minus `REJECTED` and `REVOKED`, each in `schools._school_of`'s school, so its numbers equal כל בתי הספר's. A path הדרכה (`track.PATH_COURSE_SCRATCH` then `PATH_COURSE_TINKERCAD`) is finished when `progress.cohort_progress` reads every lesson done or the `CourseCertificate` is held; started when a lesson is done or there is an `Enrollment`. Bands on the Scratch pair: two, one, started, not started; per school two, one, not yet. Per path הדרכה: started, finished, certificates, average share of lessons. `not_joined`: profiles from a school with no student row (`schools._not_started_by_school`), a number only. Fixed query count; counts only. Held by `tests/test_spr_m_101.py` and `test_spr_m_100.py`. | DONE |
| REQ-M.242 | A finished lesson says it is finished | C66. `lesson_done.lesson_states(user, course)` reads babook's `UserVideoProgress` by the rule of `progress.cohort_progress` (a lesson with a required quiz, or a reflection on a certificate course, needs `quiz_passed`): done, needs an answer, or not yet. `POST /matazim/learn/<slug>/<order>/done/` and `POST /matazim/test/lesson/<order>/done/` (sign-in; the הדרכה through `access.visible_course_slugs`; nothing written while previewing, REQ-M.198) call `lesson_done.mark_done`, which hands the lesson to babook's own `video_progress_heartbeat` on the server (RULE-3, REQ-M.14; the test of RULE-3 forbids writing the row here): percent 100, `completed_at` once, `quiz_passed` never lowered. The lesson page shows `#mzLessonState`: "✓ השיעור הושלם בהצלחה" (with "כל הכבוד!" right after the press) and the next lesson as the main button, or what is still open with a link to the question; the finish form only while not yet. A correct quiz answer or a saved reflection returns to the lesson to show it. The lesson lists of the הדרכה and of the entrance test tick by the same rule. Held by `tests/test_spr_m_102.py`. | DONE |
| REQ-M.243 | The leader corrects a student's name | C67. On `/matazim/leader/students/<id>/`, `action=rename` with `display_name` (2 to 150 characters, spaces folded) sets babook's `UserProfile.display_name` for that student, the name every screen and the certificate print. Only through `visible_students` (another leader's student is 404, anyone else 403); refused while looking as a leader (REQ-M.207). Each change writes `history.record_note` ("שינוי שם: <old> ← <new>"), shown on the history as what happened, not as a stage change. Held by `tests/test_spr_m_102.py`. | DONE |
| REQ-M.244 | One name for a student, never a stored list | C68. `names.person_name(user)`: `UserProfile.display_name`, else `first_name last_name`, else the email, else the username. Read by `landing.leader_dashboard` (האזור שלי), `roster_views.roster` and its meeting rows, the student page (title and heading), `schools._name`, `cohort_views._name`, and `certification._display_name` (the same order, so the certificate agrees). `open_class.display_name` keeps its placeholder (never the email). `roster`, `student` and `leader_home` are `never_cache`; their pages carry `data-mz-fresh`, and `base.html` reloads such a page on `pageshow` when it comes from the back-forward cache. Held by `tests/test_spr_m_103.py`. | DONE |
| REQ-M.245 | תמונת מצב by school and by month | C69. `snapshot.by_month(ids, school_by_uid, cert_at, school_order)`, returned by `snapshot.snapshot` as `months` (and so by `activity-events/snapshot/`): `{"all", "schools"}`, each block `{school, students, one, two, rows}`, a row per month (`key` YYYY-MM, `label` Hebrew month and year) from the first month with a counted lesson or a finish, at most twelve, to this month, in `Asia/Jerusalem`. `active` and `lessons`: path lessons counted by `progress.cohort_progress`'s rule, dated `completed_at` or else `updated_at`. `one`, `two`: students who by the month's end had finished at least one, and both, of `PATH_COURSE_SCRATCH`; a הדרכה is finished at its last counted lesson or at `CourseCertificate.issued_at`, whichever is first, so the last row equals the bands. Schools in the order of the schools table. Fixed query count; counts only; `is_program_manager`. Held by `tests/test_spr_m_104.py`. | DONE |
| REQ-M.246 | תמונת מצב for one school | C70. `snapshot.snapshot(user, school=None)`: `school_choices` lists the schools of the reader's students (`schools._school_of`, most students first, `NO_SCHOOL` last); a `school` in it narrows the students to that school before anything is counted, so every number on the page is that school's; a name not in it is ignored (all the schools). Returns `school` and `school_choices`; `months.all` carries the school's name and `months.schools` is empty; `not_joined` is that school's count. The page reads `?school=`, so does `activity-events/snapshot/`. `is_program_manager` only. Held by `tests/test_spr_m_105.py`. | DONE |
| REQ-M.247 | One school, one name | C71. `school_match.canonical(name, schools)`: `tidy` (no bidi marks, single spaces), `words` (geresh and quotes unified, punctuation dropped, the `COMMON` words left out); the list's name when exactly one school has the same words, else when exactly one has words inside the name's or containing them; otherwise the tidied name. `StudyClass.save` applies it against every `School`, so every report grouping by `school_name` (תמונת מצב, כל בתי הספר, the public counter) sees one name. Migration `0059` applies it once to the classes already there, `school_name` only. `/matazim/classes/` gives a leader a `datalist` `#mzSchoolList` of the active schools. Held by `tests/test_spr_m_106.py`. | DONE |
| REQ-M.248 | Other names of one school, and תמונת מצב in the menu | C72. `SchoolAlias` (school, name unique): another name of one school on the list. `school_match.canonical(name, schools, aliases)` returns the school's name when the name has the same words as exactly one alias; `StudyClass.save` passes `alias_map()`. Migration `0061`, once: the list's שמיר school becomes "עתיד שמיר רמלה" (people and graduates of any other שמיר school moved to it, those rows leave the list), "עתיד יצחק שמיר", "יצחק שמיר" and "שמיר רמלה" are kept as aliases, and every class is matched again. API `/matazim/api/school-aliases/`, program managers only. The staff menu has `#mzNavSnapshot` תמונת מצב after המובילים שלי. Held by `tests/test_spr_m_107.py`. | DONE |
| REQ-M.249 | A task on the year path, and Tinkercad in January | C73, C74. `Submission.task_key` (blank, or a key of `tasks.TASKS`; one task today, `tinkercad_task`, with its title, month and text). `track.path_steps` adds the task step after `tinkercad` (`_add_task`): the newest hand-in for it decides, an approved one always counts; approved is done (`אושר על ידי המוביל/ה`, `by_work`), waiting is doing, returned is `fix` and can be the current task, none is `טרם הוגש`. The step links to `/matazim/my-work/?task=tinkercad_task` only for a student with a leader. `my_work` reads `task` (GET or POST), shows the task, requires a file and saves `task_key`; `review` shows the task. `_approve_step` and the `path-approvals` API refuse a task key: it is approved on the hand-in. `SubmissionSerializer` takes `task_key` only if blank or a real task. Tinkercad step month `ינואר–פברואר 2027`; migration `0063` moves the seeded schedule row by its exact wording and date |
| REQ-M.250 | The grade 10 documents | C75. `static/matazim/docs/grade10-guide.pdf` and `lesson-plan-template.pdf`; migration `0063` adds a `GraduateResource` (section `teaching`, no institution, so every graduate) for each, only when no row has its title, linking to the static file |
| REQ-M.251 | Grade 9 and grade 10 apart, and who has no school | C76. `snapshot._students` and `schools.school_rows` leave out users with a `Graduate`; `snapshot.grade10` counts `visible_graduates` and approved `PracticumReport` hours; `school_choices(..., extra=)` offers a school with only grade 10; the no-school row links to `#mzSchoolNone` on כל בתי הספר |
| REQ-M.188 | Atid's look | C9. The palette, type scale, shape and header follow atidedu.org.il: burgundy `#870335` for action and links, orange-red `#FC5029` for accents and large display only, deep plum `#1E000C` for text, warm off-whites `#FBF6F5` and `#F9F1EF` for ground, peach `#F9DAB9` and lilac `#D5C2F9` as soft fills, pill-shaped buttons (their `border-radius: 50px`), and the new logo. Tokens in `matazim.css` only, so every screen follows at once and night mode is a palette swap. Every pairing is measured for contrast; orange never carries small text. The typeface is Rubik until Atid supplies its Polin (Q26). | TODO |

## 6. Open questions
| # | Question | Why it matters |
|---|---|---|
| Q4 | Does the מט״צ badge appear on public babook surfaces (profile, community, class pages)? | Chapter 10 argued yes, on the grounds that invisible status is not status. Full separation argues no. Not blocking: it only affects REQ-M.28. |
| Q5 | Litala's sign-off on the core change. Note her brief asks for **הקורסים שלי** as a site section, so she expects the site to *hold* the learning, not merely reflect it. The autonomy decision now gives her exactly that, which likely closes this rather than blocking it. Confirm with her. | Was blocking everything past the entrance funnel. Probably resolved. |
| Q6 | Production already has the old tables and, possibly, real rows. Confirm nobody has applied before we drop them. | Blocks the retirement migration in SPR-M.1. |
| Q9 | Terminology: her brief says תלמידים and מובילים, our docs say מט״צים and מובילי בית ספר. **Also קורסים vs הדרכות**, noted 2026-09-11: babook's standing brand rule is הדרכות and never קורסים, but Litala's information architecture names the section הקורסים שלי and REQ-M.5 and REQ-M.59 encode that. The product currently does both, and not at random: **הקורסים is the section name, הדרכות is the body copy**. That is defensible, and it is also exactly the kind of split that decays into randomness once four people are writing screens. | Cosmetic but pervasive. The section-name-versus-body-copy split needs to be either written down as the rule or collapsed into one word. |
| Q14 | **Is a class load-bearing?** At forty across the network a leader has one or two students per school and `school_name` *is* the group, so nobody needs to create a class. At twelve hundred a leader carries about forty-five and has to split them. | Decides whether class creation belongs in a leader's first run. Defaulted rather than blocked: a class is offered and never required, which is correct in the small world and merely incomplete in the large one. Revisit the day any single leader passes about twenty students. |
| Q15 | **Which world does an uninvited student land in?** Two places feel it. `joinable_leaders()` lists every active leader on the platform, so the open door would show one institution's staff to another's applicants. And `visible_students` folds unclaimed students into every program manager's view, because the alternative makes a teenager invisible to the only person who could help. Someone arriving by invite is already inside a world; someone arriving cold has not declared one. **Recommendation, 2026-09-11: scope by school, not by institution.** A fourteen-year-old does not know which organisation runs their programme, and should not have to; they know which school they attend. So the open door asks that first and then lists the leaders teaching there. It needs no new model, because `StudyClass.school_name` already carries it, and it fixes the confusion as well as the leak: a kid in Ramla is not offered a teacher in Modi'in even today, with one program manager. Unclaimed students stay visible as they are, since somebody with no school named yet still needs reaching. |
| Q12 | The public path shows four stages (לומדים, יוצרים, מדריכים, משפיעים) while the program has five, with מתמיינים first. Deliberate? | Cosmetic if deliberate, confusing if not. My reading is deliberate: מתמיינים is the entrance test, which has its own CTA. |
| Q16 | **Answered 2026-10-12.** Does the entrance test gate joining a leader by code? No. It is a leader's optional choice and runs in parallel (REQ-M.177, REQ-M.178). | Kept here so the thread of the decision is not lost. |
| Q17 | **Which Arduino?** Babook has two: `arduino-tinkercad` (1, intro to electronics) and `arduino` (2, control and sensors). Avi said "Arduino". **Default: both are open.** Python is `python`, MicroPython is `micropython-thonny`. | The seed list of REQ-M.163. A flag flip on the pool screen if wrong. |
| Q18 | **Do members of a class see each other?** **Default: no.** Each sees the class name and the owner, nothing about the others. | Privacy of minors among minors. Cheap to widen later, impossible to take back. |
| Q19 | **Does opening a class need a verified email, or an age floor?** Avi's example is a pupil opening a class, so no floor. The exposure is names of other minors, bounded by REQ-M.169 and by nobody being addable. **Default: neither; revisit if a class is reported.** | Whether a stranger with a throwaway account can host children. The narrow lens and consent-first join are the mitigation. |
| Q20 | **The limits of REQ-M.174.** 10 classes per owner and 100 members per class are guesses. | Abuse ceiling. One constant each. |
| Q21 | **Hebrew word for the owner.** Avi said מורה. מדריך/ה would collide with the stage name מדריכים. **Default: מורה.** | Every string on the class screens. |
| Q22 | **Confirm the list of leaders to apply to is retired for new people** (REQ-M.165). It follows from "without the code he can only learn", and it closes Q15 for new arrivals, but it removes a door that works today. Existing applications are untouched. | Whether a pupil with no code and no teacher has any way to reach a leader. Today they could ask; after this they cannot. |
| Q23 | **The defaults of REQ-M.178.** Existing leaders migrate to "test required" so nothing changes today; new leaders start with it off. And when it is off, certification skips condition one. Both are my reading of "optional, a leader can choose". | Whether any leader's students can reach certification without ever having taken the test. If Avi wants the test always recorded before certifying, condition one stays and only the *joining* part changes. |
| Q24 | **Answered 2026-10-15 by Avi: 2026.** The patrol deadline is 15.11.2026; the mail's 2027 was a typo. | Kept so the thread of the decision is not lost. |
| Q25 | **Does the hand-in gate (REQ-M.179) reach people with no leader?** Her sentence says "to the leader". Someone who joined through the open door has none, so there is no one to hand it to. **Built so the gate applies to anyone who has a leader and not to anyone who does not.** | Whether an open-door learner can ever hold a certificate from this site. If she wants it closed for them too, the open class owner would have to become the person handed to. |
| Q26 | **Answered 2026-10-15 by Avi: "Font - ok".** Rubik stays; `--mz-font` is the one line if Atid supplies Polin later. | Kept so the thread of the decision is not lost. |
| Q28 | **Answered 2026-10-15 by Avi: "Litala's definition is priority".** Request #12 reaches everyone, the open door included; see REQ-M.189. | Kept so the thread of the decision is not lost. |
| Q27 | **Answered 2026-10-15 by Avi: the product must be approved by the leader**, not merely handed in (REQ-M.179). | Kept so the thread of the decision is not lost. |

**Closed:** Q1 start clean, new Django app (2026-09-09). Q2 מט״צים-branded auth
over shared accounts (2026-09-09). Q3 courses render inside the shell
(2026-09-09). Q7 brand direction, settled by Litala's three prototype screens
(2026-09-09), read in `prototype/README.md` and summarised in section 3.2.
Q10 scale (2026-09-11): the wrong question. The data model is scale-invariant,
so nothing about the schema or the roster screens hangs on the cohort size.
Build for the larger number wherever it is cheap and reversible (search, paging,
and an admin who lands on counts rather than on a list of every student), all of
which reads correctly at forty and is the only usable option at twelve hundred.
The two real questions inside it are now Q13 and Q14.
Q11 minors' consent (2026-09-11): a parent or guardian consents for anyone under
18, recorded with a timestamp, and a school's paper consent is recorded by an
admin rather than assumed. Written as REQ-M.84.
Q8 authoring (2026-09-20): **content is created in babook only.** Avi: "Content is created only in babook. Matazim utilize them. If matazim wants new content they need to ask and hope babook will implement." So there is no authoring surface inside these walls, now or later, and the largest unbuilt item in Litala's brief is unbuilt on purpose rather than pending. מט״צים consumes the catalogue and decides only *who sees what* (REQ-M.146), which is the line: babook owns the content, מט״צים owns the exposure. This also answers her הקורסים שלי expectation in Q5 the way the product already behaves: the learning is held here and authored there. Note the cost he accepted with it: the programme cannot fix its own teaching material, and a gap in it is a request to another team rather than an afternoon's work.
Q13 who grants certification (2026-09-11): **the leader does**, not Avi and Naomi.
A leader certifies their own student by hand, gated on the entrance test and the
two Scratch certificates (REQ-M.76 to REQ-M.78). This is the answer that scales:
the people doing the granting grow with the cohort, because they are the same
people doing the teaching. The 1,250 / 120 / 28
figures came from Litala's prototype stats band, which Avi had stripped off the
home page as invented numbers.

## 7. Reference

Superseded material, kept for history: `docs/main_spec.md` Chapter 10,
`docs/backlog.md` EPIC-10, the site brief from Litala Aviv of 2026-08-03, and
the scoping conversation of 2026-08-08.
