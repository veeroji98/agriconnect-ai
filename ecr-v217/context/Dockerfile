FROM maven:3.9-eclipse-temurin-21 AS compile
WORKDIR /build
COPY backend/ backend/
RUN cd backend && mvn -B -ntp compile dependency:copy-dependencies -DincludeScope=runtime -DoutputDirectory=/build/lib
COPY Probe.java .
RUN javac -d backend/target/classes Probe.java
COPY resilience/ resilience/
RUN mkdir checks && javac -proc:none -cp "backend/target/classes:lib/*" -d checks resilience/*.java && for name in CircuitTest RetryTest LaneTest; do java -cp "checks:backend/target/classes:lib/*" com.agriconnect.$name || exit 1; done

FROM amazonlinux:2023 AS javaruntime
RUN dnf -y --refresh upgrade && \
    dnf -y --setopt=install_weak_deps=False install java-21-amazon-corretto-headless && \
    dnf clean all && rm -rf /var/cache/dnf && java -version

FROM javaruntime AS backend
WORKDIR /app
COPY --chown=10001:10001 --from=compile /build/backend/target/classes/ classes/
COPY --chown=10001:10001 --from=compile /build/lib/ lib/
RUN mkdir -p .local/mailbox && chown -R 10001:10001 .local
USER 10001:10001
ENTRYPOINT ["java","-XX:ActiveProcessorCount=2","-cp","classes:lib/*"]

FROM maven:3.9-eclipse-temurin-21 AS relaybuild
WORKDIR /build
COPY relay-pom.xml pom.xml
RUN mvn -B -ntp dependency:copy-dependencies -DincludeScope=runtime -DoutputDirectory=/build/lib
COPY relay/OrderRelay.java .
RUN javac -cp 'lib/*' OrderRelay.java
FROM javaruntime AS relay
WORKDIR /app
COPY --chown=10001:10001 --from=relaybuild /build/lib/ lib/
COPY --chown=10001:10001 --from=relaybuild /build/OrderRelay*.class ./
RUN mkdir -p .local/kafka-v4 && chown -R 10001:10001 .local
USER 10001:10001
CMD ["sh","-ec","java -Xmx96m -cp '.:lib/*' OrderRelay init && exec java -Xmx96m -cp '.:lib/*' OrderRelay"]

FROM eclipse-temurin:21-jdk AS gatewaybuild
WORKDIR /build
COPY gateway/ .
RUN javac Gateway.java && rm Gateway.java
FROM javaruntime AS gateway
WORKDIR /app
COPY --chown=10001:10001 --from=gatewaybuild /build/ .
USER 10001:10001
CMD ["java","-Xmx96m","Gateway"]

FROM backend AS api
ENV SERVER_ADDRESS=0.0.0.0
CMD ["-Xmx256m","com.agriconnect.AgriConnect"]

FROM backend AS inventory
CMD ["-Xmx96m","com.agriconnect.CommandNode","INVENTORY"]

FROM backend AS orders
CMD ["-Xmx128m","com.agriconnect.CommandNode","ORDERS"]

FROM python:3.12-slim-trixie AS pybase
RUN apt-get -o APT::Update::Error-Mode=any update && \
    DEBIAN_FRONTEND=noninteractive apt-get -y upgrade && rm -rf /var/lib/apt/lists/*
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN mkdir -p .local/v7 .local/delivery && chown -R 10001:10001 .local

USER 10001:10001
RUN python -c "import sqlite3,ssl; db=sqlite3.connect(':memory:'); assert db.execute('select 1').fetchone()==(1,); print(sqlite3.sqlite_version,ssl.OPENSSL_VERSION)"
USER 0

FROM pybase AS payment
COPY py/payment.py .
USER 10001:10001
CMD ["python","payment.py"]

FROM pybase AS analytics
COPY py/analytics.py .
COPY py/ai-engine/ ai-engine/
COPY py/planner-v9/ planner-v9/
USER 10001:10001
CMD ["python","analytics.py"]

FROM pybase AS consumer
RUN pip install --no-cache-dir --only-binary=:all: confluent-kafka==2.10.1
COPY py/ai-engine/ ai-engine/
COPY py/kafka-v4/ kafka-v4/
USER 10001:10001
CMD ["python","kafka-v4/analytics.py"]
