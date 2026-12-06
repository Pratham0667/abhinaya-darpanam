# Backend Audit Report

Date: 2026-12-05

## Scope

Audited the existing Flask backend and did not modify frontend or implementation files.

Inspected application, route, middleware, model, service, database, utility, test, configuration, and documentation files under `backend/`.

## Architecture Overview

- Flask application factory in `app/__init__.py`.
- Blueprints registered under `/api`.
- Supabase Auth JWT verification through JWKS in `app/middleware/auth_middleware.py`.
- Direct PostgreSQL access through `DATABASE_URL` using psycopg2.
- Recognition uses normalized 63-value landmarks and pgvector nearest-neighbour search.
- Feedback uses training reference vectors and a 95th-percentile threshold CSV.
- Practice and recognition-result operations use ownership and active-session checks.
- Progress analytics are implemented as SQL aggregates.

## Implemented Features

- Health endpoint.
- Registration and login through Supabase Auth REST.
- Mudra catalogue listing and individual lookup.
- Landmark payload validation.
- Wrist-centered, scale-normalized 63-value landmark vectors.
- Training-split pgvector search.
- Recognized, uncertain, no-match, and no-hand recognition states.
- Finger-wise feedback against a supplied mudra name.
- Learning and free-practice recognition orchestration.
- Target-mudra comparison for learning mode.
- JSONB storage of practice and feedback metadata.
- Atomic session ownership and active-status checks while saving recognition results.
- Practice session creation, listing, and completion.
- Progress summary and streak calculations.

## P0 — Critical correctness and security issues

1. **Cosine similarity conversion requires verification**
   - `app/database/vector_store.py` converts pgvector cosine distance using `1.0 - (distance / 2.0)`.
   - The result is currently not directly verified against real cosine similarity semantics.
   - This can affect recognition status and every learning/free-practice threshold decision.
   - Current threshold `0.99` must not be changed until conversion and measured behavior are proven.

2. **JWT verification compatibility is unverified**
   - `app/middleware/auth_middleware.py` fixes the accepted algorithm to `ES256`.
   - Supabase token algorithms and JWKS configuration can vary with project settings.
   - Actual login and protected-route integration was not verified during this read-only audit.

3. **Database role and RLS enforcement are not verified**
   - The backend connects through `DATABASE_URL` using psycopg2.
   - It is unknown whether that role bypasses RLS or is subject to Supabase policies.
   - Ownership is additionally enforced in application queries, but real role behavior and privileges must be confirmed with safe read-only checks.

4. **CORS is unrestricted**
   - `create_app()` enables `CORS(app)` without a frontend-origin allowlist.
   - Production deployment should restrict origins to the known React deployment.

## P1 — Core missing or incorrect functionality

1. **Session cancellation is missing**
   - The database status includes `cancelled`.
   - Progress analytics count cancelled sessions.
   - No model, service, or route implements cancellation.

2. **Mudra catalogue omits database fields**
   - `app/models/mudra_model.py` selects only `id`, `name`, and `slug`.
   - The existing database includes `description`, `reference_image_path`, `instructions`, and `created_at`.
   - Individual mudra responses cannot currently expose the full catalog fields described by the project.

3. **Recognition feedback and result behavior need edge validation**
   - `recognize_from_landmarks()` can raise a `ValueError` for malformed non-`None` landmarks instead of returning a consistent API error state.
   - Recognition route does not catch database or service exceptions consistently.
   - Similarity values should be checked for finite values and the 0–1 range before saving.
   - No `input_image_path` support exists despite the recognition-results table field.

4. **Progress accuracy may count uncertain attempts incorrectly**
   - `progress_service.py` currently considers every learning result with a `predicted_mudra_id` evaluable.
   - Uncertain recognition responses can contain a predicted mudra ID and similarity score.
   - Accuracy should follow recognized/evaluable status rather than prediction presence alone.

5. **Standalone recognition and feedback authentication policy is unclear**
   - Practice recognition is protected by JWT.
   - Standalone `/api/recognize` and `/api/feedback` are public.
   - Whether they are intentionally public or should be protected is a contract decision.

