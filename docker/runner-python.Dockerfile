# OPTIONAL hardened sandbox image for Python. The platform works with the stock
# python:3.11-slim image; build this one to pin your own version:
#   docker build -f docker/runner-python.Dockerfile -t assessment-runner-python .
# then set RUNNER_IMAGE_PYTHON=assessment-runner-python in .env
FROM python:3.11-slim
RUN rm -rf /root/.cache && find / -xdev -perm /6000 -type f -exec chmod a-s {} + || true
USER 65534:65534
WORKDIR /tmp
