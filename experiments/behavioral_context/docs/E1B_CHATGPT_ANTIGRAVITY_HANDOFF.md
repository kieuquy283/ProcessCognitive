# E1B private handoff: ChatGPT Astra × Antigravity Hydrogen

**State:** runnable protocol and synthetic checks only. No real StudentBench E1B labels are included. Results are LLM silver labels, never human gold. The six categories are an operational pilot rubric, not a validated ontology.

## Model and access check

OpenAI lists GPT-6 Astra (`gpt-6-astra`) and the newer GPT-6.2 Astra (`gpt-6.2-astra`) in its official model catalog. Google identifies Gemini 4 Hydrogen as `gemini-4-hydrogen` and describes selecting it in Antigravity. See https://developers.openai.com/api/docs/models and https://developers.googleblog.com/gemini-hydrogen-for-robotics/ . Product availability does not identify the model actually used in a particular ChatGPT chat. Before Judge A, confirm the ChatGPT model selector/session metadata shows Astra; before Judge B, confirm the Antigravity model selector shows `gemini-4-hydrogen`. Save a private screenshot or run metadata file and give its local path as `--model-evidence` when importing. The importer records this file's SHA256; it remains an audit record, not cryptographic provider attestation. Stop if either model cannot be selected or identified.

## Rebuild the locked source locally

Use the pinned StudentBench revision `304c8d63c726e72b60510bba3a44454fc0726721`. The checked-in repository has no real 280-row transcript, so these commands require a private local download. Run from the repository root in PowerShell:

```powershell
python -m pip install -r experiments/behavioral_context/requirements-pilot.txt
python experiments/behavioral_context/download_e1_subset.py --out data/studentbench_e1
python experiments/behavioral_context/extract_e1_candidates.py --root data/studentbench_e1 --out annotation_work/e1_source
python experiments/behavioral_context/e1_context_pilot.py --sessions annotation_work/e1_source/sessions_E0_INTERNAL.csv --turns annotation_work/e1_source/turns_E1_PRIVATE_UNLABELED.csv --out annotation_work/e1
python experiments/behavioral_context/e1b_local.py prepare --manifest annotation_work/e1/E1_split_manifest_PRIVATE.csv --summary annotation_work/e1/E1_sampling_summary.json --sheet annotation_work/e1/e1_annotator_A_UNLABELED.csv --out annotation_work/e1b/development
```

`prepare` refuses samples unless 280 source keys hash to `0d0b1fb524b0dd9abebed7abcff87c84788eb04072ef89d7d1f4dd16da5ac7af`, the split is 200/80, source sessions do not overlap, and the sheet is blank and score-free. It exports **only the 200 development turns** in 40 five-record `.prompt.txt` files. Do not send the 80 holdout turns during pilot tuning. The private source download includes assessment files needed by upstream extraction; the E1B export excludes scores.

## Independent run and data transfer

The canonical prompts are `annotation_work/e1b/development/development-001.prompt.txt` through `development-040.prompt.txt`. Their byte hashes and order are in `batch_manifest.json`. Give **the same prompt file bytes** to both judges, one batch per fresh request. Do not paraphrase the rubric, reorder records, or include previous outputs in later requests. Save each response as UTF-8 JSON with the corresponding name, for example `annotation_work/e1b/responses_A/development-001.json` and `responses_B/development-001.json`.

- **Judge A, ChatGPT:** use this chat only after its model identity is visibly verified as Astra. Attach/paste one prompt file at a time. Copy only its JSON reply to the A response folder. If the current chat is not Astra or the model cannot be verified, open/select a verified Astra session and record that session in run provenance.
- **Judge B, Antigravity:** select `gemini-4-hydrogen`. Give it a separate folder containing only copies of the canonical prompt files. Do not expose the A response folder, A labels, score files, or this chat's judgments. Save only B JSON replies in the B response folder. Antigravity and ChatGPT are not automatically connected here; local prompt and JSON files are the explicit bridge.
- Check the dataset's license, consent and institutional data-transfer requirements before sending source dialogue to either service. Keep raw prompts/responses local in ignored `annotation_work/`; never commit them or upload them as GitHub attachments. Store model screenshots locally too.

The required response is exactly:

```json
{
  "batch_id": "development-001",
  "labels": [
    {
      "pilot_id": "E1-001",
      "primary_label": "EXPLANATION_REQUEST",
      "secondary_label": null,
      "confidence": "high",
      "evidence": "Asks why a step works"
    }
  ]
}
```

The example shows one label only for readability; a real response must include **all five IDs in the manifest order**. Allowed primary values: the six rubric labels plus `UNCLEAR`, `OUT_OF_SCOPE`. Secondary is null or a *different* one of the six behavioral labels. Confidence is `low`, `medium`, or `high`. Evidence is a short source-grounded phrase of at most 240 characters. No prose, Markdown fences, extra keys, or other judge's labels.

## Validate, import and measure

After **all 40 response files exist per judge**, run:

```powershell
python experiments/behavioral_context/e1b_local.py import --batch-manifest annotation_work/e1b/development/batch_manifest.json --responses annotation_work/e1b/responses_A --judge A --family openai --model-id gpt-6.2-astra --model-evidence "local-path-to-A-model-selection-evidence" --run-id A-original-001 --out annotation_work/e1b/A-development.json
python experiments/behavioral_context/e1b_local.py import --batch-manifest annotation_work/e1b/development/batch_manifest.json --responses annotation_work/e1b/responses_B --judge B --family google --model-id gemini-4-hydrogen --model-evidence "local-path-to-B-model-selection-evidence" --run-id B-original-001 --out annotation_work/e1b/B-development.json
python experiments/behavioral_context/e1b_local.py audit --a annotation_work/e1b/A-development.json --b annotation_work/e1b/B-development.json --out annotation_work/e1b/development-audit.json
```

Use `gpt-6-astra` if that is the verified actual A model instead. Import checks every batch file hash, row count and order, allowed values, and run provenance; it refuses incomplete or malformed results and never invents labels. Audit checks matching source/prompt/rubric manifests and independent model families. It reports raw agreement, Cohen's κ including dispositions, each judge's abstention, either-judge abstention, silver consensus coverage and a confusion table. κ is `null` if its denominator is zero (for example, every label is the same). These figures measure inter-LLM reliability, not label accuracy against humans.

Review disagreements using **development only**. To unlock holdout, create a private JSON file recording `development_review_complete: true`, `holdout_protocol_frozen: true`, and exact `source_keys_sha256`, `rubric_sha256`, `prompt_sha256` copied from `batch_manifest.json`. A changed rubric or prompt requires a new version and a fresh development run. Then `prepare --phase locked_holdout --freeze-manifest <private file>` exports 80 holdout records once. Keep all holdout results separate from pilot revisions.

## Verification boundary

The accompanying synthetic test exercises 200-row batching, both strict imports, κ, malformed ID rejection and holdout blocking. It does **not** claim a live Astra or Hydrogen invocation. Report "gán nhãn đã thực hiện" only after both real JSON output sets exist, imports pass, and the source hash matches. Do not treat agreement as human gold or use outcomes to resolve disagreements.
