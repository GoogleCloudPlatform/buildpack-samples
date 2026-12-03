Sample Functions Framework Node
-------------------------------

Run all commands from this `sample-functions-framework-node` directory:

```sh
cd sample-functions-framework-node
```

### Run locally with Node.js

Install [Node.js 26](https://nodejs.org/en/download/), then install dependencies and start the Functions Framework:

```sh
npm install
npm start
```

Open http://localhost:8080 in your browser.

### Build and run locally with Buildpacks

Install [Docker](https://docs.docker.com/get-docker/) and the [`pack` CLI](https://buildpacks.io/docs/tools/pack/), then build and run the container image:

```sh
pack config trusted-builders add gcr.io/buildpacks/builder:google-24
pack build --builder=gcr.io/buildpacks/builder:google-24 --path . sample-functions-framework-node
docker run --rm -e PORT=8080 -p 8080:8080 sample-functions-framework-node
```

> **Note:** On Apple Silicon (`arm64`) Macs, pass `--platform linux/amd64` to `pack build`, or build remotely using Cloud Run below.

### Deploy from source on Cloud Run

Ensure your Google Cloud project meets the [Cloud Run source deployment prerequisites](https://cloud.google.com/run/docs/deploying-source-code), then deploy with authenticated access and test via the local proxy:

```sh
gcloud run deploy sample-functions-framework-node \
  --source . \
  --region=us-central1 \
  --no-allow-unauthenticated

gcloud run services proxy sample-functions-framework-node --region=us-central1
```

[![Run on Google Cloud](https://deploy.cloud.run/button.svg)](https://deploy.cloud.run?git_repo=https://github.com/GoogleCloudPlatform/buildpack-samples.git&dir=sample-functions-framework-node)
