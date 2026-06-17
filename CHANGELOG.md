# Changelog

All notable changes to DisclosureTrack will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-06-16

### Highlights

Version 1.0.0 — first stable production release of DisclosureTrack. A production-grade congressional disclosure intelligence platform with deterministic canonicalization, complete provenance preservation, evidence inflation prevention, automated ingestion scheduling, operational monitoring, and production deployment support.

### Added

- FastAPI backend with SQLAlchemy + PostgreSQL
- Next.js 14 frontend with Tailwind CSS + Recharts
- Multi-source ingestion pipeline:
  - CapitolExposed (Senate disclosures)
  - CapitolTrades (combined trades)
  - House Disclosure (PDF parsing via pymupdf)
  - SEC EDGAR (corporate insider filings)
- Disclosure-based position inference engine with 5-level confidence scoring
- Two-source canonicalization with deterministic verification
- Provenance preservation (source_system, source_url, source_hash, raw_payload)
- Immutable source records with FK-only canonicalization
- Evidence inflation prevention
- APScheduler with 3 recurring sync jobs (6h, 12h, 24h)
- Source health monitoring with configurable alert levels
- Ingestion metrics endpoint
- Docker Compose for full stack deployment
- Production deployment configuration
- Systemd timer/service for Linux deployment
- Comprehensive documentation (runbook, production signoff)
- 14 unit tests for canonicalization service

### Security

- API key authentication for admin endpoints
- Rate limiting on all endpoints
- Environment-based configuration (no hardcoded secrets)
