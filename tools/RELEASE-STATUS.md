# PULSE MBBS — release status, 2026-12-15

## Ready: offline web update

`index.html` contains the new study flow and a limited source-backed editorial pass.
Open it directly in a browser; the question bank and fonts are embedded. Back up
progress from Settings before replacing an old copy. Browser storage can differ
between file locations and origins; use Restore from backup when necessary.

- Default answer-position shuffle, stable saved layouts, original-index scoring.
- Optional Settings → Quiz options → Recall before options.
- Flashcards: completion summary, next unit/chapter, saved position, difficult-card retry.
- MCQs: session-only retry for mistakes/skipped questions.
- Home: due-revision shortcut and saved quiz/card sessions.
- 33 source-recorded editorial revisions: 32 shorter correct choices and one
  contradictory EXCEPT stem repaired. One additional stem was adjusted to match
  its now-singular answer. No distractors, answer indices or explanations changed.
- In those 33 records, longest-correct choices decreased from 33 to 19, with total
  correct-choice text reduced from 2,888 to 979 characters. This is **not** a claim
  that bank-wide length bias or medical distractor quality has been resolved.
- Source excerpts and immutable upstream references: `option-revisions.json`.
- Full structural audit: `OPTION-AUDIT.md`.

Tests passed after reassembly: option-revision integrity/baseline reconstruction;
study-upgrade, UI, new-content, rich-question and cloud-sync browser suites;
offline native-bridge smoke test. This is not Android-device testing.

## Android release: GitHub Actions signing path

**Current source target: 1.9 / versionCode 10.** Cloud sync now keeps completed
units and flashcards from both Android devices when restoring or resolving a
conflict. The simulated Android bridge suite passed; physical-device sync has
not been tested. The checked-in APK does not contain this fix until the signed
GitHub Actions build completes. Install the signed update over the existing app
on both devices rather than uninstalling.

Historical 1.6 / code 7 build details follow:

- Successful run: https://github.com/Deva20045/Appp/actions/runs/49469635638
- Source commit: `d85556746d83af9628831a9798260758a76f4b18`
- Signed APK bot commit on the same branch: `72723e7`
- APK SHA-256: `71345613260001965b358364ea90706de949de05366116ac3a1707a46069380a`
- HTML SHA-256: `2a024bf824102bd3f8ea7d572c0f4b3b515e895fcd665cd0ec32d97e1855e305`
- GitHub verified the original release certificate, unchanged package
  `com.deva20045.pulsembbs`, new version and byte-identical embedded HTML.
- The bot APK commit was fast-forwarded into this checkout and embedded HTML was
  independently compared to `index.html` locally. Native-device/Firebase sign-in
  testing is still outstanding.

The Appp Actions workflow restores the original key on its runner from
`PULSE_SIGNING_KEY_B64` and `PULSE_SIGNING_PASSWORD`, installs JDK/Gradle/SDK,
builds and verifies the APK, removes signing files, then commits only the APK to
the triggering branch. No local signing-key upload was needed.

The user confirmed the secrets are already in this repository. Prior successful
workflow runs were verified. The current integration cannot list secret names
(HTTP 403); **this does not mean the secrets are absent**. Never ask for their
values in chat, print them, or generate replacement signing material.

The workflow checks reassembled HTML, the editorial manifest, original signing
certificate, Android package/version and byte-identical bundled HTML. A successful
run verifies the build/signature/payload, not Google sign-in on a physical device.
See `tools/apk/README.md`. Run 49469635638 completed successfully; the tracked APK now contains this web update.

The web-update ZIP intentionally excludes the APK. Get the updated APK from the
successful Actions run or its bot commit on the same branch.

## Repository and publishing destination

The user clarified that **Appp is the app repository**. Continue working in
`Deva20045/Appp` on the session's current branch `arena/87085311-appp`; no new
session or repository transfer is needed to build the APK. The previous advice
to switch repositories to build was incorrect.

The previously recorded `/MBBS/` website is a separate deployment destination,
not a requirement for the Appp Android build. No Pages deployment or configuration
change is part of this branch build. Do not silently create a substitute website
or change the existing path. Pushing this branch triggers the signed APK workflow;
it does not itself merge the changes into main or publish a website.

## Remaining content work

The editorial pass is limited to 33 records in Pharmacology, Surgery and
Orthopaedics. All other distractors remain as supplied. Broader same-domain,
plausible distractor rewriting requires clinical review against the original
medical sources; this release does not claim that all 49,155 MCQs were clinically
reviewed or that every answer is medically validated. Personal edits remain
supported and override the shipped record on that device.
