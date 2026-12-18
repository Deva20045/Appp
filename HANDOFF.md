# PULSE MBBS — Project Handoff (from the Oct 2026 chat)

Everything needed to continue work on the PULSE MBBS offline app. Read this first.

## Signing/repository correction — current, 2026-12-15

The user clarified that **Appp is the app repository** and the original signing
material is already in **Appp GitHub Actions secrets**. Do not ask them to upload
keys or move to a new repository to build. `.github/workflows/android-release.yml`
already restores `PULSE_SIGNING_KEY_B64` / `PULSE_SIGNING_PASSWORD`, installs the
Android toolchain, builds/signs/verifies, removes secrets, commits the verified APK
to its triggering branch and uploads an artifact. Previous successful runs were
verified with `gh run list`. `gh secret list` returned 403 (integration permission),
which is not evidence that secrets are missing. No secret values were accessed.

Prepared version **1.6 / code 7** in Gradle and workflow verification/artifact labels;
added web reassembly/audit/editorial-integrity checks before signing. This supersedes
the earlier claims below that missing local signing files blocked all release paths.
Build **succeeded** in GitHub Actions run
https://github.com/Deva20045/Appp/actions/runs/49469635638 for source commit
`d85556746d83af9628831a9798260758a76f4b18`. The workflow restored the signing
secrets, signed and verified version 1.6/code 7 and committed the APK to this branch
as `72723e7`. Fast-forwarded that bot commit locally and independently confirmed
embedded HTML equality. APK SHA-256:
`71345613260001965b358364ea90706de949de05366116ac3a1707a46069380a`.
Current HTML SHA-256:
`2a024bf824102bd3f8ea7d572c0f4b3b515e895fcd665cd0ec32d97e1855e305`.
Only this session branch has been pushed; no main merge or website deployment.
Native-device/Google sign-in testing remains outstanding.
Do not switch branches or treat the separate historical `/MBBS/` site as the Android
build repository. `tools/RELEASE-STATUS.md` contains the corrected build path.

## Local study-flow update — 2026-12-15 (not published / APK not rebuilt)

- Reassembled `index.html` from `tools/app/app.js` + shell + bank plus the 33 recorded editorial revisions. Still **12 subjects / 4,800 units / 49,709 questions**. HTML SHA-256: `2a024bf824102bd3f8ea7d572c0f4b3b515e895fcd665cd0ec32d97e1855e305`.
- Default Fisher–Yates MCQ option shuffling; original indices remain authoritative for scoring, answer highlighting, keyboard shortcuts, snapshots and results. A question's order persists across redraw/reload and preference changes. Conservatively preserve source order for position-dependent option wording. Matching answer-bank chips also shuffle.
- **Settings → Quiz options → Recall before options**: optional harder practice that initially hides choices (including from letter/number shortcuts). Mock tests keep choices visible. No distractors were rewritten or padded; 32 correct choices were shortened using their existing source wording, and one contradictory EXCEPT stem was repaired (see `tools/option-revisions.json`); random order does **not** fix answer-length clues. Clinical/source-checked distractor review remains outstanding.
- **Flashcard completion**: summary of unique latest grades and unrated cards, Next unit with explicit next-chapter naming, Redo deck, Repeat hard/unrated, Chapters/Done. Final-unit and multi-unit/multi-subject decks do not suggest an arbitrary next unit.
- Whole-unit card decks unlock the next unit through `S.cardsDone`, without awarding MCQ mastery/XP. Partial decks do not unlock it. Card completion is traversal, not proof of correct recall; unrated cards are shown explicitly.
- `S.activeCards` saves card position/ratings; latest session (`S.resumeMode`) resumes on reload, and both saved quiz/card sessions remain reachable from Home. New state fields survive normal JSON backup/restore and native cloud JSON flows; reset clears in-memory sessions too.
- Added Home due-revision shortcut and MCQ results **Retry mistakes / skipped** scoped to the finished session.
- Read-only reproducible option audit: `python3 tools/audit-options.py` → `tools/OPTION-AUDIT.md`. 49,155 MCQs; **56.5% first-correct**, **55.3% longest-correct including ties**, **40.0% uniquely longest**; 0 invalid MCQ key/option structures. Not a medical correctness audit.
- Tests passed: `tools/test-study-upgrade.js` (new), `test-ui.js`, `test-new-content.js`, `test-rich-questions.js`, `test-cloud-sync.js`, and `tools/apk/smoke-android-js.js` (offline browser with native bridge stubs, **not** an Android-device test). Test-only dependencies installed under `/tmp`; standard browser download was blocked, so used npm `@sparticuz/chromium` binary with `PW_EXE=/tmp/chromium` and `LD_LIBRARY_PATH=/tmp/al2023/lib:/tmp/chrom/lib`.
- **No GitHub publish, commit or push performed. APK unchanged.** Current APK SHA-256 observed in this checkout: `e2da8f644e6d525b1085f6202c56a8331db6292ea985effd30c0f19568c07978` (differs from the older recorded hash below). This session did not verify that artifact's native version/signature. The signing keystore/password are absent from `tools/apk/keys/` in this checkout; **do not generate replacement signing material** or change the package. Java/Android SDK also unavailable here. Rebuild/repack with the original external signing material before distributing an updated APK.