6. **Session retrieval and result history are incomplete**
   - The project requires retrieving previous recognition results inside practice sessions.
   - Existing practice session listing does not include recognition result history.
   - No dedicated session-detail or recognition-history endpoint exists.

7. **No route-level practice recognition tests**
   - Service unit tests exist for learning/free-practice behavior.
   - HTTP status codes and authenticated route behavior for practice recognition are not covered.

8. **Authentication error handling is broad**
   - The middleware catches all remaining exceptions as “Unable to verify authentication token.”
   - This is safe from disclosure, but hides operational categories useful for diagnosis.

## P2 — Reliability and integration gaps

1. **Hand detector lifetime and thread safety**
   - `_default_detector` is created at module import and reused globally.
   - Concurrent Flask requests share the MediaPipe process.
   - No Flask API image endpoint currently exposes webcam detection.
   - Standalone webcam scripts exist, but end-to-end real-time API integration is not established.

2. **No database connection pooling or per-request configuration**
   - Each operation opens a new psycopg2 connection.
   - Connection cleanup is mostly present, but repeat recognition/feedback calls can be expensive.

3. **Feedback cache is in-memory only**
   - Threshold and representative-pose caches are process-local.
   - Cache clearing exists but is not exposed or automatically triggered after data changes.

4. **Broad exception handling**
   - Several route and model operations catch `Exception`.
   - They rollback or close resources where needed, but route logs may be operationally noisy.

