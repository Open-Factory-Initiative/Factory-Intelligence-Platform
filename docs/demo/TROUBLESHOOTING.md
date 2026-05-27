# Runtime Troubleshooting

This guide replaces the old generated-data demo troubleshooting path.

## Demo-Factory Is Not Running

Start Demo-Factory from its sibling checkout:

```bash
cd ../Demo-Factory
docker compose up -d --build
docker compose ps
docker compose logs -f
```

FIP should treat Demo-Factory as an external local source, not as an in-repo
service.

## FIP Stack Is Not Running

Start or inspect the FIP stack:

```bash
cd ../Factory-Intelligence-Platform
docker compose -f infra/docker/docker-compose.yml up --build
docker compose -f infra/docker/docker-compose.yml ps
docker compose -f infra/docker/docker-compose.yml logs -f
curl http://localhost:8000/health
```

## Focused API Or Workbench Development

Before all Compose services are available, use the direct development loop:

```bash
make api
cd apps/web
npm run dev
```

## Safety Boundary

Troubleshooting should never recommend industrial writeback, arbitrary tag
writes, product disposition, or QMS/MES writeback. Local Docker and
Demo-Factory checks do not prove production readiness.
