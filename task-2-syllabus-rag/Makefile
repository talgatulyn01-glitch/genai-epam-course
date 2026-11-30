.PHONY: install up down convert ingest ask ui eval verify injection-demo reset test
install:          ; pip install -r requirements.txt
up:               ; docker compose up -d && sleep 3 && curl -s localhost:6333/healthz && echo
down:             ; docker compose down
convert:          ; python -m scripts.convert_sources
verify:           ; python -m scripts.verify_dataset
ingest:           ; python -m syllabus_rag.cli ingest --recreate
ask:              ; python -m syllabus_rag.cli ask "$(Q)"
ui:               ; streamlit run syllabus_rag/app.py
eval:             ; python -m syllabus_rag.cli eval
injection-demo:   ; python -m scripts.injection_demo
test:             ; python -m pytest
reset:            ; rm -rf .qdrant_local data/raw/*.md data/index_report.json
