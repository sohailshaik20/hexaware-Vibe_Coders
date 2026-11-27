# OPTIONAL hardened sandbox image for JavaScript (see runner-python.Dockerfile)
#   docker build -f docker/runner-javascript.Dockerfile -t assessment-runner-javascript .
FROM node:20-slim
RUN find / -xdev -perm /6000 -type f -exec chmod a-s {} + || true
USER 65534:65534
WORKDIR /tmp
