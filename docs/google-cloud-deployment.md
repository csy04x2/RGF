# Google Cloud deployment

The FastAPI app runs on Cloud Run in `us-east1`, alongside Cloud SQL
`rgf-postgres`, database `rgf`. The Cloud Run service is `rgf` in project
`project-3bb2885d-05b3-4b3f-a5f`.

Live URL: https://rgf-cpebk22yva-ue.a.run.app

Deployment validation on 2026-12-04: 177 automated tests passed (local MySQL
integration tests excluded). Twenty live HTTP checks passed; the homepage and
all existing completed analysis/review pages matched Railway. A one-page PDF
was uploaded and processed through Cloud Tasks and the real OpenAI pipeline;
the saved analysis and review pages returned 200. The disposable analysis run
was removed afterward. Its source PDF remains in private storage by design.

Cloud Run uses request-based billing with minimum instances **0**, maximum
instances **1**, 1 vCPU and 512 MiB RAM. Cloud Tasks queue `rgf-analysis`
dispatches one analysis at a time to `/internal/analysis-task`. An analysis is
processed inside that HTTP request, so CPU remains allocated while it runs.
The request/task deadline is 30 minutes. Cold starts are possible.

`rgf-runtime` is the runtime service account. The worker verifies Google's OIDC
signature, audience and the expected service-account email. Browser routes keep
the existing `rgf` Basic login and same-origin write checks. An advisory lock
prevents duplicate deliveries from processing the same analysis concurrently;
completed/failed jobs are acknowledged without repeating AI calls. An interrupted
unfinished run can be retried after its worker's database lock is released.

PDFs are mounted from private bucket `rgf-uploads-3bb2885d` at `/app/uploads`.
Only the three runtime prompt files under `docs/legacy-opal/prompts` are copied
into the container. Environment files, backups and local uploads are excluded.

Secrets in Secret Manager:

- `rgf-database-url`: the `rgf_app` database user's Cloud SQL socket DSN.
- `rgf-openai-api-key`: the existing Railway API key.
- `rgf-access-password`: the existing browser access password.

Nonsecret runtime variables:

- `OPENAI_MODEL`: existing model setting.
- `RGF_UPLOAD_DIR=/app/uploads`
- `RGF_PUBLIC_URL`: actual Cloud Run service URL, with no trailing slash.
- `RGF_TASKS_QUEUE=projects/project-3bb2885d-05b3-4b3f-a5f/locations/us-east1/queues/rgf-analysis`
- `RGF_TASK_SERVICE_ACCOUNT=rgf-runtime@project-3bb2885d-05b3-4b3f-a5f.iam.gserviceaccount.com`

Local and Railway execution retain FastAPI BackgroundTasks when no queue is
configured. Cloud Run refuses analysis submission if its queue configuration is
incomplete instead of silently using an interruptible background thread.

Cloud Run scaling to zero removes the always-running app instance cost, but
Cloud SQL, Cloud Storage, Artifact Registry, builds, task requests and OpenAI
usage have their own pricing. The Cloud SQL instance is currently a 30-day trial.

Build from the repository root with the Dockerfile and `.gcloudignore`; use a
new immutable image digest on each deployment. Keep runtime secrets referenced
from Secret Manager; do not pass their values as CLI arguments or commit them.
After deployment, verify anonymous requests return 401, authenticated existing
analyses render, foreign-origin writes return 403, and task deliveries return
200 only with the expected Google identity.

Railway remains available as rollback until the Google Cloud deployment is
verified. Do not remove its database or backups as part of redeploying Cloud Run.

## GitHub main continuous deployment

Repository: `csy04x2/RGF`. Cloud Build trigger `rgf-main`
(`e740b506-453f-49d4-8b67-536c628df89e`) uses the existing first-generation
GitHub connection in **global** and matches exactly `^main$`. Cloud Run and the
image repository remain in **us-east1**. No second service, database, bucket or
runtime service account is created for continuous deployment.

