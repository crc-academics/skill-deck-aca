"""Reject pre-contract CRC slide builders.

These scripts are kept for historical auditability, but they must not be able
to mutate a live presentation.  The only supported path is the manifest-driven
compiler plus native readback and visual QA gates.
"""


def reject_legacy_path(script_name):
    raise RuntimeError(
        f"Legacy CRC Slides path disabled: {script_name}. "
        "Use scripts/native_slides.py with a contract-complete manifest, "
        "then run native readback and browser visual QA before finalize."
    )
