#!/bin/sh
set -eu
uv run --locked --inexact ruff check god_model scripts tests
exec uv run --locked --inexact pytest -q
