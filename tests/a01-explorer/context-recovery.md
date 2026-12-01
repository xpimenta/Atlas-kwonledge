# TEST-A01-002 — Context recovery

Start a new chat for the same agent. Retrieve AGENTS.md, registered Skill and both catalogs using local/native tools; verify required fields, unique URLs and validation status; report next workflow stage without modifying files.

Reported result: agent read instructions and Skill v0.1.0/native rev 2, recovered 25 sources and 25 unique URLs. Screenshot showed 40.2K/258.4K tokens (16%) versus earlier screenshot 188.7K/258.4K (73%); snapshots are not equivalent workload or billed token measurements.

Exceptions: original assignment objective and source policy not persisted (CR-011); next workflow step misidentified relative to planned pipeline (CR-012).

Status: session recovery demonstrated by report; semantic state recovery partial. Restart and native workflow session isolation not tested.