`cloudbuild.yaml` runs the isolated tests, builds the Dockerfile, pushes a unique
commit/build tag into the existing `rgf/web` image repository, resolves its digest,
and calls `scripts/deploy_image.py`. That script uses only
`gcloud run services update rgf --image=...` to change the existing service.
It compares the runtime configuration before and after the update, including
environment variables, Secret references, Cloud SQL attachment, runtime identity,
volumes, CPU/memory, concurrency, timeout, scaling, ingress and service URL.
The pipeline does not recreate runtime settings from a template.

The existing build identity is
`524636166418-compute@developer.gserviceaccount.com`. Continuous deployment adds
`roles/run.developer` on **only the rgf service** and
`roles/iam.serviceAccountUser` on **only rgf-runtime**. The public invoker binding
and the app's existing Basic authentication are retained. Secrets stay in Secret
Manager; the build does not receive their values.

Changes pushed to `main` deploy automatically after tests pass. Other branches
do not deploy. A failed test/build leaves the current revision serving traffic.
Do not save a separate Cloud Run console-generated deployment configuration:
`cloudbuild.yaml` is the source-controlled pipeline for this service.

## Resource console links

| Resource | Console |
|---|---|
| Cloud Run rgf: revisions and runtime settings | https://console.cloud.google.com/run/detail/us-east1/rgf/revisions?project=project-3bb2885d-05b3-4b3f-a5f |
| Cloud Run rgf: logs | https://console.cloud.google.com/run/detail/us-east1/rgf/logs?project=project-3bb2885d-05b3-4b3f-a5f |
| Cloud Run rgf: metrics | https://console.cloud.google.com/run/detail/us-east1/rgf/metrics?project=project-3bb2885d-05b3-4b3f-a5f |
| Cloud Build rgf-main trigger | https://console.cloud.google.com/cloud-build/triggers;region=global/edit/e740b506-453f-49d4-8b67-536c628df89e?project=project-3bb2885d-05b3-4b3f-a5f |
| Cloud Build history | https://console.cloud.google.com/cloud-build/builds?project=project-3bb2885d-05b3-4b3f-a5f |
| Artifact Registry rgf images | https://console.cloud.google.com/artifacts/docker/project-3bb2885d-05b3-4b3f-a5f/us-east1/rgf?project=project-3bb2885d-05b3-4b3f-a5f |
| Cloud SQL rgf-postgres | https://console.cloud.google.com/sql/instances/rgf-postgres/overview?project=project-3bb2885d-05b3-4b3f-a5f |
| Cloud SQL rgf database | https://console.cloud.google.com/sql/instances/rgf-postgres/databases?project=project-3bb2885d-05b3-4b3f-a5f |
| Database URL secret | https://console.cloud.google.com/security/secret-manager/secret/rgf-database-url/versions?project=project-3bb2885d-05b3-4b3f-a5f |
| OpenAI API key secret | https://console.cloud.google.com/security/secret-manager/secret/rgf-openai-api-key/versions?project=project-3bb2885d-05b3-4b3f-a5f |
| Browser password secret | https://console.cloud.google.com/security/secret-manager/secret/rgf-access-password/versions?project=project-3bb2885d-05b3-4b3f-a5f |
| Private PDF uploads bucket | https://console.cloud.google.com/storage/browser/rgf-uploads-3bb2885d?project=project-3bb2885d-05b3-4b3f-a5f |
| Analysis task queue | https://console.cloud.google.com/cloudtasks/queue/us-east1/rgf-analysis?project=project-3bb2885d-05b3-4b3f-a5f |
| Billing report grouped by Google Cloud service | https://console.cloud.google.com/billing/012397-2ECFE2-58892F/reports;grouping=GROUP_BY_SERVICE?project=project-3bb2885d-05b3-4b3f-a5f |

In the billing report, select project `project-3bb2885d-05b3-4b3f-a5f` and the
desired period. Cloud Run, Cloud SQL, Cloud Build, Artifact Registry and Storage
are billed separately; OpenAI usage is checked in the OpenAI account.