5. **CORS and environment configuration**
   - `.env.example` omits `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `DATABASE_URL`, and authentication settings.
   - Flask config does not provide separate production/development defaults for CORS and secret handling.

6. **README is stale**
   - It describes database integration and recognition as placeholders.
   - It does not document practice, feedback, progress, Supabase, or actual endpoint behavior.

7. **Unused placeholder module**
   - `app/models/user_model.py` is only a placeholder.
   - This does not block the current implementation because profile data is handled by Supabase Auth and SQL elsewhere.

8. **Database schema file is not an actual schema**
   - `app/database/schema.sql` is only a design placeholder.
   - It must not be used for migrations or treated as the real Supabase schema.

## P3 — Performance and documentation improvements

1. No measured vector-search latency or PostgreSQL query-plan benchmark exists.
2. No pgvector index exists in the known database; adding one should follow dataset-size and query-plan evaluation.
3. Feedback may repeatedly normalize and query reference vectors on cache misses.
4. Root-level interactive scripts are not safe test-suite inputs and should remain excluded from `tests/`.
5. API endpoint documentation should include authentication, practice, cancellation, and response contracts.
6. Backend setup instructions should include Supabase environment variables and test commands.

## Test Audit

The existing backend test directory contains:

- Health.
- Catalogue.
- Normalization.
- Landmark validation.
- Recognition validation.
- Progress and streak.
- Learning/free-practice recognition service unit tests.

No current tests cover:

- Registration and login behavior.
- JWT middleware success and failure paths.
- Protected-route ownership.
- Practice session route status codes.
- Session cancellation.
- Recognition-result database failure and race conditions.
- Feedback unit behavior.
- Mudra full-field catalogue behavior.
- Vector search against the live database.
- Live Supabase connectivity.

Previously observed suite result: **25 tests passed** using `python -m pytest -v tests/`.

This audit did not create implementation changes or claim live database verification.

## Broken or Placeholder Areas

- Mudra model incomplete for database fields.
- Session cancellation incomplete.
- Recognition-result history incomplete.
- Standalone webcam service not integrated into Flask routes.
- Authentication integration and actual JWT algorithm compatibility unverified.
- Database role/RLS behavior unverified.
- README and `.env.example` not aligned with implementation.
- `schema.sql` remains a placeholder and must not be used as a migration source.

## Security and Error-Handling Findings

- Practice and progress routes use JWT-derived user IDs.
- Practice session queries check ownership.
- Recognition-result insertion atomically rechecks user ownership and active status.
- SQL uses parameterized queries in the audited application code.
- Passwords are submitted through Supabase Auth and are not stored by Flask.
- Route responses generally avoid exposing database traceback details.
- Secrets are read from environment variables and are not hardcoded in application source.
- Unrestricted CORS and unverified JWT/database configuration remain deployment concerns.

## Completion verification

- Cosine distance conversion was corrected to `1 - distance`, clamped to `0–1`, and covered by unit tests.
- Supabase JWKS verification succeeded with one ES256 key.
- Live read-only PostgreSQL verification succeeded and returned 28 mudras.
- CORS is configurable through `ALLOWED_ORIGINS`.
- Session cancellation and recognition history endpoints were implemented.
- The backend suite passed 38 tests.
- Full RLS integration with a least-privilege application role remains a deployment verification step.

## Recommended Implementation Priority

1. Verify and correct recognition cosine-similarity semantics if necessary.
2. Verify JWT algorithm/issuer/audience compatibility with the configured Supabase project.
3. Verify database role privileges and RLS behavior with read-only integration checks.
4. Complete session cancellation and recognition history.
5. Expand the mudra catalogue fields and progress accuracy semantics.
6. Add route, authentication, feedback, and database-failure unit tests.
7. Restrict CORS and update environment/setup documentation.
8. Add query-plan and performance measurements after functional correctness is established.

## Prioritized Task List

### P0 — Correctness and security blockers

1. **Verify and, if needed, correct cosine-similarity conversion**
   - Add targeted unit coverage for pgvector cosine-distance semantics.
   - Confirm similarity values remain finite and within `0–1`.
   - Preserve the existing `CONFIDENCE_THRESHOLD = 0.99` until real behavior is verified.

2. **Verify Supabase JWT compatibility**
   - Confirm the project JWKS, issuer, audience, and signing algorithm.
   - Update middleware only if real configuration proves a compatibility issue.
   - Add mocked success, expiration, invalid-token, missing-token, and configuration tests.

3. **Verify database role and RLS behavior**
   - Use read-only Supabase checks where credentials permit.
   - Confirm the configured role cannot bypass ownership rules unexpectedly.
   - Document role behavior without exposing credentials or secret values.

4. **Restrict CORS for deployment**
   - Replace unrestricted CORS with an explicit allowed-origin configuration.
   - Preserve local frontend development access through environment configuration.

### P1 — Core backend workflows

1. **Complete practice-session management**
   - Add cancellation to the model, service, and route layers.
   - Prevent recognition and duplicate completion after terminal session states.
   - Add session ownership and UUID tests.

2. **Complete recognition-result history**
   - Add an authenticated session-detail or recognition-history endpoint.
   - Preserve existing session and result contracts.
   - Ensure only the authenticated session owner can retrieve results.

3. **Complete the mudra catalogue**
   - Include database-supported catalogue fields.
   - Verify 404 behavior and database error handling.
   - Preserve existing `id`, `name`, and `slug` response fields.

4. **Correct progress accuracy semantics**
   - Ensure only recognized/evaluable learning attempts contribute to accuracy.
   - Keep uncertain and missing-prediction attempts separate.
   - Add SQL and unit coverage for learning-only accuracy.

5. **Complete recognition and feedback error handling**
   - Return consistent API errors for invalid numerical vectors.
   - Validate similarity values before database insertion.
   - Add database-failure and no-reference tests.

### P2 — Integration and reliability

1. Add route-level practice-session and recognition-result tests.
2. Add registration, login, and JWT middleware tests.
3. Complete standalone webcam/API integration only if a backend image endpoint is approved.
4. Improve database connection and transaction failure handling.
5. Add consistent route exception handling and protected-route policy.

### P3 — Performance and documentation

1. Update `.env.example` with placeholder-only Supabase and database settings.
2. Replace stale README setup and endpoint information.
3. Document existing API contracts and authentication requirements.
4. Benchmark vector-search and feedback cache behavior without fabricating metrics.
5. Evaluate pgvector indexing through dataset-size and `EXPLAIN` measurements only.
