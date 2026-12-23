-- Neon Postgres + pgvector schema and seed data for Project 2 (SupplyGraph)
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS contract_chunks (
    doc_id TEXT NOT NULL,
    clause TEXT NOT NULL,
    title TEXT NOT NULL,
    entities TEXT[] NOT NULL,
    content TEXT NOT NULL,
    embedding vector(8),
    PRIMARY KEY (doc_id, clause)
);

INSERT INTO contract_chunks (doc_id, clause, title, entities, content, embedding) VALUES
('CTR-2026-01', '§4.2', 'Apex Precision Components — Master Supply Agreement', ARRAY['V-101','PLANT-B','CNC-SENSOR','ISO-9001'], 'Apex Precision Components supplies CNC servo sensors to Plant B with 98% on-time SLA.', '[0.82,0.12,0.44,0.05,0.61,0.18,0.09,0.33]'),
('CTR-2026-02', '§7.1', 'Nordic Freight Logistics — Cross-Border Cold Chain SLA', ARRAY['V-204','PLANT-B','CORRIDOR-EU-IN','CUSTOMS-HOLD'], 'Nordic Freight operates EU-India corridor for Plant B with air-freight backup after 72h customs hold.', '[0.41,0.79,0.22,0.14,0.19,0.68,0.11,0.27]'),
('CTR-2026-03', '§9.4', 'Quasar Cloud Security — Watchlist Remediation Notice', ARRAY['V-309','SOC2-GAP','POLICY-FIN-10K','PLANT-A'], 'Quasar Cloud Security on Compliance Watchlist due to unresolved SOC 2 Type II exception.', '[0.09,0.18,0.11,0.91,0.07,0.12,0.84,0.21]'),
('CTR-2026-04', '§3.5', 'Himalayan Industrial Supplies — Refractory & Packaging Terms', ARRAY['V-412','PLANT-A','KILN-LINE-2','ISO-14001'], 'Himalayan Industrial supplies kiln refractory liners for Plant A Kiln Line 2.', '[0.25,0.21,0.78,0.15,0.49,0.14,0.19,0.62]'),
('CTR-2026-05', '§6.3', 'Pacific Semiconductor Corp — Dual-Source Allocation Policy', ARRAY['V-518','CNC-SENSOR','PLANT-B','SINGLE-SOURCE-RISK'], 'Pacific Semiconductor is qualified secondary supplier for CNC-SENSOR microcontroller sub-assemblies.', '[0.76,0.19,0.38,0.11,0.88,0.25,0.16,0.29]'),
('POL-2026-08', '§2.1', 'Enterprise Procurement Approval & Escalation Matrix', ARRAY['POLICY-FIN-10K','SOC2-GAP','VP-PROCUREMENT'], 'Orders >$10k, SLA waivers, or SOC2-GAP watchlist vendors require VP Procurement or CISO sign-off.', '[0.14,0.16,0.15,0.88,0.12,0.09,0.91,0.18]')
ON CONFLICT (doc_id, clause) DO NOTHING;

SELECT count(*) AS seeded_chunks FROM contract_chunks;
