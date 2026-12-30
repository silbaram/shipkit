"""Studio UI language. Keep command options, paths and saved identifiers untranslated."""
from collections.abc import Mapping
import os

# Standalone CLI commands retain their original messages. Studio selects English
# on first launch and passes the current language to its worker processes.
_language = os.environ.get('SHIPKIT_STUDIO_LANG', 'ko')


def language():
    return _language


def set_language(code):
    global _language
    if code not in ('en', 'ko'):
        raise ValueError(code)
    _language = code


def tr(message, *values):
    if _language == 'ko':
        from studio_ko import MESSAGES
        message = MESSAGES.get(message, message)
    return message.format(*values) if values else message


class Labels(Mapping):
    """Resolve display tables on access, even when imported before Studio starts."""

    def __init__(self, entries):
        self.entries = entries

    def __getitem__(self, key):
        value = self.entries[key]
        if isinstance(value, tuple):
            return tuple(tr(part) for part in value)
        return tr(value)

    def __iter__(self):
        return iter(self.entries)

    def __len__(self):
        return len(self.entries)
