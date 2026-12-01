# LocalStay — AI-Powered Accommodation Marketplace

> A trust-first accommodation marketplace that helps guests discover and compare stays, gives hosts practical listing tools, and gives administrators controlled verification and marketplace-insight workflows.

**Project status:** Local development / academic project. The application has been run and checked locally. It has **not yet been deployed to a public production URL**.

---

## Table of Contents

- [Overview](#overview)
- [Problem Statement](#problem-statement)
- [Core Differentiators](#core-differentiators)
- [User Roles and Features](#user-roles-and-features)
- [AI Features](#ai-features)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [Database Design](#database-design)
- [Security and Responsible AI Design](#security-and-responsible-ai-design)
- [Project Structure](#project-structure)
- [Local Setup](#local-setup)
- [Environment Variables](#environment-variables)
- [Running the Application](#running-the-application)
- [API Documentation and Key Endpoints](#api-documentation-and-key-endpoints)
- [Testing and Validation](#testing-and-validation)
- [Known Limitations](#known-limitations)
- [Future Improvements](#future-improvements)
- [Screenshots](#screenshots)

---

## Overview

LocalStay is a two-sided accommodation marketplace with a third administrative role. It is designed around three principles:

- **Trust:** hosts submit property-verification evidence and administrators review it before a listing can be approved.
- **Transparency:** guests can inspect property and room details, availability information, and recorded pricing components before making a booking decision.
- **Practical assistance:** specialised AI features support property discovery, property questions, listing preparation, comparable-based pricing, evidence screening, and read-only business intelligence.

The application includes separate experiences for **Guests**, **Hosts**, and **Administrators**. The frontend is built with HTML, CSS, and JavaScript. It communicates with a Python FastAPI backend through REST APIs. SQLAlchemy manages relational data stored in SQLite, while ChromaDB stores the retrieval index used by the AI Concierge.

## Problem Statement

Accommodation marketplaces can make property discovery easier, but guests may still face fragmented listing information, uncertainty about listing credibility, unclear price components, and difficulty comparing properties. Independent hosts also need practical tools to maintain listings and respond to guest questions, while administrators need a consistent way to review listings and verification evidence.

LocalStay addresses these problems through role-based workflows, evidence review, transparent property information, booking-related checks, and specialised AI assistance.

## Core Differentiators

### TruePrice

LocalStay calculates an estimated room cost from the stored nightly rate, number of nights, and recorded room-level cleaning and platform fees. The fee components are kept visible rather than presenting only a base nightly rate. The estimate reflects the values recorded in the application and does not claim to include taxes or external charges that are not stored.

### StayTrust

Hosts submit evidence in defined categories. StayTrust performs local screening checks and flags files that may need attention. An administrator remains responsible for reviewing evidence and making the final verification decision. A listing cannot be approved until all four verification checks are marked as verified.

## User Roles and Features

### Guest

- Browse approved and active accommodation listings.
- View property details, room information, amenities, capacity, prices, fees, and recorded policies.
- Check room availability against booking records for selected dates.
- Use natural-language search through StayMatch AI.
- Ask property-related questions through LocalStay AI Concierge.
- Compare two or three eligible properties.
- Access booking-related pages and guest booking views.

### Host

- Manage owned property and room information.
- View host-side booking and operational information.
- Submit property-verification evidence through StayTrust.
- Use Host Copilot to draft listing titles, descriptions, highlights, listing checks, and guest replies.
- Use SmartPrice to review comparable listing rates and descriptive price statistics.

### Administrator

- Review property listings and update listing status.
- Review submitted verification evidence and retrieve private evidence files through protected routes.
- View StayTrust screening signals while retaining responsibility for the final decision.
- Ask supported marketplace questions through the read-only Business Intelligence assistant.

## AI Features

LocalStay uses specialised AI modules rather than giving one unrestricted chatbot access to every marketplace operation. Language-model output is validated and then handled by deterministic backend rules where appropriate.

| Feature | Purpose | Main implementation approach |
|---|---|---|
| **StayMatch AI** | Converts a guest's natural-language accommodation request into structured search intent and ranked property/room recommendations. | Groq-based intent extraction, Pydantic validation, SQL filters, room-capacity and booking-overlap checks, budget checks, and optional semantic preference matching. |
| **LocalStay AI Concierge** | Answers guest questions about approved properties and active rooms using LocalStay's stored information. | Retrieval-Augmented Generation (RAG), local embeddings, ChromaDB, retrieved property/room records, and grounded response generation. |
| **AI Property Comparison** | Compares two or three eligible listings and explains their differences and trade-offs. | Retrieves approved, active listing facts and uses an LLM to generate an explanation grounded in those facts. |
| **Host Copilot** | Helps hosts prepare listing content and guest communication. | Generates title options, description drafts, factual highlights, listing-completeness checks, and guest-reply drafts. Suggestions are not automatically published. |
| **StayTrust AI** | Screens submitted evidence and flags potential issues for administrator attention. | Local PDF text extraction with pypdf, image validation with Pillow, category keyword checks, SHA-256 duplicate detection, and manual review. It does not authenticate documents or approve evidence. |
| **SmartPrice AI** | Gives hosts a descriptive price reference based on comparable LocalStay properties. | Selects eligible comparable listings and calculates minimum, median, maximum, and (when the sample condition is met) an interquartile suggested range. It does not automatically change the saved price. |
| **Business Intelligence Assistant** | Answers supported administrator questions about marketplace activity. | LLM classification into a fixed metric set followed by predefined, read-only SQLAlchemy queries. The model does not generate or execute arbitrary SQL. |

### Important AI behaviour

- StayMatch uses structured intent extraction, but property eligibility, capacity, room availability, amenities, and budget conditions are enforced by backend code.
- Concierge answers from retrieved LocalStay property and room records. It does not use the vector index as a source of live room availability; date-specific availability belongs to the booking workflow.
- StayTrust provides screening indicators only. Human administrator review is mandatory.
- SmartPrice is descriptive analysis of the available LocalStay comparison set, not a demand forecast or guaranteed optimal price.
- The BI assistant supports a finite set of predefined metrics and remains read-only.

## Technology Stack

| Layer | Technologies | Usage |
|---|---|---|
| Backend language | Python 3.13 | API, business logic, AI orchestration, data access, and tests |
| Backend framework | FastAPI, Uvicorn | REST API and local ASGI server |
| Validation | Pydantic v2 | Request/response validation and structured AI intent validation |
| ORM / database access | SQLAlchemy | Database sessions, queries, relationships, and analytics |
| Relational database | SQLite | Users, properties, rooms, bookings, amenities, and evidence metadata |
| Frontend | HTML5, CSS3, JavaScript | Guest, Host, and Admin interfaces |
| LLM inference | Groq API | Selected language tasks such as intent extraction and grounded text generation |
| Vector database | ChromaDB | Persistent retrieval collection for the AI Concierge |
| Document processing | pypdf | Local extraction of text from digital PDF evidence |
| Image processing | Pillow (PIL) | Image validation and dimension checks |
| Authentication | pwdlib, PyJWT (HS256) | Password hashing and signed access tokens |
| Testing | pytest | Automated and targeted service tests |

## System Architecture

```text
┌─────────────────────────────────────────────────────────────┐
│                    Browser Frontend                          │
│                 HTML + CSS + JavaScript                      │
│              Guest | Host | Administrator                     │
└──────────────────────────────┬──────────────────────────────┘
                               │ REST API / HTTP
                               ▼
┌─────────────────────────────────────────────────────────────┐
│                     FastAPI Backend                          │
│     Routes | Pydantic Schemas | Authentication | RBAC         │
└──────────────────────────────┬──────────────────────────────┘
                               │
              ┌────────────────┼─────────────────┐
              ▼                ▼                 ▼
       Marketplace         AI Services       Admin Workflows
       Services             (7 modules)       Review / BI
              │                │                 │
              ▼                ├──────────┐      ▼
       SQLAlchemy             ▼          ▼   SQLAlchemy
              │            Groq API   ChromaDB    │
              ▼                │      + local    ▼
           SQLite              │      embeddings SQLite
                               │
                               ▼
                       Grounded AI responses
```

The backend is organised into feature-specific routers, schemas, and services. FastAPI dependencies provide database sessions and authenticated user context. SQLAlchemy handles relational records. ChromaDB stores the Concierge knowledge collection. Private verification files are stored separately from public frontend assets.

## Database Design

The main relational entities documented for LocalStay are:

| Table / entity | Purpose |
|---|---|
| `users` | Registered marketplace users, roles, password hashes, and account state. |
| `properties` | Accommodation listings, owner relationship, location, pricing, capacity, listing status, and verification statuses. |
| `rooms` | Room-level capacity, nightly rate, fees, and active state for a property. |
| `amenities` | Standard amenity names. |
| `property_amenities` | Association between properties and amenities. |
| `bookings` | Guest/property/room references, date range, status, and total amount. |
| `property_evidence` | Verification evidence metadata, uploader, category, private storage key, media information, and review state. |

The exact column definitions and constraints are maintained in the SQLAlchemy models.

## Security and Responsible AI Design

- Passwords are stored as hashes; access tokens are signed using JWT with HS256.
- Role checks separate guest, host, and administrator operations.
- Host operations use the authenticated owner identity and ownership-scoped property lookups.
- Verification files are stored outside the public frontend directory.
- Evidence uploads validate the allowed file type and file signature, enforce a configured size limit, and use server-generated storage keys.
- Private evidence retrieval is restricted to administrator routes.
- StayTrust does not prove identity, authenticate government documents, or make final approval decisions.
- Host Copilot returns drafts; it does not automatically publish listing changes.
- SmartPrice is read-only and does not overwrite the host's saved property price.
- BI uses predefined SQLAlchemy `SELECT` operations; it does not execute user-provided SQL or SQL generated by the LLM.
- **Never commit `.env`, API keys, passwords, access tokens, private evidence, or a database containing real user information.**

## Project Structure

The following is a representative structure based on the project architecture. Your actual folder may contain additional feature modules and frontend assets; keep your real filenames when preparing the repository.

```text
LocalStay/
├── backend/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── security.py
│   └── ai/
│       ├── staymatch_router.py
│       ├── staymatch_service.py
│       ├── staymatch_search.py
│       ├── concierge_router.py
│       ├── concierge_service.py
│       ├── concierge_knowledge.py
│       ├── comparison_router.py
│       ├── comparison_service.py
│       ├── host_copilot_router.py
│       ├── host_copilot_service.py
│       ├── staytrust_router.py
│       ├── staytrust_service.py
│       ├── smartprice_router.py
│       ├── smartprice_service.py
│       ├── bi_router.py
│       ├── bi_service.py
│       └── bi_queries.py
├── data/                         # Local-only data; do not upload private DB/index files
├── frontend_public/
│   ├── index.html
│   ├── styles.css
│   ├── app.js
│   ├── property.html
│   └── ...                       # Other guest, host, and admin pages/assets
├── requirements.txt
├── .env.example                  # Template only; never put real secrets here
├── .gitignore
└── README.md
```

## Local Setup

### Prerequisites

- Windows, macOS, or Linux
- Python 3.13 (the documented development environment used Python 3.13.2)
- Git
- A Groq API key for AI features that call the Groq service

### 1. Clone the repository

```bash
git clone https://github.com/<YOUR-GITHUB-USERNAME>/LocalStay.git
cd LocalStay
```

### 2. Create and activate a virtual environment

**Windows PowerShell:**

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3.13 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Use the `requirements.txt` generated and checked from the project's actual working environment. Do not add unrelated packages from another Python environment.

### 4. Configure environment variables

Create a local `.env` file in the project root using `.env.example` as a reference. Add a unique `LOCALSTAY_SECRET_KEY` and the Groq API credential using the exact variable name expected by the backend configuration. Do not commit the real `.env` file.

### 5. Prepare the local database

The development application uses SQLite under the `data/` directory. The local database file is intentionally not included in the public repository because it may contain account records, password hashes, bookings, and test data. Before running a fresh clone, initialise the schema and add synthetic demo records using the database setup/seed procedure included in the source code. Do not use or publish a database containing real personal information.

> Repository maintainer note: add the exact database initialisation and demo-seed command here after confirming it from the current source tree. The project report does not establish a single public seed command.

## Running the Application

Run the backend and frontend in **two separate terminals** from the project root.

### Terminal 1 — FastAPI backend

Activate the virtual environment, then run:

```powershell
python -m uvicorn backend.main:app --reload --reload-dir backend --host 127.0.0.1 --port 8000
```

Backend URLs:

- Health check: <http://127.0.0.1:8000/health>
- Interactive API documentation: <http://127.0.0.1:8000/docs>

### Terminal 2 — Frontend

```powershell
cd frontend_public
python -m http.server 5500
```

Open the application at:

<http://127.0.0.1:5500/index.html>

Keep both terminals running while using the application. If your frontend is configured to call a different API base URL, update its development configuration to match the backend URL above.

## API Documentation and Key Endpoints

The FastAPI OpenAPI page at `/docs` is the authoritative route catalogue for the running application. The following routes were explicitly confirmed during project inspection:

| Method | Endpoint | Purpose / access |
|---|---|---|
| `GET` | `/health` | Backend health check. |
| `GET` | `/api/properties` | Public property listing. |
| `GET` | `/api/properties/{slug}` | Public property details. |
| `POST` | `/api/ai/staymatch` | Guest-facing natural-language property search. |
| `POST` | `/api/ai/concierge` | Guest-facing RAG property question answering. |
| `POST` | `/api/ai/compare` | Guest-facing comparison of two or three eligible properties. |
| `POST` | `/api/host/copilot` | Authenticated host listing and guest-reply assistance. |
| `POST` | `/api/host/smartprice` | Authenticated host comparable-based pricing insight. |
| `POST` | `/api/admin/staytrust/analyze` | Administrator-only evidence screening. |
| `POST` | `/api/admin/bi/ask` | Administrator-only read-only BI question answering. |
| `POST` | `/api/host/properties/{property_id}/evidence` | Owner-scoped private evidence upload. |
| `GET` | `/api/admin/evidence/{evidence_id}/file` | Administrator-only private evidence download. |
| `PATCH` | `/api/admin/properties/{property_id}/review` | Administrator property review and status update. |

The application also contains additional marketplace, room, booking, user, and evidence routes. Check `/docs` for the complete route list and request schemas.

## Testing and Validation

The project report records the following local validation evidence:

- **Business Intelligence:** 3 of 3 pytest tests passed, covering response behaviour, predefined analytics queries, and BI service/classification behaviour.
- **StayMatch:** targeted amenity-matching cases and semantic-search helper checks passed. The semantic similarity path in the targeted test used a mock.
- **Concierge:** a mocked retrieval/generation history test checked follow-up context handling and exclusion of client-supplied assistant messages.
- **SmartPrice:** a local database smoke test confirmed owner scoping and that the saved nightly price remained unchanged after analysis.
- **AI routes:** all seven AI endpoints were present in the FastAPI OpenAPI schema during inspection.
- **Frontend:** the local homepage, property cards, and images loaded in a manual browser check; no browser-console errors were reported in that check.
- **StayTrust:** important upload and storage controls were reviewed in source code. This was not a full automated acceptance test of every upload/download path.

These are targeted development checks, not proof of complete end-to-end coverage or production readiness. Re-run the checks after making changes to the repository.

## Known Limitations

- The application has been validated in a local Windows development setup. Public production deployment has not been completed or verified.
- The current SQLite database and local file/vector storage are intended for the demonstrated development environment; production hosting needs an operational storage and database review.
- Concierge answers depend on the completeness and freshness of the approved property/room knowledge index. The index is not a live availability source.
- StayMatch ranking quality depends partly on the clarity of the guest request and the stored listing information. A match score is not a probability of guest satisfaction.
- SmartPrice uses the available LocalStay comparable listings. It does not include external market listings, occupancy, booking history, seasonality, or local events.
- StayTrust flags evidence for human review; it does not verify legal ownership, authenticate documents, or perform OCR-based identity recognition.
- BI supports a fixed set of predefined analytics metrics, not arbitrary natural-language SQL over every table.
- The recorded tests do not constitute a complete browser regression, accessibility, load, penetration, or production acceptance suite.

## Future Improvements

- Deploy the frontend and backend with HTTPS, production CORS settings, secure secret management, persistent storage, backups, and monitoring.
- Add a payment provider, payment-status records, verified webhooks, and refund/reconciliation workflows.
- Strengthen booking concurrency controls with transactional room locking or database constraints.
- Evaluate StayMatch and Concierge using labelled test sets and measurable retrieval/ranking metrics.
- Expand SmartPrice with reliable occupancy, seasonality, and external market reference data where available.
- Extend BI only when metric definitions and source data are sufficiently reliable.
- Add broader automated API and browser regression tests, accessibility checks, and responsive-device validation.

## Screenshots

Add screenshots of the Guest homepage, property details, booking flow, Host dashboard, Admin dashboard, and AI features in a folder such as `docs/screenshots/`. Use demo data only. Blur or remove emails, phone numbers, credentials, private evidence, personal details, and access tokens before publishing screenshots.

<!-- Example after adding screenshots:
![Guest homepage](docs/screenshots/guest-homepage.png)
![Host dashboard](docs/screenshots/host-dashboard.png)
![Admin dashboard](docs/screenshots/admin-dashboard.png)
-->

---

## Author
TANISHA PALMIA
Developed as an academic full-stack project. See the repository history for implementation changes.
