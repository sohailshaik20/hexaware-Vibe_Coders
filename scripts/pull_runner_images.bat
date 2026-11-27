@echo off
REM Downloads the sandbox images used to execute candidate code (one-time, needs Docker Desktop running)
docker pull python:3.11-slim
docker pull node:20-slim
