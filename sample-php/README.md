Sample PHP
----------

Run all commands from this `sample-php` directory:

```sh
cd sample-php
```

### Run locally with PHP

Install [PHP 8.5](https://www.php.net/downloads.php) and [Composer](https://getcomposer.org/download/), then install dependencies and start the local development server:

```sh
composer install
php -S localhost:8080
```

Open http://localhost:8080 in your browser.

### Build and run locally with Buildpacks

Install [Docker](https://docs.docker.com/get-docker/) and the [`pack` CLI](https://buildpacks.io/docs/tools/pack/), then build and run the container image (which serves the app using Nginx and PHP-FPM):

```sh
pack config trusted-builders add gcr.io/buildpacks/builder:google-24
pack build --builder=gcr.io/buildpacks/builder:google-24 --path . sample-php
docker run --rm -e PORT=8080 -p 8080:8080 sample-php
```

> **Note:** On Apple Silicon (`arm64`) Macs, pass `--platform linux/amd64` to `pack build`, or build remotely using Cloud Run below.

### Deploy from source on Cloud Run

Ensure your Google Cloud project meets the [Cloud Run source deployment prerequisites](https://cloud.google.com/run/docs/deploying-source-code), then deploy with authenticated access and test via the local proxy:

```sh
gcloud run deploy sample-php \
  --source . \
  --region=us-central1 \
  --no-allow-unauthenticated

gcloud run services proxy sample-php --region=us-central1
```

[![Run on Google Cloud](https://deploy.cloud.run/button.svg)](https://deploy.cloud.run?git_repo=https://github.com/GoogleCloudPlatform/buildpack-samples.git&dir=sample-php)
