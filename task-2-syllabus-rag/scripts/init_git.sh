#!/usr/bin/env bash
# Build a Git history in which every numbered requirement of the assignment has
# a commit of its own, so the repository shows the work step by step.
#
# Run once, from the project root, after setting your own Git identity:
#
#   git config --global user.name  "Your Name"
#   git config --global user.email "you@example.com"
#   bash scripts/init_git.sh
#
# Commits are authored by you. Each message carries a Co-Authored-By trailer
# recording that an AI assistant contributed - keep it: two of the syllabuses in
# this very dataset require AI use to be declared.
set -euo pipefail

# Works in two layouts:
#   - standalone: this folder becomes a new repository (git init);
#   - inside an existing repository (e.g. a course repo with one folder per
#     task): commits go on top of that repository's history and touch only
#     this folder. Paths below are relative to this folder either way.
if git rev-parse --show-toplevel >/dev/null 2>&1; then
  INSIDE_REPO=1
  if [ -n "$(git ls-files -- . | head -1)" ]; then
    echo "This folder already has tracked files in the enclosing repository; commit by hand."
    exit 1
  fi
else
  INSIDE_REPO=0
fi
if ! git config user.name >/dev/null 2>&1 || ! git config user.email >/dev/null 2>&1; then
  echo "Set git user.name and user.email first (see the header of this script)."
  exit 1
fi

TRAILER=$'\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>'

commit () {  # commit <message> <path>...
  local msg="$1"; shift
  git add -- "$@"
  git commit -q -m "${msg}${TRAILER}"
  printf '  %s\n' "$msg"
}

[ "$INSIDE_REPO" = 1 ] || git init -q

commit "chore: project scaffold, dependencies and configuration" \
  .gitignore requirements.txt .env.example Makefile pytest.ini syllabus_rag/__init__.py \
  syllabus_rag/console.py syllabus_rag/config.py

commit "step 2: add the four original syllabuses as untouched source data" \
  data/source

commit "step 2: annotate the sources and generate the dataset from them" \
  data/annotations/CSCI408.yaml data/annotations/PHYS421.yaml \
  data/annotations/PLS120.yaml data/annotations/KAZ378.yaml \
  scripts/__init__.py scripts/convert_sources.py

commit "step 2: add the Kazakh-English translation and two derived reference notes" \
  data/authored

commit "step 2: verify the generated dataset against the source documents" \
  data/annotations/facts.yaml scripts/verify_dataset.py

commit "step 2: commit the generated dataset and source extractions" \
  data/raw data/extracted

commit "step 3: run Qdrant locally and define the hybrid collection" \
  docker-compose.yml syllabus_rag/vectordb.py syllabus_rag/textutil.py

commit "step 4: embeddings client - Gemini, OpenAI, DIAL and offline backends" \
  syllabus_rag/embeddings.py

commit "step 5: chunking and the ingestion script that fills the database" \
  syllabus_rag/chunking.py syllabus_rag/ingest.py

commit "step 6: LLM client for Gemini, DIAL and OpenAI, with an offline fallback" \
  syllabus_rag/llm.py

commit "step 8: join the system - hybrid retrieval, fenced context, cited answers" \
  syllabus_rag/retrieval.py syllabus_rag/rag.py

commit "step 7: command-line interface" \
  syllabus_rag/cli.py

commit "step 7: Streamlit interface with source inspection and a no-RAG comparison" \
  syllabus_rag/app.py

commit "test: unit and integration tests for tokenisation, chunking and retrieval" \
  tests

commit "eval: gold question set and retrieval metrics harness" \
  data/eval eval

commit "security: demonstrate and defend the prompt injection in the PLS 120 syllabus" \
  scripts/injection_demo.py

commit "step 1: project description, requirement map, transcripts and video shot list" \
  PROJECT.md README.md HANDOFF.md docs scripts/init_git.sh

# anything not explicitly listed above (index report, eval results, ...)
if [ -n "$(git status --porcelain -- .)" ]; then
  commit "chore: generated reports and saved evaluation results" .
fi

echo
echo "Done. $(git rev-list --count HEAD) commits."
echo "Review with:  git log --oneline --stat | head -60"
echo
if [ "$INSIDE_REPO" = 1 ]; then
  echo "Next: git push"
else
  echo "Next: create an empty repository on GitHub, then"
  echo "  git remote add origin <url>"
  echo "  git branch -M main && git push -u origin main"
fi
