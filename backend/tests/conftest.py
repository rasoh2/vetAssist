"""Configuración global de pytest: fuerza modo mock offline para pruebas reproducibles."""

import os

os.environ["APP_ENV"] = "test"
os.environ["AI_PROVIDER_MODE"] = "mock"
