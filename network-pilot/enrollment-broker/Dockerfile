# Broker Axis Enrollment. Contexto de build: network-pilot/
#   docker build -f enrollment-broker/Dockerfile -t axis-enrollment-broker network-pilot
FROM python:3.12.7-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /opt/broker/enrollment-broker
COPY enrollment-broker/requirements.txt ./
RUN pip install --no-cache-dir --disable-pip-version-check --require-hashes -r requirements.txt
COPY enrollment-broker/app ./app
# app.admin reutiliza la normalización v2 del cliente de #16.
COPY enrollment/client /opt/broker/enrollment/client
# Sin root: el usuario lo fija `docker run --user` para leer los secretos 0600 del host.
USER 65534:65534
EXPOSE 8443
ENTRYPOINT ["python", "-m", "app.serve"]
CMD ["--cert", "/srv/axis/tls/server.pem", "--key", "/srv/axis/tls/server.key", "--host", "0.0.0.0", "--port", "8443"]
