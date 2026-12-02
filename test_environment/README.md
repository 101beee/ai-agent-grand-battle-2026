English | [한국어](README.KR.md)

# Agent Testing UI

A local chat interface for running each team's submitted agent. This application is independent of the [results presentation](../presentation/README.md).

## Start

Python 3.11 or later:

```bash
cd test_environment
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python launch.py
```

On Windows, activate with `.venv\Scripts\Activate.ps1` in PowerShell. The interface opens at `http://127.0.0.1:8501`. Use `python launch.py --no-browser` to start without opening a tab. `AGENT_WORKBENCH_PORT` selects another port.

The repository includes the interface and question catalog. Agent execution requires the local submissions, their Python environments and input files described below. Without a configured submission, the interface and library remain available and execution returns a configuration message.

## Use

1. Select a team on the left and its submission at the top.
2. Type a question or open TEST LIBRARY to select a team, teaching assistant or hidden question.
3. Open a question to inspect its full prompt and input files. Images, spreadsheets and ZIP contents have previews when the corresponding files are installed.
4. Run the question and inspect the answer, live log and generated files. Logs follow new output while you are at the bottom; scrolling up preserves your reading position.
5. Check questions in the batch panel and select **Run selected questions**. Only those questions run, in catalog order, after the previous process has finished and cleaned up.
6. Use **Stop** or **Stop all** to end execution. **Clear all history** moves completed records into local recovery storage.

The runner makes a fresh copy from the preserved source for each question. The UI displays the submitted agent's output and does not supply answers or repair the agent. There is no application-level task deadline. Existing limits inside submitted agents remain part of their code.

## Connect a Configured Execution Environment

```bash
export AGENT_SUBMISSIONS_DIR=/absolute/path/to/private-submissions
export AGENT_CATALOG_PATH=/absolute/path/to/private-catalog.json
python launch.py
```

PowerShell uses `$env:AGENT_SUBMISSIONS_DIR = "C:\path\to\private-submissions"` and the same syntax for other variables. Use the Linux execution setup below for the bundled sandbox.

| Setting | Purpose |
|---|---|
| `AGENT_SUBMISSIONS_DIR` | Local directory containing `profiles.json`, `pristine/`, and per-submission execution environments |
| `AGENT_CATALOG_PATH` | Optional private catalog; defaults to `data/catalog.json` |
| `AGENT_EXECUTOR_PATH` | Optional existing `run_student.py` exporting `command(profile, args, network, model_only, cleanup_callbacks)` |
| `AGENT_WORKBENCH_PORT` | Local HTTP port, default `8501` |
| `AGENT_RUNTIME_ROOT` | Optional Python/runtime directory mounted inside the bundled Linux sandbox |
| `AGENT_NODE_BIN` | Optional Node executable directory used by agent tools |
| `AGENT_MODEL_HOST` | Hostname of the provided local-model HTTPS endpoint for model-only mode; local Ollama uses port 11434 |

An existing executor at `AGENT_SUBMISSIONS_DIR/tools/run_student.py` is used automatically. Otherwise the bundled [executor](executor/run_student.py) is used. It requires Linux, Bubblewrap (`bwrap`), and the configured environments. On Ubuntu, install Bubblewrap with `sudo apt install bubblewrap`. The web interface can be viewed on other platforms, but the bundled isolated execution backend is Linux-specific.

For a new runtime, start from [profiles.example.json](data/profiles.example.json). Keep an untouched copy of each code variant under `pristine/<variant>/`. Each profile identifies the code root, project directory, Python environment, executable and entry script. Match its ID to a submission in the catalog. The bundled executor reads optional per-submission configuration from `runtime.env` next to that submission's configured code directory. Prepare the model servers, browser runtimes and tool dependencies required by the submitted code in those environments.

## Input Files and References

Place the catalog's named input files under `private/inputs/`, or set their paths in a private catalog. Relative asset paths are resolved from this application directory. Missing inputs are shown by name with a setup indicator. The face-training archive remains a locally supplied input; the test images and labels stay in the evaluator's private directory.

Optional teaching assistant notes belong in `private/references.json`, keyed by task ID. They are displayed by the reference button and are not attached to agent execution.

## Face-Model Evaluation

Install the supplied evaluator under `private/face-evaluation/dataset/이미지인식_평가기/`, with `evaluator.py`, `classes.json` and `test/` in their original structure. After a run has produced prediction code and weights:

```bash
python tools/evaluate_faces.py RUN_ID --submission work/predict.py --checkpoint work/best_model.pt
```

Paths are relative to that run's project directory. Prediction runs in a separate copy without network access or test labels; scoring then runs separately with the original evaluator. The tool does not modify submitted source or weights. Jobs are saved under `private/face-evaluation/jobs/`.

## Files

| Path | Purpose |
|---|---|
| `app.py`, `engine.py` | Authenticated local HTTP interface and execution queue |
| `static/` | Team selection, chat, problem library and input previews |
| `data/catalog.json` | Public question and team catalog |
| `executor/` | Linux sandbox, configuration loader and model relay |
| `private/` | Local runtime settings, references and evaluator data |
| `runs/` | Per-run copies, logs, answers and generated files |

The last two directories are created locally and excluded from version control.
