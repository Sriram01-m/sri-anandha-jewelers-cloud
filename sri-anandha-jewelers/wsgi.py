"""WSGI entrypoint for Gunicorn on AWS EC2."""

from app import create_app
from app.config import ProductionConfig

app = create_app(ProductionConfig)
