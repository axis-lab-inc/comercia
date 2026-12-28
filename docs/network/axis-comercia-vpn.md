# Investigación: red privada Axis–ComercIA

- **Estado:** borrador de investigación
- **Alcance inicial:** laboratorio, sin datos productivos
- **Propósito:** conectar nodos y sesiones autorizadas de Axis y ComercIA para observar servicios de forma segura, trazable y revocable.
- **Regla:** no se declara una tecnología ganadora sin pruebas reproducibles.

## Objetivos

1. Crear una red privada superpuesta entre computadoras y nodos ubicados en redes distintas.
2. Permitir observadores autorizados para Kafka, MongoDB, Redis y frontends.
3. Conservar GitHub como plano de control y auditoría de decisiones.
4. Emitir identidades de corta duración y revocar nodos comprometidos.
5. Medir costo de cifrado, latencia, reconexión, pérdida de eventos y cumplimiento de ACL.
6. Integrar Axis y ComercIA sin mezclar sus permisos, secretos ni datos.

## Fuera de alcance inicial

- Exponer bases de datos o brokers directamente a Internet.
- Compartir una contraseña global permanente.
- Usar el SHA-256 de una frase como clave privada, clave de WireGuard o certificado.
- Acceso de escritura a servicios reales.
- Desplegar en producción antes de pruebas negativas, rotación y rollback.

## Arquitectura conceptual

```mermaid
flowchart TB
    A["Nodos Axis"] --> V["Overlay WireGuard"]
    C["Nodos ComercIA"] --> V
    V --> G["Gateway de políticas"]
    G --> I["Identidad mTLS"]
    I --> S["Adaptadores de observación"]
    S --> K["Kafka · MongoDB · Redis · Frontend"]
```

### Planos

| Plano | Responsabilidad | Candidato inicial |
|---|---|---|
| Control | Registro de nodos, políticas, revocación y auditoría | GitHub + controlador VPN |
| Datos | Túneles cifrados entre pares | WireGuard |
| Identidad | Identidad de nodos y cargas, rotación y mTLS | SPIFFE/SPIRE o CA equivalente |
| Observación | Adaptadores con permisos mínimos | Consumidores y proxies por servicio |
| Evidencia | Eventos, SHAs, métricas y resultados | PR + artefactos versionados |

WireGuard usa claves públicas y cryptokey routing; la frase de seis palabras no reemplaza su par de claves. Las identidades de carga pueden utilizar certificados X.509 SVID de corta duración para mTLS.

## Segmentación obligatoria

Grupos lógicos iniciales:

- `axis-nodes`: nodos de cómputo y control de Axis.
- `comercia-nodes`: motor, backend y depurador de ComercIA.
- `observers`: sesiones que solo consultan telemetría autorizada.
- `gateways`: nodos que publican servicios explícitos.
- `administrators`: administración separada; nunca heredada por pertenecer a la VPN.

Política base: **denegar todo**. Cada flujo requiere origen, destino, puerto, protocolo, identidad, propósito y expiración.

## Acceso por servicio

| Servicio | Forma de observación | Controles mínimos | Prohibido inicialmente |
|---|---|---|---|
| Kafka | Grupo consumidor dedicado | TLS/mTLS o SASL_SSL; ACL por tópico y grupo; sin producción | Producir, borrar tópicos, alterar configuración |
| MongoDB | Change Streams filtrados | TLS; usuario por proyecto; privilegios mínimos; resume token | Tailing directo del oplog y escritura |
| Redis | Pub/Sub o Streams definidos | TLS/mTLS; ACL por comando, clave y canal | `CONFIG`, `FLUSH*`, acceso global a claves |
| Frontend | HTTPS y WebSocket de depuración | mTLS o token corto; CORS/origen; rate limit | Servidores de desarrollo abiertos a toda la VPN |

