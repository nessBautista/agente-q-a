# Rules for main branch

1. The wire protocol changes only together with its fixture file and its three
   decoders: backend, iOS and web.
2. Graph nodes never import the transport layer. They take state and return updates.
3. Every external service (LLM, search) sits behind an interface with a fake for tests.
4. iOS: no logic in views; every side effect goes through a TCA dependency.
5. Invalid generated UI never reaches the client and never fails a run.
6. Infrastructure changes only through the CloudFormation templates.
7. No secrets in git, templates or the app bundle's source.
8. Tests pass before merging to `main` or `development`.
9. The backend runs and is tested inside its container. The host only starts
   containers, deploys to AWS, and builds the iOS app.
10. `evaluation` imports from `app`. `app` never imports from `evaluation`.
11. An evaluator is a function of inputs, outputs and reference. Those that use a
    model get it from `llm.py` and have a test with a fake.
12. A change that affects the agent's answers is not done until the evaluation
    has run and its result is recorded in `backend/evaluation/results/`.
13. The case's dataset is never edited. Questions we add are marked as ours.
14. The assistant answers customers in Spanish. Code, comments and commits are in
    English.
15. Content comes only from the URLs in `backend/corpus/urls.txt`, downloaded with
    `just collect`. Never PDFs, forms, simulators or pages behind a login.
16. The index in `backend/index/` is built only with `just index`, from
    `backend/corpus/pages/`, and is committed. The index and the queries use the
    same embedding model.
17. The search tool is chosen in `backend/app/tools/provider.py`. The default is
    the local index. `SEARCH_PROVIDER=tavily` exists to repeat experiment 2, not
    for production.
18. The web client mirrors the iOS client and adds no features of its own. It is
    built and tested in its container; `backend/web_dist/` is generated, never
    edited or committed.
19. One secret opens the socket: `CLIENT_TOKEN`. iOS sends it in a header; the
    web client trades it for a session cookie at `/login`. `backend/app/access.py`
    is the only module that checks either.
20. The web client is reached only through the CloudFront address, never by the
    instance's IP. The instance runs only during a demo window.
