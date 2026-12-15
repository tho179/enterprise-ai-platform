# syntax=docker/dockerfile:1
# One Dockerfile for every Java service (ADR 0015): SERVICE names the Maven module,
# e.g. docker build --build-arg SERVICE=identity-service .
ARG SERVICE

# Stage 1: build the module and the modules it uses
FROM maven:3.9-eclipse-temurin-17-alpine AS builder
ARG SERVICE
WORKDIR /build

# Optional extra root CA (e.g. an antivirus that inspects TLS, see certs/README.md);
# trusted by the build stage only, never copied into the runtime image.
RUN --mount=type=secret,id=extra_ca,required=false     if [ -s /run/secrets/extra_ca ]; then       keytool -importcert -noprompt -cacerts -storepass changeit -alias extra-ca -file /run/secrets/extra_ca;     fi

COPY pom.xml .
COPY platform-common ./platform-common
COPY platform-directory ./platform-directory
COPY identity-service ./identity-service
COPY document-service ./document-service
COPY assistant-service ./assistant-service
COPY workplace-service ./workplace-service
COPY work-service ./work-service
COPY api-gateway ./api-gateway
# The Maven cache is shared by the builds of all services, one build at a time.
RUN --mount=type=cache,target=/root/.m2,sharing=locked \
    mvn -B -q -pl "${SERVICE}" -am package -DskipTests

# Stage 2: runtime
FROM eclipse-temurin:17-jre-alpine
ARG SERVICE
WORKDIR /app

# Run as non-root user
RUN addgroup -S appgroup && adduser -S appuser -G appgroup \
    && mkdir -p /app/data/uploads \
    && chown -R appuser:appgroup /app/data
USER appuser

COPY --from=builder /build/${SERVICE}/target/app.jar app.jar

ENTRYPOINT ["java", "-jar", "app.jar"]