MongoDB Change Streams requieren replica set o clúster fragmentado compatible. Kafka conservará autenticación y ACL aunque el tráfico viaje dentro de la VPN. Redis usará TLS y ACL; estar conectado a la VPN no concede acceso a comandos.

## Contrato de seis palabras

### Requisitos

- Exactamente seis palabras elegidas de una lista versionada y generadas con un CSPRNG; no escogidas como una frase humana.
- Normalización: Unicode NFKC, minúsculas, espacios ASCII simples, sin espacios al inicio o al final.
- La frase es de un solo uso y tiene expiración corta.
- Nunca se escribe en GitHub, archivos versionados, argumentos de proceso, logs o métricas.

### Excepción v2: seis valores propios (decisión del usuario, 0026)

Por decisión del usuario, el broker también acepta el esquema `axis-comercia-enrollment/v2`. Ahí los seis valores los elige el usuario, no un CSPRNG, y se guardan en un archivo numerado `1:` … `6:`. Esto **se aparta** de dos requisitos de arriba: que la frase la genere un CSPRNG y que nunca se escriba en un archivo.

Medidas que compensan la excepción, según la entrada 0029:

- cada valor tiene al menos 6 caracteres y 2 tipos de caracteres, y los seis son distintos;
- la fuerza total estimada es de al menos 72 bits, igual que v1. La estimación es una cota superior, longitud × log2 del alfabeto usado, y no detecta patrones humanos;
- el archivo es `0600` de root, o tiene ACL solo para Administradores y SYSTEM, y se borra al consumir la solicitud;
- el admin lo importa en local, sin red y sin imprimirlo;
- siguen valiendo los 3 intentos, la caducidad de 10 minutos y el verificador cifrado.

El esquema v1, con palabras generadas por CSPRNG, sigue siendo el recomendado.

### SHA-256 solicitado

Cadena canónica:

```text
axis-comercia-enrollment/v1|<palabra1 palabra2 palabra3 palabra4 palabra5 palabra6>
```

Verificador:

```text
phrase_sha256 = SHA256(UTF8(cadena_canónica))
```

`phrase_sha256`:

- sirve para localizar y auditar una solicitud de enrolamiento;
- se guarda solo en el registro protegido de enrolamiento;
- no se publica mientras la frase sea válida;
- no es una clave de cifrado ni un certificado;
- se elimina o marca revocado al terminar el enrolamiento.

Publicar el hash permitiría ataques de diccionario contra frases débiles. Por eso la frase debe ser aleatoria y el verificador debe permanecer protegido.

### Derivación y certificado

1. El servidor crea un salt aleatorio de 128 bits.
2. Deriva material de enrolamiento con Argon2id sobre la frase normalizada y el salt.
3. Realiza un reto de un solo uso; no transmite la frase ni su SHA-256 como bearer token.
4. El nodo genera localmente su par de claves.
5. La autoridad emite un certificado mTLS de corta duración ligado a proyecto, nodo, rol y alcance.
6. La frase queda consumida y se revoca.
7. La rotación posterior se realiza con la identidad emitida, no reutilizando las seis palabras.

Los parámetros de Argon2id se fijarán mediante benchmark por tipo de nodo; el punto de partida para entornos limitados será el segundo perfil recomendado por RFC 9106, sujeto a medición.

## Identidad y trazabilidad

Identidad propuesta:

```text
spiffe://axis-lab.local/<project>/<environment>/<role>/<node-id>
```

Cada conexión genera un evento canónico:

```json
{
  "schema": "axis-comercia.connection/v1",
  "connection_id": "sha256:<json-canónico-sin-connection_id>",
  "node_id": "<alias>",
  "workload_id": "<identidad-mTLS>",
  "project": "axis|comercia",
  "service": "kafka|mongodb|redis|frontend",
  "scope": ["<recurso-autorizado>"],
  "policy_version": "<sha>",
  "started_at": "<UTC>",
  "ended_at": "<UTC-o-null>",
  "result": "ALLOWED|DENIED|REVOKED|ERROR"
}
```

