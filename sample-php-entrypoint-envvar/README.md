Sample PHP (Custom Entrypoint via `GOOGLE_ENTRYPOINT`)
------------------------------------------------------

This sample demonstrates overriding the default PHP entrypoint using the `GOOGLE_ENTRYPOINT` build environment variable (configured in `project.toml`).

> **Note:** `php -S` is PHP's built-in single-threaded development server and is used here only to illustrate custom entrypoint configuration. For production workloads, omit `GOOGLE_ENTRYPOINT` to use the default Nginx and PHP-FPM stack shown in `sample-php`.

Run all commands from this `sample-php-entrypoint-envvar` directory:

```sh
cd sample-php-entrypoint-envvar
```

### Run locally with PHP

Install [PHP 8.5](https://www.php.net/downloads.php), then start the local development server:

```sh
php -S localhost:8080 index.php
```

Open http://localhost:8080 in your browser.

### Build and run locally with Buildpacks

Install [Docker](https://docs.docker.com/get-docker/) and the [`pack` CLI](https://buildpacks.io/docs/tools/pack/), then build and run the container image (you can also pass `--env GOOGLE_ENTRYPOINT='php -S 0.0.0.0:$PORT index.php'` on the command line instead of `project.toml`):

```sh
pack config trusted-builders add gcr.io/buildpacks/builder:google-24
pack build --builder=gcr.io/buildpacks/builder:google-24 --path . sample-php-entrypoint-envvar
docker run --rm -e PORT=8080 -p 8080:8080 sample-php-entrypoint-envvar
```

> **Note:** On Apple Silicon (`arm64`) Macs, pass `--platform linux/amd64` to `pack build`, or build remotely using Cloud Run below.

### Deploy from source on Cloud Run

Ensure your Google Cloud project meets the [Cloud Run source deployment prerequisites](https://cloud.google.com/run/docs/deploying-source-code), then deploy with authenticated access and test via the local proxy:

```sh
gcloud run deploy sample-php-entrypoint-envvar \
  --source . \
  --region=us-central1 \
  --no-allow-unauthenticated

gcloud run services proxy sample-php-entrypoint-envvar --region=us-central1
```

[![Run on Google Cloud](https://deploy.cloud.run/button.svg)](https://deploy.cloud.run?git_repo=https://github.com/GoogleCloudPlatform/buildpack-samples.git&dir=sample-php-entrypoint-envvar)
