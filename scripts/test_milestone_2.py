from pathlib import Path
from backend.config import get_settings
from backend.rag.vector_rag.retriever import VectorRAGService

def seed_sample_unstructured_data(target_dir: Path) -> None:
    target_dir.mkdir(parents=True, exist_ok=True)

    (target_dir / "incident_2026_09_db_outage.log").write_text(
        """[2026-09-14 02:14:03 UTC] SEV-1 INCIDENT: Primary billing database experienced a 42-minute failover delay.
Root Cause: Unindexed query on vendor_invoices table exhausted connection pool (max_connections=200).
Customer Impact: 1,420 failed checkout requests across EU-West region.
Remediation: Added composite index on (tenant_id, created_at) and enabled PgBouncer transaction pooling.
Compliance Note: No PII or cardholder data was exposed; incident logged for SOC 2 CC7.2 audit.""",
        encoding="utf-8",
    )

    (target_dir / "support_ticket_4821_sso.txt").write_text(
        """Ticket #4821 | Customer: Acme Corp | Priority: High
Issue: SAML 2.0 Single Sign-On (SSO) fails for Okta users when group claims exceed 50 roles.
Support Engineer Notes: Confirmed token header size exceeds 8KB nginx proxy buffer limit.
Workaround: Customer filtered Okta group claims to Argus-prefixed roles only.
Status: Permanent fix scheduled for v2.4 release by increasing proxy_buffer_size to 32k.""",
        encoding="utf-8",
    )

    (target_dir / "vendor_email_subprocessor_update.md").write_text(
        """From: legal@cloudvendor-example.com
To: compliance@argus-client.com
Subject: 30-Day Notice: New Sub-processor Addition (DataDog EU)
Date: 2026-10-01

Per Section 8.3 of our Data Processing Addendum (DPA), we are providing 30 days advance notice
that we will onboard DataDog (EU-Central Frankfurt region) for infrastructure observability
effective November 1, 2026. No customer payload data is stored; only anonymized latency metrics.""",
        encoding="utf-8",
    )

def main():
        settings = get_settings()
        raw_dir = settings.data_dir / "raw" / "unstructured"
        seed_sample_unstructured_data(raw_dir)

        rag=VectorRAGService()

        print("\n--- TEST 1: First Ingestion ---")
        count_1 = rag.ingest_directory(raw_dir)
        print(f"Total chunks after 1st run: {count_1}")

        print("\n--- TEST 2: Idempotency Check (Re-running Ingestion) --- ")
        count_2 = rag.ingest_directory(raw_dir)
        assert count_1 == count_2, f"Duplicate chunks detected! {count_1}!={count_2}"
        print("Idempotency PASSED (no duplicate chunks). ")

        print("\n--- TEST 3: Semantic Search (unfiltered) ---")
        results = rag.retrieve("What caused the billing database outage and was any PII leaked", top_k = 2)
        for r in results:
            print(f"[{r.score:.3f}] ({r.doc_type} | {r.source_file}) : {r.content[:140]}...")

        print("\n--- TEST 4: Metadata-Filtered Search (doc_type = 'email') ---")
        email_results = rag.retrieve("new sub-processor notice", top_k = 2, doc_type="email")
        for r in email_results:
            print(f"[{r.score:.3f}] ({r.doc_type} | {r.source_file}) : {r.content[:140]}....")
        assert len(email_results)>0 and all(r.doc_type=="email" for r in email_results)
        print("Metadata filter PASSED.")
    
if __name__=="__main__":
    main()