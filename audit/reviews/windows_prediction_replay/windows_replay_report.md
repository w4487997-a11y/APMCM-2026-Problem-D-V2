# V2.2 Windows prediction replay

**PASS**

- Expected HEAD: a08a295b9b969f60039b3869b0cf8fd7bd913180
- Observed HEAD: a08a295b9b969f60039b3869b0cf8fd7bd913180
- System: Windows-10-10.0.26200-SP0 (AMD64)
- Python: 3.10.11
- Git: git version 2.53.0.windows.2

Installed packages: numpy=2.2.6, scipy=1.15.3, scikit-learn=1.7.2, joblib=1.5.2, threadpoolctl=3.6.0, pandas=not installed
Recorded only. The archived inference path uses the standard-library CSV reader.

Numerical runtime: [{"internal_api": "openblas", "version": "0.3.29", "architecture": "Haswell", "num_threads": 1}, {"internal_api": "openmp", "version": null, "num_threads": 1}, {"internal_api": "openblas", "version": "0.3.28", "architecture": "Haswell", "num_threads": 1}]

| Table | Rows | ID order | Field | Equal | Nonzero | Max abs | Max rel | Status |
|---|---:|---|---|---:|---:|---:|---:|---|
| Q1 04 C5 | 3703 | True | V_hat | 3703 | 0 | 0.0 | 0.0 | PASS |
| Q1 04 B2 | 3703 | True | V_hat | 3703 | 0 | 0.0 | 0.0 | PASS |
| Q2 Pool 07 | 2704 | True | V_hat | 2704 | 0 | 0.0 | 0.0 | PASS |
| Q2 Pool 11 | 529 | True | V_hat | 529 | 0 | 0.0 | 0.0 | PASS |
| Q3 Pool 08 | 8112 | True | V_hat | 8112 | 0 | 0.0 | 0.0 | PASS |
| Q3 Pool 12 | 1587 | True | V_hat | 1587 | 0 | 0.0 | 0.0 | PASS |

### Q1 04 C5

- File: handoff/final/predictions/q1_holdout_predictions.csv
- SHA-256: bf005d9475c15c5be169ee36784ba9a168f821bdf5f5d46af62cad06780e7a3b
- No nonzero difference recorded among compared finite values.

### Q1 04 B2

- File: handoff/final/predictions/q1_holdout_predictions_b2_backup.csv
- SHA-256: df75b543dd9b7008ea7d301cc8407e891d1ef51d8244b37304c55ef17181ed75
- No nonzero difference recorded among compared finite values.

### Q2 Pool 07

- File: handoff/final/predictions/q2_pool_predictions.csv
- SHA-256: 8421fe03ec8461ae996762101694db924079ebbbb27e84f5b9d38fd8fb1de829
- No nonzero difference recorded among compared finite values.

### Q2 Pool 11

- File: handoff/final/predictions/q2_blind_predictions.csv
- SHA-256: 8c9bfd622e441a0236ffcb940c1ddbd83481e65b1cee7c640748dca5d3be6539
- No nonzero difference recorded among compared finite values.

### Q3 Pool 08

- File: handoff/final/predictions/q3_pool_predictions.csv
- SHA-256: e59dc03bcab93f332a3509422ae3fc7e0bec1d52c25068fa3c46595cdecbe5d4
- No nonzero difference recorded among compared finite values.

### Q3 Pool 12

- File: handoff/final/predictions/q3_blind_predictions.csv
- SHA-256: 291570efc7b2c9d9f80220689c8aba650b3ae6031d9e8b772b0adc799e697719
- No nonzero difference recorded among compared finite values.

## Verified model and input SHA-256

- input | 2026 APMCM Problem D/date/04_castelli_test_holdout.csv | 8ed9d46b8c134ce55a633df768acbd0ce2beff4e49df4ee5bc41f06d71c58d52
- input | 2026 APMCM Problem D/date/07_castelli_q2_pool.csv | a0cd72b4b0ca52269277d4e8287da92d8d8751a291733586fba8a08d8d3f91fe
- input | 2026 APMCM Problem D/date/08_castelli_q3_pool.csv | d09da16984ab90b110c934bdd51e129818d5d527d75854f74acf8c98d73b941b
- input | 2026 APMCM Problem D/date/11_castelli_q2_pool_blind.csv | 8227db4320dd5a435e993a261ede446ee2068382ee8e4648152fd42a593c0721
- input | 2026 APMCM Problem D/date/12_castelli_q3_pool_blind.csv | 321cef2c4fafcf66b7141360e7dc247b9f6f71ac60c6206c0f910303a3f67868
- model | handoff/v2/models/q1_v2_final.joblib | 0d9fdcbf4b7148be9d23f10fbe5b3934ef1f1753a8f9613aae11f17df2b0a3c7
- model | handoff/v2/models/q1_v2_backup_b2.joblib | 12b9e2f04bcd51fb0f94796a3f433e1734dcd58da4a25486581918d5bab2cd7b
- model | handoff/v2/models/q23_v2_final.joblib | c7c64f1657d5e4afd0566929e355665cf5593cabc372dc4750908b6e5d559c60
- element table | handoff/final/provenance/V2_ELEMENT_PROPERTIES_CANDIDATE.csv | 94111a035aef0e17b64b56c08de8d33dc62764918798b5beaf3835b2f81a2b84
