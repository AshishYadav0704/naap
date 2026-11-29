"""Swappable voice/AI providers.

Each provider is a thin, well-tested HTTP adapter. The rest of the app talks to
the `Providers` registry only, so a vendor can be replaced by editing one file
and an environment variable.

Defaults when no keys are set:
  * speech-to-text  -> the browser's built-in recogniser (runs client-side)
  * understanding   -> the built-in Hinglish rule engine (runs on this server)
  * text-to-speech  -> the browser's speechSynthesis (runs client-side)
"""

from .registry import Providers, ProviderError, get_providers

__all__ = ["Providers", "ProviderError", "get_providers"]
