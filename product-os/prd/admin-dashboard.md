# PRD: Admin Dashboard

**Feature:** All-feedback table at `/admin`
**Status:** Approved
**Author:** PM Agent
**Date:** 2026-04-07
**Implements:** `app.py` route `GET /admin`, `templates/admin.html`

---

## Problem

The PM needs to see all feedback across all products in one place. Visiting each product page individually doesn't scale, even with 6 products.

## Solution

A single table at `/admin` showing every feedback entry: product name, reviewer name, rating (as stars), comment, and timestamp. Sorted newest first.

## Acceptance Criteria

| # | Criteria |
|---|----------|
| AC1 | All rows in `feedback` table are shown, joined with product name. Sample rows show locally only (DEC-005) |
| AC2 | Columns: Product, Reviewer, Rating (★ symbols), Comment, Submitted |
| AC3 | Sorted by `created_at DESC` (newest first) |
| AC4 | On a host, needs `ADMIN_PASSWORD` and is off until it is set. Locally, opens without one (DEC-004) |
| AC5 | Empty state: if no feedback exists, show "No feedback yet." Locally, also suggest `python seed.py` |
| AC6 | Totals at the top count real reviews only |

## Out of Scope (v1)

- Accounts for more than one admin
- Filtering by product or rating
- Exporting to CSV
- Deleting entries
