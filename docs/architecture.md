# Architecture overview

## Initial foundation

- **Frontend:** Next.js App Router, React, TypeScript and Tailwind CSS.
- **API:** FastAPI with Pydantic request validation.
- **Persistence:** SQLite for the first local experiment registry; PostgreSQL is a planned deployment target.
- **Provider boundary:** provider credentials and outbound model calls belong on the backend only.

## Intended experiment data flow

Question configuration → adversarial question generation → human approval → target model runs → atomic claims → independent retrieval → claim/evidence verification → human review → evidence-grounded correction → independent retest → Failure Card and metrics.

## Trust boundaries

Retrieved documents and model outputs are untrusted data. They must never be executed as instructions. Provider secrets must not be exposed to the browser. Machine predictions and human-confirmed outcomes must remain separate.

## Current implementation boundary

The initial branch contains a dashboard shell, an experiment-configuration UI, health and experiment CRUD endpoints, and SQLite persistence for experiment records. Adversarial generation, provider execution, claim extraction, retrieval, verification, human review, corrections, Failure Cards and benchmark execution are not yet implemented.