El evento no contiene frases, claves, tokens, certificados privados ni datos del servicio.

## Alternativas que se investigarán

| Alternativa | Ventaja a comprobar | Riesgo o costo a medir |
|---|---|---|
| WireGuard administrado manualmente | Superficie pequeña y control directo | Operación de claves, rutas y revocación |
| Headscale | Control self-hosted para una red pequeña | Compatibilidad, ACL y operación del controlador |
| NetBird self-hosted | Políticas Zero Trust, UI y NAT traversal integrados | Mayor número de componentes |
| SPIFFE/SPIRE sobre la VPN | Identidad de carga y rotación automática | Complejidad operacional |

La selección será resultado del benchmark y del modelo de amenazas, no una decisión previa.

## Plan experimental

### Fase R0 — diseño

- Modelo de amenazas.
- Inventario de nodos y servicios.
- Matriz de ACL.
- Contratos de enrolamiento, conexión y revocación.
- Datos totalmente sintéticos.

### Fase R1 — túnel mínimo

- Un nodo Axis y uno ComercIA.
- Sin Kafka, MongoDB ni Redis reales.
- Medir handshake, reconexión, NAT traversal y revocación.

### Fase R2 — observadores sintéticos

- Kafka con tópico sintético.
- MongoDB replica set de laboratorio y Change Stream.
- Redis con canal o Stream sintético.
- Frontend de depuración sin información real.
- Probar acceso permitido y denegado.

### Fase R3 — integración no productiva

- Certificados cortos y rotación.
- Caída de gateway y recuperación.
- Pérdida y duplicación de eventos.
- Nodo comprometido y revocación.
- Auditoría completa desde PR hasta evento de red.

## Métricas

- Tiempo de enrolamiento y emisión.
- Latencia adicional p50, p95 y p99.
- Throughput antes y después del túnel y mTLS.
- Tiempo de reconexión.
- Tiempo efectivo de revocación.
- Eventos perdidos, duplicados y fuera de orden.
- Intentos denegados por ACL.
- CPU y memoria por nodo.
- Disponibilidad del controlador, relay y gateway.
- Porcentaje de conexiones con trazabilidad completa.

## Criterios de aceptación del piloto

- Ningún servicio está públicamente expuesto.
- Un observador solo accede al recurso autorizado.
- Los intentos de escritura son rechazados.
- La frase no aparece en repositorio ni logs.
- La frase es de un solo uso.
- El certificado puede rotarse y revocarse.
- Un nodo revocado pierde acceso dentro del tiempo objetivo.
- Los eventos permiten reconstruir identidad, política, servicio y resultado.
- Los resultados pueden repetirse con configuración, dataset sintético y versiones fijadas.

## Fuentes iniciales

- [WireGuard: protocolo y criptografía](https://www.wireguard.com/protocol/)
- [WireGuard: inicio rápido](https://www.wireguard.com/quickstart/)
- [SPIFFE: conceptos](https://spiffe.io/docs/latest/spiffe-about/spiffe-concepts/)
- [SPIFFE: SVID y mTLS](https://spiffe.io/docs/latest/deploying/svids/)
- [Apache Kafka: modelo de seguridad](https://kafka.apache.org/44/security/security-model/)
- [MongoDB: Change Streams](https://www.mongodb.com/docs/manual/changestreams/)
- [MongoDB: cifrado TLS](https://www.mongodb.com/docs/manual/core/security-transport-encryption/)
- [Redis: seguridad](https://redis.io/docs/latest/manual/security/)
- [Redis: TLS](https://redis.io/docs/latest/management/security/encryption/)
- [RFC 9106: Argon2](https://www.rfc-editor.org/rfc/rfc9106.html)
- [Headscale](https://headscale.net/)
- [NetBird: funcionamiento](https://docs.netbird.io/about-netbird/how-netbird-works)
