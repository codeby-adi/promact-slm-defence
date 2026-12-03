# Offline public procurement and policy assistant

Upload a reviewed, public text PDF from the desktop. Select a page range, then generate a short source extract and a contextual acronym list. The optional trained Qwen draft runs locally. The interface uses a file chooser and has no web server.

## Start on a laptop

Extract the entire ZIP. Use desktop Python 3.11 or 3.12 with Tk support. On Windows, double-click **START_WINDOWS.bat** in the extracted folder. On macOS/Linux run **python3 app.py** from the project root. If Linux lacks Tk, install the distribution's python3-tk package during setup.

1. Click **Open PDF** and select **examples/OROP_pages_1-3.pdf**.
2. Keep pages **1 to 3** and click **Generate**. The default source mode works with the included pypdf reader, without pip or model files. Expected results include a 69-word extract and OROP, PBOR and CPC expansions. RM is unresolved.
3. For a single term enter its acronym before clicking Generate. An empty term selects both document tasks. The summary requires 500–1,500 words; scanned pages need prior OCR.

The source mode copies sentences and explains expansions with source context. This is a rules-based fallback. Selecting **Include local Qwen pilot draft** invokes the trained model. In document view the model supplies an additional summary; in single-term mode it proposes an expansion and meaning when direct evidence lookup is inconclusive. Verify the draft against the PDF. Only use reviewed public, unclassified, non-operational sources. Keyword checks can miss paraphrases and can also reject benign material.

## One-time setup for the trained model

The ZIP includes the trained adapter. Fetch the official Qwen base once on the target machine or prepare the same folders on a connected machine and transfer them. The weight file alone is about 1 GB. Python, PyTorch and its dependencies require additional disk and RAM. CPU inference uses float32. Models and dependencies for disconnected use must be present before disconnecting.

On Windows, double-click **SETUP_QWEN_WINDOWS.bat** for setup and a socket-blocked model smoke test. Manual commands follow. Run these from the extracted project root. On Windows use the virtual environment's Python:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-model.txt
.\.venv\Scripts\python prepare_model.py
.\.venv\Scripts\python verify_offline.py --qwen
.\.venv\Scripts\python app.py
```

On macOS/Linux create the environment with `python3 -m venv .venv`, then replace the Windows interpreter path above with `.venv/bin/python`. In the window select **Include local Qwen pilot draft**. Once prepared, the model loader always uses local files. To verify on the actual laptop, disconnect Wi-Fi and repeat the last two commands. The batch launcher uses the project virtual environment if present.

The model resides in `models/base/` and the adapter in `models/adapter/`. Never put private documents into the repository. For GPU quantisation use a separate free CUDA runtime with bitsandbytes; the desktop path does not need it. Base model source and terms: https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct

## CLI, data audit and evaluation

Run from the root. The first four commands also work without the model environment.

```sh
python demo.py examples/OROP_pages_1-3.pdf --pages 1 3
python verify_offline.py
python audit_data.py
python evaluate.py
python check_refusals.py
python demo.py --sentence "Government e Marketplace (GeM) is a procurement portal." --acronym GeM --qwen
```

`evaluate.py` rebuilds the table in the report from saved predictions (no GPU). It computes normalised exact match and word-level ROUGE-1/2/L F1 without stemming and averages per summary. It compares 80 acronym questions and the same 19 unchanged passages across scored configurations. The test set contains 100 items. Item 093 changed after generation to remove incidental operational route information and needs fresh inference. Earlier Colab overlap metrics used stemming and 20 summaries. Compare within one scoring protocol.

For training, after preparing the base run `python train_pilot.py --output models/new-pilot`. It uses the two original examples; the packaged adapter was trained in Colab. The repeat script sets a seed; the historical run did not record one. The newly added validation item was created after training. Original training and benchmarking procedures are in the notebooks; use those as a record of the Colab experiments. Their historical filenames and paths refer to the original Drive layout. For the optional notebook interface run `%run notebooks/colab_app.py` from the project root with ipywidgets installed.

**7B baseline**. The recorded scores cover the small base model, small tuned model and simple method. To obtain the missing untrained 7B baseline on a sufficiently provisioned free CUDA runtime:
```sh
python -m pip install -r requirements-model.txt bitsandbytes
python prepare_model.py --large-baseline
python large_baseline.py
python evaluate.py
```
This generation uses NF4, greedy decoding and the same task prompts and generation limits as the small-model evaluation. Provision space for the larger original checkpoint before starting. Only a completed predictions file enters scoring. The source passage is local during inference.

## Evidence and limitations

- `report.pdf` gives methods, results, limitations and the source appendix. `model_card.pdf` describes intended use, measured performance and failures.
- `data/splits/test.csv` includes the inputs, reference labels, ambiguity flags, evidence locations and AI labelling notes; `data/test.sha256` identifies this version. Exact source URLs, terms and available collection dates are in `data/sources.csv`. Missing historical dates remain blank. One validation source was added by this packaging review.
- `results/*benchmark.json` contains original timings and allocation measurements. `factuality_review.csv` records AI review of the two pilot configurations, with one example error per flagged output. `safety_pilot_results.jsonl` records original model answers. `desktop_boundary_checks.csv` tests the final document guard separately.
- `results/offline_portable_smoke.txt` records a successful source-mode test with Python site packages disabled and socket access denied. `results/table_smoke.txt` records an optional pdfplumber test on a synthetic ruled table. On a clean laptop, install `requirements.txt` to enable that table-aware parser. Unruled tables, OCR and complicated columns remain limited.
- Partial requirements include the larger baseline, independent candidate labels and candidate-authored probes, the 20–80 MB corpus target, validation beyond a smoke item, and final testing of the installed model environment on the actual laptop. Only the Colab GPU model run is evidenced. The reported peak PyTorch allocation excludes other runtime allocations.
- Before submission, publish this local repository to your chosen host, verify the reviewers can download the adapter, register according to the placement-cell reminder, and email both required recipients. No repository has been published or email sent by this package.

## AI assistance

AI helped draft code, labels, test prompts, documentation and parts of the data preparation, and scored archived outputs. The candidate executed the historical Colab runs and demonstrated PDF processing. The packaging assistant produced the desktop version, the source-mode checks, rescoring and report. Independent candidate review has not been asserted. In an interview, distinguish extracted sentences from generated text, report the two-example training size, and show a case where the trained model changes a qualifying condition.
