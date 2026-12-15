# VocalCoach local tools and external runtime adapter

The default coach is deterministic; no LLM call is made. /coach.html reads the most recent explicitly saved local profile session, sends only a numeric summary, task type and self-reported comfort to the local API, and displays evidence IDs. No raw audio, identity, device identifier or full profile is transmitted to the coach endpoint.

POST /api/coach/decision and /api/coach/lesson accept strict JSON models (see /docs). The endpoints are read-only computations without account data or writes. Do not use public network exposure. No authorization on this single-user local app; bind to 127.0.0.1. The plan uses a six-step in-memory UI; actual recording and retest must be manually performed and confirmed in the studio. Refresh loses plan progress.

For an independent local agent runtime that supports HTTP tool registration, generate tool descriptors:
```bash
python -m tools.export_coach_tools --base-url http://127.0.0.1:8765 --output ./local-coach-tools
```
Review descriptors, choose the runtime's actual tenant/project, register individually via its documented tool marketplace, and install the local skills/vocal-coach/SKILL.md. The service must share the same loopback host. Keep all keys in the runtime environment; do not commit them. Do not register publicly accessible or unauthenticated remote endpoints. Restrict runtime to these read-only tools and disable unrelated filesystem/shell access; runtime may persist conversations, so do not pass identifiable or sensitive records. Verify tool discovery and a synthetic request before actual use. No external runtime registration, real LLM call or integration test performed by this commit. For remote or multi-user deployment, implement authenticated authorization and tenant isolation first.
