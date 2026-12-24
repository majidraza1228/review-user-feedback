# FeedbackLoop — Launch Checklist

**Target Launch:** 2026-04-28
**Version:** v1.0
**Owner:** PM (Syed)

---

## Pre-Launch

### PM Layer
- [x] All PRDs approved (`prd/`)
- [x] OKRs defined and baselined (`strategy/okrs.md`)
- [x] Decision log current (`decisions/log.md`)
- [x] Metrics framework written (`metrics/framework.md`)
- [ ] Sprint 2 retro complete
- [ ] All `[FILL IN]` placeholders removed from `product-os/`

### Technical
- [x] Schema finalized (`schema.sql`)
- [x] All 4 routes return correct data
- [x] Form validation works (AC1–AC5 from `prd/feedback-submission.md`)
- [x] `python seed.py` tested on empty database
- [x] Submit feedback → appears on the product page and in admin (automated test)
- [x] Repeat reviews and password guesses are limited
- [ ] Live site set up with [`docs/HOSTING.md`](../../docs/HOSTING.md), including `ADMIN_PASSWORD`
- [ ] Real products added, no sample data on the live site
- [ ] Backup downloaded and restored once
- [ ] No card on the hosting account, and a reminder set before the trial ends

### Documentation
- [ ] `README.md` written (what it is, how to run)
- [ ] "How the PM workflow works" section in README
- [ ] Build order (PM before code) documented
- [ ] CLAUDE.md accurate and complete

### QA
- [ ] QA Agent validates all acceptance criteria from 3 PRDs
- [x] Edge cases tested: empty comment, rating out of range, missing product_id
- [ ] Tested in Chrome, Firefox, Safari

---

## Launch Day

- [ ] Final `grep -r "\[FILL IN\]" product-os/` returns 0 matches
- [ ] The live link works on a phone
- [ ] Your products are visible on the homepage
- [ ] Share the live link with 5 to 10 target users

---

## Post-Launch (Week 1)

- [ ] Update `metrics/dashboard.md` with real data
- [ ] Log any new decisions from launch feedback
- [ ] Decide on Sprint 3 scope (CSV export? Auth?)

---

## Known Risks at Launch

| Risk | Mitigation |
|------|-----------|
| Weak admin password | Use a long, new one. Failed sign-ins are limited (DEC-004) |
| SQLite handles one write at a time | Fine for a small test group. Revisit if reviews arrive constantly |
| Spam from many addresses | Remove it with `flask delete-review` |
