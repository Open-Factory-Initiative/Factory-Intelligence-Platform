FROM python:3.12-slim

WORKDIR /app

COPY requirements-dev.txt pyproject.toml ./
RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir -r requirements-dev.txt

COPY packages ./packages
COPY services/simulator ./services/simulator

ENV PYTHONPATH=/app/packages/factory-events:/app/services/simulator
ENV OPCUA_DEMO_HOST=0.0.0.0
ENV OPCUA_DEMO_PORT=4840
ENV OPCUA_DEMO_ENDPOINT_PATH=/ofi/demo
ENV OPCUA_DEMO_SCENARIO=fill_weight_drift_demo
ENV OPCUA_DEMO_DRIFT_ACTIVE=false

EXPOSE 4840

CMD ["python", "-m", "factory_simulator.opcua_server"]
