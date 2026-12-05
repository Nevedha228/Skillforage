# SkillForge AI — validation status

## Verified in the current authoring environment

- Backend suite: **100 passed, 24 skipped** (`pytest -q`). Skips include tests that require a supported runtime/provider or host capability; skipped tests are not evidence of live provider integration.
- Python syntax compilation: passed (`python -m compileall -q backend`).
- Frontend unit tests: **15 passed** (`npm test`).
- JavaScript/JSX syntax transpilation: 46 source files checked without syntax diagnostics.
- Relative frontend imports: no missing relative imports found.
- New Career Journey CSS parsed successfully.

## Not verified here

- Full Vite production build: `npm ci` did not finish before the environment timeout, so `npm run build` could not be run. Run it after `npm install` locally.
- Live Adzuna credentials/API access, live Gemini responses, SMTP delivery, YouTube API, and Judge0: require the user's own credentials and network/provider availability.
- Browser-level end-to-end testing of real microphone permissions, live external providers, and the complete UI workflow.

## Career Journey engine

- Added authenticated `/api/v1/career-journey` and `/api/v1/career-journey/missions` endpoints.
- Readiness weights: role-required skill evidence 35%, selected-role roadmap 25%, role-matched project progress 25%, and completed selected-role interview evidence 15%.
- Missing skill evidence contributes zero. Learning completion is reported separately and only quiz-passed lessons count.
- XP and level are derived from persisted XP logs. Mission cards navigate to activities; they do not falsely mark themselves complete or award XP by clicking.
- A separate journey record is kept per user and selected role so role changes do not overwrite prior journey history.
- The global journey strip is added to the existing app shell; existing visual styles/layout are otherwise preserved.

## Explicit limitations

- Assessment content is database-backed. Truly novel adaptive question generation requires a populated question bank or configured AI question-generation service.
- Browser-only project workspace cannot monitor a separate local VS Code process.
- Market postings depend on provider credentials/data. Synthetic examples remain labelled as demo data and are not presented as live vacancies.
- Resume ATS and interview scores are educational estimates, not hiring guarantees.
- Arbitrary hackathon sites are not automatically scraped/refreshed; access permissions and source validation still matter.
