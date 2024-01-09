#!/bin/bash

export BINARY_TASK_WEB_HOME=/home/ddmlab/experiments/maria/binary-choice-observability-outcomes

cd $BINARY_TASK_WEB_HOME

source maria_venv/bin/activate

FLASK_APP=run.py flask run -h 0.0.0.0 -p 5885
