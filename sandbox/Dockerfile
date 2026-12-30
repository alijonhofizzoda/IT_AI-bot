FROM python:3.13-slim
WORKDIR /sandbox
COPY runner.py /sandbox/runner.py
USER 65534:65534
ENTRYPOINT ["python", "-I", "-B", "/sandbox/runner.py"]
