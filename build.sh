#!/usr/bin/env bash
# Render runs this file every time it builds the website.
set -o errexit  # stop if any command fails

pip install -r requirements.txt       # install all Python packages
python manage.py collectstatic --no-input  # copy CSS/JS into staticfiles/
python manage.py migrate              # create/update database tables