### Follow-up: source-backed first pass and release preparation

- User selected **both** source-backed options work and web/APK release preparation.
- `tools/option-revisions.json` records **33** source-verified changes: 32 correct-choice editorial reductions and one contradictory EXCEPT stem fix. Two stems changed in total. All distractors, answer indices and explanations unchanged; original records and source question IDs retained. Upstream Surgery and ORTHO files were read via GitHub API and their immutable commit/file hashes recorded. Pharmacology uses the existing local source.
- `tools/test-option-revisions.py` passes: exact original-bank reconstruction, no unrecorded bank edits, stable counts, and assembled-bank equality. In the revised 33-record set, longest-correct decreased **33 → 19**, answer-text characters **2,888 → 979**. Not a bank-wide clinical distractor rewrite.
- All five browser suites and offline native-bridge smoke test rerun successfully after the bank changes.
- `tools/prepare-web-release.py` produces `PULSE-MBBS-web-update.zip` with offline HTML, release status, audit, revision provenance and checksums. It **excludes APKs and signing material**.
- `tools/RELEASE-STATUS.md` lists the remaining blockers and next steps. GitHub API confirms `Deva20045/MBBS` Pages uses `main` at `/`; this checkout is `Deva20045/Appp` and session work is restricted to its current branch, so no deployment to MBBS was attempted. Do not publish a substitute Appp site. Original signing files and Android toolchain remain absent. No commit/push/PR/release made.

## Obs (Obstetrics) re-audit — 2026-12-18 (pushed; MBBS site publish BLOCKED on token)

User: "Obs in this app need serious re audit because question and options are very bad, dont remove any question."
Zero questions removed; counts stay **12 subjects / 4,800 units / 49,709 questions** (obg: 24 ch / 342 u / 2,710 q).
User then said "Push and Publish".

- **Read-only audit**: `python3 tools/audit-obg.py > tools/OBS-AUDIT.md` (all defect detectors now report **0**).
- **Editorial overlay**: `tools/reframe_obg_questions.py` → `tools/obg-question-revisions.json` (2,174 recorded
  question changes: 631 text + 1,543 rotation-only; baseline sha `d3001d8c…` = revised gyne bank, revised sha
  `53b281b3…` = current bank). Bank content changed **only** through this manifest — same precedent as gyne/options.
  Fixes: "Fill up: " label prefixes (333), truncated/duplicated fill-up stems, true/false dash-fragment stems (101),
  scenario "Advise that … is the correct …" option wrappers (52), notes-boilerplate options (65), section-title
  option prefixes (20), 175 hand-reconstructed broken stems (garbled scenario prefixes, truncated match-table left
  items, mid-sentence starts), 22 hand-rebuilt option sets, and spread the always-first correct answer to
  ~25% first-position (Fisher–Yates already shuffles display; this fixes stored order). Explanations, pages,
  sections, formats, answer keys (text) and all other subjects are byte-identical to before.
- **Verification** (all green): reverting the manifest reproduces git-HEAD `bank.json` byte-for-byte; every
  answer-text change is explained by a recorded text category; rotation-only option multisets preserved;
  `python3 tools/test-option-revisions.py` now chains all three overlays
  (option-revisions → gyne → obg) to the pristine baseline (PASS obg: 2,174 changes, exact baseline reconstruction).
- Browser suites + smoke rerun green after reassembly
  (`test-ui`, `test-new-content`, `test-rich-questions`, `test-cloud-sync`, `test-study-upgrade`, `smoke-android-js`).
  `tools/test-new-content.js` search step was repaired: it called `setTab('search')`, but the app's `setTab` only
  handles subjects/review/progress and falls through to the mock view — it now clicks `[data-search-open]`
  (the test failed identically on pristine HEAD, i.e. it was a stale test, not a regression).
- Reassembled `index.html` (`python3 tools/app/assemble.py pulse-mbbs.html && cp pulse-mbbs.html index.html`).
  **No commit/push/PR/publish/APK rebuild in this session without explicit user consent.**
