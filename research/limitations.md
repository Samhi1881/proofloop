# Current limitations

This document describes the first foundation milestone, not the final system.

- The dashboard is a visual shell; only experiment configuration persistence is connected to the API.
- SQLite is used for local development; PostgreSQL migrations and production deployment are not present.
- No provider calls or API-key management flow is implemented yet.
- Adversarial generation, claim extraction, evidence retrieval, verification, human review, correction, retesting and Failure Cards remain unimplemented.
- Language labels in the configuration form are selectable profiles, not proof of language processing or evaluated language support.
- No benchmark datasets have been downloaded or evaluated.
- No SOTA baseline is claimed as reproduced.
- The API is not yet a multi-user service.
- Frontend-to-backend URL is currently configured for local development at http://localhost:8000.
