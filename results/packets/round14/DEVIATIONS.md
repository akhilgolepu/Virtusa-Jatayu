# Round 14: notes for the packet (deviations)

- 2026-12-04 ~10:50 IST: at the project owner's request the app server was started directly (uvicorn jatayu.api:app on 127.0.0.1:8000), WITHOUT the start_demo pre-flight, while the remote collection server (127.0.0.1:8021) and its tunnel were open for the S01 dev link. The tunnel exposes only :8021 (main-app routes return 404 through it, checked 2026-12-04). Personal trial, not a demo.
