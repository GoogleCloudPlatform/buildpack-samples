Sample Functions Framework Go
-----------------------------

Run all commands from this `sample-functions-framework-go` directory:

```sh
cd sample-functions-framework-go
```

### Run locally with Go

Install [Go 1.27](https://go.dev/dl/), then start the local Functions Framework server:

```sh
go run cmd/main.go
```

Open http://localhost:8080 in your browser.

### Build and run locally with Buildpacks

Install [Docker](https://docs.docker.com/get-docker/) and the [`pack` CLI](https://buildpacks.io/docs/tools/pack/), then build and run the container image:

```sh
pack config trusted-builders add gcr.io/buildpacks/builder:google-24
pack build --builder=gcr.io/buildpacks/builder:google-24 --path . sample-functions-framework-go
docker run --rm -e PORT=8080 -p 8080:8080 sample-functions-framework-go
```

> **Note:** On Apple Silicon (`arm64`) Macs, pass `--platform linux/amd64` to `pack build`, or build remotely using Cloud Run below.

### Deploy from source on Cloud Run

Ensure your Google Cloud project meets the [Cloud Run source deployment prerequisites](https://cloud.google.com/run/docs/deploying-source-code), then deploy with authenticated access and test via the local proxy:

```sh
gcloud run deploy sample-functions-framework-go \
  --source . \
  --region=us-central1 \
  --no-allow-unauthenticated

gcloud run services proxy sample-functions-framework-go --region=us-central1
```

[![Run on Google Cloud](https://deploy.cloud.run/button.svg)](https://deploy.cloud.run?git_repo=https://github.com/GoogleCloudPlatform/buildpack-samples.git&dir=sample-functions-framework-go)
