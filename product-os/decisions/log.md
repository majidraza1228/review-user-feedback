# FeedbackLoop — Decision Log

> Log every non-trivial architectural or product decision here. Format: context → options considered → decision → rationale → trade-offs.

---

## DEC-001: No Authentication in v1

**Date:** 2026-04-07
**Status:** Accepted for local use. DEC-004 replaces it for a hosted site
**Decision Maker:** PM (Syed) + PM Agent

### Context

The admin dashboard at `/admin` exposes all feedback. Should we add auth?

### Options Considered

| Option | Pros | Cons |
|--------|------|------|
| No auth | Zero setup, demo runs immediately | Anyone with the URL can see all feedback |
| Single-password auth (HTTP Basic) | Simple, adds protection | Adds config step, reduces demo legibility |
| Session-based auth (Flask-Login) | Proper UX | Adds dependency, complexity, migration |

### Decision

**No auth in v1.** The admin route is unprotected.

### Rationale

FeedbackLoop is a demo for local use. The threat model is: developer running it on localhost. Adding auth increases setup friction and obscures the core demo value (feedback collection workflow). Auth can be added in v2 if the project extends beyond local use.

### Trade-offs Accepted

- Anyone with server access can read all feedback
- Not suitable for production deployment without adding auth first
- Documented here so future agents don't "fix" the missing auth without understanding the decision

---

## DEC-002: SQLite over PostgreSQL

**Date:** 2026-04-07
**Status:** Accepted
**Decision Maker:** Engineer Agent + PM Agent

### Context

What database should FeedbackLoop use?

### Options Considered

| Option | Pros | Cons |
|--------|------|------|
| SQLite | Zero ops, single file, no server | Not suitable for concurrent writes at scale |
| PostgreSQL | Production-ready, concurrent | Requires server, Docker, or managed DB |
| MySQL | Familiar to many devs | Same ops overhead as PostgreSQL |

### Decision

**SQLite.** Database is a single `database.db` file, git-ignored.

### Rationale

The primary constraint is "runs with `python app.py`, zero infra." SQLite satisfies this completely. At the scale of a demo (6 products, <100 feedback entries), SQLite has no meaningful limitations. Migration to PostgreSQL would require changing 3 lines in `app.py` if needed later.

### Trade-offs Accepted

- Not suitable for concurrent multi-user writes
- Database is local-only (not shareable without copying the file)
- Acceptable for a demo; documented for future agents considering a hosted version

---

## DEC-003: Vanilla CSS/JS over Tailwind/React

**Date:** 2026-04-07
**Status:** Accepted
**Decision Maker:** PM Agent

### Context

Should the frontend use a CSS framework (Tailwind) or JS framework (React/Vue)?

### Options Considered

| Option | Pros | Cons |
|--------|------|------|
| Tailwind CSS | Rapid styling, consistent design | Requires build step or CDN, adds unfamiliar classes |
| React | Component model, reactive state | Massive complexity for a demo, requires Node.js |
| Vanilla CSS + JS | Zero build step, fully readable | More verbose, no component reuse |

### Decision

**Vanilla CSS + JS.** No framework dependencies beyond Flask.

### Rationale

The repo is meant to be read by developers exploring AI Product OS. A Tailwind class soup or React component tree would obscure the actual PM-workflow story we're trying to tell. Vanilla HTML/CSS/JS is immediately legible to any developer without consulting documentation. The star rating widget (the only interactive element) is implemented in < 30 lines of JS.

### Trade-offs Accepted

- CSS is more verbose than Tailwind equivalent
- No component reuse across templates (Jinja2 includes used instead)
- Acceptable: demo code should prioritize legibility over elegance

---

## DEC-004: One Admin Password and Visitor Limits for a Hosted Site

**Date:** 2026-12-24
**Status:** Proposed. Accepted when Syed merges the pull request
**Decision Maker:** PM (Syed)

### Context

DEC-001 left `/admin` open because the app only ran locally. It said auth must come first if that changed. The next step is a hosted test with 5 to 10 real users.

### Options Considered

| Option | Pros | Cons |
|--------|------|------|
| One password (HTTP Basic) | No new dependency, one setting | No sign-out button, no separate accounts |
| Accounts with a sign-in page | Better for teams | More code and data to protect, for one admin |
| Keep `/admin` local only | Nothing to attack | You couldn't read feedback online |

### Decision

**One password, set as `ADMIN_PASSWORD`.** On a host, the page stays off until it is set. Locally (`python app.py`) it still opens without one. Each visitor address can send 5 reviews and make 10 failed sign-ins every 10 minutes.

### Trade-offs Accepted

- People on one shared network share a limit
- A determined spammer can change address. Spam is removed with `flask delete-review`
- Visitor addresses are stored for the limit. Ones older than 10 minutes are deleted the next time someone sends a review or signs in

---

## DEC-005: Sample Data Never Appears on a Hosted Site

**Date:** 2026-12-24
**Status:** Proposed. Accepted when Syed merges the pull request
**Decision Maker:** PM (Syed)

### Context

`seed.py` adds made-up reviews of real products such as Notion AI and Linear. On a public site they would look genuine, and they would distort the metrics.

### Decision

**Mark sample rows with `is_sample`.** Locally they show with a "Sample" label. On a host they are hidden. The totals on `/admin` count real reviews only, everywhere.

### Trade-offs Accepted

- A hosted site starts empty, so real products are added with `flask add-product`
- Older databases are upgraded automatically, and only rows that exactly match the sample data are marked

---

## DEC-006: Host for Free, Starting With Railway

**Date:** 2026-12-24
**Status:** Budget decided by Syed. Railway is proposed, and accepted when Syed merges the pull request
**Decision Maker:** PM (Syed)

### Context

Syed doesn't want to spend money on hosting for now, or to use PythonAnywhere. SQLite needs a disk that is kept between restarts.

### Options Considered

| Option | Pros | Cons |
|--------|------|------|
| Railway free plan | No card, keeps a 0.5 GB volume, deploys from GitHub | 30-day trial first, then sleeps when idle |
| Fly.io free plan | Keeps a volume | Needs a card |
| Render free plan | Simple | Can't keep files, so reviews would be lost |
| Own computer with a tunnel | No account | Works only while the computer is on |

### Decision

**Railway's free plan, with no card.** Use your own computer for a quick demo.

### Trade-offs Accepted

- Someone must switch the account to the free plan when the trial ends, or the site stays offline and its data is later deleted
- The app won't start without a volume, so reviews can't be lost by a missed step
