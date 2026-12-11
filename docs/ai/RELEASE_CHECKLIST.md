# Release checklist

Record revision, environment, date, reviewer and evidence for each row. Default
NOT VERIFIED is deliberate. Use PASS/FAIL/NOT VERIFIED/NOT APPLICABLE; commands not
executed are NOT RUN. A release cannot be certified by unit tests alone.

| Gate | Initial status | Required evidence |
| --- | --- | --- |
| Scope and contracts | NOT VERIFIED | Reviewed diff; stable API/contract versions |
| Automated checks | NOT VERIFIED | Framework, frontend, Python and applicable integration logs |
| Security and privacy | NOT VERIFIED | Owner-denial/session/CSRF tests; redacted logging and export/retention review |
| Dependencies and secrets | NOT VERIFIED | Current audits and source scan, reviewed findings |
| Runtime configuration | NOT VERIFIED | DEBUG off, hosts/origins, HTTPS/cookies/headers and deploy checks |
| Database changes | NOT VERIFIED | Migration plan, lock/resource assessment, isolated execution |
| Backup and restore | NOT VERIFIED | Actual recovery test and protected backup location |
| Market use | NOT VERIFIED | Rights, validation, publication approval and geographic review |
| Operations | NOT VERIFIED | Health/monitoring, bounded load evidence and incident ownership |
| UI | NOT VERIFIED | Keyboard/mobile/error states, accessibility and visual review |
| Rollback | NOT VERIFIED | Prior artifact/config availability, schema compatibility and recovery steps |
| Final authorization | NOT VERIFIED | Existing approval for the concrete deployment/publication |

Do not delete database volumes as rollback. Do not republish research to satisfy an
availability demo. Preserve frozen scenarios, historical releases and original bytes.
