# SkillForge AI — Applied Modifications

The existing visual theme and page layout styles are preserved. The new addition is a compact shared Career Journey strip; the application has not been given a wholesale redesign.

## Included in this archive

1. Removed the Challenges page from navigation/routes; legacy `/challenges` URLs redirect to Dashboard. Coding Practice remains available.
2. Career Discovery offers skill assessments before matching and displays role details before requiring explicit target-role confirmation.
3. Target role is saved to the backend and local context and used for role-specific filtering/copy in Roadmap, Projects, Market Intelligence, and Emergency Mode.
4. Assessment question presentation order is shuffled; skill evidence and assessment history are saved; roadmap UI gates topic completion at 70%.
5. Market Intelligence supports job/internship cards, source labels, provider-provided application links, and Adzuna sync. The collector now reads the same `settings` object as the API status endpoint rather than stale module-level environment values.
6. Roadmap tasks are sequential; roadmap project tasks can be added to Projects. Projects support role filtering and custom planned projects.
7. Emergency Mode includes resource/topic lookup and the What-if simulator; the separate What-if navigation entry is removed.
8. Profile is the final primary sidebar item.
9. Added a persistent `UserCareerJourney` record per user/role. Selecting another target role retains the previous role's journey rather than overwriting its record.
10. Added authenticated `/api/v1/career-journey` and `/api/v1/career-journey/missions` endpoints. Readiness uses one shared model: skill evidence 35%, target-role roadmap 25%, role-matched project progress 25%, and completed target-role interview evidence 15%. Missing evidence contributes zero; separate learning progress is reported independently.
11. Added the compact global Career Journey strip across signed-in pages: target role, readiness %, level and level-progress %, XP, next action, and expandable daily mission shortcuts. It refreshes on navigation, explicit target-role changes, and a short polling interval.
12. Added tests for authentication, evidence-based progress response, missions, and target-role history preservation.
13. Added `google-genai` to backend requirements so the optional Gemini integration can be installed when configured.
14. Removed bundled local user databases from the distributable archive because they contained user/session/OTP records. The app recreates a clean local database; run the seed script to add starter content.

## Setup

Follow `README.md`. Create `backend/.env` from `backend/.env.example`; no API keys are included in this archive. Adzuna credentials are required for provider-backed job collection, and Gemini requires a compatible API key plus the installed dependency. Credential presence is not a guarantee that the provider is reachable.

## Validation performed for this archive

- Backend: **100 passed, 24 skipped** with `pytest -q`.
- Python syntax compilation: passed.
- JavaScript/JSX syntax transpilation across 46 frontend source files: passed.
- A full Vite production build was **not verified** in this environment because `npm ci` did not complete before timeout. Run `npm install` and `npm run build` locally before submission.

## Limitations still explicit

- Dynamic new assessment questions require a populated question bank or a configured AI question-generation service; existing skill assessments use database-backed questions.
- Browser-only project tracking cannot detect activity in a separate VS Code process.
- Market listings depend on provider data and credentials; demo data is not a real vacancy feed.
- Resume ATS scoring and interview rubric scores are preparation aids, not hiring guarantees.
- Automatic live hackathon refresh from arbitrary event sites is not included.
