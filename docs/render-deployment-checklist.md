# Render deployment checklist

Deployment is intentionally deferred while local development is the focus.
Use this checklist when the repository and Render account are ready.

## Access and repository preparation

- [ ] Push the reviewed project to the GitHub repository and confirm the
  intended branch is current.
- [ ] Sign in to Render with permission to create a Blueprint and paid web
  service/disk if required by the selected plan.
- [ ] Confirm `Dockerfile`, `requirements-render.txt`, `render.yaml`, and
  `scripts/start.sh` are present on the branch to deploy.
- [ ] Confirm the Docker image builds and the local app responds at
  `/_stcore/health`.

## Create the Render service

1. In Render, choose **New + → Blueprint** and connect the repository/branch.
2. Review the `quickloan` web service generated from [`../render.yaml`](../render.yaml).
3. Confirm the service uses the Docker runtime and the persistent disk is
   mounted at `/var/data` with enough capacity for SQLite checkpoints and the
   Chroma index.
4. Supply `GROQ_API_KEY` as a Render secret. Do not add a real key to the
   repository, Blueprint, Dockerfile, or build arguments.
5. `LANGSMITH_API_KEY` is optional. If supplied, the application sends only
   redacted custom traces while `QUICKLOAN_REDACTED_TRACING=true`. Set that
   variable to `false` or omit the key to avoid remote tracing.
6. Review the non-secret settings: `QUICKLOAN_LLM_PROVIDER=groq`,
   `QUICKLOAN_USE_MCP=true`, persistent database/checkpoint/vector paths, and
   the sample Groq input/output token rates used only for cost estimates.
7. Apply the Blueprint and wait for the Docker build and deploy to finish.

## Verify and operate

- [ ] Open the generated Render URL and check `/_stcore/health`.
- [ ] Test a document question, a rate/eligibility question, and an EMI
  calculation with fictional data.
- [ ] Check the Render logs for startup/bootstrap errors without printing
  secrets or applicant data.
- [ ] Confirm the disk remains attached after a restart and that the app can
  read its initialized database and vector index.
- [ ] Review the plan, disk capacity, backup, log retention, and secret
  rotation settings before inviting users.

## Security and product boundary

The app stores applicant chat and financial details in its SQLite checkpoint
store so a conversation can continue. The persistent Render disk retains those
records; **Clear this session** deletes an individual graph thread, but this is
not a regulated retention or secure-erasure service. Do not use real applicant
data until access control, retention, deletion, backups, and legal/compliance
requirements have been reviewed.

The current HITL button is a local acknowledgement only. It does not create a
case, send an email, or notify a loan officer. A public deployment must not be
described as a working loan-officer escalation or as a loan approval service.