- Medical correctness and distractor plausibility remain a source-checked clinical pass (out of scope here);
  `tools/OPTION-AUDIT.md` regenerated (`python3 tools/audit-options.py`) — obg first-correct now 25.0%.

### Push / build / publish status (2026-12-18)

- **Pushed** branch `arena/d2c648a5-appp` (commits `9edd88a` content, `ef1a3aa` verify_apk fix, plus Actions bot
  APK commits `eb6b68b`/`db6db07`); **PR #9** open against `main`: https://github.com/Deva20045/Appp/pull/9 (not merged).
- **Android release workflow ran twice, both green** (runs `50238371885`, `50239464994`): Gradle build, signed,
  apksigner+aapt verified, committed `PULSE-MBBS-offline.apk` **versionName 1.10 / versionCode 11**, 10,512,048 B,
  sha256 `b61c2cd3563bb4ffc17e708582b744144438fafe1411420ebd0307172845b823`. Independent local
  `tools/apk/verify_apk.py` ALL PASS (v1+v2, cert `41380ada…`, embedded `assets/index.html` == `index.html`
  sha256 `42b6ae448e0d84479da48404261a4a1bcbb1b6d00dfe0a4b04e3022bc8e2b2cd`).
  `verify_apk.py` was fixed for this build: JAR manifest continuation-line unfolding, `.SF` section digests hashed
  over original wrapped bytes, v3 reported optional for minSdk-23 (v1+v2 is what CI's apksigner accepts).
- **MBBS site publish BLOCKED**: `git push` to `Deva20045/MBBS` → 403 "Permission … denied"; REST `POST /git/blobs`
  → 403 "Resource not accessible by integration". The sandbox token is read-only on MBBS (repo metadata shows
  admin:true but the credential is an installation/app token without Contents write) — same limitation §4 records.
  Ready to publish the moment a **fresh fine-grained PAT with Contents: Read & Write on `Deva20045/MBBS`** exists
  (or manual upload): root files `index.html` (sha `42b6ae44…`) + `PULSE-MBBS-offline.apk` (sha `b61c2cd3…`),
  commit `962e81b` already prepared in a `/tmp/mbbs-site` clone (wipes between sessions — redo §4 if needed).
  Live site still serves the old 1.3-era pair until then. **No claim of publication.**

## 1. What exists today

- **Offline single-file web app**: `index.html` (19.1 MB) — 12 subjects, 3,665→**4,800 units**, **49,709 questions**, Subject→Chapter→Unit, quiz, mistakes/spaced Review tab, focus timer, notes, mock tests, flashcards, Light/Dark + accent themes, fully offline (fonts embedded).
- **Currently present Android APK artifact**: `PULSE-MBBS-offline.apk` — **versionName 1.4 / versionCode 5**, package `com.deva20045.pulsembbs`, minSdk 23 / target 34, only permission `VIBRATE`, signed v1/v2/v3 with certificate SHA-256 `41380ada09d0f07a002e44ae55373ba84f6cb2fca257cd120a5f8d57095367b8`. It does **not** contain Firebase sync. The unreleased Android source is 1.5 / code 6. The installed artifact's WebView loads through `appassets.androidplatform.net` and has no INTERNET permission.
- **Previously published site/APK**: https://deva20045.github.io/MBBS/ and https://deva20045.github.io/MBBS/PULSE-MBBS-offline.apk were verified byte-identical at publish time (commit `047fbb28` in `Deva20045/MBBS`, branch `main`, files at repo root). No new publish is claimed for this turn.
- Previously recorded SHA256 (superseded by the local-update note above): `index.html` = `29c647fc2f15058da12e721b51e8ecc1943a48af6c7bb80dd023df98d4377eb8`,
  APK = `13ac313684bfe68edc9b40de78943a95fa7d599adc787e3625fef5b17ae8ff9e`.

### Features added late in the project (shipped unless noted)
1. **Edit question** — ✎ button above every quiz question/flashcard: edit stem/case, options, correct answer, explanation; **Restore original**; edits stored in `S.edits` (key `subjectId#questionIndex`), survive relaunch, included in progress backups; attempts snapshot the question so completed scores are never rewritten.
2. **Recovered context** — 656 Pediatrics questions got their missing case stems / matching lists re-injected from the original subject page (`tools/recover_context.py`).
3. **Next unit fix** — results screen targets the unit *after* the one just finished (`resultsNextIdx()`), toasts when locked (old bug: jumped to first-unfinished unit = "chapter 1").
4. **Quiz resume** — unfinished run persists in `S.active`; auto-resumes at the same question on relaunch; home shows a "Continue · question x of y" card.
5. **Dashboard volumes** — subjects group by family (`sp`): one **Medicine** card → volumes view → Vol 1/2/3 → chapters. Other subjects are single cards.
6. **Footer "Android app ↓"** link (`#apkLink`, relative `PULSE-MBBS-offline.apk`, hidden when `window.PulseAndroid` exists).
7. **Fill-in-the-blank + matching questions** (this session) — the 464 fill and 90 match questions in Pharm used to render
   a stem with **zero answer controls** (unanswerable). They now render a typed answer box (graded with the book's
   normalisation + aliases) or a tap-to-match board; they score, snapshot, lock in mock tests, show real answer text on
   results and flashcards, resume after relaunch, and edit safely. Payload lives in an optional `q[7]` slot — see §5.1.
   Subject/chapter/unit/question counts are unchanged (12 / 4,800 / 49,709).

### 1.1 Outstanding / caveats

- **The APK was rebuilt by repacking, not by `build.sh`.** This session had no JDK and no reachable `dl.google.com`, so
  Build-Tools 34 could not be installed. `tools/apk/sign_apk.py` therefore re-signed the previous APK with the new web
  payload instead of recompiling it; the Java sources were untouched, so the binary payload is byte-identical (verified).
  Next time `build.sh` can run, prefer it — it is the canonical path and produces the same app.
- Signing material is **not** in this repo and is gitignored (`.gitignore`, §9). It must be restored before any rebuild.
- **The MBBS site is still serving 1.3.** Publishing was attempted in this session and blocked: the available GitHub
  credential is an installation token with read-only access to `Deva20045/MBBS` (`git push` -> 403 "Permission to
  Deva20045/MBBS.git denied", `POST /git/blobs` -> 403 "Resource not accessible by integration"), even though it can
  push to `Deva20045/Appp`. Nothing was published there; do not claim otherwise. The site commit is prepared and
  verified locally — re-run it with a token that has Contents: Read & Write on MBBS, or upload both files by hand:

  ```bash
  # what the site needs, both already verified in this repo
  PULSE-MBBS-offline.apk   sha256 13ac313684bfe68edc9b40de78943a95fa7d599adc787e3625fef5b17ae8ff9e
  index.html               sha256 0c58ad84b21654ceb4ac42b4d7743f07f26184fad68a9e825acd16b79c7a64d4
  ```
- One harmless consequence of the block: `tools/apk/keys/` must be restored by hand (§9), because this session could
  only verify the key against the previously shipped APK, not fetch it from anywhere.
- `pulse-mbbs.html` is a transient build output; it is not tracked (it is just a copy of `index.html`).

## 2. File map

```
index.html                     THE web deliverable (assembled; also copied into the APK)
pulse-mbbs.html                transient build output written by assemble.py (untracked, = index.html)
PULSE-MBBS-offline.apk         signed APK deliverable (+ .idsig is intentionally not shipped)
dashboard-home.png,
dashboard-volumes.png          UI reference screenshots of the volumes dashboard
tools/app/head.html            HTML shell + all CSS
tools/app/app.js               ALL application logic (single file)
tools/app/editor.js            question editor; prepended into app.js by assemble.py
tools/app/fonts/               embedded font files (assembled into the HTML)
tools/app/assemble.py          builds one self-contained HTML → pulse-mbbs.html
tools/bank.json                THE CONTENT: 12 subjects {c,u,q}, 49,709 questions
                               (+ optional q[7] payload for fill/match — see §5.1)
tools/test-env.js              shared test env: PW_PATH / PW_EXE / PULSE_HTML overrides
tools/test-ui.js               regression: resume, Next unit, editor, footer link
tools/test-new-content.js      regression: volumes dashboard, Med-V1/Gyne/Aneesh, search
tools/test-rich-questions.js   regression: fill/match payloads, grading, mock lock, editor, resume
tools/restore_rich_questions.py  idempotent: restores fill/match payloads into bank slot 7
tools/recover_context.py       re-injects stem/pairs into bank from original subject pages
tools/import_new_subjects.py   idempotent importer for medv1/gyne/aneesh from tools/sources
tools/audit-obg.py             read-only Obs defect audit → tools/OBS-AUDIT.md (all detectors 0)
tools/reframe_obg_questions.py Obs editorial fixes → tools/obg-question-revisions.json (recorded overlay)
tools/obg-question-revisions.json  2,174-change Obs manifest; full before/after, revert restores git baseline
tools/OBS-AUDIT.md             Obs audit report (inventory, cue metrics, defect table, boundary)
tools/context-recovery-report.json   audit of the peds recovery run
tools/sources/                 source material: *-app.html (repo-published apps),
                               {medv1,aneesh,gyne}-data.json (extracted chapter data),
                               {medv2,medv3,obg}.html (original subject pages), pharm-app.html
tools/apk/build.sh             Gradle Firebase build+sign pipeline (JDK17/SDK35 + original key)
tools/apk/sign_apk.py          repack + re-sign WITHOUT the SDK for HTML-only changes (not native changes)
tools/apk/verify_apk.py        independent v1/v2/v3 verifier; supports Gradle APKs and repacked APKs
tools/apk/repack.sh            HTML-only wrapper; cannot include native Firebase Auth/Firestore code
tools/apk/setup-sdk.py         legacy manual SDK downloader; not sufficient for the Gradle Firebase build
tools/apk/app/src/main/...     AndroidManifest.xml (permissions/components); version 1.5/code 6 comes from app/build.gradle
tools/apk/keys/pulse-upload.p12 + keys/password.txt   ★ SIGNING KEY — REQUIRED FOR ALL FUTURE UPDATES
tools/apk/README.md            build/transfer/signing notes
tools/apk/smoke-android-js.js  headless Chromium test with simulated PulseAndroid bridge
tools/apk/v1.1-update.md       release notes log (1.1, 1.2, 1.3)
```

Not included / ephemeral: `/tmp` (wipes between sessions — SDK, node_modules, screenshots regenerate), `tools/apk/app/src/main/assets/index.html` (staged at build time), Android SDK (auto-downloaded).

## 3. Rebuild commands

```bash
# HTML
python3 tools/app/assemble.py pulse-mbbs.html && cp pulse-mbbs.html index.html

# Tests (need Playwright + Chromium; for the simulated native cloud bridge, also run)
node tools/test-ui.js
node tools/test-new-content.js
node tools/test-rich-questions.js
node tools/apk/smoke-android-js.js
node tools/test-cloud-sync.js

# If Playwright's own browser download is blocked, drive any Chromium instead:
#   PW_EXE=/path/to/chromium LD_LIBRARY_PATH=/path/to/nss-libs node tools/test-ui.js
# A pinned binary that still needs libnspr4/libnss3: `npm i @sparticuz/chromium`, then
# extract bin/al2023.tar.br with brotli and point LD_LIBRARY_PATH at the extracted lib/.
# PULSE_HTML=file:///path/to/index.html overrides the page under test.
# The suites now default to <repo>/index.html, so they work from any clone.

# Firebase-enabled APK (JDK 17 + Gradle 8.9+ + Android SDK 35; original key required)
# Publish tools/apk/firestore.rules in Firebase before attempting cloud sync.
bash tools/apk/build.sh
python3 tools/apk/verify_apk.py PULSE-MBBS-offline.apk --expect-html index.html \
  --expect-cert 41380ada09d0f07a002e44ae55373ba84f6cb2fca257cd120a5f8d57095367b8

# The no-JDK repack path is only valid for HTML-only changes; it cannot include
# native Firebase Auth/Firestore code and must not be used for this release.
```

`/tmp/node_modules/playwright` disappears between sessions — reinstall it for tests.

## 4. Publish to GitHub (Deva20045/MBBS, branch main, files at repo root)

Tokens were shared in chat and must be treated as burned — ask the user for a **fresh fine-grained PAT** scoped to `Deva20045/MBBS` with Contents: Read & Write (or let them upload manually). Procedure that worked (single atomic commit, Python `requests`):

1. `POST /repos/Deva20045/MBBS/git/blobs` for `index.html` and `PULSE-MBBS-offline.apk` (`{"content": base64, "encoding":"base64"}`; ~19 MB bodies are fine, timeout 600).
2. `GET /git/ref/heads/main` → head sha; `GET /git/commits/{head}` → base tree sha.
3. `POST /git/trees` `{base_tree, tree:[{path,mode:"100644",type:"blob",sha}×2]}` → new tree.
4. `POST /git/commits` `{message, tree, parents:[head]}` → new commit.
5. `PATCH /git/refs/heads/main` `{sha:new, force:true}`.
6. Verify: raw.githubusercontent SHA256 == local; poll https://deva20045.github.io/MBBS/ until SHA256 matches (Pages takes ~10–70 s); same for the APK URL.

## 5. Content pipeline (repo → bank)

Subject sources are **Deva20045 repos**; the published pages embed JS data arrays. Extraction technique (worked for all three new subjects): locate `const NAME = [` / `{`, slice the balanced bracket run with a string/comment-aware matcher, `Function('return (...)')` it (see `/tmp/extract_chapters.js` pattern — reimplement if needed). Then `tools/import_new_subjects.py` maps to bank schema.

Bank schema: subject `{c, u, q}`; `c=[chapterNo, title, startPage|null]`; `u=[chapterIdx0, unitId, title, guide, diagram|null, startIdx, count]` (ranges partition q, sorted); `q=[text, opts[], ansIdx, explanation, fmt, page, sec, extras?]`. Unit progress key = `sid|chapterIdx|unitId` (`uArr`).

### 5.1 `q[7]` extras — questions that are not multiple choice

The flat tuple can only describe an MCQ, but the Pharm source also has:

| source `type` | source fields | rendered as | `q[7]` |
|---|---|---|---|
| `fill`  | `blank`, `aliases[]` | typed answer box | `{t:'fill', blank, aliases}` |
| `match` | `left[]`, `right[]`, `ans[]` | tap-to-match board | `{t:'match', left, right, key:ans}` |

Slot 7 is **optional and additive** — slots 0-6 are untouched, so old backups, `S.edits` keys, progress and every other
subject behave exactly as before. `opts` stays `[]` and `ans` stays `null`/the key list for these rows; read them only
through the helpers, never directly:

```
richKind(q) / isFillQ / isMatchQ / isRichQ      what kind is this row
qMeta(q)                                        the slot-7 object
matchKey(q)                                     match key (permutation of right[])
correctAnswerText(q) / chosenAnswerText(q,chosen)  one-line text for results + flashcards
fillMatches(q, text) / matchCorrect(q, chosen)   grading
optionsHtml(q, answered, revealed, test)        the answer area (routes to optionHtml/fillHtml/matchHtml)
```

`chosen` in `run.log[i]` is an option index for MCQ, a **string** for fill and an **array** for match — always go through
`chosenAnswerText()` rather than indexing `q[1]`. Anything that renders questions must use `effectiveQ()` first, then these
helpers (a personal edit can change whether a row is rich only if the edit carries slot 7, which the editor preserves).

Restore/refresh the payload with `python3 tools/restore_rich_questions.py` — it re-derives from
`tools/sources/pharm-app.html`, asserts 1:1 text alignment against the bank, and is idempotent. Never hand-edit slot 7.

| Repo | Bank subject | Notes |
|---|---|---|
| Med-V1 | `medv1` (Volume 1) | 61 ch / 414 u / 3,958 q — all live |
| Med-V2 | `medv2` (Volume 2) | 57 ch / 3,429 q — verified current |
| Medicine | `medv3` (Volume 3) | 74 ch / 5,373 q — verified current |
| OBG | `obg` ("Obs") | **Obstetrics**, 24 ch / 2,710 q — verified current |
| Gyne | `gyne` | **Gynaecology** (complement, not duplicate), 49 ch / 563 u / 4,947 q; nested `CHAPTERS[].sections[].units[].questions[]` with keys `q/options/correct/why` |
| Aneesh | `aneesh` | only chapters with `live:true` (15 of 51!) / 158 u / 687 q |
| Peds, Pharm, Surgery, ORTHO, OPHTHAL, Stratum(=Derma) | as-is | verified current |
| ENT | — | empty repo (409), nothing to import |

Re-check upstream before content work: `pushed_at` per repo; questions diff by `(q, opts)` signature.

## 6. Standing user constraints (do not violate)

- Repo name **MBBS** only; site path `/MBBS/`. User uploads manually unless they explicitly hand a token. Never push to their other repos; never delete/archive them.
- Premium, minimal copy; no branding as "Main Dashboard"; structure **Subject → Chapter → Unit**; photo-era PULSE feel; one combined **Review** tab (mistakes + spaced); offline-first, everything in one HTML / one APK; Light/Dark + Blue/Orange+other colours; embedded premium sans fonts (Plus Jakarta Sans / DM Sans — no serif/typewriter).
- **"Permanent on my phone"** = the APK. Package id + `tools/apk/keys/pulse-upload.p12` (+ password) must never change/loss → in-place updates keep user progress.
- Edits/corrections are the user's manual safety net; bank content only changes from their repo sources — never invent questions.
- No claim that we published to GitHub unless we actually did with their token/consent.

## 7. Known gotchas

- `keytool` not on PATH → `/usr/lib/jvm/jdk-11/bin/keytool` (baked into build.sh).
- Build Tools/Platform pinned with SHA1 checks in `setup-sdk.py` (`/tmp/pulse-mbbs-android-sdk`).
- `recover_context.py` needs the `json.dumps` signature fix (already in file) and exact `page`/`exp` disambiguation; med-v2/v3/obg originals carry no stem/pairs.
- Some bank options arrays historically held nested lists — never hash `tuple(opts)`.
- **No emulator/adb/kvm exists in this environment** — never claim on-device testing; headless Chromium + simulated bridge is the test floor.
- The APK is a ZIP whose eight entries must keep their order and the STORED ones their 4-byte alignment; `sign_apk.py`
  handles that. Never rebuild the ZIP with a generic tool and never re-sign with a different key — either breaks in-place
  updates (progress loss) or Android's verifier.
- `versionName` is a fixed-width UTF-16 string in the binary manifest, so `sign_apk.py --version-name` only accepts a value
  of the same length (`1.3` → `1.4`). A longer name needs a real `aapt` rebuild.
- Playwright browser and system libs reset between sessions (see §3).
- Search caps at 200 question hits; `effectiveQ()` must be used everywhere questions render (edits override).
- **Silent payload loss in importers.** The original Pharm import dropped `blank`/`aliases`/`left`/`right` because the tuple
  had no slot for them: 554 questions shipped with `opts=[]`, so they rendered no controls and were unanswerable, and the
  bank still "validated" (counts matched upstream exactly). Count parity is *not* proof of fidelity — diff fields, not
  counts. `node tools/test-rich-questions.js` now fails loudly if any row has empty options and no kind.
- Other subjects legitimately use mixed `fmt` names (`fillup`/`fill`, `truefalse`/`tf`, `oddoneout`/`odd`, `case`, `mcq`)
  and keep those as ordinary MCQs with real options — only use `q[7]` when there really are no options.
- Home family card uses `sp` grouping — adding a second subject with the same `sp` automatically creates a volumes view.

## 8. Verification checklist for the next change

1. `node --check tools/app/app.js`, assemble, byte-compare counts: 12 subjects / 4,800 units / 49,709 q
   (and 554 rows carrying `q[7]` — 464 fill + 90 match).
2. Four test suites green (`test-ui`, `test-new-content`, `test-rich-questions`, `smoke-android-js`), zero page errors.
3. Build APK → v1/v2/v3 valid → embedded `assets/index.html` == `index.html` (needs the signing key, §9). Without the
   SDK, `verify_apk.py` proves this independently: ZIP CRCs + alignment, v1 manifest/`.SF`/PKCS#7, v2+v3 content digests
   recomputed from the file, the RSA signatures, and cert == `41380ada…`. Bump `versionCode` for every release.
4. Upload (or user uploads) → raw SHA match → live SHA match → spot-check site markers (`data-fam="Medicine"`, footer link) and APK download.
5. Tell the user to revoke any token that appeared in chat.

## 9. How this bundle travels (new-chat transfer)
- Public repo clone (no token needed to fetch): `git clone https://github.com/Deva20045/Appp.git`
  (or download raw files from that URL). The repo contains this whole tree except `tools/apk/keys/*`.
- Signing keys travel separately as TEXT: `pulse-upload.p12.b64.txt` (4.6 KB, base64 of the PKCS12)
  and `password.txt` (44 bytes). Download both from the original chat and attach/upload as .txt,
  or paste their contents. Restore: `base64 -d pulse-upload.p12.b64.txt > tools/apk/keys/pulse-upload.p12 && chmod 600 ...` + password.txt beside it.
- Publishing the app (index.html + APK) to the MBBS site still requires a fresh fine-grained token
  with Contents Read & Write on Deva20045/MBBS — see §4. Do not reuse tokens seen in chat.

## 10. Unreleased change — Android-only Google account sync (source in progress)

The user approved optional Google sign-in and private cross-device progress sync **inside the Android APK only** (no webpage login). Firebase project `pulse-mbbs` is on Spark; user reports Firestore is ready. Google provider is enabled. Project's Android package is `com.deva20045.pulsembbs`, with release SHA-1 `95:A8:EE:73:75:B0:48:22:CA:D0:00:1D:2C:B9:DC:48:05:44:60:42` and SHA-256 `41380ADA09D0F07A002E44AE55373BA84F6CB2FCA257CD120A5F8D57095367B8`. Public Web client ID (not a secret) is configured in `MainActivity.java`; never copy the Web client secret into the app or repo.

Source work currently adds:
- Native Firebase Auth Google sign-in + Firestore progress snapshot in `tools/apk/app/src/main/java/.../MainActivity.java`; native callbacks include the Firebase UID so late responses from a previous account are ignored.
- Android-only account/sync controls, debounced local-to-cloud writes, explicit conflict choices, and cloud-payload fingerprint validation before restore in `tools/app/app.js`.
- Android INTERNET permission for native Firebase SDK only; WebView still blocks network requests; lessons/local progress stay offline-first.
- Firebase Android config at `tools/apk/app/google-services.json`; Gradle files under `tools/apk/`; owner-only Firestore rule source at `tools/apk/firestore.rules`.
- Local config inspection: the type-1 Android OAuth entry matches package `com.deva20045.pulsembbs` and the known release SHA-1; the type-3 Web OAuth client matches the ID in `MainActivity.java`. This is a static config consistency check, not proof that Google sign-in works; Firebase console settings and a real device still need validation.

**This source is not a tested release.** The root `PULSE-MBBS-offline.apk` is still 1.4 / code 5 (sha256 `13ac313684bfe68edc9b40de78943a95fa7d599adc787e3625fef5b17ae8ff9e`) and does not contain this work. The new source `index.html` is sha256 `29c647fc2f15058da12e721b51e8ecc1943a48af6c7bb80dd023df98d4377eb8`; its bank is byte-identical to `tools/bank.json`. Headless JS syntax/assembly checks, `test-ui`, `test-new-content`, `test-rich-questions`, `smoke-android-js`, and the simulated bridge test `test-cloud-sync.js` pass. The Java file passes a syntax parser only, not a compiler. Current sandbox has no `java`, `javac`, Gradle, or Android SDK. The original PKCS#12 and password have now been restored locally under ignored `tools/apk/keys/`, opened successfully, and matched against the existing release certificate; these sensitive files are not tracked. The new Firebase Android code has not compiled, the APK has not been rebuilt, and no device test was run. Do not claim login/sync works yet. Before shipping: provide JDK 17 + Gradle 8.9+ + Android SDK 35/Build-Tools, build release 1.5/code 6 using the restored original key, deploy `tools/apk/firestore.rules` in Firebase, validate Google sign-in and two-device sync on real devices, then run the independent APK verifier.

Firebase sync rules expected in the console are in `tools/apk/firestore.rules`; until those rules are published, Firestore correctly denies app reads/writes. Free Spark quotas apply; do not upgrade to Blaze for this feature.

### Follow-up validation (2026-10-29)

- Updated Android Settings copy to clearly say that local progress is the default, account sign-in is optional, internet is only needed for cloud sync, and studying continues offline.
- Removed `package`, version overrides, and `<uses-sdk>` from the source manifest so Gradle `namespace` / `defaultConfig` is authoritative; `app/build.gradle` specifies package `com.deva20045.pulsembbs`, version 1.5/code 6, minSdk 23, target 34.
- Added cloud fingerprint verification before data import, reject corrupt/malformed cloud documents instead of treating them as empty, and include Firebase UID on native cloud callbacks so responses from a signed-out account cannot affect the current account.
- Reassembled `index.html`. Current source HTML SHA-256 is `29c647fc2f15058da12e721b51e8ecc1943a48af6c7bb80dd023df98d4377eb8`; embedded bank equality with `tools/bank.json` passed.
- Final re-run passed: `node --check`, `bash -n tools/apk/build.sh`, Python compilation of `verify_apk.py`, Java syntax parsing (not compilation), APK verifier on the existing (old) APK, `test-ui.js`, `test-new-content.js`, `test-rich-questions.js`, `smoke-android-js.js`, `test-cloud-sync.js`, embedded-bank equality, and `git diff --check`. These do not replace Android compilation, Firebase deployment, or real-device testing.
- User-provided original `pulse-upload.p12.b64.txt` and `password.txt` were decoded/copied to `tools/apk/keys/` with mode 0600. The keystore opened successfully, and its certificate SHA-256 matches `41380ada09d0f07a002e44ae55373ba84f6cb2fca257cd120a5f8d57095367b8`; both files are Git-ignored. `tools/apk/build.sh` was retried and still stops before Gradle because JDK 17+ is not installed.
- For an Android-only build, added `.github/workflows/android-release.yml` to build/sign on GitHub Actions and upload the APK as a 14-day artifact. It expects encrypted repository secrets `PULSE_SIGNING_KEY_B64` and `PULSE_SIGNING_PASSWORD`, pins actions, and removes signing files from the runner.
- User authorized the cloud build and said “Done” after being asked to add both secrets through GitHub Settings. The integration cannot inspect Actions secrets (`gh secret list` returned HTTP 403), so their presence is unverified by this session.
- Commit `9441907` was pushed only to `arena/a342ac6a-appp`; run `49456765974` started but failed in the Android SDK setup step, before reading secrets or attempting compilation. No APK artifact was produced. Logs were not accessible through the Actions log endpoint.
- Updated the workflow locally to current pinned checkout/setup-java/setup-android actions after the failed run; these changes still need a follow-up commit/push on the same branch. Do not send secrets in chat.
