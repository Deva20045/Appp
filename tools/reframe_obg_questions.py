#!/usr/bin/env python3
"""Editorial re-audit overlay for the Obs (obstetrics, `obg`) subject.

Fixes the defects catalogued in tools/OBS-AUDIT.md WITHOUT removing a single
question: counts stay 24 chapters / 342 units / 2,710 questions, and every
option set keeps four choices with a valid answer index.

Categories applied (see MANIFEST notes inside main):
  fillup_label        strip the redundant "Fill up: " stem prefix
  notes_tail_stem     drop the redundant "according to the notes?" stem tail
  option_boilerplate  strip "is the listed … as per the notes" and
                      "… with appropriate counselling and management as per notes"
  sec_prefix_option   strip a "<section title> — " prefix repeated into options
  patA_wrapper        strip the broken "Advise that … is the correct … for this
                      patient at this gestation" option wrapper (scenario items)
  tf_stem             rebuild "Which statement about X — <fragment> is TRUE?"
                      into "Which of the following statements about X is TRUE?"
  manual_stem         hand-re-authored stems (broken templates, telegraphic
                      fragments, answer leaks)
  manual_option       hand-re-authored option text (grammar after wrapper strip)
  option_rotation     move the stored answer position to a uniform cycle so the
                      bank no longer stores 76% of answers first (content-neutral:
                      same option texts, same answer, reordered)

Every change is recorded in tools/obg-question-revisions.json with full
before/after state so the baseline bank can be reconstructed exactly.
Source question IDs, explanations, pages, sections, formats, unit ranges,
chapters and all other subjects are untouched.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BANK_PATH = ROOT / "bank.json"
MANIFEST_PATH = ROOT / "obg-question-revisions.json"

# ---------------------------------------------------------------- manual ----
# Hand-re-authored stems. Key = obg question index (source order).
MANUAL_STEMS: dict[int, str] = {
    # --- scenario items whose vignette stated the answer and whose options were
    #     wrapped in "Advise that … is the correct … at this gestation" (patA) ---
    34: "What do ovarian reserve tests actually assess?",
    46: "How many follicles are present in the ovary at birth?",
    47: "What is the ovarian follicular pool by puberty?",
    51: "What can a zygote up to the 8-cell stage form?",
    52: "Which sequence best describes the migration of primordial germ cells?",
    58: "How long does in vitro capacitation take?",
    287: "How is an elderly primigravida defined?",
    288: "Which is the earliest probable sign of pregnancy on bimanual examination?",
    290: "Which sign refers to marked pulsations felt in the lateral vaginal fornices?",
    296: "External abdominal ballottement becomes evident from which week of gestation?",
    672: "What gross congenital-anomaly risk is assigned to an HbA1c of at least 10%?",
    675: "Which tool is listed for detecting fetal congenital anomalies in diabetes?",
    677: "Which organ system is most commonly affected by congenital anomalies in diabetes?",
    679: "Which cardiac anomaly is the most specific in diabetic embryopathy?",
    682: "What folic acid schedule prevents congenital anomalies in diabetic pregnancy?",
    836: "A pregnant woman's severe BP stays high after the 15-minute repeat. What should be done?",
    845: "What urine dipstick protein level is the stated OPD screening threshold in pregnancy?",
    849: "Which finding counts as a severe feature of pre-eclampsia?",
    858: "Which of these is a non-differentiating feature in the severity-assessment table?",
    874: "PRES is described as oedema localised to which region?",
    988: "Which retinal condition is termed Purtscher retinopathy?",
    993: "A woman with eclampsia improves and her fetal heart sounds normalise. What does the source direct?",
    1014: "Which drug class is listed as contraindicated in pregnancy?",
    1018: "For which condition may diuretics be used in pregnancy?",
    1022: "What is the stated therapeutic range of magnesium sulfate?",
    1028: "How many 1-g ampoules are needed for the 10-g IM loading dose of the Pritchard regimen?",
    1035: "What must be present before magnesium sulfate maintenance is started?",
    1036: "What minimum respiratory rate is required before magnesium sulfate maintenance?",
    1041: "What is the first sign of magnesium sulfate toxicity?",
    1255: "Which is the most common endocrine cause of recurrent pregnancy loss?",
    1257: "Which is the most common uterine cause of first-trimester abortion?",
    1259: "Which group lists the acquired uterine causes of recurrent pregnancy loss?",
    1267: "Which investigation is listed as NOT done in the recurrent-loss workup?",
    1274: "What is the normal cervical length in pregnancy?",
    1279: "What happens to the cervix as it dilates?",
    1418: "Which method is listed for second-trimester abortion?",
    1426: "How does mifepristone act?",
    1431: "What route ranking for medical abortion does the source give?",
    1434: "When is follow-up arranged after medical abortion to ensure completion?",
    1442: "Which of these is a listed contraindication to medical abortion?",
    1448: "Cardiac activity is present on scan after medical abortion. What is done next?",
    1453: "Which method is described as the best MTP method at 9–12 weeks?",
    1455: "Which instrument is used to dilate the internal os in suction evacuation?",
    1752: "How does a type 3 placenta previa present?",
    1756: "How do revealed, concealed and mixed abruptio differ in clot and bleeding?",
    1759: "How do grade 1 and grade 2 abruptio differ?",
    1760: "Which features define grade 3 abruptio?",
    1761: "Which are the predisposing factors for abruptio placenta?",
    2319: "What intrauterine pressures are recorded in the 1st stage, 2nd/3rd stage and at basal tone?",
    2327: "What do hypotonic contractions lead to, and how are they managed?",
    2337: "How much does the occiput rotate, at what level, and how is the rotation divided?",
    2338: "What is crowning?",
    # --- garbled stems: template prefix with a fact truncated mid-word ----------
    266: "According to standard obstetric definitions, which range covers the second trimester of pregnancy?",
    271: "A pregnant woman reports an LMP of January 10th and has a regular menstrual cycle length of 35 days. What is her corrected EDD?",
    276: "Intrauterine fetal death (IUD) / stillbirth is defined under standard obstetric criteria as fetal demise occurring at or beyond:",
    391: "What is the single most accurate ultrasound parameter for determining gestational age across the entire pregnancy?",
    396: "When measuring the biparietal diameter (BPD) in the second trimester, on which skull margins should the ultrasound calipers be placed?",
    464: "What is the primary cytogenetic diagnostic disadvantage of chorionic villus sampling (CVS) compared to amniocentesis?",
    469: "In the third trimester, what was the classic indication for performing diagnostic amniocentesis?",
    544: "What physiological acid-base state is characteristically seen on maternal arterial blood gas analysis during normal pregnancy?",
    549: "Approximately how much total elemental calcium does the fetal skeleton accumulate across pregnancy, and how is it supplied?",
    2128: "In anencephaly the most common presenting part is ______, and face presentation is most commonly seen in ______?",
    2133: "Match each suture with its location — sagittal : coronal : lambdoid?",
    2137: "Complete the terminology: vertex is the ______; frontal is any point on the ______; bregma is any point on the ______?",
    2202: "What are the durations of the latent and active phases — primigravida : multigravida?",
    2207: "Is a prolonged latent stage an indication for caesarean section — true or false?",
    2262: "Which features describe the WHO Labour Care Guide?",
    2267: "How is moulding denoted on the partograph?",
    2508: "Which are the indications for surgical management (incision and drainage with mattress-suture cavity closure) of a vulval haematoma?",
    2513: "Repair setting — 1st & 2nd degree : 3rd & 4th degree; suture material?",
    2670: "Uterine weight — after 1 week : 2 weeks : 4 weeks; and position at 1 and 2 weeks?",
    2675: "What does uterine artery Doppler show in the puerperium?",
    # --- tf "regarding <fragment>" stems --------------------------------------
    269: "Which range correctly defines the embryonic period?",
    278: "Which ultrasound finding is the earliest sign of intrauterine fetal death?",
    466: "Why is early amniocentesis before 15 weeks not recommended?",
    653: "Which of these contributes to congenital malformations in diabetic pregnancy?",
    2515: "In what order should a 3rd or 4th degree perineal tear be repaired?",
    # --- tf questions whose options repeated the section title -----------------
    273: "A pregnancy at 37w0d–38w6d is classified as:",
    394: "Up to what crown-rump length is CRL used for dating before BPD and head circumference take over?",
    398: "Between which weeks is the Level II anomaly scan (TIFFA) universally recommended?",
    636: "Maternal transfer to the fetus — which of these does NOT cross the placenta?",
    640: "Which antithyroid drug is the drug of choice in the first trimester?",
    647: "At what gestation does significant insulin resistance develop?",
    650: "Which maternal substance crosses the placenta to supply the fetus?",
    660: "Between which weeks does gestational diabetes usually develop?",
    2130: "Head attitude flexed : deflexed/neutral : partial extension : full extension corresponds to which presentations?",
    2135: "Which option correctly describes fontanelles and their number at birth?",
    2140: "Which is the longest anteroposterior diameter of the fetal skull, and where is it seen?",
    2210: "What is the normal rate of head descent in the active phase — primigravida : multigravida?",
    2260: "Who introduced the alert and action lines, and what minimum active-phase cervical dilatation rate do they imply?",
    2265: "What are the recommended recording intervals and normal fetal heart rate range in the modified WHO partograph — low risk : high risk : normal FHR?",
    2270: "Which graph plots the cervix as X and descent as O, with one box representing one hour?",
    2673: "Which pair correctly names the structure the lower uterine segment becomes and the cervical length after take-up?",
    2677: "Which trio of postpartum findings is correct — placental site take-up time, commonest endometriosis location, and fundal height at 2 weeks?",
    # --- broken fill-up stem with "according to the notes" in the middle ------
    629: "How does the thyroid gland normally change during pregnancy, and what does a goitre mean?",
    # --- fill-up stems truncated at the start ---------------------------------
    465: "The standard gestational window for mid-trimester diagnostic amniocentesis and its procedure-related fetal loss rate is ______.",
    545: "The biological advantage of maternal physiological respiratory alkalosis (low maternal pCO2 of 28-32 mmHg) for the fetus is ______.",
    652: "Why should a pregnant woman with diabetes avoid fasting, vomiting or diarrhea?",
    656: "Why are congenital malformations characteristic of pregestational diabetes but not typical of gestational diabetes?",
    659: "What differentiates A1 from A2 gestational diabetes is ______.",
    # --- fill-up stems with a duplicated ". is ______." tail ------------------
    2203: "Plotting of the active phase begins at ______ on the modified WHO partogram and at ______ on the WHO Labour Care Guide 2020; the latent phase is ______.",
    2259: "The Friedman curve was the ______ partogram and has a ______ shape.",
    2269: "In the modified WHO partograph, the interval for fetal parameters is represented by one small box equal to ______, and the three parts of the sheet are ______.",
    # --- match stems whose left items were template fragments ------------------
    50: "Match the cell potency with the correct detail — 1) Primordial germ cells are classified as pluripotent because 2) The human zygote up to the 8-cell stage is 3) The correct sequential migratory route taken by primordial germ cells is … A) Form all three embryonic germ layers B) Form both embryonic and extraembryonic tissues C) Epiblast → Yolk sac wall → Genital ridge → Gonads",
    280: "Match the dating and fetal demise with the correct detail — 1) A confirmed intrauterine fetal death retained for at least 4 weeks can precipitate 2) Intrauterine fetal death is defined as fetal demise at or beyond 3) While idiopathic causes are common overall, a commonly associated finding is … A) Disseminated intravascular coagulation (DIC) B) >= 20 weeks of gestation (or birth weight >= 500 g) C) Unrecognized intrauterine growth restriction (IUGR)",
    686: "Match the pre-GDM complications with the correct detail — 1) Insulin resistance in pregestational diabetes across pregnancy 2) The correct statement about antenatal surveillance in pregnancy 3) A listed increased-risk complication in pregestational diabetes is … A) It remains increased throughout pregnancy B) Serial growth scans and antepartum testing from 32-34 weeks are standard when control is poor or vasculopathy is present C) Pregnancy-induced hypertension",
    852: "Match the superimposed pre-eclampsia with the correct detail — 1) Why is aspirin considered in a woman with chronic hypertension 2) The urine protein:creatinine ratio that meets the listed proteinuria threshold 3) The dipstick protein result that is the OPD screening threshold … A) To prevent superimposed pre-eclampsia B) At least 0.3 C) At least +1",
    871: "Match the atypical eclampsia with the correct detail — 1) A postpartum seizure timing that is atypical for eclampsia is 2) An antenatal seizure timing that should be considered atypical eclampsia is 3) The investigation of choice for atypical eclampsia is … A) More than 48 hours after delivery B) Before 20 weeks of pregnancy C) MRI",
    1003: "Match the labetalol regimen with the correct detail — 1) The first IV labetalol dose in the regimen is 2) The sequence that correctly describes escalation of IV labetalol is 3) The maximum IV labetalol dose in the regimen is … A) 20 mg IV B) 20 mg, then 40 mg, then 80 mg, then 80 mg at 15-minute checks C) 220 mg",
    1008: "Match the hydralazine regimen with the correct detail — 1) The maximum hydralazine dose in the source is 2) The route for nifedipine in severe PIH is 3) First-line oral drugs for chronic hypertension are … A) 30 mg B) Orally, not sublingually C) Methyldopa, labetalol, and nifedipine",
    1037: "Match the MgSO4 monitoring with the correct detail — 1) The minimum urine output required before MgSO4 maintenance is 2) The first clinical sign of magnesium sulfate toxicity is 3) The serum magnesium level at which loss of the knee jerk occurs is approximately … A) At least 100 cc in 4 hours B) Loss of knee jerk C) 9–10 mEq/L",
    1039: "Match the Zuspan/Sibai regimen with the correct detail — 1) The IV loading dose in the Zuspan/Sibai regimen is 2) The IV maintenance infusion rate in the regimen is 3) The MgSO4 regimen recommended by ACOG is the … A) 4–6 g in 100 mL IV fluid over 15–20 minutes B) 1–2 g/hour in 100 mL IV infusion C) Zuspan/Sibai regimen",
    1252: "Match the recurrent abortion causes with the correct detail — 1) The most common group of causes of recurrent abortion is 2) The most common individual cause of recurrent abortion is 3) Recurrent abortion is defined as at least … A) Endocrine causes B) APLA syndrome C) 3; 20",
    1430: "Match the medical abortion protocol with the correct detail — 1) The day-3 drug and dose in the protocol is 2) The preferred route order for 800-microgram misoprostol is 3) Bleeding usually occurs after the day-3 misoprostol within … A) Misoprostol 800 micrograms B) Vaginal, then sublingual, then oral C) Within 4–6 hours",
    1766: "Match the PP vs abruptio risk factors with the correct detail — 1) The most common risk factor for abruptio placenta, with its recurrence, is 2) The item that is NOT a listed abruptio risk factor is 3) Risk factors common to both placenta previa and abruptio are … A) Previous abruptio; recurrence 15% B) Folic acid deficiency C) Increased maternal age, increased parity and smoking",
    # --- broken "is TRUE" item with self-contradictory option text -------------
    1767: "Which of these is NOT a listed risk factor for placenta previa or abruptio?",
    # --- further match stems with truncated/template left items ----------------
    49: "Match the menopause reserve with the correct detail — 1) At the onset of menopause, the number of follicles remaining is 2) Primordial germ cells are classified as pluripotent because 3) The human zygote up to the 8-cell stage is … A) Zero (depleted) B) Form all three embryonic germ layers C) Form both embryonic and extraembryonic tissues",
    292: "Match the clinical signs of pregnancy with the correct detail — 1) Which of the following signs or symptoms provides definitive evidence of pregnancy 2) Quickening—the maternal perception of initial fetal movements—is typically 3) At approximately 12 weeks of gestation, the uterine size corresponds to … A) Demonstration of fetal cardiac activity on ultrasound B) 18-20 weeks and 16-18 weeks, respectively C) At the upper border of the pubic symphysis",
    685: "Match the pre-GDM complications with the correct detail — 1) Which infection is specifically highlighted as an increased risk in pregnancy 2) What happens to insulin resistance in pregestational diabetes across pregnancy 3) Which statement about antenatal surveillance in pregnancy is correct … A) Asymptomatic bacteriuria B) It remains increased throughout pregnancy C) Serial growth scans and antepartum testing from 32-34 weeks are standard when control is poor or vasculopathy is present",
    1264: "Match the recurrent-loss investigation with the correct detail — 1) The targeted investigation used when an endocrine cause is suspected is 2) The targeted investigation used when a uterine cause is suspected is 3) The two etiologic tests routinely included after recurrent pregnancy loss are … A) TSH B) TVS C) APLA antibody testing and parental karyotyping",
    1270: "Match the cervical incompetence with the correct detail — 1) The history that supports cervical incompetence is 2) The non-pregnant test can support cervical incompetence by showing 3) The Foley catheter finding that supports cervical incompetence is … A) At least 3 painless second-trimester abortions B) Hegar dilator number 8 C) No. 16 Foley with a 1-mL inflated bulb passes without resistance",
    1420: "Match the second-trimester abortion with the correct detail — 1) Which surgical methods are listed for second-trimester abortion 2) Which prostaglandin is listed as an option for second-trimester abortion 3) Which non-prostaglandin medication is listed for second-trimester medical abortion … A) Suction evacuation and dilatation & evacuation B) Misoprostol C) Oxytocin",
    1445: "Match the medical abortion contraindications with the correct detail — 1) Which two conditions are listed as contraindications to medical abortion 2) Which pre-assessment test is included before medical abortion 3) Which blood test or grouping is included in pre-assessment for medical abortion … A) Porphyria and glaucoma B) Hemoglobin C) ABO/Rh grouping",
    1450: "Match the medical abortion assessment with the correct detail — 1) Which pre-assessment test is included before medical abortion 2) Which blood test or grouping is included in pre-assessment for medical abortion 3) Which statement about medical abortion is correct … A) Hemoglobin B) ABO/Rh grouping C) Any intrauterine device must be removed before starting, and the woman must have access to emergency surgical care",
    1741: "Match the PP vs abruptio with the correct detail — 1) The definition of abruptio placenta is 2) In placenta previa, uterine contraction and cervical dilatation lead to 3) The statement about bleeding in placenta previa that is TRUE is … A) Premature separation of a normally located (upper-segment) placenta B) Opening of venous sinuses of the intervillous space C) The placenta does not separate and no thromboplastin is released",
    2324: "Match the tachysystole, precipitate labour & hypotonic contractions with the correct detail — 1) The consequence of tachysystole and its CTG picture 2) Management sequence of tachysystole: 3) Precipitate labour is defined as completion of the second stage in … A) Fetal distress due to ↓ blood supply; prolonged deceleration B) Stop the oxytocin, turn her to the left, give oxygen, fluids if needed, then terbutaline C) <3 hours; perineal tear, hematoma, PPH",
    2331: "Match the augmentation of labour with the correct detail — 1) Absolute contraindications to ARM are: 2) In abruptio placentae, ARM is beneficial because it: 3) Indication for augmentation is slow progress (dilatation <1 cm/hr); the sequence with the head engaged is … A) Maternal HIV, genital herpes infection, IUD of fetus B) Confirms the diagnosis and accelerates the process of labour C) Engaged: ARM → 30 min → oxytocin; not engaged: oxytocin followed by ARM (↑ cord prolapse risk)",
    # --- telegraphic/no-cue plain stems ---------------------------------------
    1711: "Which tumour size and metastasis counts define low versus high risk in the WHO GTN score?",
    1931: "How is twin-to-twin transfusion syndrome treated at ≤28 weeks versus >28 weeks?",
    1934: "Which combination of findings defines TAPS (twin anaemia–polycythaemia sequence)?",
    2162: "How is transverse lie managed in the antenatal period and in labour?",
    2215: "What is the sequence of augmentation when the head is engaged versus not engaged?",
    2243: "How do Bandl's ring and Schroeder's ring differ in palpability, visibility and maternal/fetal condition?",
    2248: "Is ambulation allowed in early labour, and what position is advised in late labour or after membrane rupture?",
    2253: "What is the recommended monitoring frequency in the first stage — maternal pulse/BP : temperature (intact/ruptured membranes) : contractions : P/V?",
    2254: "How often should the fetal heart rate be auscultated — 1st stage low risk : 1st stage high risk : 2nd stage low risk : 2nd stage high risk?",
    2298: "What are the time-bound alert figures for cervical dilatation in the Labour Care Guide at 5 cm : 6 cm : 7 cm : 8 cm : 9 cm?",
    2299: "What is the WHO maximum duration of the second stage — primigravida without epidural : multigravida without epidural : with epidural?",
    2343: "What are the signs of engagement — on P/A : on P/V?",
    2355: "What level of block and what type of block does epidural analgesia in labour aim for?",
    2359: "At which site, through which ligament, and at which stage does a pudendal nerve block work?",
    2361: "What are the sites of a paracervical block, which sites are avoided and why, and how long does it last?",
    2375: "How is a Bishop score of 5 or less, 6 or more and 9 or more interpreted?",
    2386: "What dose, site, repeat interval, maximum number of doses and storage apply to Cerviprime (dinoprostone) gel?",
    2387: "What dose, release rate, site and duration apply to the Cervidil (dinoprostone) insert?",
    2396: "How is induction of labour done for intrauterine fetal death at 20–28 weeks versus >28 weeks?",
    2398: "What is the main factor affecting placental separation, the plane of separation and the most common method of separation in the third stage of labour?",
    2410: "What type of uterine contraction does oxytocin produce compared with methylergometrine?",
    2411: "What is the site of action and use of oxytocin compared with methylergometrine?",
    2412: "What complication does IV bolus oxytocin cause compared with methylergometrine?",
    2468: "If bleeding continues after compression sutures, what is the next step with radiointervention available and without it?",
    2487: "How is uterine inversion classified by time after delivery — acute : sub-acute : chronic?",
    2488: "How is uterine inversion classified by extent — 1st : 2nd : 3rd : 4th degree?",
    2500: "What are the two clinical phases of amniotic fluid embolism — Phase I : Phase II?",
    2502: "Within what time does each cause of postpartum collapse appear — PPH : uterine inversion : AFE?",
    2503: "What P/A and P/V findings distinguish the causes of postpartum collapse — PPH : uterine inversion : AFE?",
    2516: "When should a perineal tear be repaired if delivery was less than 24 hours ago versus more than 24 hours ago?",
    2520: "How do median and mediolateral episiotomies differ?",
    2531: "What are the abdominal findings in occipito-posterior versus occipito-anterior position?",
    2532: "Which diameters engage in occipito-posterior (deflexed) versus occipito-anterior (well flexed) positions?",
    2537: "How is deep transverse arrest managed in an android pelvis versus a roomy pelvis?",
    2540: "What is the outcome of posterior rotation in an anthropoid pelvis versus other pelvis types?",
    2542: "What are the presentation, denominator and most common position in transverse lie?",
    2554: "What follows a successful versus failed external cephalic version — first attempt and second attempt?",
    2559: "How is mento-anterior versus mento-posterior face presentation managed?",
    2580: "What are the denominator, engaging diameter and most common position in assisted breech delivery?",
    2602: "How is an entrapped after-coming head managed in a preterm breech versus a term breech?",
    2621: "How do the English lock and the sliding lock of forceps differ?",
    2630: "What is the ideal direction of pull for low forceps versus outlet forceps?",
    2633: "What traction force is used for forceps delivery in a primigravida versus a multigravida?",
    2635: "What fetal complications are typical of forceps versus vacuum delivery?",
    2680: "What contraception is advised in the puerperium for non-breastfeeding versus breastfeeding women?",
    2684: "How long does each parameter take to return to normal after delivery — blood volume : cardiac output and heart rate : GFR : dilated ureter/renal pelvis?",
    2689: "The investigation of choice is pelvic USG — what findings suggest retained products versus an incompletely remodelled spiral artery?",
    2703: "How is septic pelvic thrombophlebitis managed when there is no evidence of thrombophlebitis versus when there is evidence?",
}

# Hand-re-authored full option arrays (only where the automatic wrapper strip
# leaves ungrammatical text). Index -> four new options, answer index unchanged.
MANUAL_OPTIONS: dict[int, list[str]] = {
    34: [
        "The presence of an adequate pool of resting follicles within the ovary",
        "The mitotic division rate of granulosa cells within preantral follicles",
        "The functional competence of the meiotic spindle in metaphase II",
        "The rate of follicular fluid accumulation within the graafian antrum",
    ],
    51: [
        "Both embryonic and extraembryonic tissues",
        "Only the three definitive embryonic germ layers",
        "Only the central nervous system",
        "The placenta without an embryo",
    ],
    287: [
        "A woman who conceives for the first time at or above 35 years of age",
        "A woman who conceives for the first time at or above 30 years of age",
        "A woman who delivers for the second time above 40 years of age",
        "A woman who conceives via ART above 32 years of age",
    ],
    675: [
        "Level I ultrasound alone",
        "Karyotyping",
        "A non-stress test",
        "TIFFA",
    ],
    677: [
        "Gastrointestinal system only",
        "Cardiovascular system, more than CNS",
        "Renal system, more than cardiovascular",
        "Musculoskeletal system only",
    ],
    679: [
        "Ventricular septal defect",
        "Tetralogy of Fallot",
        "Patent ductus arteriosus",
        "Transposition of the great arteries",
    ],
    1018: [
        "Routine PIH prevention",
        "All normal pregnancies",
        "Pulmonary edema or congestive heart failure",
        "Mild PE managed on OPD",
    ],
    1255: [
        "Hypothyroidism",
        "PCOS",
        "Hyperprolactinemia",
        "Uncontrolled diabetes",
    ],
    1259: [
        "Cervical incompetence, a submucous fibroid and Asherman syndrome",
        "Placenta previa, which implants low and bleeds repeatedly",
        "A previous ectopic pregnancy, which scars the uterine cavity",
        "An ovarian cyst, which distorts the outline of the uterus",
    ],
    1267: [
        "Parental karyotyping",
        "APLA antibody testing",
        "TVS when a uterine cause is suspected",
        "TORCH testing",
    ],
    1418: [
        "Cervical MgSO4 instillation",
        "Extra-amniotic ethacridine instillation",
        "Intravascular anti-D instillation",
        "Intrauterine insulin instillation",
    ],
    858: [
        "BP ≥160/110 mmHg",
        "Pulmonary edema",
        "Severe headache",
        "IUGR",
    ],
    993: [
        "Perform immediate caesarean solely for the prior tracing",
        "Stop magnesium sulfate",
        "Discharge immediately",
        "Continue eclampsia management",
    ],
    1014: [
        "Oral nifedipine",
        "Hydralazine",
        "ACE inhibitors",
        "Labetalol",
    ],
    1752: [
        "Partial covering of the internal os (incomplete PP)",
        "Complete covering of the internal os",
        "Edge within 2 cm of the os",
        "Edge not reaching the LUS",
    ],
    1756: [
        "Revealed – clot (−), bleeding (+); concealed – clot (+), bleeding (−); mixed – clot (+), bleeding (+)",
        "Revealed – clot (+), bleeding (−); concealed – clot (−), bleeding (+); mixed – both (−)",
        "Revealed – both (+); concealed – both (−); mixed – clot (+) only",
        "All three show bleeding with no clot",
    ],
    1759: [
        "Grade 1 – FHS normal; grade 2 – fetal distress",
        "Grade 1 – fetal death; grade 2 – FHS normal",
        "Both show fetal distress",
        "Grade 1 – distress; grade 2 – death",
    ],
    1760: [
        "Bleeding + pain, maternal shock, +/− DIC and fetal death",
        "Painless bleeding with normal FHS",
        "Only a retroplacental clot found retrospectively",
        "Bleeding with fetal distress but stable mother",
    ],
    1761: [
        "PIH, primigravida and smoking",
        "Grand multiparity only",
        "Diabetes only",
        "Previous C-section only",
    ],
    2319: [
        "40–50 mmHg : 100–120 mmHg : 10–20 mmHg",
        "100–120 : 40–50 : 5 mmHg",
        "20–25 : 40–50 : 10 mmHg",
        "60–75 : 120–150 : 20–30",
    ],
    2327: [
        "Prolonged or slow progress of labour; augmentation with ARM and oxytocin",
        "Fetal distress from reduced perfusion; tocolysis with terbutaline",
        "Precipitate labour with rapid delivery; tocolysis and bed rest",
        "Uterine rupture with severe pain; immediate caesarean section",
    ],
    1767: [
        "Thrombophilia",
        "Cigarette smoking and cocaine abuse",
        "Single umbilical artery with preterm rupture of membranes",
        "Young maternal age in the first pregnancy",
    ],
}

# ---------------------------------------------------------------- helpers ----
FILLUP_LABEL = re.compile(r"^fill[\s-]?up\s*:\s*", re.I)
NOTES_TAIL = re.compile(r"\s+according to the notes\?\s*$", re.I)
BOILER_LISTED = re.compile(r"\s*is the listed\b.*?\s*as per the notes\.?$", re.I)
BOILER_COUNSEL = re.compile(
    r"\s*with appropriate counselling and management as per notes\.?$", re.I
)
SOURCE_PREFIX = re.compile(r"^The source states that\s+", re.I)
ADVISE_WRAP = re.compile(
    r"^Advise that (.*?) is the correct .*? for this patient at this gestation$", re.S
)
TF_DASH = re.compile(r"^Which statement about .+ — .+ is TRUE\?$")
# Mirrors tools/app/app.js orderSensitive(): rows whose stored order must stay.
ORDER_SENSITIVE = re.compile(
    r"\b(?:all|none|both)\s+(?:of\s+)?(?:the\s+)?(?:above|below)\b"
    r"|\b(?:options?|answers?)\s*\(?[A-D1-4]\)?\b"
    r"|\bboth\s+[A-D]\s+(?:and|&)\s+[A-D]\b",
    re.I,
)


def cap_first(s: str) -> str:
    for i, ch in enumerate(s):
        if ch.isalpha():
            return s[:i] + ch.upper() + s[i + 1 :]
        if ch.isalnum():
            return s
    return s


def sec_topic_for_tf(sec: str) -> str:
    """Lower-case the first letter of a section title unless it is an acronym."""
    if sec and sec[0].isupper() and not re.search(r"[A-Z0-9]", sec[1:]):
        return sec[0].lower() + sec[1:]
    return sec


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def rotate_left(opts: list, k: int) -> list:
    k %= len(opts)
    return opts[k:] + opts[:k]


def main() -> None:
    bank_bytes = BANK_PATH.read_bytes()
    baseline_sha = sha256(bank_bytes)
    if MANIFEST_PATH.exists():
        prev = json.loads(MANIFEST_PATH.read_text())
        if prev.get("revised_bank_sha256") == baseline_sha:
            print("bank.json already matches obg-question-revisions.json; nothing to do.")
            return

    bank = json.loads(bank_bytes)
    obg = bank["obg"]
    original = json.loads(bank_bytes)  # pristine copy for before-states
    qs = obg["q"]
    assert len(qs) == 2710, len(qs)
    assert len(obg["c"]) == 24 and len(obg["u"]) == 342

    # index -> set of category tags
    tags: dict[int, set[str]] = {}

    def tag(i: int, cat: str) -> None:
        tags.setdefault(i, set()).add(cat)

    # 1. "Fill up: " stem labels
    for i, q in enumerate(qs):
        if FILLUP_LABEL.match(q[0]):
            q[0] = FILLUP_LABEL.sub("", q[0], count=1)
            tag(i, "fillup_label")

    # 1b. redundant "according to the notes?" stem tails
    for i, q in enumerate(qs):
        t = NOTES_TAIL.sub("?", q[0])
        if t != q[0]:
            q[0] = t
            tag(i, "notes_tail_stem")

    # 2. option notes-boilerplate
    for i, q in enumerate(qs):
        for j, o in enumerate(q[1]):
            s = str(o)
            t = BOILER_LISTED.sub("", s)
            t = BOILER_COUNSEL.sub("", t).strip()
            m = SOURCE_PREFIX.match(t)
            if m:
                t = cap_first(t[m.end():])
            if t != s:
                assert t, (i, j, s)
                q[1][j] = t
                tag(i, "option_boilerplate")

    # 3. options that repeat the section title as a "<sec> — " prefix
    for i, q in enumerate(qs):
        sec = str(q[6]).strip()
        if not sec:
            continue
        for j, o in enumerate(q[1]):
            m = re.match(r"^([^—]+) — (.+)$", str(o))
            if m and m.group(1).strip().casefold() == sec.casefold():
                q[1][j] = m.group(2)
                tag(i, "sec_prefix_option")

    # 4. scenario wrapper options: "Advise that X is the correct Y …"
    for i, q in enumerate(qs):
        for j, o in enumerate(q[1]):
            m = ADVISE_WRAP.match(str(o))
            if m:
                x = m.group(1).strip()
                assert x, (i, j, o)
                q[1][j] = cap_first(x)
                tag(i, "patA_wrapper")

    # 5. mangled true/false stems
    for i, q in enumerate(qs):
        if TF_DASH.match(q[0]):
            sec = str(q[6]).strip()
            assert sec, i
            q[0] = (
                "Which of the following statements about "
                + sec_topic_for_tf(sec)
                + " is TRUE?"
            )
            tag(i, "tf_stem")

    # 6. manual stems
    for i, stem in MANUAL_STEMS.items():
        if qs[i][0] != stem:
            qs[i][0] = stem
            tag(i, "manual_stem")

    # 7. manual option arrays (answer index must stay valid)
    for i, opts in MANUAL_OPTIONS.items():
        assert len(opts) == 4 and all(isinstance(x, str) and x.strip() for x in opts)
        assert len(set(x.casefold() for x in opts)) == 4, i
        ans = qs[i][2]
        assert 0 <= ans < 4
        qs[i][1] = list(opts)
        tag(i, "manual_option")

    # 8. answer-position rotation -> uniform stored positions (content-neutral).
    #    Skip rows whose wording is position-sensitive (same rule as the app).
    rotation_only: dict[int, int] = {}
    counter = 0
    for i, q in enumerate(qs):
        opts, ans = q[1], q[2]
        assert len(opts) == 4 and type(ans) is int and 0 <= ans < 4
        text = " ".join([q[0]] + [str(x) for x in opts])
        if ORDER_SENSITIVE.search(text):
            counter += 1
            continue
        target = counter % 4
        counter += 1
        k = (ans - target) % 4
        if k == 0:
            continue
        if i in tags:
            # text already edited this run; rotation folds into the full record
            q[1] = rotate_left(opts, k)
            q[2] = (ans - k) % 4
            tags[i].add("option_rotation")
        else:
            q[1] = rotate_left(opts, k)
            q[2] = (ans - k) % 4
            rotation_only[i] = k
            tag(i, "option_rotation")

    # ---------------------------------------------------------- validation ---
    for i, q in enumerate(qs):
        o0, n0 = original["obg"]["q"][i], q
        assert len(n0[1]) == 4, i
        assert type(n0[2]) is int and 0 <= n0[2] < 4, i
        assert str(n0[3]).strip(), i
        if i not in tags:
            assert o0 == n0, f"unrecorded change at {i}"
        else:
            # option multiset may change only for the text categories
            text_cats = {"option_boilerplate", "sec_prefix_option", "patA_wrapper", "manual_option"}
            if not (tags[i] & text_cats):
                assert sorted(map(str, o0[1])) == sorted(map(str, n0[1])), (
                    i, tags[i],
                )
            assert n0[0] == o0[0] or {"manual_stem", "tf_stem", "fillup_label", "notes_tail_stem"} & tags[i], i
    assert len(qs) == 2710

    # ------------------------------------------------------------- manifest ---
    changes = []
    by_cat: dict[str, int] = {}
    for i in sorted(tags):
        o0 = original["obg"]["q"][i]
        n0 = qs[i]
        cats = sorted(tags[i])
        for c in cats:
            by_cat[c] = by_cat.get(c, 0) + 1
        if o0 == n0:
            continue  # rotation with k==0 tagged but identical (shouldn't happen)
        rec: dict = {"index": i, "categories": cats}
        if o0[0] != n0[0]:
            rec["stem_before"] = o0[0]
            rec["stem_after"] = n0[0]
        if o0[1] != n0[1]:
            rec["options_before"] = o0[1]
            rec["options_after"] = n0[1]
        if o0[2] != n0[2]:
            rec["ans_before"] = o0[2]
            rec["ans_after"] = n0[2]
        if cats == ["option_rotation"]:
            rec["rotate_by"] = rotation_only[i]
            # compact rotation record: undo by rotating right
            rec.pop("options_before", None)
            rec.pop("options_after", None)
            rec.pop("ans_before", None)
            rec.pop("ans_after", None)
        changes.append(rec)

    revised_bytes = json.dumps(bank, ensure_ascii=False, separators=(",", ":")).encode()
    manifest = {
        "date": "2026-12-18",
        "scope": (
            "Editorial re-audit overlay for subject obg (Obs/Obstetrics). No question, "
            "option set, answer, explanation, chapter or unit was removed: counts stay "
            "24 chapters / 342 units / 2,710 questions. Stems and options were repaired "
            "in place; the source page tools/sources/obg.html is left untouched."
        ),
        "source": "tools/sources/obg.html (fidelity verified before editing; see tools/OBS-AUDIT.md)",
        "baseline_bank_sha256": baseline_sha,
        "revised_bank_sha256": sha256(revised_bytes),
        "counts": {
            "obg_questions_before": 2710,
            "obg_questions_after": len(qs),
            "chapters": len(obg["c"]),
            "units": len(obg["u"]),
            "changed_questions": len(changes),
            "by_category": by_cat,
        },
        "rotation_note": (
            "option_rotation records store rotate_by only: undo by rotating the option "
            "array right by rotate_by and adding it back to the answer index."
        ),
        "changes": changes,
    }

    BANK_PATH.write_bytes(revised_bytes)
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=1))

    print(f"baseline {baseline_sha}")
    print(f"revised  {manifest['revised_bank_sha256']}")
    print(f"changed questions: {len(changes)}")
    for c, n in sorted(by_cat.items(), key=lambda x: -x[1]):
        print(f"  {c}: {n}")
    print(f"manifest: {MANIFEST_PATH}")


if __name__ == "__main__":
    main()
