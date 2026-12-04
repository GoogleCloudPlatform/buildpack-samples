Sample PHP (Custom Entrypoint via `Procfile`)
---------------------------------------------

This sample demonstrates overriding the default PHP entrypoint using a `Procfile`.

> **Note:** `php -S` is PHP's built-in single-threaded development server and is used here only to illustrate custom `Procfile` configuration. For production workloads, omit the `Procfile` to use the default Nginx and PHP-FPM stack shown in `sample-php`.

Run all commands from this `sample-php-entrypoint-procfile` directory:

```sh
cd sample-php-entrypoint-procfile
```

### Run locally with PHP

Install [PHP 8.5](https://www.php.net/downloads.php), then start the local development server:

```sh
php -S localhost:8080 index.php
```

Open http://localhost:8080 in your browser.

### Build and run locally with Buildpacks

Install [Docker](https://docs.docker.com/get-docker/) and the [`pack` CLI](https://buildpacks.io/docs/tools/pack/), then build and run the container image:

```sh
pack config trusted-builders add gcr.io/buildpacks/builder:google-24
pack build --builder=gcr.io/buildpacks/builder:google-24 --path . sample-php-entrypoint-procfile
docker run --rm -e PORT=8080 -p 8080:8080 sample-php-entrypoint-procfile
```

> **Note:** On Apple Silicon (`arm64`) Macs, pass `--platform linux/amd64` to `pack build`, or build remotely using Cloud Run below.

### Deploy from source on Cloud Run

Ensure your Google Cloud project meets the [Cloud Run source deployment prerequisites](https://cloud.google.com/run/docs/deploying-source-code), then deploy with authenticated access and test via the local proxy:

```sh
gcloud run deploy sample-php-entrypoint-procfile \
  --source . \
  --region=us-central1 \
  --no-allow-unauthenticated

gcloud run services proxy sample-php-entrypoint-procfile --region=us-central1
```

[![Run on Google Cloud](https://deploy.cloud.run/button.svg)](https://deploy.cloud.run?git_repo=https://github.com/GoogleCloudPlatform/buildpack-samples.git&dir=sample-php-entrypoint-procfile)
