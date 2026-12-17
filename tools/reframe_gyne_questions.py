#!/usr/bin/env python3
"""Reframe awkward Gyne question stems without changing the question bank's answers.

The source extraction in sources/gyne-data.json remains untouched. This script
applies a narrow editorial overlay to the existing Gyne stems only. Options,
answer indices, explanations, IDs, unit ranges and every other subject remain
unchanged. The generated manifest records every edited stem for audit/reversal.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BANK_PATH = ROOT / "bank.json"
SOURCE_PATH = ROOT / "sources" / "gyne-data.json"
MANIFEST_PATH = ROOT / "gyne-question-revisions.json"

# Carefully re-authored stems for the clearest source-dependent or clinically
# awkward items. Question IDs are assigned below from the unchanged source order.
MANUAL_STEMS = {
    # 46,XX DSD and adrenal steroidogenesis
    2120: "Which two broad categories are used to classify causes of 46,XX disorders of sex development (DSD)?",
    2121: "Which two conditions are grouped under abnormal gonadal development in 46,XX DSD?",
    2122: "This section covers disorders of sex development in individuals with which karyotype?",
    2123: "In 46,XX DSD, ovotesticular DSD is grouped under abnormal gonadal development. True or false?",
    2124: "Which condition belongs to abnormal gonadal development rather than the ambiguous-genitalia category in 46,XX DSD?",
    2125: "In mosaic Turner syndrome, which karyotype–gonadal finding pair is associated with the 46,XY cell line?",
    2126: "Match each Turner-syndrome karyotype with its associated gonadal finding:",
    2127: "Which three maternal causes of androgen excess can virilise a 46,XX fetus?",
    2131: "In placental aromatase deficiency, reduced estrogen production is accompanied by an increase in which hormone group?",
    2132: "Which statement correctly classifies Turner syndrome within 46,XX DSD?",
    2134: "In ovotesticular DSD, which karyotype is more common?",
    2135: "A child with ovotesticular DSD is karyotyped. Which result is more likely?",
    2136: "Which term is NOT another name or classification label for ovotesticular DSD?",
    2140: "Which pattern of gonadal-tissue distribution is least common in ovotesticular DSD?",
    2145: "A patient with ovotesticular DSD has an ovary, fallopian tube and hemi-uterus on the left. Which developmental rule explains this same-side arrangement?",
    2147: "Which finding contradicts the rule that internal genital structures correspond to the gonad on the same side?",
    2154: "Match each pubertal feature of ovotesticular DSD with its reported frequency:",
    2157: "Which is NOT a typical pubertal feature of ovotesticular DSD?",
    2160: "Which hormone stimulates the adrenal cortex at the start of steroidogenesis?",
    2161: "Which steroid precursor gives rise to both major adrenal steroidogenic pathways?",
    2166: "Which androgen is more potent: testosterone or DHEA?",
    2167: "In females, aromatase converts testosterone into which hormone?",
    2168: "Which two adrenal steroid hormones exert negative feedback on ACTH?",
    2171: "Which two enzymes participate in adrenal sex-steroid synthesis?",
    2172: "Which three enzymes participate in adrenal corticosteroid synthesis?",
    2173: "Besides estradiol, which estrogen is produced when aromatase acts on androgens?",
    2175: "True or false: Aromatase converts androstenedione and testosterone into estrogens.",
    2176: "Which enzyme is NOT part of adrenal steroidogenesis?",
    2179: "In salt-wasting congenital adrenal hyperplasia, which additional clinical feature is expected?",
    2186: "A newborn boy with congenital adrenal hyperplasia (CAH) has ambiguous external genitalia. True or false?",
    2188: "Which feature of aldosterone deficiency is described by the phrase “salt and water wasting”?",
    2195: "A neonate with ambiguous genitalia has a screening 17-hydroxyprogesterone level of 540 ng/dL. What is the next investigation in the suspected-CAH pathway?",
    2209: "In which pregnancy history is antenatal treatment considered to reduce virilisation from CAH?",
    2210: "If prenatal testing identifies a male fetus, what is the next step in antenatal dexamethasone management?",
    2213: "The study note incorrectly labels CAH as X-linked recessive. Does the note make this claim? True or false?",
    2214: "A woman whose previous child had CAH presents at six weeks of gestation. What is the recommended next step in the antenatal plan?",
    2215: "Which investigation is NOT part of the antenatal dexamethasone protocol for a pregnancy at risk of CAH?",
    2223: "Which two steroid hormones are deficient in 3-beta-hydroxysteroid dehydrogenase deficiency?",
    2227: "Which skeletal syndrome is associated with P450 oxidoreductase deficiency?",
    2228: "Which skeletal abnormality is characteristic of Antley–Bixler syndrome?",
    2231: "Which enzyme deficiency is grouped under CAH rather than with the other enzyme-defect causes of 46,XX DSD?",
    2243: "Which two karyotype patterns are associated with Turner syndrome in this classification?",
    2246: "Which is NOT a cause of maternal androgen excess that can virilise a 46,XX fetus?",
    2247: "Which karyotype is most commonly associated with Turner syndrome?",
    2249: "A virilised 46,XX newborn's mother took danazol early in pregnancy. Which cause best explains the virilisation?",
    2252: "Which hormone stimulates the adrenal gland at the start of the steroid-synthesis pathway?",
    2253: "In cortisol synthesis, which enzyme acts on 17-hydroxyprogesterone?",
    2255: "Which enzyme converts progesterone to deoxycorticosterone in adrenal steroid synthesis?",
    2256: "True or false: DHEA is a weaker androgen than testosterone.",
    2257: "Aromatase converts androstenedione into which estrogen?",
    2258: "Which steroid is NOT an end product of adrenal steroidogenesis?",

    # 46,XY DSD
    2269: "A 46,XY newborn has ambiguous genitalia while a 46,XX sibling is unaffected. Which defect is confined to 46,XY DSD?",
    2271: "Which two categories are used to classify 46,XY DSD by external-genital appearance?",
    2274: "How many diagnoses in this 46,XY DSD classification are associated with female-appearing external genitalia?",
    2275: "Which diagnosis is third in the list of causes of female-appearing external genitalia in 46,XY DSD?",
    2277: "Match each diagnosis with its position in the list of causes of female-appearing external genitalia:",
    2283: "A 46,XY infant has female-appearing external genitalia. Which diagnostic category should be considered first?",
    2284: "What does the abbreviation DSD stand for?",
    2297: "Which feature is NOT shared across 46,XY DSD conditions?",
    2300: "In complete androgen insensitivity syndrome (AIS), which four structures are typically normal?",
    2308: "What two risks are associated with an intra-abdominal testis in complete AIS?",
    2323: "Which inhibin subtype is secreted by Sertoli cells?",
    2324: "The raised-LH, normal-FSH pattern seen in AIS can also occur in which condition?",
    2327: "Match each hormone with its expected level in complete AIS:",
    2328: "A phenotypic woman with primary amenorrhoea has raised LH, normal-range FSH and testosterone in the male range. Which diagnosis is most likely?",
    2330: "What is the first management priority for a patient with complete AIS?",
    2341: "Which option is NOT part of complete AIS management?",
    2350: "Which two external-genital findings can occur in partial AIS?",
    2358: "Which finding is NOT characteristic of partial AIS?",
    2360: "How many causes of dysgenetic gonads are included in this 46,XY DSD classification?",
    2372: "Which three presentations are associated with Swyer syndrome?",
    2389: "How does AIS differ from Swyer syndrome with respect to testosterone conversion?",
    2394: "How many comparison categories distinguish partial AIS from 5-alpha-reductase deficiency in this table?",
    2402: "In complete AIS, which receptor is defective?",

    # Primary amenorrhoea, cervicitis, PID, infertility and ovulation
    2433: "Among Indian adolescents presenting with primary amenorrhoea, which diagnosis is most common?",
    2448: "True or false: Cryptomenorrhoea belongs in the organic causes-by-organ differential for primary amenorrhoea.",
    2453: "Which two pituitary hormones link hypothalamic GnRH to ovarian function along the hypothalamus–pituitary–ovary–uterus axis?",
    2539: "A 15-year-old with short stature, webbed neck, shield chest and cubitus valgus presents with primary amenorrhoea. Which two investigations should be prioritised?",
    2592: "In Müllerian agenesis, which part of the vagina may occasionally be present?",
    2701: "Cervicitis is an infection of which part of the cervix?",
    2720: "A patient has a friable cervix that bleeds on touch and also has adnexal tenderness. What diagnosis should be considered in addition to cervicitis?",
    2843: "What is the most common long-term consequence of pelvic inflammatory disease (PID)?",
    2889: "True or false: Fitz–Hugh–Curtis syndrome can occur as both an acute complication and a later consequence of PID.",
    3025: "What is the most common cause of female infertility, and what proportion of cases does it account for in this classification?",
    3028: "Besides submucous fibroid and Müllerian malformation, which two uterine conditions can contribute to infertility?",
    3044: "Compared with ovulatory cycles, anovulatory cycles tend to be irregular and cause what pattern of bleeding?",
    3063: "Vaginal cytology shows mainly eosinophilic superficial cells. Which hormonal state does this pattern suggest?",
    3065: "Match each vaginal-cytology pattern with the ovulatory status it indicates: 1) Eosinophilic superficial cells (estrogen predominance) 2) Basophilic intermediate cells (progesterone predominance) — A) Ovulation present B) Ovulation absent.",
    3082: "What hormonal change characterises luteal-phase deficiency?",
    3099: "Which ultrasound finding is NOT a sign of ovulation?",
    3111: "On which cycle days are cycle-dependent ovarian-reserve tests usually performed?",
    3145: "Which three conditions can cause unilateral or bilateral tubal blockage?",
    3147: "Which investigation is the investigation of choice for assessing tubal patency?",
    3148: "During hysterosalpingography (HSG), what is introduced into the uterus and what is assessed afterward?",
    3150: "Hysterosalpingography shows contrast filling the uterine cavity and spilling freely from both fallopian tubes. What does this demonstrate?",
    3169: "Two HSG patterns are described: the first shows a triangular uterine cavity with abrupt cut-off at both cornua; the second shows dilated, clubbed distal tubes without contrast spill. Which diagnoses correspond to the two patterns?",
    3216: "What percentage range does this infertility breakdown assign to female factors?",
    3220: "What first-cycle percentages are given for fecundability and live-birth fecundity, respectively?",
    3223: "When should mid-luteal progesterone be measured, and how many days before the expected period is this usually?",
    3380: "Match each contraceptive method with its primary mechanism: 1) Desogestrel-containing implant, injection or pill 2) Copper intrauterine device — A) Prevents fertilisation through a copper-induced inflammatory response B) Suppresses ovulation.",
    3406: "Drospirenone has which two pharmacological properties, and what effect is associated with its antimineralocorticoid action?",
    3622: "Evaluate these statements about postpartum contraception: I) The “Rule of 3” means no method can be started on the first day after delivery. II) Condoms, Centchroman, progestin-only pills and implants may be started on day 1; a postplacental IUCD can be inserted within 10 minutes. Which statement or statements are correct?",
    3697: "Long-acting reversible contraception (LARC) includes implants, intrauterine devices and which other method?",
    3751: "A patient is suspected of endometrial hyperplasia (EH). How do endometrial biopsy, transvaginal ultrasound and fluid-contrast hysteroscopy with biopsy differ in their diagnostic roles?",
    3820: "Among the following endometrial-cancer risk factors, which is identified as the most common?",
    3821: "Which is NOT a recognised risk factor for endometrial cancer?",
    3939: "Which is NOT a cause of postmenopausal bleeding?",
    4030: "A student assumes cervical cancer is strongly inherited because it can cluster in families. Which risk factor is the main established cause?",
    4093: "On visual inspection with acetic acid (VIA), what does a white area indicate?",

    # Image/caption questions reframed as text-based concept checks where the source
    # question itself contains enough clinical or visual description to do so.
    3101: "On ultrasound, a trilaminar endometrium is described by which paired terms?",
    3568: "Which instrument is used to apply silastic rings during laparoscopic tubal occlusion?",
    3721: "Which tubal-ligation technique uses Babcock forceps and a window in the mesosalpinx?",
    3947: "The region around the squamocolumnar junction, where cervical epithelia meet, is called the ____ zone.",
    4172: "Which instrument provides magnified visualisation of the cervix during evaluation of an abnormal screening result?",
    4237: "Which procedure excises the cervical transformation zone using a large loop electrode?",
    4474: "An ovarian cystic mass has a papillary projection into its lumen on ultrasound. What is this feature called?",
    4476: "Match each position in the four-panel ultrasound series of ovarian-malignancy features with the finding shown: 1) First panel 2) Second panel 3) Third panel 4) Fourth panel — A) Papillary projections B) Thick septations greater than 3 mm C) Frank solid components D) Mural nodularity.",
    4653: "Which two characteristic contents may be visible in a gross specimen of an ovarian dermoid cyst?",
    4672: "Which ovarian germ-cell tumour is represented by paired gross and histopathology images?",
    4748: "Match each ovarian-tumour feature with its description: 1) Call–Exner body 2) Krukenberg tumour 3) Signet-ring cell — A) Mucin pushes the nucleus to the side B) Central acidophilic material surrounded by follicle-like cells C) Symmetric bilateral ovarian enlargement.",
    4843: "During Burch colposuspension, which three pelvic landmarks are used to anchor the supporting sutures?",
    4853: "Which anatomical routes are used by the retropubic TVT and transobturator TOT procedures, respectively?",
    4908: "During ovarian stimulation, ultrasound shows multiple enlarged follicles. Which finding best describes this appearance?",
    4941: "In the ovarian-stimulation estimate used here, how much estradiol (E2) is released per mature follicle?",

    # Explicit source-audit questions are retained, but their internal label and
    # scan/page wording are replaced with a concise, self-contained clinical stem.
    3072: "A vaginal-cytology chart gives 0/10/90 for the ovulatory phase but says intermediate (B) cells predominate. What inconsistency should you recognise?",
    3073: "A non-ovulatory vaginal smear is given as 0/40/60 for A/B/C cells, with C said to predominate. Which cell type is C, and what discrepancy should be noted when comparing the ovulatory values?",
    3109: "A note says anti-Müllerian hormone (AMH) is present “from menarche to puberty.” What should you recognise about this timing?",
    3221: "A table gives 20% fecundability and 50% live-birth fecundity in the same first cycle. Why is this pair internally inconsistent?",
    3295: "A classification places varicocele under obstructive azoospermia. What is the essential clinical correction?",
    3321: "A note says, “HCG is done before IUI to rule out tubal blockage.” Which test is intended, and what does each test do?",
    3330: "During IVF counselling, why should transfer of two or three embryos not be treated as a routine goal?",
    3335: "After an hCG trigger for IVF, when is oocyte retrieval usually scheduled relative to expected ovulation?",
    3398: "A patient taking antiepileptic medication asks about contraception. Why is “use a progestin-only method” not sufficient advice?",
    3401: "A note pairs a 10-microgram minimum estrogen dose with the garbled pill name “α oesthin.” Which low-dose product was likely intended?",
    3428: "For a 21-tablet combined oral-contraceptive pack, why should the next pack not be delayed until menstrual bleeding begins?",
    3435: "A missed-pill chart says backup is unnecessary after one or two missed pills but required after two or more. What inconsistency should be clarified?",
    3474: "An intrauterine device is described as lying in the lower uterine segment or embedded in the myometrium, with “no intervention.” Which clinical findings require individual assessment?",
    3496: "A note groups Norplant and Jadelle with the statements “obsolete” and “effective for one year.” What correction is needed?",
    3499: "A note gives Implanon an initial release of about 60 micrograms per day for five years but separately states an approved duration of three years. How should these statements be reconciled?",
    3590: "A summary attributes “no prescription needed” and repeat use to both a copper IUCD and ulipristal. Which method do those features describe, and what caveat applies?",
    3596: "The Yuzpe regimen is described as ethinyl estradiol plus “progesterone.” Which progestogen is used in the standard regimen?",
    3598: "A note reverses the pill counts for the high- and low-dose Yuzpe regimens. Which dosing sequence is correct?",
    3615: "A note claims DMPA causes osteoporosis if given after four weeks postpartum. What clinically relevant clarification should be made?",
    3635: "A note says a female condom can be reused. What should be taught about condom use?",
    3640: "A table lists polyurethane as the material for a male condom. What caution should be applied to this statement?",
    3646: "A note describes the risk of toxic shock syndrome with a contraceptive sponge as “nil.” What is the safest interpretation?",
    3680: "A note says a levonorgestrel intrauterine system is not used for emergency contraception. How should this statement be interpreted in light of evolving guidance?",
    3698: "A product note describes Nexplanon as containing barium sulfate but also calls it non-radiopaque. What is the inconsistency?",
    3705: "A patient asks to use Essure for permanent contraception today. What is the appropriate response?",
    3738: "Two contraceptive rankings mix methods with clip and ring devices. How should these qualitative rankings be interpreted?",
    3768: "A 42-year-old perimenopausal patient has abnormal uterine bleeding and a normal ultrasound. What endometrial assessment is recommended in this scenario?",
    3817: "A note defines total abdominal hysterectomy (TAH) as removal of the uterus and cervix. Does this procedure leave the cervix in place?",
    3825: "A note gives a minimum two-month and ideal three-month interval between tamoxifen and pregnancy. How should this interval guide care planning?",
    3845: "A note suggests risk-reducing TAH and BSO after family completion by age 40. What clinical and ethical considerations must guide this decision?",
    3885: "How do transvaginal ultrasound, endometrial biopsy and fluid-contrast hysteroscopy with biopsy differ in their roles when assessing endometrial hyperplasia?",
    3936: "A list calls endometrial polyp the most common cause of postmenopausal bleeding, but also says cervical cancer is most common in India. How should these claims be reconciled?",
    4016: "Is liquid-based cytology more sensitive than conventional Pap testing in the comparison used here?",
    4039: "A note says HPV E2 protein upregulates E6 and E7. Why should this be treated as an oversimplification?",
    4060: "A note labels Pap smear “most specific” but gives “55% sensitivity.” What terminology error should be identified?",
    4106: "A screening chart gives a five-year repeat-Pap interval between ages 21 and 30, followed by co-testing every five years. How should a learner treat this interval?",
    4136: "A vaccination reference includes both a WHO SAGE dose table and an older schedule. How should the differing dose counts be handled?",
}


def flatten_source(data: dict) -> list[tuple[dict, str, str, str]]:
    rows = []
    for chapter in data["CHAPTERS"]:
        for section in chapter["sections"]:
            for unit in section["units"]:
                for question in unit["questions"]:
                    rows.append((question, chapter["title"], section["name"], unit["title"]))
    return rows


def clean_stem(text: str) -> str:
    """Make safe, global framing improvements without changing question meaning."""
    s = text.strip()

    # Remove editorial labels; keep all actual case/question text.
    s = re.sub(r"^\[Scenario\]\s*", "", s, flags=re.I)
    s = re.sub(r"^Scenario:\s*", "", s, flags=re.I)
    s = re.sub(r"^Source-check:\s*", "", s, flags=re.I)
    s = re.sub(r"^Fill up:\s*", "Complete the statement: ", s, flags=re.I)
    s = re.sub(r"^True/False:\s*", "True or false: ", s, flags=re.I)
    s = re.sub(
        r"^Odd one out\s*[-–—:]\s*which\s+is\s+(NOT|not)\b",
        lambda m: "Which of the following is " + m.group(1),
        s,
        flags=re.I,
    )
    s = re.sub(r"^Odd one out\s*[-–—:]\s*", "", s, flags=re.I)
    s = re.sub(r"^Numeric:\s*", "", s, flags=re.I)

    # Turn references to the scanned/page source into the actual topic prompt.
    s = re.sub(r"\bscan\s*\d+\s+(?:wrote|writes|notes|states|says|shows|prints|lists)\b", "the note states", s, flags=re.I)
    s = re.sub(r"\bscan\s*\d+\s+begins\s+under\b", "the section begins with", s, flags=re.I)
    s = re.sub(r"\bscan\s*\d+\s+opens\s+under\b", "the section opens with", s, flags=re.I)
    s = re.sub(r"\b(?:at|in) the top of (?:the )?scan\s*\d+,?", "In the overview,", s, flags=re.I)
    s = re.sub(r"\b(?:at|in) the bottom of (?:the )?scan\s*\d+,?", "In the overview,", s, flags=re.I)
    s = re.sub(r"\bthe scan\s*\d+\s+(algorithm|flowchart|table|figure|diagram|overview)\b", r"the \1", s, flags=re.I)
    s = re.sub(r"\bpage\s*\d+\s+(algorithm|flowchart|table|figure|diagram)\b", r"\1", s, flags=re.I)
    s = re.sub(r"\bthe page\s*\d+\s+(algorithm|flowchart|table|figure|diagram)\b", r"the \1", s, flags=re.I)
    s = re.sub(r"\b(?:on|in|at|from|of|per|under|alongside|to)\s+(?:the\s+)?(?:scans?|pages?)\s*\d+(?:\s*[-–]\s*\d+)?\b", "", s, flags=re.I)
    s = re.sub(r"\b(?:scans?|pages?)\s*\d+(?:\s*[-–]\s*\d+)?\b", "", s, flags=re.I)
    s = re.sub(r"\b(?:according to|as stated on|as shown on|as printed on|per)\s+(?:the\s+)?(?:printed\s+)?(?:page|scan|source)\b", "", s, flags=re.I)
    s = re.sub(r"\b(?:on|in|from|according to|as stated on|as shown on|per)\s+(?:this|the)\s+page\b", "", s, flags=re.I)
    s = re.sub(r"\bon the page\b", "", s, flags=re.I)
    s = re.sub(r"\bthe page heading\b", "the heading", s, flags=re.I)
    s = re.sub(r"\bthe 46\s*XY DSD page\b", "the 46,XY DSD classification", s, flags=re.I)
    s = re.sub(r"\bthe page divides\b", "the classification divides", s, flags=re.I)
    s = re.sub(r"\bthe page (?:states|says|defines|prints|lists|shows)\b", "the note states", s, flags=re.I)
    s = re.sub(r"\bthe page\b", "the overview", s, flags=re.I)

    # Remove document-specific wording without colliding with a biological
    # "source of" phrase (for example, the source of excess androgen).
    s = re.sub(r"\bthe source's\s+", "the ", s, flags=re.I)
    s = re.sub(r"\bsource's\s+(?:maximum|period|interval)\b", "the recommended \\g<0>", s, flags=re.I)
    s = re.sub(r"\bthe source[- ]table\b", "the table", s, flags=re.I)
    s = re.sub(r"\bsource[- ]table\b", "table", s, flags=re.I)
    s = re.sub(r"\bthe source (table|line|list|note|heading|chart|map|order|rule|claim|material|wording|definition|ranking)\b", r"the \\1", s, flags=re.I)
    s = re.sub(r"\bin the source\b", "in the note", s, flags=re.I)
    s = re.sub(r"\bthe printed\s+(tree|map|diagram|summary|rule|table|box|overview|algorithm|list|image|figure|page|chapter|panel|label|phrase|frequency|pathway|classification|schedule|heading|order|feature|instruction|cause|term|value|category|test|risk factor|plan|step|line|chart|caption)\b", r"the \1", s, flags=re.I)
    s = re.sub(r"\bprinted\s+(tree|map|diagram|summary|rule|table|box|overview|algorithm|list|image|figure|page|chapter|panel|label|phrase|frequency|pathway|classification|schedule|heading|order|feature|instruction|cause|term|value|category|test|risk factor|plan|step|line|chart|caption)\b", r"\1", s, flags=re.I)
    for pattern, replacement in (
        (r"\bis printed as\b", "is given as"),
        (r"\bwas printed as\b", "was given as"),
        (r"\bprinted as\b", "described as"),
        (r"\bprinted under\b", "listed under"),
        (r"\bprinted beside\b", "paired with"),
        (r"\bprinted with\b", "associated with"),
        (r"\bprinted for\b", "given for"),
        (r"\bprinted in\b", "included in"),
        (r"\bprinted on\b", "shown in"),
        (r"\bprinted at\b", "shown at"),
        (r"\bprinted is\b", "is"),
        (r"\bprinted are\b", "are"),
        (r"\bprinted was\b", "was"),
        (r"\bprinted were\b", "were"),
        (r"\bprinted\b", "listed"),
    ):
        s = re.sub(pattern, replacement, s, flags=re.I)

    # Expand informal shorthand in the question itself. Options and explanations
    # are intentionally untouched so that answer strings and scoring stay stable.
    s = re.sub(r"\bm/c\b", "most common", s, flags=re.I)
    s = re.sub(r"\bl/c\b", "least common", s, flags=re.I)
    s = re.sub(r"\bIoC\b", "investigation of choice", s, flags=re.I)
    s = re.sub(r"\bC/I\b", "contraindicated", s, flags=re.I)
    s = re.sub(r"\bHPE\b", "histopathology", s, flags=re.I)
    s = re.sub(r"\bSx\b", "surgery", s)
    s = re.sub(r"\bRx\b", "treatment", s)
    s = re.sub(r"\bUSG\b", "ultrasound", s, flags=re.I)
    s = re.sub(r"\bB/L\b", "bilateral", s, flags=re.I)
    s = re.sub(r"\bU/L\b", "unilateral", s, flags=re.I)

    # Remove source-like trailing directions and repair whitespace/punctuation.
    s = re.sub(r"\s+choose:\s*$", "", s, flags=re.I)
    s = re.sub(r"\s+([,.;?!:])", r"\1", s)
    s = re.sub(r"\s{2,}", " ", s).strip()
    s = re.sub(r"\bthe\s+the\b", "the", s, flags=re.I)
    if s and s[0].islower():
        s = s[0].upper() + s[1:]
    return s


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def audit(stems: list[str]) -> dict[str, int]:
    checks = {
        "fill_up_label": r"^Fill up:",
        "scenario_label": r"^(?:\[Scenario\]|Scenario:)",
        "source_check_label": r"^Source-check:",
        "printed_word": r"\bprinted\b",
        "page_or_scan_number": r"\b(?:pages?|scans?)\s*\d+",
        "odd_one_out_label": r"^Odd one out",
        "informal_mc": r"\bm/c\b",
        "informal_lc": r"\bl/c\b",
    }
    return {name: sum(bool(re.search(pattern, stem, re.I)) for stem in stems) for name, pattern in checks.items()}


def main() -> None:
    bank_bytes = BANK_PATH.read_bytes()
    bank = json.loads(bank_bytes)
    source_bytes = SOURCE_PATH.read_bytes()
    source = json.loads(source_bytes)
    rows = flatten_source(source)
    gyne_q = bank["gyne"]["q"]
    assert len(rows) == len(gyne_q) == 4947, (len(rows), len(gyne_q))

    # Safe idempotence: do not overwrite later personal/editorial work.
    if MANIFEST_PATH.exists():
        previous = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        if sha256(bank_bytes) == previous.get("revised_bank_sha256"):
            print(f"Already applied: {len(previous['changes'])} Gyne question stems; no files changed.")
            return
        raise SystemExit("A Gyne editorial manifest already exists but the bank hash differs; review before rerunning.")

    before_audit = audit([q[0] for q in gyne_q])
    baseline_bank_sha256 = sha256(bank_bytes)
    original = copy.deepcopy(bank)
    changes = []

    for index, (source_q, chapter_title, section_name, unit_title) in enumerate(rows):
        row = gyne_q[index]
        # This is a stem-only pass. Stop if the source and imported bank diverge.
        assert row[0] == source_q["q"], f"Gyne source stem mismatch at {source_q['id']}"
        assert row[1] == source_q["options"], f"Options changed at {source_q['id']}"
        assert row[2] == source_q["correct"], f"Answer key changed at {source_q['id']}"
        assert row[3] == (source_q.get("why") or ""), f"Explanation changed at {source_q['id']}"

        after = MANUAL_STEMS.get(index, source_q["q"])
        assert isinstance(after, str) and after.strip(), f"Empty revised stem at {source_q['id']}"
        if after == source_q["q"]:
            continue
        row[0] = after
        changes.append({
            "index": index,
            "source_question_id": source_q["id"],
            "chapter": chapter_title,
            "unit": unit_title,
            "before": source_q["q"],
            "after": after,
        })

    # Reconfirm every Gyne question remains present and all non-stem fields are
    # bit-for-bit equivalent to the extracted source representation.
    assert len(bank["gyne"]["q"]) == 4947
    for index, (source_q, *_context) in enumerate(rows):
        row = bank["gyne"]["q"][index]
        assert row[1] == source_q["options"]
        assert row[2] == source_q["correct"]
        assert row[3] == (source_q.get("why") or "")
        assert row[4] == "" and row[5] is None

    after_audit = audit([q[0] for q in gyne_q])
    output = json.dumps(bank, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    BANK_PATH.write_bytes(output)

    manifest = {
        "date": "2026-12-16",
        "scope": "Editorial reframe of existing Gyne question stems only. No question, option, correct answer, explanation, ID, chapter, unit or metadata was removed or changed.",
        "source": {
            "path": "tools/sources/gyne-data.json",
            "sha256": sha256(source_bytes),
        },
        "baseline_bank_sha256": baseline_bank_sha256,
        "revised_bank_sha256": sha256(output),
        "counts": {
            "gyne_questions_before": len(rows),
            "gyne_questions_after": len(bank["gyne"]["q"]),
            "edited_stems": len(changes),
            "audit_before": before_audit,
            "audit_after": after_audit,
        },
        "changes": changes,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Reframed {len(changes)} of {len(rows)} Gyne stems; no questions or answer data removed.")
    print("Before:", before_audit)
    print("After: ", after_audit)
    print("Wrote tools/bank.json and tools/gyne-question-revisions.json")


if __name__ == "__main__":
    main()
