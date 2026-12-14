# Lab 18 — Extension survey

Detector contract: `frigate/object_detection/base.py`
- `class ObjectDetector(ABC)` with `@abstractmethod detect(self, tensor_input, threshold=0.4) -> list`
- `class BaseLocalDetector(ObjectDetector)` provides process/shared-memory plumbing;
  concrete backends live in `frigate/detectors/plugins/` (14 backends).
- Backend selection: `create_detector()` from `frigate/detectors`.

GenAI plugin pattern: `frigate/genai/plugins/ollama.py`
- Imports `GenAIClient, register_genai_provider` from `frigate.genai`.
- Provider is registered through that decorator/registry, then selected by
  `GenAIProviderEnum` in `frigate/config`.

Extension points confirmed:
- Detectors: `frigate/detectors/plugins/` (14 files, `__init__.py` excluded).
- GenAI: `frigate/genai/plugins/` (azure-openai, gemini, llama_cpp, ollama, openai).
- Docs: `docs/docs/integrations/third_party_extensions.md`.

Negative check: no SMS plugin exists in `frigate/genai/plugins/` — SMS stays a
VisionGuard proposal, not a native plugin.

Evidence: `evidence/static_results.json` (LAB18 checks).
