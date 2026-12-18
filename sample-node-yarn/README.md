Sample Node w/ Yarn
-------------------

Run all commands from this `sample-node-yarn` directory:

```sh
cd sample-node-yarn
```

### Run locally with Yarn

Install [Node.js 26](https://nodejs.org/en/download/) and [Yarn](https://classic.yarnpkg.com/en/docs/install/), then install dependencies and start the server:

```sh
yarn install
yarn start
```

Open http://localhost:8080 in your browser.

### Build and run locally with Buildpacks

Install [Docker](https://docs.docker.com/get-docker/) and the [`pack` CLI](https://buildpacks.io/docs/tools/pack/), then build and run the container image:

```sh
pack config trusted-builders add gcr.io/buildpacks/builder:google-24
pack build --builder=gcr.io/buildpacks/builder:google-24 --path . sample-node-yarn
docker run --rm -e PORT=8080 -p 8080:8080 sample-node-yarn
```

> **Note:** On Apple Silicon (`arm64`) Macs, pass `--platform linux/amd64` to `pack build`, or build remotely using Cloud Run below.

### Deploy from source on Cloud Run

Ensure your Google Cloud project meets the [Cloud Run source deployment prerequisites](https://cloud.google.com/run/docs/deploying-source-code), then deploy with authenticated access and test via the local proxy:

```sh
gcloud run deploy sample-node-yarn \
  --source . \
  --region=us-central1 \
  --no-allow-unauthenticated

gcloud run services proxy sample-node-yarn --region=us-central1
```

[![Run on Google Cloud](https://deploy.cloud.run/button.svg)](https://deploy.cloud.run?git_repo=https://github.com/GoogleCloudPlatform/buildpack-samples.git&dir=sample-node-yarn)
